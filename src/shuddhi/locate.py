"""Finds WHERE the numbers of a table stand on a scan, with plain image processing. It never reads anything: no OCR engine is used.
In: the page image, and how many rows and number columns Patram's table has. Out: boxes [row][column], or None if the page does not clearly
show a table of exactly that shape. Refusing is right: a wrong position would make a second look read the wrong number."""
import cv2, numpy as np


def _ink(gray):
    """1 where there is ink, with ruled lines removed. Works on uneven lighting."""
    h, w = gray.shape; back = cv2.medianBlur(cv2.dilate(gray, np.ones((7, 7), np.uint8)), 41); flat = 255 - cv2.absdiff(gray, back); t, _ = cv2.threshold(flat, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU); ink = (flat < min(t, 235)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink, connectivity=8); keep = np.zeros(n, np.uint8); keep[1:] = (st[1:, 4] >= 6); ink = keep[lab]
    across = cv2.dilate(cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((1, max(40, w // 18)), np.uint8)), np.ones((3, 5), np.uint8)); down = cv2.dilate(cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((max(40, h // 18), 1), np.uint8)), np.ones((5, 3), np.uint8))
    return ink & (1 - across) & (1 - down)


def _angle(ink):
    """The small turn (degrees) that makes the text lines sharpest."""
    small = cv2.resize(ink * 255, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA).astype(np.float32); h, w = small.shape
    def sharp(a): p = cv2.warpAffine(small, cv2.getRotationMatrix2D((w / 2, h / 2), a, 1), (w, h)).sum(1); return float(((p[1:] - p[:-1]) ** 2).sum())
    best = max(np.arange(-3, 3.01, .5), key=sharp); return max(np.arange(best - .4, best + .41, .1), key=sharp)


def _runs(on):
    edge = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(np.int8), [0]]))); return list(zip(edge[::2], edge[1::2]))


def locate(gray, rows, cols):
    if rows < 2 or cols < 1: return None
    h, w = gray.shape; ink = _ink(gray); a = _angle(ink); M = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1); ink = cv2.warpAffine(ink, M, (w, h), flags=cv2.INTER_NEAREST)
    line = ink.sum(1); bands = [(t, b) for t, b in _runs(line > max(2, .004 * w)) if b - t >= 5]
    if len(bands) < rows: return None
    tall = float(np.median([b - t for t, b in bands])); bands = [x for x in bands if .45 * tall <= x[1] - x[0] <= 2.2 * tall]; words = []
    for t, b in bands:                                            # words on each line: ink joined across gaps smaller than a space between columns
        words.append([(l, r) for l, r in _runs(cv2.dilate(ink[t:b].max(0)[None], np.ones((1, max(3, int(.75 * tall))), np.uint8))[0] > 0) if ink[t:b, l:r].sum() >= 6])
    found = []
    for s in range(len(bands) - rows + 1):                        # `rows` lines in a row, evenly spaced, each with a label and `cols` groups to its right
        use = range(s, s + rows); mid = [sum(bands[i]) / 2 for i in use]; step = np.diff(mid)
        if len(step) and (step.max() > 1.5 * np.median(step) or step.min() < .6 * np.median(step)): continue
        if any(len(words[i]) < cols for i in use): continue
        right = np.array([[r for _, r in words[i][-cols:]] for i in use], float); left = np.array([[l for l, _ in words[i][-cols:]] for i in use], float); spread = lambda x: np.abs(x - np.median(x, 0)).max(0)
        off = np.minimum(spread(right), spread(left)).max(); extra = np.mean([len(words[i]) == cols + 1 for i in use])
        if off <= 1.1 * tall: found.append((extra, -off, s, left, right))
    if not found: return None
    if max(f[2] for f in found) - min(f[2] for f in found) > 1: return None   # more lines of this shape than a header explains: Patram lost a row, or there are two tables
    extra, _, s, left, right = max(found, key=lambda f: f[2])     # the header has the same shape as the rows, so take the lower block
    l, r = left.min(0), right.max(0)
    if (r[:-1] >= l[1:]).any(): return None
    before = [words[i][-cols - 1][1] for i in range(s, s + rows) if len(words[i]) > cols]; edges = [((max(before) if before else l[0] - tall) + l[0]) / 2] + list((r[:-1] + l[1:]) / 2) + [min(w - 1, r[-1] + .5 * tall)]
    mids = [(bands[i][0], bands[i][1]) for i in range(s, s + rows)]; tops = [mids[0][0] - .35 * tall] + [(mids[i][1] + mids[i + 1][0]) / 2 for i in range(rows - 1)] + [mids[-1][1] + .35 * tall]; back = cv2.invertAffineTransform(M); out = []
    for i in range(rows):
        out.append([])
        for j in range(cols):
            q = np.array([[edges[j], tops[i], 1], [edges[j + 1], tops[i], 1], [edges[j + 1], tops[i + 1], 1], [edges[j], tops[i + 1], 1]]) @ back.T; out[-1].append([round(float(v), 1) for v in (*q.min(0), *q.max(0))])
    return out

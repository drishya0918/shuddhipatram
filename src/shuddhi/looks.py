"""Makes the extra looks at a page. A look is a crop plus a prompt; Patram does the reading.
In: page image + cell boxes [row][col] = (left, top, right, bottom). Out: small images and what to ask.
Looks: 0 page | 1 row | 2 column | 3 blind A | 4 blind B. A blind crop shows ONE cell and nothing else, so the total cannot be
guessed from neighbours. A and B differ in crop, size and prompt, so that agreeing means something."""
import re
import cv2, numpy as np
from .equations import number

PAGE, ROW, COLUMN, BLIND_A, BLIND_B = range(5)
NAMES = ["page", "row", "column", "blind A", "blind B"]
BLIND = (BLIND_A, BLIND_B)
PROMPTS = {ROW: "Extract all text from this page.", COLUMN: "Extract all text from this page.",
           BLIND_A: "Extract all text from this page.", BLIND_B: "What number is printed in this image? Reply with the number only."}


def load(image: bytes): return cv2.imdecode(np.frombuffer(image, np.uint8), cv2.IMREAD_GRAYSCALE)


def _cut(page, box, pad, scale, border):
    h, w = page.shape; l, t, r, b = box; l, t, r, b = max(0, int(l - pad[0])), max(0, int(t - pad[1])), min(w, int(r + pad[0] + .99)), min(h, int(b + pad[1] + .99))
    a = cv2.resize(page[t:b, l:r], None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return cv2.imencode(".png", cv2.copyMakeBorder(a, border, border, border, border, cv2.BORDER_CONSTANT, value=int(np.median(page))))[1].tobytes()


def _union(boxes): b = np.array(boxes); return b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max()


def crop(page, boxes, look, row, col) -> bytes:
    """`row`/`col` name the cell; a row look ignores `col`, a column look ignores `row`."""
    if look == ROW: return _cut(page, _union(boxes[row]), (2, 1), 2, 20)
    if look == COLUMN: return _cut(page, _union([r[col] for r in boxes]), (1, 1), 1.5, 20)
    if look == BLIND_A: return _cut(page, boxes[row][col], (-2, -1), 3, 40)
    if look == BLIND_B: return _cut(page, boxes[row][col], (0, 0), 5, 70)
    raise ValueError(look)


def numbers_in(text, count):
    """The numbers read, in order, exactly as written. If there are not exactly `count` of them we cannot tell which is which: all None."""
    text = re.sub(r"```\w*|<[^>]*>|[|*#$\\]", "\n", text); lines = [x.strip() for x in text.split("\n") if x.strip()]
    if count == 1: return [lines[0] if len(lines) == 1 and number(lines[0]) else None]     # one cell: the whole answer must be one number
    found = re.findall(r"(?<![\w.,])\d[\d,]*(?:\.\d{1,2})?(?![\w%]|\.\d)", "\n".join(lines))
    return found if len(found) == count else [None] * count

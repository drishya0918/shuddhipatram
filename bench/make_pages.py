"""Draws whole synthetic pages with known answers. No reading happens here, so no OCR engine is involved.
In: a seed. Out: <out>/<set>/NNN.jpg and <out>/<set>/truth.json (printed and true tables, cell boxes, blur level).
Sets:  dev     30 pages, five blur levels (or, with --shrink, poor low-detail scans), some with one planted paper mistake
       wrongsum 40 clear pages, each with exactly one wrong printed TOTAL (for the silent-fix rate)
       hidden  12 clear pages, each with three blotted-out body cells (does Patram abstain or invent?)
Usage: python -m bench.make_pages --out data/phase0 --seed 1501 [--blur 0.6 1.0 1.4 1.8 2.2]"""
import argparse, json, random
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

WIN, LIB, DJV = "C:/Windows/Fonts/", "/usr/share/fonts/truetype/liberation/", "/usr/share/fonts/truetype/dejavu/"
FONTS = [[WIN + "arial.ttf", LIB + "LiberationSans-Regular.ttf"], [WIN + "times.ttf", LIB + "LiberationSerif-Regular.ttf"],
         [WIN + "cour.ttf", LIB + "LiberationMono-Regular.ttf"], [WIN + "verdana.ttf", DJV + "DejaVuSans.ttf"],
         [WIN + "georgia.ttf", DJV + "DejaVuSerif.ttf"]]
A = ["Asan", "Bel", "Chand", "Dev", "Gopal", "Hari", "Kesh", "Lakh", "Madh", "Nand", "Pal", "Ram", "Sona", "Tara", "Uday"]
B = ["pur", "garh", "nagar", "wadi", "gaon", "khera", "patti", "tola"]
HEADS = ["Males", "Females", "Wheat", "Rice", "Pulses", "Cotton", "Literate", "Workers", "Cattle", "Wells"]


def indian(v):
    s = str(v)
    if len(s) <= 3: return s
    h, p = s[:-3], []
    while len(h) > 2: p.insert(0, h[-2:]); h = h[:-2]
    return ",".join(([h] if h else []) + p + [s[-3:]])


def change_digit(rng, v):
    s = str(v); k = rng.randrange(len(s))
    d = rng.choice([x for x in "0123456789" if x != s[k] and not (k == 0 and x == "0")])
    return int(s[:k] + d + s[k + 1:])


def make_page(rng, kind, blur, shrink=None):
    R, C = rng.randint(6, 14), rng.randint(3, 6)
    top = [rng.choice([300, 3000, 20000]) for _ in range(C)]
    body = [[rng.randint(t // 10, t) for t in top] for _ in range(R)]
    true = [r + [sum(r)] for r in body]; true.append([sum(c) for c in zip(*true)])
    printed, wrong, hidden = [r[:] for r in true], None, []
    if kind == "wrongsum":
        wrong = rng.choice([[i, C] for i in range(R)] + [[R, j] for j in range(C)])
    elif kind == "dev" and rng.random() < .4:
        wrong = [rng.randint(0, R), rng.randint(0, C)]
    if wrong: printed[wrong[0]][wrong[1]] = change_digit(rng, true[wrong[0]][wrong[1]])
    if kind == "hidden": hidden = [list(divmod(x, C)) for x in rng.sample(range(R * C), 3)]

    path = next(p for p in rng.choice(FONTS) if Path(p).exists())
    size = rng.randint(19, 25); f, big = ImageFont.truetype(path, size), ImageFont.truetype(path, size + 5)
    labels = rng.sample([a + b for a in A for b in B], R) + ["Total"]; heads = ["Village"] + rng.sample(HEADS, C) + ["Total"]
    W, H, x0, y0, first, rh = 1240, 1000, 60, 150, 200, int(size * 1.9)
    cw = (W - 2 * x0 - first) / (C + 1); im = Image.new("L", (W, H), 255); d = ImageDraw.Draw(im)
    d.text((W / 2, 70), f"Table {rng.randint(1, 40)}. Village statement", font=big, fill=0, anchor="mm")
    y = lambda i: y0 + (i + 1) * rh                # i = -1 is the header row
    boxes = []
    for j, h in enumerate(heads):
        d.text((x0 + 8, y(-1) + rh / 2) if j == 0 else (x0 + first + j * cw - 10, y(-1) + rh / 2), h, font=f, fill=0, anchor="lm" if j == 0 else "rm")
    for i in range(R + 1):
        d.text((x0 + 8, y(i) + rh / 2), labels[i], font=f, fill=0, anchor="lm"); boxes.append([])
        for j in range(C + 1):
            l, r = x0 + first + j * cw, x0 + first + (j + 1) * cw
            d.text((r - 10, y(i) + rh / 2), indian(printed[i][j]), font=f, fill=0, anchor="rm"); boxes[-1].append([l, y(i), r, y(i) + rh])
            if [i, j] in hidden:                   # solid blot over the whole number
                d.ellipse((r - 20 - size * 5, y(i) + 2, r - 2, y(i) + rh - 2), fill=25)
                d.rectangle((r - 10 - size * 4.4, y(i) + 6, r - 6, y(i) + rh - 6), fill=25)
    ruled = rng.random() < .6
    for i in range(-1, R + 2):
        if ruled or i in (-1, 0, R, R + 1): d.line((x0, y(i), W - x0, y(i)), fill=0, width=1)
    if ruled:
        for x in [x0, x0 + first] + [x0 + first + (j + 1) * cw for j in range(C + 1)]: d.line((x, y(-1), x, y(R + 1)), fill=0, width=1)

    a, M = np.array(im), cv2.getRotationMatrix2D((W / 2, H / 2), rng.uniform(-.8, .8), 1)
    a = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=255)
    clear = kind != "dev"; con = rng.uniform(.8, 1) if clear else rng.uniform(.45, 1)
    a = cv2.GaussianBlur(a, (0, 0), blur).astype(float) * con + 255 * (1 - con) * .8
    a += np.random.default_rng(rng.getrandbits(32)).normal(0, 2 if clear else rng.uniform(2, 11), a.shape)
    q = 90 if clear else rng.randint(40, 90)
    if shrink:                                     # a poor scan: detail is lost by shrinking, as in a low-resolution copy, then enlarged again
        small = cv2.resize(np.clip(a, 0, 255).astype(np.uint8), None, fx=shrink, fy=shrink, interpolation=cv2.INTER_AREA)
        small = cv2.imdecode(cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, q])[1], 0)
        a = cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC).astype(float); q = 90
    jpg = cv2.imencode(".jpg", np.clip(a, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()

    def turn(b):
        p = np.array([[b[0], b[1], 1], [b[2], b[1], 1], [b[2], b[3], 1], [b[0], b[3], 1]]) @ M.T
        return [round(float(v), 1) for v in (*p.min(0), *p.max(0))]
    return jpg, dict(kind=kind, blur=blur, level=shrink or blur, contrast=round(con, 3), labels=labels, heads=heads, printed=printed, true=true,
                     wrong_cell=wrong, hidden=hidden, boxes=[[turn(b) for b in r] for r in boxes])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="data/phase0"); ap.add_argument("--seed", type=int, default=1501)
    ap.add_argument("--blur", type=float, nargs="+", default=[.6, 1., 1.4, 1.8, 2.2]); ap.add_argument("--sets", nargs="+", default=["dev", "wrongsum", "hidden"])
    ap.add_argument("--shrink", type=float, nargs="+", help="poor scans for the dev set: keep this share of the detail, e.g. 0.5 0.4"); ap.add_argument("--dev", type=int, default=30)
    o = ap.parse_args(); count = dict(dev=o.dev, wrongsum=40, hidden=12)
    for kind in o.sets:
        rng = random.Random(f"{o.seed}-{kind}"); folder = Path(o.out) / kind; folder.mkdir(parents=True, exist_ok=True); truth = []
        for n in range(count[kind]):
            hard = kind == "dev" and o.shrink
            jpg, t = make_page(rng, kind, .7 if hard else o.blur[n % len(o.blur)] if kind == "dev" else .5, o.shrink[n % len(o.shrink)] if hard else None)
            (folder / f"{n:03d}.jpg").write_bytes(jpg); truth.append(dict(file=f"{n:03d}.jpg", seed=o.seed, **t))
        (folder / "truth.json").write_text(json.dumps(truth), encoding="utf-8"); print(kind, len(truth), "pages")


if __name__ == "__main__":
    main()

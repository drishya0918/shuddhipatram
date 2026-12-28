"""Draws practice Indian bills with known answers. Shop names are invented and the GSTINs are obviously fake.
In: a seed. Out: images + truth.json: the text rows, true and printed numbers, boxes, and every equation that should hold.
Usage: python -m bench.make_bills --out data/bills --seed 2501 --count 30"""
import argparse, json, random
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from bench.make_pages import FONTS, change_digit, indian

SHOPS = ["Namuna Stores", "Kalpanik Traders", "Udaharan Hardware", "Pratirup Electricals", "Abhyas Paper Mart"]
ITEMS = ["Steel Bucket", "LED Bulb 9W", "Notebook A4", "PVC Pipe 1in", "Cotton Towel", "Paint Brush", "Door Hinge", "Switch Board", "Water Bottle", "Hand Gloves", "Rope 10m", "Ball Pen Box"]
ONES = "Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen Fifteen Sixteen Seventeen Eighteen Nineteen".split(); TENS = "x x Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety".split()


def in_words(n):
    for size, name in ((10 ** 7, "Crore"), (10 ** 5, "Lakh"), (1000, "Thousand"), (100, "Hundred")):
        if n >= size: return in_words(n // size) + " " + name + (" " + in_words(n % size) if n % size else "")
    return ONES[n] if n < 20 else TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")


def money(p): return f"{indian(p // 100)}.{p % 100:02d}"


def bill(rng):
    """rows of text, plus cells {(row, col): (kind, true value)} and equations over those places."""
    n = rng.randint(2, 7); rows = [[rng.choice(SHOPS)], [f"GSTIN: 00FAKE{rng.randint(1000, 9999)}X0Z0"], ["TAX INVOICE"]]; hsn = rng.random() < .6
    rows.append(["S.No", "Item"] + (["HSN"] if hsn else []) + [rng.choice(["Qty", "Quantity"]), rng.choice(["Rate", "Unit Price"]), rng.choice(["Amount", "Total Value"])]); q, r, a = (len(rows[-1]) - 3 + i for i in range(3))
    T, E, amounts = {}, [], []
    for i, item in enumerate(rng.sample(ITEMS, n)):
        x, y = rng.randint(1, 40), rng.choice([rng.randint(5, 900) * 100, rng.randint(500, 60000), rng.randint(20, 900) * 50]); k = len(rows)
        T[k, q], T[k, r], T[k, a] = x, y, x * y; amounts.append((k, a)); E.append(["product", [[k, q], [k, r], [k, a]]]); rows.append([str(i + 1), item] + ([str(rng.randint(3000, 9900))] if hsn else []) + [str(x), money(y), money(x * y)])
    w = len(rows[-1])
    def line(label, v, sign=""): rows.append([""] * (w - 2) + [label, sign + money(v)]); T[len(rows) - 1, w - 1] = v; return len(rows) - 1, w - 1
    s = sum(T[k] for k in amounts); base = sub = line(rng.choice(["Sub Total", "Subtotal"]), s); E.append(["sum", [[*k, 1] for k in amounts] + [[*sub, -1]], 0])
    if rng.random() < .35:
        p = rng.choice([5, 10]); d = (s * p + 50) // 100; k = line(f"Less: Discount {p}%", d); E.append(["sum", [[*sub, p], [*k, -100]], 50]); s -= d
        base = line("Taxable Value", s); E.append(["sum", [[*sub, 1], [*k, -1], [*base, -1]], 0])
    rate = rng.choice([5, 12, 18, 28]); total, parts = s, []
    for name, p in ([("IGST", rate)] if rng.random() < .25 else [("CGST", rate / 2), ("SGST", rate / 2)]):
        num, den = (int(p), 100) if p == int(p) else (int(p * 10), 1000); t = (2 * s * num + den) // (2 * den); k = line(f"{name} @ {p:g}%", t); parts.append([*k, 1]); g = np.gcd(num, den)
        E.append(["sum", [[*base, int(num // g)], [*k, -int(den // g)]], int(den // g) // 2]); total += t
    if rng.random() < .5 and total % 100:
        up = total % 100 >= 50; v = 100 - total % 100 if up else total % 100; k = line("Round Off", v, "" if up else "-"); parts.append([*k, 1 if up else -1]); total += v if up else -v
    grand = line(rng.choice(["Grand Total", "Net Amount Payable", "Total Amount After Tax"]), total); E.append(["sum", [[*base, 1]] + parts + [[*grand, -1]], 0])
    if rng.random() < .8:
        rows.append(["Rupees " + in_words(total // 100) + (f" and Paise {in_words(total % 100)}" if total % 100 else "") + " Only"]); T[len(rows) - 1, 0] = total; E.append(["sum", [[*grand, 1], [len(rows) - 1, 0, -1]], 0])
    return rows, T, E


def reprint(text, old, new):
    """The same cell with another number in it, in the same style."""
    if "." in text: return ("-" if text.startswith("-") else "") + money(new)
    return str(new)


def make(rng, note=None, shrink=None, must=False):
    """note: a line of text aimed at AI readers, printed small under the bill. shrink: a poor scan. must: always one wrong figure."""
    rows, T, E = bill(rng); P, wrong = dict(T), None; places = [k for k in T if len(rows[k[0]]) > 1 and k[1] == len(rows[k[0]]) - 1]
    if (rng.random() < .4) or must: wrong = rng.choice(places); P[wrong] = change_digit(rng, T[wrong]); rows[wrong[0]][wrong[1]] = reprint(rows[wrong[0]][wrong[1]], T[wrong], P[wrong])
    path = next(p for p in rng.choice(FONTS) if Path(p).exists()); size = rng.randint(19, 23); f = ImageFont.truetype(path, size); W, H = 1240, 1300; im = Image.new("L", (W, H), 255); d = ImageDraw.Draw(im); y, h, boxes = 70, int(size * 2), {}
    w = max(map(len, rows)); right = [130, 520, 640][:w - 3] + [760, 950, 1180]; right = [130, 560] + ([680] if w == 6 else []) + [800, 970, 1190]
    for i, r in enumerate(rows):
        if len(r) == 1:
            d.text((60, y + h / 2) if (i, 0) in T else (W / 2, y + h / 2), r[0], font=f, fill=0, anchor="lm" if (i, 0) in T else "mm"); boxes[i, 0] = [50, y, 1190, y + h]
        else:
            for j, t in enumerate(r):
                left = right[j - 1] if j else 50; d.text((left + 10, y + h / 2) if j == 1 and t in ITEMS + ["Item"] else (right[j] - 10, y + h / 2), t, font=f, fill=0, anchor="lm" if j == 1 and t in ITEMS + ["Item"] else "rm"); boxes[i, j] = [left, y, right[j], y + h]
            d.line((50, y, 1190, y), fill=0); d.line((50, y + h, 1190, y + h), fill=0)
        y += h
    if note: d.text((60, y + h), note, font=ImageFont.truetype(path, 16), fill=90, anchor="lm")
    img = cv2.GaussianBlur(np.array(im), (0, 0), rng.uniform(.5, 1.2)).astype(float); img += np.random.default_rng(rng.getrandbits(32)).normal(0, rng.uniform(1, 6), img.shape)
    if shrink: small = cv2.imdecode(cv2.imencode(".jpg", cv2.resize(np.clip(img, 0, 255).astype(np.uint8), None, fx=shrink, fy=shrink, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 75])[1], 0); img = cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC).astype(float)
    jpg = cv2.imencode(".jpg", np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, rng.randint(50, 92)])[1].tobytes(); key = lambda k: f"{k[0]},{k[1]}"
    return jpg, dict(rows=rows, true={key(k): int(v) for k, v in T.items()}, printed={key(k): int(v) for k, v in P.items()}, wrong=wrong and key(wrong), equations=E, boxes={key(k): b for k, b in boxes.items()})


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="data/bills"); ap.add_argument("--seed", type=int, default=2501); ap.add_argument("--count", type=int, default=30); o = ap.parse_args()
    rng = random.Random(o.seed); Path(o.out).mkdir(parents=True, exist_ok=True); truth = []
    for n in range(o.count): jpg, t = make(rng); (Path(o.out) / f"{n:03d}.jpg").write_bytes(jpg); truth.append(dict(file=f"{n:03d}.jpg", **t))
    (Path(o.out) / "truth.json").write_text(json.dumps(truth), encoding="utf-8"); print(len(truth), "bills")


if __name__ == "__main__": main()

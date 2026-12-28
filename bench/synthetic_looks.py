"""Extra looks at our own drawn pages, where the box of every number is known.
In: a page's truth + Patram's page answer. Out: a `look_again` for pipeline.run that finds answers in the cache, and a list of the
crops that are still missing, which scripts/kaggle_job.py can send to Patram.
Usage: python -m bench.synthetic_looks pack --user NAME      (after the Gate 0 answers are in the cache)"""
import argparse, functools, hashlib, json, random, sys
from pathlib import Path
import numpy as np
from bench import phase0
from shuddhi import equations as eq, looks
from shuddhi.errors import learn
from shuddhi.grid import parse_table
from shuddhi.patram import CacheMiss, Patram
from shuddhi.pipeline import run
sys.path[:0] = ["scripts"]


@functools.lru_cache(4)
def crop_index(path="cache/crops.json"):
    """{page hash: {"look,row,column": crop hash}} as made on the machine that asked Patram. OpenCV rounds differently on other
    processors, so a crop made here can differ by a grey level and would not be found again. Holds positions only, no numbers."""
    return json.loads(Path(path).read_text()) if Path(path).exists() else {}


def name_of(index, look, i, j): return index.get(f"{look},{0 if look == looks.COLUMN else i},{0 if look == looks.ROW else j}")


class Looker:
    """Turns 'look again at text row r, column c' into a crop of the drawn page, and asks the reader (or notes what is missing).
    It knows only WHERE the numbers are (the boxes), never what they are. If Patram's table does not have as many rows and columns
    of numbers as there are boxes, we cannot tell which is which, and nothing is looked at again."""
    def __init__(self, boxes, image, text, reader):
        self.boxes, self.page, self.reader, self.missing = boxes, looks.load(image), reader, []; self.index = crop_index().get(hashlib.sha256(image).hexdigest(), {})
        page = eq.find(eq.rows_of(text)); size = lambda r: sum(c.row == r for c in page.cells); need = max(1, len(boxes[0]) // 2)
        rows = [r for r in sorted({c.row for c in page.cells}) if size(r) >= need]; inside = [c for c in page.cells if c.row in rows]
        cols = [c for c in sorted({c.col for c in inside}) if sum(k.col == c for k in inside) >= len(rows) / 2]; fits = len(rows) == len(boxes) and len(cols) == len(boxes[0])
        self.row = {r: i for i, r in enumerate(rows)} if fits else {}; self.col = {c: j for j, c in enumerate(cols)} if fits else {}

    def crop(self, look, i, j): return looks.crop(self.page, self.boxes, look, i, j), looks.PROMPTS[look]

    def __call__(self, look, row, col, count):
        i, j = self.row.get(row), self.col.get(col)
        if i is None or j is None: return None
        image, prompt = self.crop(look, i, j)
        known = name_of(self.index, look, i, j)
        try: a = self.reader.read(image, prompt, known) if known else self.reader.read(image, prompt)
        except CacheMiss: self.missing.append((image, prompt)); return None
        return a["key"], a["text"]


def page_pairs(pages):
    """(printed, read) for every number Patram read in the right place."""
    out = []
    for t, a in pages:
        for i, r in enumerate(phase0.align(t, parse_table(a["text"]))): out += [(str(t["printed"][i][j]), d) for j, (s, d) in enumerate(r) if s == "number"]
    return out


def look_pairs(t, image, reader):
    """(printed, read) for each extra look, from whatever answers exist."""
    page, B, P = looks.load(image), t["boxes"], t["printed"]; nr, nc = len(P), len(P[0]); out = {k: [] for k in range(1, 5)}; index = crop_index().get(hashlib.sha256(image).hexdigest(), {})
    def ask(look, i, j, cells):
        try: a = reader.read(looks.crop(page, B, look, i, j), looks.PROMPTS[look], name_of(index, look, i, j))
        except CacheMiss: return
        out[look] += [(str(P[r][c]), "".join(ch for ch in x if ch.isdigit()) if x else None) for (r, c), x in zip(cells, looks.numbers_in(a["text"], len(cells)))]
    for i in range(nr): ask(looks.ROW, i, 0, [(i, c) for c in range(nc)])
    for j in range(nc): ask(looks.COLUMN, 0, j, [(r, j) for r in range(nr)])
    for i in range(nr):
        for j in range(nc):
            for b in looks.BLIND: ask(b, i, j, [(i, j)])
    return out


def wanted(t, image, text, models, settings, rng, extra=4):
    """Crops for a dev page: every row and column, both blind looks at doubtful numbers, and at a few random ones."""
    L = Looker(t["boxes"], image, text, Patram(offline=True, cache="cache/none")); run(text, models, settings, L); nr, nc = len(t["printed"]), len(t["printed"][0])
    out = L.missing + [L.crop(looks.ROW, i, 0) for i in range(nr)] + [L.crop(looks.COLUMN, 0, j) for j in range(nc)]
    for i, j in rng.sample([(i, j) for i in range(nr) for j in range(nc)], extra): out += [L.crop(b, i, j) for b in looks.BLIND]
    return out


def main():
    import kaggle_job as job
    ap = argparse.ArgumentParser(); ap.add_argument("do", choices=["pack"]); ap.add_argument("--user", required=True); ap.add_argument("--data", default="data/phase0_poor/dev"); ap.add_argument("--prompt", default="page_parse_markdown"); ap.add_argument("--name", default="devlooks"); o = ap.parse_args()
    prompt = json.loads(Path("configs/prompts.json").read_text(encoding="utf-8"))[o.prompt]; S = json.loads(Path("configs/settings.json").read_text(encoding="utf-8")); reader = Patram(offline=True, settings=job.settings_for("float16"))
    folder = Path(o.data); T = json.loads((folder / "truth.json").read_text()); raw = [(folder / t["file"]).read_bytes() for t in T]; A = [reader.read(b, prompt) for b in raw]
    models = [learn(page_pairs(list(zip(T, A))))] + [learn([])] * 4; rng = random.Random(9); items = []
    for t, b, a in zip(T, raw, A): items += wanted(t, b, a["text"], models, S, rng)
    base, n = job.pack_crops(o.name, o.user, "float16", items); print(base, n, "crops", round((base / "data/images.bin").stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__": main()

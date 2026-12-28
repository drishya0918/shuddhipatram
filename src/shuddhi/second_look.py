"""Second looks at any table page, with NOTHING given but the image: positions come from locate.py.
Safety check: Patram first re-reads the top and the bottom line at the positions found. If most of those numbers are not the ones it read
there on the whole page, the positions are not trusted and nothing on the page is looked at again."""
import hashlib
from . import equations as eq, looks
from .locate import locate


class SecondLook:
    def __init__(self, image, text, reader, index=None):
        """reader.read(image, prompt[, known_as]) -> answer. index: {place: crop hash}, filled in, or used to find saved answers."""
        self.page, self.reader, self.index, self.row, self.col, self.boxes, self.why = looks.load(image), reader, index, {}, {}, None, "trusted"; p = eq.find(eq.rows_of(text)); size = lambda r: sum(c.row == r for c in p.cells)
        big = max([size(r) for r in {c.row for c in p.cells}], default=0); rows = [r for r in sorted({c.row for c in p.cells}) if size(r) >= max(1, big / 2)]; inside = [c for c in p.cells if c.row in rows]; cols = [c for c in sorted({c.col for c in inside}) if sum(k.col == c for k in inside) >= len(rows) / 2]
        if len(rows) < 2 or rows != list(range(rows[0], rows[-1] + 1)): self.why = "no single table in Patram's answer"; return
        self.boxes = locate(self.page, len(rows), len(cols))
        if self.boxes is None: self.why = "no table of that shape found on the page"; return
        first = {(c.row, c.col): c.digits for c in p.cells}
        for i in (0, len(rows) - 1):
            a = self._ask(looks.ROW, i, 0); got = looks.numbers_in(a["text"], len(cols)) if a else [None]; same = sum(g is not None and "".join(ch for ch in g if ch.isdigit()) == first.get((rows[i], c)) for g, c in zip(got, cols))
            if same < max(2, .5 * len(cols)): self.why = f"re-reading line {i + 1} gave other numbers"; return
        self.row, self.col = {r: i for i, r in enumerate(rows)}, {c: j for j, c in enumerate(cols)}

    def _ask(self, look, i, j):
        image = looks.crop(self.page, self.boxes, look, i, j); name = f"{look},{0 if look == looks.COLUMN else i},{0 if look == looks.ROW else j}"; known = (self.index or {}).get(name); prompt = looks.PROMPTS[look]; a = self.reader.read(image, prompt, known) if known else self.reader.read(image, prompt)
        if self.index is not None and not known: self.index[name] = hashlib.sha256(image).hexdigest()
        return a

    def __call__(self, look, row, col, count):
        i, j = self.row.get(row), self.col.get(col)
        if i is None or j is None: return None
        a = self._ask(look, i, j); return a["key"], a["text"]

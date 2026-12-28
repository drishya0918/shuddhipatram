"""Second looks at drawn bills. Like bench/synthetic_looks.py, it knows only WHERE things are printed, never what they say.
layout = {"items": [{"row": box, "cells": [quantity, rate, amount boxes]}], "lines": [amount box of each line below the items]}.
If Patram's text does not have as many item rows (or lines) as there are boxes, those are not looked at again."""
import hashlib, json
from pathlib import Path
from shuddhi import equations as eq, looks
from shuddhi.patram import CacheMiss


def layout(t):
    """From a drawn bill's truth to positions only."""
    box = {tuple(map(int, k.split(","))): b for k, b in t["boxes"].items()}; items = [e[1] for e in t["equations"] if e[0] == "product"]; used = {k[0][0] for k in items}; union = lambda B: [min(b[0] for b in B), min(b[1] for b in B), max(b[2] for b in B), max(b[3] for b in B)]
    lines = sorted(tuple(map(int, k.split(","))) for k in t["true"]); lines = [k for k in lines if k[0] not in used and k[1] > 0]
    return dict(items=[dict(row=union([b for k, b in box.items() if k[0] == x[0][0]]), cells=[box[tuple(c)] for c in x]) for x in items], lines=[box[k] for k in lines])


def slots(page):
    """(item rows, lines below) as lists of cell indexes, from Patram's text alone."""
    rows = {}
    for k, c in enumerate(page.cells):
        if not c.words: rows.setdefault(c.row, []).append(k)
    items = [r for r in sorted(rows) if len(rows[r]) >= 3]; last = items[-1] if items else -1
    return [rows[r][-3:] for r in items], [rows[r][-1:] for r in sorted(rows) if r > last and len(rows[r]) < 3]


class BillLooker:
    def __init__(self, where, image, text, reader, index=None):
        self.page, self.reader, self.index, self.missing = looks.load(image), reader, index, []; self.p = eq.find(eq.rows_of(text)); items, lines = slots(self.p); self.box, self.row = {}, {}; at = lambda k: (self.p.cells[k].row, self.p.cells[k].col)
        if len(items) == len(where["items"]):
            for ks, w in zip(items, where["items"]): self.row[self.p.cells[ks[0]].row] = w["row"]; self.box.update({at(k): b for k, b in zip(ks, w["cells"])})
        if len(lines) == len(where["lines"]): self.box.update({at(k[0]): b for k, b in zip(lines, where["lines"])})

    def __call__(self, look, row, col, count):
        if look == looks.ROW: box = self.row.get(row)
        elif look == looks.COLUMN:
            same = [(c.row, c.col) for c in self.p.cells if not c.words and c.col == col and len(self.p.rows[c.row]) == len(self.p.rows[row])]; B = [self.box.get(k) for k in same]
            box = None if None in B or len(B) != count or len(B) < 2 else [min(b[0] for b in B), min(b[1] for b in B), max(b[2] for b in B), max(b[3] for b in B)]
        else: box = self.box.get((row, col))
        if box is None: return None
        name = f"{look}:" + ",".join(str(round(v)) for v in box); image = looks.crop(self.page, [[box]], look, 0, 0); known = (self.index or {}).get(name)
        try: a = self.reader.read(image, looks.PROMPTS[look], known) if known else self.reader.read(image, looks.PROMPTS[look])
        except CacheMiss: self.missing.append(name); return None
        if self.index is not None and not known: self.index[name] = hashlib.sha256(image).hexdigest()   # so that the answer can be found again on any computer
        return a["key"], a["text"]

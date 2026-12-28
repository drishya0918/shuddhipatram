"""Positions found from the picture alone: right on clear pages, and not trusted when Patram lost a row or a column."""
import random
import pytest
from bench.make_pages import indian, make_page
from bench.locate_test import one
from shuddhi import looks, pipeline
from shuddhi.decoder import BINARY
from shuddhi.second_look import SecondLook
from tests.mock_patram import html
from tests.simulate import MODELS
import json


class Honest:
    """Reads whatever number really stands in a crop, by comparing with the page. Row crops are answered from the true row at that height."""
    def __init__(self, t, page, boxes): self.t, self.page, self.boxes = t, page, boxes
    def read(self, image, prompt, known=None):
        B, P = self.boxes, self.t["printed"]; T = self.t["boxes"]; mid = lambda b: (b[1] + b[3]) / 2; near = lambda b: min(range(len(T)), key=lambda i: abs(mid(T[i][0]) - mid(b)))
        for i in range(len(B)):
            if image == looks.crop(self.page, B, looks.ROW, i, 0): return dict(key="k", text="\n".join(indian(v) for v in P[near(B[i][0])]))
            for j in range(len(B[0])):
                for b in looks.BLIND:
                    if image == looks.crop(self.page, B, b, i, j): return dict(key="k", text=indian(P[near(B[i][j])][min(range(len(T[0])), key=lambda q: abs(T[0][q][2] - B[i][j][2]))]))
        return dict(key="k", text="unclear")


@pytest.mark.skipif(not BINARY.exists(), reason="build the decoder first")
def test_found_positions(monkeypatch):
    import shuddhi.second_look as sl
    S = json.load(open("configs/settings.json")); trusted = refused = 0
    for n in range(6):
        jpg, t = make_page(random.Random(n), "dev", .7, .5); page = looks.load(jpg); damage = {} if n < 3 else {"drop_row": 2}; real = sl.locate; seen = {}
        monkeypatch.setattr(sl, "locate", lambda g, r, c: seen.setdefault("b", real(g, r, c)))
        reader = Honest(t, page, None); read = reader.read; reader.read = lambda *a: (setattr(reader, "boxes", seen["b"]), read(*a))[1]
        L = SecondLook(jpg, html(t, damage), reader); monkeypatch.setattr(sl, "locate", real); trusted += bool(L.row) and n < 3; refused += not L.row and n >= 3
    assert trusted == 3 and refused == 3

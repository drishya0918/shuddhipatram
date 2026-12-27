"""Heavy known damage on every Phase 0 dev page: the scorer must blame digits for digit damage and layout for layout damage."""
import json, random
from pathlib import Path
import pytest
from bench import phase0
from bench.make_pages import change_digit, indian
from shuddhi.grid import parse_table
from tests.mock_patram import html

PAGES = json.loads(Path("data/phase0/dev/truth.json").read_text())


@pytest.mark.parametrize("rate", [.1, .3])
def test_digit_damage_is_not_called_layout_damage(rate):
    rng = random.Random(1); planted = found = structural = false = 0
    for t in PAGES:
        d = {(i, j): indian(change_digit(rng, v)) for i, r in enumerate(t["printed"]) for j, v in enumerate(r) if rng.random() < rate}
        got = phase0.align(t, parse_table(html(t, d)))
        for i, r in enumerate(got):
            for j, (s, v) in enumerate(r):
                bad = s == "number" and v != str(t["printed"][i][j])
                planted += (i, j) in d; found += bad and (i, j) in d; false += bad and (i, j) not in d; structural += s == "structural"
    assert false == 0 and structural <= .01 * planted and found >= .99 * planted


def test_layout_damage_is_not_called_digit_damage():
    rng = random.Random(2)
    for t in PAGES:
        n = len(t["printed"])
        for d in ({"drop_row": rng.randrange(n)}, {"short_row": rng.randrange(n)}):
            got = phase0.align(t, parse_table(html(t, d))); lost = next(iter(d.values()))
            for i, r in enumerate(got):
                assert all(s == "structural" for s, _ in r) if i == lost else [v for _, v in r] == [str(v) for v in t["printed"][i]]


def test_an_extra_serial_number_column_is_ignored():
    for t in PAGES[:10]:
        rows = [["No."] + t["heads"]] + [[str(i + 1), t["labels"][i]] + [indian(v) for v in r] for i, r in enumerate(t["printed"])]
        text = "<table>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
        assert [[v for _, v in r] for r in phase0.align(t, parse_table(text))] == [[str(v) for v in r] for r in t["printed"]]

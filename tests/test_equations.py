import json, random
import pytest
from bench.equation_test import bills, census, plain, score
from bench.make_bills import make
from shuddhi.equations import find, rows_of
from shuddhi.looks import numbers_in
from shuddhi.words import paise


@pytest.mark.parametrize("maker", [plain, census, bills])
def test_at_least_95_percent_of_proposed_equations_are_real(maker):
    s, _ = score(maker, 15, .05, 5); assert s["precision"] >= .95 and s["recall"] >= .85


def test_the_failing_line_is_kept_because_it_is_the_one_we_want():
    rows = [["Village", "A", "B", "Total"], ["x", "100", "200", "300"], ["y", "150", "250", "400"], ["z", "110", "210", "920"], ["w", "10", "20", "30"]]
    p = find(rows); v = [c.value for c in p.cells]; assert len(p.equations) == 4 and [e.off(v) for e in p.equations].count(0) == 3


def test_unrelated_columns_get_no_equation():
    rng = random.Random(1); assert find([["Village", "Males", "Females", "Total"]] + [[f"v{i}"] + [str(rng.randint(100, 9999)) for _ in range(3)] for i in range(12)]).equations == []


def test_bill_from_html_and_markdown():
    rows = make(random.Random(3))[1]["rows"]; n = len(find(rows).equations); wide = [r for r in rows if len(r) > 1]
    html = "<table>" + "".join("<tr>" + "".join(f"<td>{t}</td>" for t in r) + "</tr>" for r in wide) + "</table>" + f"<p>{rows[-1][0]}</p>"; md = "\n".join("| " + " | ".join(r) + " |" for r in wide) + "\n\n" + rows[-1][0]
    assert n >= 5 and len(find(rows_of(html)).equations) == n == len(find(rows_of(md)).equations)


@pytest.mark.parametrize("text,want", [("Rupees One Lakh Two Thousand Three Hundred Four and Paise Fifty Only", 10230450), ("INR Eleven Hundred Eighty Only", 118000), ("Rupees Fvie only", None), ("Total", None)])
def test_words(text, want): assert paise(text) == want


def test_numbers_in_a_crop():
    assert numbers_in("| Devpur | 1,234 | 56.50 |", 2) == ["1,234", "56.50"] and numbers_in("12 34 56", 2) == [None, None]
    assert numbers_in("1,234", 1) == ["1,234"] and numbers_in("The number is 1,234", 1) == [None] and numbers_in("I don't know", 1) == [None]

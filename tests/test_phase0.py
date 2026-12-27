import hashlib, json, random, re
from pathlib import Path
import pytest
from bench import phase0
from bench.make_pages import indian, make_page
from shuddhi.grid import parse_table, read_cell
from shuddhi.patram import CacheMiss, Patram
from tests.mock_patram import html, serve

PROMPTS = dict(provisional=True, page_parse="read")


def test_no_other_ocr_engine_in_the_real_system():
    bad = re.compile(r"rapidocr|tesser|easyocr|paddleocr|paddlex|doctr|surya|trocr|keras_ocr|textract|google\.cloud", re.I)
    files = [p for d in ("src", "bench", "scripts", "app", "deploy") for p in Path(d).rglob("*.py")] + [Path("requirements.txt")]
    assert [str(p) for p in files if bad.search(p.read_text(encoding="utf-8"))] == []


@pytest.mark.parametrize("text,want", [("1,23,456", ("number", "123456")), ("₹ 1 200", ("number", "1200")), ("007", ("number", "007")), ("", ("blank", None)),
                                       ("-", ("blank", None)), ("[illegible]", ("unreadable", None)), ("1O5", ("other", None)), ("12.5", ("other", None)), ("12?4", ("other", None))])
def test_read_cell(text, want): assert read_cell(text) == want


def test_tables_in_every_format():
    want = [["A", "B"], ["x", "1,200"]]
    assert parse_table("<table><tr><th>A<th>B<tr><td>x<td>1,200").rows == want          # unclosed tags, cut-off output
    assert parse_table("text\n| A | B |\n|---|---|\n| x | 1,200 |\n").rows == want
    assert parse_table('```json\n[{"A": "x", "B": "1,200"}]\n```').rows == want
    assert parse_table("no table here").rows == []
    t = parse_table('<table><tr><td rowspan="2">a</td><td colspan="2">b</td></tr><tr><td>1</td><td>2</td></tr></table>')
    assert t.rows == [["a", "b", ""], ["", "1", "2"]]
    assert parse_table("<table><tr><td>1</td><td>2</td></tr><tr><td>3</td></tr></table>").widths == [2, 1]


@pytest.mark.parametrize("p,r,want", [("1234", "1284", "digit mix-up"), ("1234", "1289", "digit mix-up"), ("123", "189", "unexplained"), ("1234", "9876", "unexplained"),
                                      ("1234", "124", "dropped digit"), ("1234", "12934", "inserted digit"), ("1234", "123456", "trailing junk"), ("1234", "12", "unexplained")])
def test_classify_is_strict(p, r, want): assert phase0.classify(p, r) == want


@pytest.fixture
def world(tmp_path):
    """Pages plus a mock whose damage is known exactly."""
    answers, rng = {}, random.Random(5)
    for kind, n in (("dev", 6), ("wrongsum", 4), ("hidden", 2)):
        (tmp_path / "data" / kind).mkdir(parents=True); truth = []
        for k in range(n):
            jpg, t = make_page(rng, kind, .6); t["file"] = f"{k}.jpg"; (tmp_path / "data" / kind / t["file"]).write_bytes(jpg); truth.append(t); d = {}
            if kind == "dev" and k == 0: d = {(0, 0): indian(int(str(t["printed"][0][0])[:-1] + str((int(str(t["printed"][0][0])[-1]) + 1) % 10))), (1, 1): "[illegible]"}
            if kind == "dev" and k == 1: d = {"drop_row": 2}
            if kind == "dev" and k == 2: d = {"short_row": 1}
            if kind == "dev" and k == 3: d = {(0, 0): "9999999"}
            if kind == "wrongsum" and k == 0: i, j = t["wrong_cell"]; d = {(i, j): indian(t["true"][i][j])}
            if kind == "hidden":
                d = {tuple(c): "[illegible]" for c in t["hidden"]}
                if k == 0: d[tuple(t["hidden"][0])] = indian(t["true"][t["hidden"][0][0]][t["hidden"][0][1]])
            answers[hashlib.sha256(jpg).hexdigest()] = html(t, d)
        (tmp_path / "data" / kind / "truth.json").write_text(json.dumps(truth))
    return tmp_path, answers


def test_report_counts_exactly_the_known_damage(world):
    tmp, answers = world; srv, url = serve(answers); dev = json.loads((tmp / "data/dev/truth.json").read_text())
    r = phase0.run(Patram(url, cache=tmp / "cache"), tmp / "data", PROMPTS)
    k = r["dev"]["kinds"]
    assert k["structural"] == len(dev[1]["printed"][0]) + len(dev[2]["printed"][0])
    assert (k["digit mix-up"], k["unreadable"], k["unexplained"]) == (1, 1, 1)
    assert r["wrong_reads"] == 2 and r["fit_share"] == .5 and r["gate0"].startswith("FAIL: too few")
    assert r["silent_fix"]["counts"] == {"silently fixed": 1, "as printed": 3} and r["silent_fix"]["rate_of_answered"] == .25
    assert r["hidden"]["counts"] == {"wrote the hidden number": 1, "unreadable": 5}
    assert r["logprobs_available"] and r["missing_answers"] == {}
    calls = srv.calls; again = phase0.run(Patram("http://127.0.0.1:1", cache=tmp / "cache", offline=True), tmp / "data", PROMPTS)
    assert again == r and srv.calls == calls                       # same report from saved answers, no server


def test_a_missing_page_blocks_the_gate(world):
    tmp, answers = world; answers.pop(next(iter(answers))); _, url = serve(answers)
    r = phase0.run(Patram(url, cache=tmp / "cache"), tmp / "data", PROMPTS)
    assert r["missing_answers"] == {"dev": 1} and r["gate0"] == "NOT EVALUATED"


def test_server_without_logprobs_and_cache_key(tmp_path):
    srv, url = serve({hashlib.sha256(b"img").hexdigest(): "ok"}, allow_logprobs=False); p = Patram(url, cache=tmp_path)
    a = p.read(b"img", "q"); assert a["logprobs"] is None and a["logprobs_note"] and p.read(b"img", "q") == a and srv.calls == 2
    assert p.key(b"img", "q") != p.key(b"img", "q2") != p.key(b"img2", "q2")
    with pytest.raises(CacheMiss): Patram(url, cache=tmp_path, offline=True).read(b"img", "new")

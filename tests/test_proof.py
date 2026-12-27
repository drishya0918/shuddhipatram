"""Phase 4 exit test: the independent checker accepts genuine proof files and rejects 100 of 100 tampered ones."""
import copy, json, random, re
from pathlib import Path
import pytest
from shuddhi import pipeline, proof
from shuddhi.decoder import BINARY
from concurrent.futures import ThreadPoolExecutor
from tests.simulate import MODELS, page
from verify.check_proof import check

pytestmark = pytest.mark.skipif(not BINARY.exists(), reason="build the decoder first")
S = json.loads(Path("configs/settings.json").read_text())


@pytest.fixture(scope="module")
def genuine():
    rng = random.Random(41); pages = [page(rng) for _ in range(24)]
    one = lambda a: json.loads(json.dumps(proof.write(pipeline.run(a[1][0], MODELS, S, a[1][1]), f"made-up page {a[0]}")))
    with ThreadPoolExecutor(8) as ex: out = list(ex.map(one, enumerate(pages)))
    return out


def test_genuine_files_pass(genuine): assert [check(f) for f in genuine] == [[]] * len(genuine)


def tamper(f, rng, how):
    """Changes one thing that matters. Returns False if this page has nothing of that kind."""
    x = rng.choice(f["slips"]); k = x["cell"]; tied = [y for y in f["slips"] if y["equations"]]
    if how == "status": x["status"] = rng.choice([t for t in ("accept", "repaired", "paper", "review", "abstain") if t != x["status"]])
    elif how == "margin": y = rng.choice([y for y in tied if y["runner_up"]] or [None]); 
    if how == "margin":
        if not y: return False
        y["margin"] = min(S["cap"], y["margin"] + rng.uniform(.5, 5)) if y["margin"] < S["cap"] - .01 else y["margin"] + 1
    if how == "printed": f["printed"][k] += rng.choice([1, 10, 100]); x["printed"] = f["printed"][k]
    if how == "expected": y = rng.choice(tied); f["expected"][y["cell"]] += 7; y["expected"] += 7
    if how == "reading": r = rng.choice(f["cells"][k]["reads"]); r["digits"] = (r["digits"] or "") + "3"
    if how == "both": 
        c = rng.choice([c for c in f["cells"] if not c["words"] and c["reads"][0]["digits"]]); r = c["reads"][0]; v = str(int(r["digits"]) + 1000); r["digits"] = v; r["text"] = v[:-2] + "." + v[-2:] if c["decimals"] else v
    if how == "equation": e = rng.choice(f["equations"]); e["terms"].pop(0) if e["kind"] == "sum" else e.update(scale=e["scale"] * 10)
    if how == "drop slip": f["slips"].remove(x)
    if how == "cost": f["cost"] -= rng.uniform(.1, 3)
    if how == "runner-up":
        y = rng.choice([y for y in tied if y["runner_up"]] or [None])
        if not y: return False
        j = rng.choice(list(y["runner_up"])); y["runner_up"][j][1] += 9
    return True


def test_100_of_100_tampered_files_are_rejected(genuine):
    rng = random.Random(8); kinds = ["status", "margin", "printed", "expected", "reading", "both", "equation", "drop slip", "cost", "runner-up"]; caught = []; tried = 0
    while tried < 100:
        f = copy.deepcopy(rng.choice(genuine)); how = kinds[tried % len(kinds)]
        if not tamper(f, rng, how): continue
        tried += 1; caught.append((how, bool(check(f))))
    assert [h for h, c in caught if not c] == []


def test_checker_is_independent_and_short():
    t = Path("verify/check_proof.py").read_text(encoding="utf-8"); assert len(t.splitlines()) < 150
    assert set(re.findall(r"^(?:from|import) (.+)$", t, re.M)) == {"hashlib, json, math, re, sys", "pathlib import Path"}


def test_a_lone_number_is_never_called_proved():
    r = pipeline.run("<table><tr><td>Wells</td><td>77</td></tr><tr><td>Tanks</td><td>12</td></tr></table>", MODELS, S, lambda look, row, col, n: ("x", "77" if row == 0 else "13"))
    assert r.verdicts == [("accept", "looks agree"), ("review", "none")]

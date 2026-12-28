"""The whole evaluation on made-up answers from a noisy pretend reader. Checks the plumbing, not Patram."""
import json, random, shutil
from pathlib import Path
import pytest
from bench import evaluate as ev
from bench.equation_test import slip
from bench.make_pages import indian, make_page
from shuddhi import looks
from shuddhi.decoder import BINARY
from shuddhi.patram import answer_key
from tests.mock_patram import html
from verify.check_proof import check


@pytest.mark.skipif(not BINARY.exists(), reason="build the decoder first")
def test_tune_then_test(tmp_path):
    rng = random.Random(77); P = ev.load_prompts(); way = json.loads(Path("configs/reader.json").read_text()); import hashlib
    def save(image, prompt, text, most):
        s = {**way, "max_tokens": most}; sha = hashlib.sha256(image).hexdigest(); k = answer_key(sha, prompt, s); f = tmp_path / "c" / k[:2] / f"{k}.json"; f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(dict(key=k, image_sha256=sha, prompt=prompt, settings=s, text=text, logprobs=[[x, -.01] for x in text], finish_reason="stop", seconds=1, served_model="FAKE")))
    for name in ("dev", "test"):
        (tmp_path / name).mkdir(); T = []
        for n in range(4):
            jpg, t = make_page(rng, "dev", .6); t["file"] = f"{n}.jpg"; (tmp_path / name / t["file"]).write_bytes(jpg); T.append(t); page, B, V = looks.load(jpg), t["boxes"], t["printed"]; say = lambda v, p: indian(slip(rng, v) if rng.random() < p else v)
            for prompt in (P["page_parse_markdown"], P["abstain"]): save(jpg, prompt, html(t, {(i, j): say(v, .06) for i, r in enumerate(V) for j, v in enumerate(r)}), 8192)
            for i, r in enumerate(V): save(looks.crop(page, B, 1, i, 0), looks.PROMPTS[1], "\n".join(say(v, .05) for v in r), 512); [save(looks.crop(page, B, b, i, j), looks.PROMPTS[b], say(v, .04), 512) for j, v in enumerate(r) for b in looks.BLIND]
            for j in range(len(V[0])): save(looks.crop(page, B, 2, 0, j), looks.PROMPTS[2], "\n".join(say(r[j], .05) for r in V), 512)
        (tmp_path / name / "truth.json").write_text(json.dumps(T))
    f = ev.tune(tmp_path / "dev", tmp_path / "c", tmp_path / "frozen.yaml"); assert f["dev_pages"] == 4 and all(x["read"] for x in f["looks_on_dev"].values())
    r = ev.test(tmp_path / "test", tmp_path / "c", tmp_path / "frozen.yaml", tmp_path / "results.json", tmp_path / "proofs"); m = r["methods"]; ev.show(m)
    assert set(m) == {ev.ONCE, ev.SURE, ev.TOLD, ev.VOTE, ev.FIX, ev.VOTEFIX, ev.OURS} and .85 < m[ev.ONCE]["right"] < .99 and m[ev.ONCE]["accepted"] > .99
    assert m[ev.OURS]["right"] > m[ev.ONCE]["right"] and m[ev.OURS]["wrong_among_accepted"] < .02
    files = list((tmp_path / "proofs").glob("*.json")); assert len(files) == 4 and all(check(json.loads(p.read_text()), tmp_path / "c") == [] for p in files)

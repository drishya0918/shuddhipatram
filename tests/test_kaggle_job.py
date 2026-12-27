"""The whole Kaggle round trip with a pretend reader: pack, run, stop, resume, fetch, score offline."""
import hashlib, importlib.util, json, random
from pathlib import Path
import pytest
from bench import phase0
from bench.make_pages import make_page
from shuddhi.patram import Patram
from tests.mock_patram import html


def load(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


job, worker = load("scripts/kaggle_job.py"), load("deploy/kaggle/run_patram.py")


def test_round_trip(tmp_path):
    rng, truth, texts, d = random.Random(9), [], {}, tmp_path / "data/dev"; d.mkdir(parents=True)
    for k in range(3):
        jpg, t = make_page(rng, "dev", .6); t["file"] = f"{k}.jpg"; (d / t["file"]).write_bytes(jpg); truth.append(t); texts[hashlib.sha256(jpg).hexdigest()] = html(t, {})
    (d / "truth.json").write_text(json.dumps(truth))
    base, n = job.pack("t", "someone", ["float16", "bfloat16"], sorted(d.glob("*.jpg")), "read", root=tmp_path / "k"); assert n == 3
    names = {p.name for p in (base / "data").iterdir()}; assert "truth.json" not in names and len(names) == 5     # no answers leave this PC
    manifest = json.loads((base / "data/manifest.json").read_text()); broken = [True]

    def fake(settings):
        def ask(image, prompt, max_tokens):
            if broken[0]: broken[0] = False; raise RuntimeError("one bad page")
            return dict(text=texts[hashlib.sha256(image).hexdigest()], finish_reason="stop", logprobs=[["x", -.1]], logprobs_note=None, seconds=1, served_model="FAKE", usage={})
        return ask
    out = tmp_path / "result/answers"
    assert worker.run_jobs(manifest, base / "data", out, fake, clock=iter([0, 1, 2, 99999]).__next__) == [f"{manifest['jobs'][0]['image']} float16: RuntimeError: one bad page", "stopped at the time limit"]
    assert len(list(out.glob("*.json"))) == 1 and worker.run_jobs(manifest, base / "data", out, fake) == [] and len(list(out.glob("*.json"))) == 6
    assert job.fetch(tmp_path / "result", tmp_path / "cache") == 6
    r = phase0.run(Patram(cache=tmp_path / "cache", offline=True, settings=job.settings_for("float16")), tmp_path / "data", dict(provisional=False, page_parse="read"))
    assert r["dev"]["accuracy"] == 1 and r["missing_answers"] == {} and r["settings"]["dtype"] == "float16"
    r = phase0.run(Patram(cache=tmp_path / "cache", offline=True), tmp_path / "data", dict(provisional=False, page_parse="read"))
    assert r["missing_answers"] == {"dev": 3} and r["gate0"] == "NOT EVALUATED"             # Kaggle answers never pass as another setup's
    p = next(out.glob("*.json")); a = json.loads(p.read_text()); a["prompt"] = "changed"; p.write_text(json.dumps(a))
    with pytest.raises(SystemExit): job.fetch(tmp_path / "result", tmp_path / "cache")

"""Do the crops show the right number, and does the re-read job carry the right questions? Uses a pretend reader."""
import hashlib, importlib.util, json, random
import numpy as np
import pytest
from bench import synthetic_looks as sl
from bench.make_pages import indian, make_page
from shuddhi import looks, pipeline
from shuddhi.decoder import BINARY
from shuddhi.patram import Patram
from tests.mock_patram import html
from tests.simulate import MODELS
from tests.test_kaggle_job import job, worker


@pytest.mark.skipif(not BINARY.exists(), reason="build the decoder first")
def test_job_and_loop_round_trip(tmp_path):
    S = json.load(open("configs/settings.json")); rng = random.Random(4); jpg, t = make_page(rng, "dev", .6); t["printed"] = [r[:] for r in t["true"]]; v = t["true"][1][1]
    text = html(t, {(1, 1): indian(v + 1)}); prompt_of = {q: k for k, q in looks.PROMPTS.items()}; page = looks.load(jpg)
    items = sl.wanted(t, jpg, text, MODELS, S, rng); base, n = job.pack_crops("x", "me", "float16", items, root=tmp_path)
    names = {p.name for p in (base / "data").iterdir()}; assert names == {"images.bin", "manifest.json", "dataset-metadata.json"} and '"printed":' not in (base / "data/manifest.json").read_text()
    right = {}                                                    # what an honest reader would say about each crop
    for i in range(len(t["printed"])): right[looks.crop(page, t["boxes"], looks.ROW, i, 0)] = "\n".join([t["labels"][i]] + [indian(x) for x in t["printed"][i]])
    for j in range(len(t["printed"][0])): right[looks.crop(page, t["boxes"], looks.COLUMN, 0, j)] = "\n".join(indian(r[j]) for r in t["printed"])
    for i, r in enumerate(t["printed"]):
        for j, x in enumerate(r):
            for b in looks.BLIND: right[looks.crop(page, t["boxes"], b, i, j)] = indian(x)
    fake = lambda settings: lambda image, prompt, m: dict(text=right[image], finish_reason="stop", logprobs=[], logprobs_note=None, seconds=1, served_model="FAKE", usage={})
    man = json.loads((base / "data/manifest.json").read_text()); assert worker.run_jobs(man, base / "data", tmp_path / "r/answers", fake) == []
    assert job.fetch(tmp_path / "r", tmp_path / "cache") == n
    reader = Patram(offline=True, cache=tmp_path / "cache", settings=job.settings_for("float16", 512)); L = sl.Looker(t["boxes"], jpg, text, reader); r = pipeline.run(text, MODELS, S, L)
    k = next(k for k, c in enumerate(r.page.cells) if c.digits == str(v + 1)); assert r.verdicts[k] == ("repaired", "arithmetic") and r.decoded.printed[k] == v
    pairs = sl.look_pairs(t, jpg, reader); assert all(a == b for q in pairs.values() for a, b in q) and all(len(pairs[k]) > 0 for k in range(1, 5))


def test_a_blind_crop_holds_only_its_own_number():
    jpg, t = make_page(random.Random(12), "wrongsum", .5); page = looks.load(jpg); h, w = page.shape
    for b in looks.BLIND:
        a = looks.load(looks.crop(page, t["boxes"], b, 2, 1)); l, u, r, d = t["boxes"][2][1]; scale = {3: 3, 4: 5}[b]
        assert a.shape[0] <= (d - u + 4) * scale + 160 and a.shape[1] <= (r - l + 4) * scale + 160

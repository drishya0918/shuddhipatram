"""The all-in-one session with a pretend reader: right crops, no answers needed, stops on time, answers usable offline."""
import importlib.util, json, random, sys
from pathlib import Path
import pytest
from bench import phase0
from bench.make_pages import indian, make_page
from bench.synthetic_looks import Looker
from shuddhi import looks, pipeline
from shuddhi.decoder import BINARY
from shuddhi.patram import Patram
from tests.mock_patram import html
from tests.simulate import MODELS
from tests.test_kaggle_job import job

sys.path[:0] = ["scripts"]
import pack_loop
S = json.loads(Path("configs/settings.json").read_text())


@pytest.mark.skipif(not BINARY.exists(), reason="build the decoder first")
def test_session(tmp_path):
    rng, folder, T, right = random.Random(21), tmp_path / "dev", [], {}; folder.mkdir()
    for k in range(3):
        jpg, t = make_page(rng, "dev", .6); t["file"] = f"{k}.jpg"; (folder / t["file"]).write_bytes(jpg); T.append(t); page, B, P = looks.load(jpg), t["boxes"], t["printed"]
        right[jpg] = html(t, {(1, 1): indian(P[1][1] + 1), **({"drop_row": 2} if k == 2 else {})})
        for i, r in enumerate(P):
            right[looks.crop(page, B, looks.ROW, i, 0)] = " | ".join(map(indian, r))
            for j, v in enumerate(r):
                for b in looks.BLIND: right[looks.crop(page, B, b, i, j)] = indian(v)
        for j in range(len(P[0])): right[looks.crop(page, B, looks.COLUMN, 0, j)] = "\n".join(indian(r[j]) for r in P)
    (folder / "truth.json").write_text(json.dumps(T)); base, m = pack_loop.pack("x", "me", [("dev", folder)], MODELS, S, root=tmp_path / "k"); assert set(m["pages"][0]) == {"image", "set", "boxes"}
    code = "".join(json.loads((base / "notebook/run.ipynb").read_text(encoding="utf-8"))["cells"][0]["source"]); names = {"__name__": "notebook"}; exec(compile(code, "notebook", "exec"), names)
    ask = lambda image, prompt, most: dict(text=right[image], finish_reason="stop", logprobs=[["x", -.1]], logprobs_note=None, seconds=1, served_model="FAKE", usage={}); import zipfile
    z = zipfile.ZipFile(base / "data/images.bin"); assert names["session"](m, z.read, tmp_path / "r/answers", ask) == []
    assert "time is up" in names["session"]({**m, "stop_after": -1}, z.read, tmp_path / "r2/answers", ask)[0]
    job.fetch(tmp_path / "r", tmp_path / "cache"); whole, near = (Patram(offline=True, cache=tmp_path / "cache", settings=m[k]) for k in ("page_settings", "crop_settings"))
    for k, t in enumerate(T):
        jpg = (folder / t["file"]).read_bytes(); text = whole.read(jpg, m["prompt"])["text"]; L = Looker(t["boxes"], jpg, text, near); r = pipeline.run(text, MODELS, S, L)
        if k == 2: assert L.row == {}; continue                    # a row is missing: nothing may be re-read, because positions are uncertain
        assert L.missing == [] and all(r.decoded.printed[i] == t["printed"][L.row[c.row]][L.col[c.col]] for i, c in enumerate(r.page.cells) if r.verdicts[i][0] in ("accept", "repaired", "paper"))


def test_crops_do_not_need_the_answers():
    source = Path("bench/synthetic_looks.py").read_text(encoding="utf-8").split("class Looker")[1].split("\ndef ")[0]; assert "printed" not in source and "true" not in source.lower().replace("true value", "")

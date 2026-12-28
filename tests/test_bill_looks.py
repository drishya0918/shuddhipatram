"""Bills through the whole Kaggle session with a pretend reader: every crop shows the right number, and nothing leaks."""
import json, random, sys, zipfile
from pathlib import Path
import pytest
from bench.bill_looks import BillLooker, layout, slots
from bench.make_bills import make
from shuddhi import equations as eq, looks, pipeline
from shuddhi.decoder import BINARY
from tests.simulate import MODELS
sys.path[:0] = ["scripts"]
import pack_bills


def text(rows, change={}):
    w = max(map(len, rows)); out = []
    for i, r in enumerate(rows): r = [change.get((i, j), c) for j, c in enumerate(r)]; out += ["| " + " | ".join(r) + " |"] + (["|" + "---|" * w] if "Item" in r else []) if len(r) > 1 else [r[0]]
    return "\n".join(out)


@pytest.mark.skipif(not BINARY.exists(), reason="build the decoder first")
def test_session(tmp_path):
    folder = tmp_path / "b"; folder.mkdir(); T, answers = [], {}
    for n in range(4):
        jpg, t = make(random.Random(n), must=n % 2 == 0); t["file"] = f"{n}.jpg"; (folder / t["file"]).write_bytes(jpg); T.append(t); p = looks.load(jpg); rows, L = t["rows"], layout(t); items, lines = slots(eq.find(eq.rows_of(text(rows)))); assert (len(items), len(lines)) == (len(L["items"]), len(L["lines"]))
        a = next(k for k in t["true"] if k.split(",")[0] == str(4) and int(k.split(",")[1]) == len(rows[4]) - 1); i, j = map(int, a.split(",")); bad = rows[i][j].replace(rows[i][j][0], str((int(rows[i][j][0]) % 9) + 1), 1); answers[jpg] = text(rows, {(i, j): bad})
        cells = {tuple(map(int, k.split(","))): b for k, b in t["boxes"].items()}
        for k, b in cells.items():
            for look in looks.BLIND: answers[looks.crop(p, [[b]], look, 0, 0)] = rows[k[0]][k[1]] if k[1] < len(rows[k[0]]) else ""
        for x in L["items"]: r = next(k[0] for k, b in cells.items() if b[1] == x["row"][1]); answers[looks.crop(p, [[x["row"]]], looks.ROW, 0, 0)] = " | ".join(rows[r])
    (folder / "truth.json").write_text(json.dumps(T), encoding="utf-8"); base, m = pack_bills.pack("x", "me", [("b", folder)], root=tmp_path / "k"); assert not any(w in json.dumps(m["pages"]) for w in ("true", "printed", "wrong"))
    code = "".join(json.loads((base / "notebook/run.ipynb").read_text(encoding="utf-8"))["cells"][0]["source"]); names = {"__name__": "notebook"}; exec(compile(code, "notebook", "exec"), names); z = zipfile.ZipFile(base / "data/images.bin"); unknown = []
    def ask(image, prompt, most): (image in answers) or unknown.append(prompt); return dict(text=answers.get(image, "nothing clear"), finish_reason="stop", logprobs=[["x", -.1]], logprobs_note=None, seconds=1, served_model="FAKE", usage={})
    assert names["session"](m, z.read, tmp_path / "r/answers", ask) == []; places = json.loads((tmp_path / "r/bill_crops.json").read_text()); assert len(places) == 4 and all(places.values())
    from shuddhi.patram import Patram
    import hashlib
    cache = tmp_path / "cache"; sys.modules.get("x"); [((cache / f.stem[:2]).mkdir(parents=True, exist_ok=True), (cache / f.stem[:2] / f.name).write_bytes(f.read_bytes())) for f in (tmp_path / "r/answers").glob("*.json")]
    fixed = 0
    for n, t in enumerate(T):
        jpg = (folder / t["file"]).read_bytes(); L = BillLooker(layout(t), jpg, answers[jpg], Patram(offline=True, cache=cache, settings=m["crop_settings"]), places[hashlib.sha256(jpg).hexdigest()]); r = pipeline.run(answers[jpg], m["models"], m["settings"], L); fixed += any(v[0] == "repaired" for v in r.verdicts)
        assert L.missing == []
    assert fixed >= 3

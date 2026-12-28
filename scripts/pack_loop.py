"""Packs drawn pages for deploy/kaggle/run_loop.py. In: data/s1/dev and data/s1/test. Out: out/kaggle/<name>/. No answers are packed.
Usage: python scripts/pack_loop.py s1 --user NAME"""
import argparse, hashlib, json, sys, zipfile
from pathlib import Path
sys.path[:0] = ["src", ".", "scripts"]
import kaggle_job as job
from bench import phase0
from bench.synthetic_looks import page_pairs
from shuddhi.errors import learn
from shuddhi.patram import Patram

ABSTAIN = "Parse this document to Markdown. If you are not sure of a number, write [illegible] in its place instead of guessing."


def pack(name, user, sets, models, settings, root="out/kaggle", stop_after=3.4 * 3600, receipts=25, blind_limit=30):
    base = Path(root) / name; pages, images = [], {}
    for s, folder in sets:
        for t in json.loads((Path(folder) / "truth.json").read_text()):
            raw = (Path(folder) / t["file"]).read_bytes(); n = hashlib.sha256(raw).hexdigest() + ".jpg"; images[n] = raw; pages.append(dict(image=n, set=s, boxes=t["boxes"]))
    prompts = json.loads(Path("configs/prompts.json").read_text(encoding="utf-8"))
    m = dict(pages=pages, prompt=prompts["page_parse_markdown"], abstain_prompt=ABSTAIN, abstain_sets=["test"], page_settings=job.settings_for("float16"), crop_settings=job.settings_for("float16", 512),
             models=models, settings={**settings, "margin_cut": 4.0}, stop_after=stop_after, receipts=receipts, blind_limit=blind_limit)
    job._folders(base, name, user, m, [f"{user}/shuddhi-weights"])
    with zipfile.ZipFile(base / "data/images.bin", "w") as z: [z.writestr(n, raw) for n, raw in images.items()]
    with zipfile.ZipFile(base / "data/code.bin", "w", zipfile.ZIP_DEFLATED) as z:
        for f in [*Path("src/shuddhi").glob("*.py"), Path("bench/phase0.py"), Path("bench/synthetic_looks.py"), Path("cpp/decoder.cpp")]: z.write(f, f.as_posix())
    code = Path("deploy/kaggle/run_patram.py").read_text(encoding="utf-8").split('\nif __name__ == "__main__"')[0] + "\n\n" + Path("deploy/kaggle/run_loop.py").read_text(encoding="utf-8")
    nb = json.loads((base / "notebook/run.ipynb").read_text(encoding="utf-8")); nb["cells"][0]["source"] = code.splitlines(keepends=True); (base / "notebook/run.ipynb").write_text(json.dumps(nb), encoding="utf-8"); return base, m


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--user", required=True); o = ap.parse_args(); r = Patram(offline=True, settings=job.settings_for("float16"))
    T = [t for t in json.loads(Path("data/phase0_poor/dev/truth.json").read_text()) if t["level"] >= .25]; P = json.loads(Path("configs/prompts.json").read_text(encoding="utf-8"))["page_parse_markdown"]
    model = learn(page_pairs([(t, r.read((Path("data/phase0_poor/dev") / t["file"]).read_bytes(), P)) for t in T]))     # how Patram slipped in the first Gate 0 run (dev pages)
    base, m = pack(o.name, o.user, [("dev", "data/s1/dev"), ("test", "data/s1/test")], [model] * 5, json.loads(Path("configs/settings.json").read_text())); print(base, len(m["pages"]), "pages;", "answers inside:", any(k in json.dumps(m["pages"]) for k in ('"printed"', '"true"', '"wrong_cell"')), *(f"{f.name} {f.stat().st_size // 1024} KB" for f in (base / "data").iterdir()))

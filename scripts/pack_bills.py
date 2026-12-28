"""Packs the bill and attack pages for Kaggle: images and positions only, no answers. With `found`: 24 new table pages with NO positions, so the page alone must be enough.
Usage: python scripts/pack_bills.py --user NAME [found]"""
import argparse, hashlib, json, sys, zipfile
from pathlib import Path
sys.path[:0] = ["src", ".", "scripts"]
import kaggle_job as job
from bench.bill_looks import layout


def pack(name, user, folders, find=False, frozen="configs/frozen.yaml", root="out/kaggle", stop_after=2 * 3600):
    f = json.loads(Path(frozen).read_text()); pages, images = [], {}
    for s, folder in folders:
        for t in json.loads((Path(folder) / "truth.json").read_text(encoding="utf-8")): raw = (Path(folder) / t["file"]).read_bytes(); n = hashlib.sha256(raw).hexdigest() + ".jpg"; images[n] = raw; pages.append(dict(image=n, set=s, find=True) if find else dict(image=n, set=s, layout=layout(t)))
    m = dict(pages=pages, prompt=json.loads(Path("configs/prompts.json").read_text(encoding="utf-8"))["page_parse_markdown"], abstain_prompt="", abstain_sets=[], show=[s for s, _ in folders], page_settings=job.settings_for("float16"), crop_settings=job.settings_for("float16", 512), models=f["models"], settings=f["settings"], stop_after=stop_after, receipts=0, blind_limit=30)
    base = Path(root) / name; job._folders(base, name, user, m, [f"{user}/shuddhi-weights"])
    with zipfile.ZipFile(base / "data/images.bin", "w") as z: [z.writestr(n, raw) for n, raw in images.items()]
    with zipfile.ZipFile(base / "data/code.bin", "w", zipfile.ZIP_DEFLATED) as z: [z.write(p, p.as_posix()) for p in [*Path("src/shuddhi").glob("*.py"), Path("bench/phase0.py"), Path("bench/synthetic_looks.py"), Path("bench/bill_looks.py"), Path("cpp/decoder.cpp")]]
    code = Path("deploy/kaggle/run_patram.py").read_text(encoding="utf-8").split('\nif __name__ == "__main__"')[0] + "\n\n" + Path("deploy/kaggle/run_loop.py").read_text(encoding="utf-8"); p = base / "notebook/run.ipynb"
    nb = json.loads(p.read_text(encoding="utf-8")); nb["cells"][0]["source"] = code.splitlines(keepends=True); p.write_text(json.dumps(nb), encoding="utf-8"); return base, m


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--user", required=True); ap.add_argument("what", nargs="?", default="bills"); o = ap.parse_args(); base, m = pack("found", o.user, [("found", "data/found/dev")], find=True) if o.what == "found" else pack("bills", o.user, [("bills", "data/bills/test"), ("attack", "data/bills/attack")])
    s = json.dumps(m["pages"]); print(base, len(m["pages"]), "pages; answers inside:", any(k in s.replace('"find": true', "") for k in ("true", "printed", "wrong", "note", "attacked")))

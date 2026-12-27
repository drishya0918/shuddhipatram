"""Packs pages for Kaggle, and brings Patram's answers back into the cache.
  pack  In: pages. Out: out/kaggle/<name>/data (images + manifest, NO answers) and out/kaggle/<name>/notebook.
  fetch In: the notebook's downloaded output folder. Out: checked answers in cache/patram.
Usage: python scripts/kaggle_job.py pack smoke --user NAME --dtypes float16 bfloat16 --pages data/phase0/dev/000.jpg ... --control
       python scripts/kaggle_job.py pack gate0 --user NAME --dtypes float16 --sets dev wrongsum hidden
       python scripts/kaggle_job.py fetch out/kaggle/smoke/result"""
import argparse, hashlib, json, sys, zipfile
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parents[1] / "src")]
from shuddhi.patram import REVISION, answer_key


def settings_for(dtype, max_tokens=8192):
    return dict(engine="transformers 4.57.6", gpu="2x T4", dtype=dtype, revision=REVISION, max_tokens=max_tokens, do_sample=False)


def pack_crops(name, user, dtype, items, max_tokens=512, root="out/kaggle", model_from=("shuddhi-weights",)):
    """items: (image bytes, prompt). Crops are many and small, so they travel in one file, images.bin (a zip)."""
    base = Path(root) / name; way = settings_for(dtype, max_tokens); jobs, images = [], {}
    for raw, prompt in items: sha = hashlib.sha256(raw).hexdigest(); images[sha + ".png"] = raw; jobs.append(dict(image=sha + ".png", prompt=prompt, keys=[answer_key(sha, prompt, way)]))
    jobs = list({j["keys"][0]: j for j in jobs}.values()); _folders(base, name, user, dict(control=False, settings=[way], jobs=jobs), [f"{user}/{m}" for m in model_from])
    with zipfile.ZipFile(base / "data/images.bin", "w") as z:
        for n, raw in images.items(): z.writestr(n, raw)
    return base, len(jobs)


def pack(name, user, dtypes, pages, prompts, control=False, root="out/kaggle"):
    base = Path(root) / name; data = base / "data"
    data.mkdir(parents=True, exist_ok=True)
    ways, jobs, prompts = [settings_for(d) for d in dtypes], [], [prompts] if isinstance(prompts, str) else prompts
    for prompt, p in ((q, p) for q in prompts for p in pages):
        raw = Path(p).read_bytes(); sha = hashlib.sha256(raw).hexdigest(); file = sha + Path(p).suffix.lower(); (data / file).write_bytes(raw)
        jobs.append(dict(image=file, prompt=prompt, keys=[answer_key(sha, prompt, w) for w in ways]))
    keep = {j["image"] for j in jobs}
    for f in data.iterdir():
        if f.suffix in (".jpg", ".png", ".jpeg") and f.name not in keep: f.unlink()
    _folders(base, name, user, dict(control=control, settings=ways, jobs=jobs), [])
    return base, len(jobs)


def _folders(base, name, user, manifest, kernels):
    data, book = base / "data", base / "notebook"; data.mkdir(parents=True, exist_ok=True); book.mkdir(parents=True, exist_ok=True)
    (data / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    slug = f"shuddhi-{name}"
    (data / "dataset-metadata.json").write_text(json.dumps(dict(title=slug + "-pages", id=f"{user}/{slug}-pages", licenses=[dict(name="CC0-1.0")])))
    code = Path("deploy/kaggle/run_patram.py").read_text(encoding="utf-8")
    (book / "run.ipynb").write_text(json.dumps(dict(nbformat=4, nbformat_minor=4, metadata=dict(kernelspec=dict(name="python3", display_name="Python 3", language="python")),
        cells=[dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=code.splitlines(keepends=True))])), encoding="utf-8")
    (book / "kernel-metadata.json").write_text(json.dumps(dict(id=f"{user}/{slug}", title=slug, code_file="run.ipynb", language="python", kernel_type="notebook",
        is_private=True, enable_gpu=True, enable_internet=True, dataset_sources=[f"{user}/{slug}-pages"], competition_sources=[], kernel_sources=kernels), indent=1))


def fetch(result, cache="cache/patram"):
    good = 0
    for p in sorted(Path(result).rglob("answers/*.json")):
        a = json.loads(p.read_text(encoding="utf-8"))
        if a["key"] != p.stem or a["key"] != answer_key(a["image_sha256"], a["prompt"], a["settings"]):
            raise SystemExit(f"{p.name}: the key does not match its contents")
        to = Path(cache) / a["key"][:2] / p.name; to.parent.mkdir(parents=True, exist_ok=True); to.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8"); good += 1
    return good


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="do", required=True); a = sub.add_parser("pack"); a.add_argument("name"); a.add_argument("--user", required=True)
    a.add_argument("--dtypes", nargs="+", required=True); a.add_argument("--pages", nargs="*", default=[]); a.add_argument("--sets", nargs="*", default=[]); a.add_argument("--control", action="store_true")
    a.add_argument("--prompts", nargs="+", default=["page_parse"], help="names in configs/prompts.json"); a.add_argument("--folder", default="data/phase0")
    b = sub.add_parser("fetch"); b.add_argument("result"); o = ap.parse_args()
    if o.do == "fetch": print(fetch(o.result), "answers saved in cache/patram")
    else:
        pages = o.pages + [str(p) for s in o.sets for p in sorted(Path(o.folder, s).glob("*.jpg"))]
        known = json.loads(Path("configs/prompts.json").read_text(encoding="utf-8"))
        print(*pack(o.name, o.user, o.dtypes, pages, [known[k] for k in o.prompts], o.control), "reads")

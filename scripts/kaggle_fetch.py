"""Downloads only the answers still missing from a finished Kaggle job, then puts them in the cache.
In: job name, owner. Out: checked answers in cache/patram. Usage: python scripts/kaggle_fetch.py gate0 OWNER"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0] = ["scripts"]
import kaggle_job
K = next(str(p.resolve()) for p in Path(sys.executable).parent.glob("kaggle*") if p.suffix in ("", ".exe")); name, owner = sys.argv[1:3]; base = Path("out/kaggle") / name; out = base / "result"
keys = [k for j in json.loads((base / "data/manifest.json").read_text())["jobs"] for k in j["keys"]]; missing = lambda: [k for k in keys if not (out / "answers" / f"{k}.json").exists()]


def get(part): subprocess.run([K, "kernels", "output", f"{owner}/shuddhi-{name}", "-p", str(out), "--page-size", "200", "--file-pattern", "|".join(part)], capture_output=True, timeout=900)


for _ in range(3):
    m = missing(); print(len(keys) - len(m), "of", len(keys), "here", flush=True)
    if not m: break
    with ThreadPoolExecutor(4) as ex: list(ex.map(get, [m[i::4] for i in range(4) if m[i::4]]))
print(kaggle_job.fetch(out), "answers in the cache;", len(missing()), "still missing"); sys.exit(bool(missing()))

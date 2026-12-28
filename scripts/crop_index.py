"""Adds the test pages to cache/crops.json: which saved answer belongs to which position. In: index_*.json from deploy/kaggle/crop_index.py,
run on the same kind of machine as Patram, and the saved answers. Dev pages keep the positions from scripts/replay_dev_crops.py, which
also serve as a check here. Positions and hashes only; no number is looked at. Usage: python scripts/crop_index.py out/cropgpu"""
import hashlib, json, sys
from pathlib import Path
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8")); name = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
dev = {name(p) for p in Path("data/s1/dev").glob("*.jpg")}; test = {name(p) for p in Path("data/s1/test").glob("*.jpg")}; kept = {h: d for h, d in load("cache/crops.json").items() if h in dev}
asked = {a["image_sha256"] for a in map(load, Path("cache/patram").rglob("*.json")) if a["settings"].get("max_tokens") == 512}; replayed = {h for d in kept.values() for h in d.values()}; rest = asked - replayed; best = None
for f in sorted(Path(sys.argv[1]).glob("index_*.json")):
    x = load(f); found = rest & {h for t in test for h in x[t].values()}; same = sum(x[p].get(k) == h for p, d in kept.items() for k, h in d.items()); wrong = sum(h in {v for q, v in x[p].items() if q != k} and x[p].get(k) != h for p, d in kept.items() for k, h in d.items())
    print(f"{f.name}: test answers placed {len(found)} of {len(rest)}; dev positions that agree with the replay {same} of {sum(map(len, kept.values()))}, that contradict it {wrong}"); best = max(best or (-1, None), (len(found), str(f)))
if best[0] < len(rest): print("NOTE: some test answers have no position and will count as missing looks")
x = load(best[1]); Path("cache/crops.json").write_text(json.dumps({**kept, **{t: x[t] for t in test}}), encoding="utf-8"); print("used", best[1])

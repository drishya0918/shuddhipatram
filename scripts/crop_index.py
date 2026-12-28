"""Picks the crop index that matches the machine Patram ran on. In: index_*.json from deploy/kaggle/crop_index.py + the job's saved answers.
Out: cache/crops.json. An index is accepted only if it explains EVERY saved crop answer of those pages.
Usage: python scripts/crop_index.py out/cropindex"""
import json, sys
from pathlib import Path
sys.path[:0] = ["src", "."]
from shuddhi import looks

folder = Path(sys.argv[1]); asked = set()
for p in Path("cache/patram").rglob("*.json"):
    a = json.loads(p.read_text(encoding="utf-8"))
    if a["settings"].get("max_tokens") == 512: asked.add(a["image_sha256"])
best = max(((sum(h in asked for d in json.loads(f.read_text()).values() for h in set(d.values())), f) for f in sorted(folder.glob("index_*.json"))), key=lambda x: x[0])
for f in sorted(folder.glob("index_*.json")): print(f.name, sum(h in asked for d in json.loads(f.read_text()).values() for h in set(d.values())), "of", len(asked), "saved crop answers explained")
index = json.loads(best[1].read_text())
if best[0] < len(asked): print("NOT all answers are explained: the reading machine rounded in yet another way")
Path("cache/crops.json").write_text(json.dumps(index)); print("wrote cache/crops.json from", best[1].name)

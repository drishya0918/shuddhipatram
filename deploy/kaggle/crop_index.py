# Works out the fingerprint of every crop as Kaggle's own machines make it. No model, no GPU, no answers: only page images and box positions.
# Why: OpenCV resizes with slightly different rounding on different processors, so the same crop has different bytes on another computer.
# Out: index_<way>.json = {page fingerprint: {"look,row,column": crop fingerprint}} for each processor path OpenCV can take.
import json, os, subprocess, sys, zipfile
from pathlib import Path

CHILD = r'''
import hashlib, json, sys, zipfile
from pathlib import Path
folder, code, way = Path(sys.argv[1]), sys.argv[2], sys.argv[3]; sys.path[:0] = [code + "/src", code]
import cv2
if way == "one_thread": cv2.setNumThreads(1)
from shuddhi import looks
m = json.loads((folder / "manifest.json").read_text(encoding="utf-8")); z = zipfile.ZipFile(folder / "images.bin"); out = {}
for p in m["pages"]:
    raw = z.read(p["image"]); page, B = looks.load(raw), p["boxes"]; d = out[hashlib.sha256(raw).hexdigest()] = {}
    for i in range(len(B)):
        for j in range(len(B[0])):
            for look in range(1, 5):
                if (look == looks.ROW and j) or (look == looks.COLUMN and i): continue
                d[f"{look},{i},{j}"] = hashlib.sha256(looks.crop(page, B, look, i, j)).hexdigest()
Path(f"/kaggle/working/index_{way}.json").write_text(json.dumps(out)); print(way, cv2.__version__, sum(map(len, out.values())), "crops", flush=True)
'''
folder = next(Path("/kaggle/input").rglob("manifest.json")).parent; code = "/tmp/code"; zipfile.ZipFile(folder / "code.bin").extractall(code)
print(subprocess.run("lscpu | grep 'Model name'", shell=True, capture_output=True, text=True).stdout, flush=True)
for way in ("default", "again", "avx2", "sse42", "one_thread"):
    env = dict(os.environ); env.pop("OPENCV_IPP", None)
    if way in ("avx2", "sse42"): env["OPENCV_IPP"] = way
    subprocess.run([sys.executable, "-c", CHILD, str(folder), code, way], env=env)

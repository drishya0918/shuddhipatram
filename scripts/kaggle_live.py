"""Follows a running Kaggle job. Saves development answers into the cache as they are printed, and ends when the job ends.
In: owner/notebook. Out: answers in cache/patram, progress lines on screen."""
import json, subprocess, sys, time
from pathlib import Path
sys.path[:0] = ["src"]
from shuddhi.patram import answer_key
K = next(str(p.resolve()) for p in Path(sys.executable).parent.glob("kaggle*") if p.suffix in ("", ".exe")); ref = sys.argv[1]; seen, last, start = set(), "", time.time()


def status():
    try: r = subprocess.run([K, "kernels", "status", ref], capture_output=True, text=True, timeout=90, encoding="utf-8", errors="replace").stdout
    except (subprocess.TimeoutExpired, OSError): return "NO REPLY"
    return r.split("KernelWorkerStatus.")[-1].split('"')[0] if "KernelWorkerStatus" in r else "NO REPLY"


while time.time() - start < 12 * 3600:
    s = status()
    if s != last: print(time.strftime("%H:%M:%S"), s, flush=True); last = s
    if s == "RUNNING":
        p = subprocess.Popen([K, "kernels", "logs", ref, "-f"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
        for line in p.stdout:
            line = line.strip()
            if line.startswith("ANS "):
                try: a = json.loads(line[4:])
                except ValueError: continue
                if a["key"] in seen or a["key"] != answer_key(a["image_sha256"], a["prompt"], a["settings"]): continue
                seen.add(a["key"]); a["logprobs"] = None; a["logprobs_note"] = "from the live log"; f = Path("cache/patram") / a["key"][:2] / f"{a['key']}.json"
                if not f.exists(): f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
            elif line.startswith("IDX "):                       # which crop is where, for drawn bills
                try: new = json.loads(line[4:])
                except ValueError: continue
                f = Path("cache/bill_crops.json"); old = json.loads(f.read_text()) if f.exists() else {}; f.write_text(json.dumps({**old, **new}))
            elif line.startswith(("page ", "decoder", "model", "finished", "time is")) or "Error" in line:
                if line not in seen: seen.add(line); print(time.strftime("%H:%M:%S"), line[:250], flush=True)
        p.wait()
    if s in ("COMPLETE", "ERROR") or "CANCEL" in s: break
    time.sleep(30)

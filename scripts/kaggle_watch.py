"""Waits for a Kaggle notebook to end, then prints the useful log lines. In: owner/notebook. Out: text on screen."""
import subprocess, sys, time
from pathlib import Path
K = next(str(p) for p in Path(sys.executable).parent.glob("kaggle*") if p.suffix in ("", ".exe")); ref = sys.argv[1]; last, start = "", time.time()
call = lambda *a: subprocess.run([K, *a], capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace")
while time.time() - start < 6 * 3600:
    try: r = call("kernels", "status", ref).stdout
    except subprocess.TimeoutExpired: r = "no reply"
    s = r.split("KernelWorkerStatus.")[-1].split('"')[0] if "KernelWorkerStatus" in r else r[:80]
    if s != last: print(time.strftime("%H:%M:%S"), s, flush=True); last = s
    if s in ("COMPLETE", "ERROR") or "CANCEL" in s: break
    time.sleep(30)
print("\n".join(l[:300] for l in call("kernels", "logs", ref).stdout.splitlines() if any(w in l for w in ("Error", "float16", "finished", "CONTROL", "ecret")))[-6000:])

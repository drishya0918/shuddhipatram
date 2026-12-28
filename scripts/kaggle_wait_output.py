"""Waits until a private notebook's output holds a file whose name contains a word. In: owner/notebook, word. Out: one line on screen."""
import subprocess, sys, time
from pathlib import Path
K = next(str(p) for p in Path(sys.executable).parent.glob("kaggle*") if p.suffix in ("", ".exe")); start = time.time()
while time.time() - start < 10 * 3600:
    try: r = subprocess.run([K, "kernels", "files", sys.argv[1]], capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace").stdout
    except subprocess.TimeoutExpired: r = ""
    if sys.argv[2] in r: print(time.strftime("%H:%M:%S"), "found\n" + r[-1500:]); break
    time.sleep(60)

"""Makes the two upload files. In: the committed repo + submission/. Out: out/upload/source.zip (tracked files only) and submission.zip. Fails over 50 MB."""
import re, subprocess, zipfile
from pathlib import Path
out = Path("out/upload"); out.mkdir(parents=True, exist_ok=True); src, sub = out / "source.zip", out / "submission.zip"
left = [p.name for p in Path("submission").glob("*") if p.suffix in (".md", ".html") and "template" not in p.name and "{{" in p.read_text(encoding="utf-8")]; assert not left, f"empty placeholders in {left}"
secret = re.compile(rb"hf_[A-Za-z0-9]{30,}|KGAT_[a-f0-9]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|ak-[A-Za-z0-9]{20,}"); bad = [f for f in subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines() if Path(f).is_file() and secret.search(Path(f).read_bytes())]; assert not bad, f"looks like a token in {bad}"
subprocess.run(["git", "archive", "--format=zip", "--prefix=shuddhipatram/", "-o", str(src), "HEAD"], check=True)
with zipfile.ZipFile(sub, "w", zipfile.ZIP_DEFLATED) as z:
    for p in [Path("submission/deck.pdf"), Path("submission/writeup.pdf"), *sorted(Path("submission/snapshots").glob("*.png"))]: assert p.stat().st_size < 3e6 or p.suffix == ".pdf", p; z.write(p, p.name)
for p in (src, sub): print(p, round(p.stat().st_size / 1e6, 1), "MB"); assert p.stat().st_size < 50e6

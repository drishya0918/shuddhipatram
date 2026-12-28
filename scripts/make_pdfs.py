"""Turns the filled write-up and slides into PDFs, and photographs the demo. In: submission/writeup.md, submission/deck.html, app/. Out: submission/*.pdf, submission/snapshots/*.png.
Needs Chrome or Edge. Usage: python scripts/make_pdfs.py snapshots | pdfs"""
import functools, http.server, shutil, subprocess, sys, tempfile, threading
from pathlib import Path
import markdown
from pypdf import PdfReader
C = next(p for p in ("C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", shutil.which("google-chrome"), shutil.which("chromium")) if p and Path(p).exists()); S = Path("submission").resolve()
CSS = "@page{size:A4;margin:12mm 15mm}body{font:9.1pt/1.32 'Segoe UI','Nirmala UI',sans-serif;color:#1d2430}h1{font-size:16pt;margin:0 0 4pt}h2{font-size:11.5pt;margin:7pt 0 2pt}p,ul{margin:2pt 0 4pt}ul{padding-left:14pt}table{border-collapse:collapse;width:100%;font-size:8.2pt;margin:3pt 0}td,th{border-bottom:1px solid #d0d5dc;padding:1.5pt 5pt;text-align:left}img{width:88%}"


def chrome(*args):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d: subprocess.run([C, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={d}", "--allow-file-access-from-files", "--virtual-time-budget=6000", *args], check=True, capture_output=True, timeout=120)


def pdf(html, out, limit): chrome("--no-pdf-header-footer", f"--print-to-pdf={out}", html.as_uri()); n = len(PdfReader(out).pages); print(out.name, n, "pages", round(out.stat().st_size / 1e6, 2), "MB"); assert n <= limit, f"{out.name} has {n} pages, limit {limit}"


def pdfs():
    body = markdown.markdown((S / "writeup.md").read_text(encoding="utf-8").replace("submission/snapshots/", "snapshots/"), extensions=["tables", "sane_lists"]); h = S / "writeup.html"; h.write_text(f"<!DOCTYPE html><html lang=en><meta charset=utf-8><title>Shuddhipatram</title><style>{CSS}</style>{body}", encoding="utf-8")
    pdf(S / "deck.html", S / "deck.pdf", 10); pdf(h, S / "writeup.pdf", 2)


def snapshots(app="app"):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=app)); threading.Thread(target=web.serve_forever, daemon=True).start(); at = f"http://127.0.0.1:{web.server_port}/"; (S / "snapshots").mkdir(parents=True, exist_ok=True)
    for name, q, size in (("errata", "?page=1", "1400,1000"), ("one_number", "?page=1&number=paper", "1400,1000"), ("repaired", "?page=2&number=repaired", "1400,1000")): out = S / f"snapshots/{name}.png"; chrome("--hide-scrollbars", "--force-device-scale-factor=2", f"--window-size={size}", f"--screenshot={out}", at + q); print(out.name, out.stat().st_size // 1024, "KB")


if __name__ == "__main__": {"pdfs": pdfs, "snapshots": snapshots}[sys.argv[1]](*sys.argv[2:])

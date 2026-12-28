"""Locks away a book's errata pages without showing them. In: a PDF and the PDF page numbers of its errata pages (given by a person).
Out: sealed/<name>.pdf (never committed), data/real/<name>_rest.pdf (the book without those pages), sealed_hashes.json (committed, so that
anyone can check later that the sealed pages were not swapped). It prints no text and makes no picture of the sealed pages.
Usage: python scripts/seal.py book.pdf NAME 7 8        python scripts/seal.py --check NAME"""
import hashlib, json, sys, time
from pathlib import Path
from pypdf import PdfReader, PdfWriter
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def seal(book, name, pages, root="."):
    root = Path(root); log = root / "sealed_hashes.json"; H = json.loads(log.read_text()) if log.exists() else {}; assert name not in H, f"{name} is already sealed"
    r = PdfReader(book); pages = sorted(set(map(int, pages))); assert pages and 1 <= pages[0] and pages[-1] <= len(r.pages), f"the book has pages 1 to {len(r.pages)}"; paths = [root / "sealed" / f"{name}.pdf", root / "data/real" / f"{name}_rest.pdf"]
    for path, keep in zip(paths, (lambda n: n in pages, lambda n: n not in pages)):
        w = PdfWriter(); [w.add_page(p) for n, p in enumerate(r.pages, 1) if keep(n)]; path.parent.mkdir(parents=True, exist_ok=True); w.write(path)
    H[name] = dict(sealed_sha256=sha(paths[0]), rest_sha256=sha(paths[1]), book_sha256=sha(book), pdf_pages=pages, when=time.strftime("%Y-%m-%d %H:%M")); log.write_text(json.dumps(H, indent=1)); return H[name]


def check(name, root="."): return json.loads((Path(root) / "sealed_hashes.json").read_text())[name]["sealed_sha256"] == sha(Path(root) / "sealed" / f"{name}.pdf")


if __name__ == "__main__":
    if sys.argv[1] == "--check": print("unchanged since sealing" if check(sys.argv[2]) else "CHANGED since sealing")
    else: print("sealed", len(seal(sys.argv[1], sys.argv[2], sys.argv[3:])["pdf_pages"]), "pages. Now commit sealed_hashes.json. Do not open sealed/.")

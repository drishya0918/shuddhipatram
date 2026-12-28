from pypdf import PdfReader, PdfWriter
from scripts import seal


def test_seal(tmp_path):
    w = PdfWriter(); [w.add_blank_page(100 + n, 200) for n in range(6)]; w.write(tmp_path / "b.pdf"); h = seal.seal(tmp_path / "b.pdf", "x", ["3", "5"], tmp_path); size = lambda p: [int(q.mediabox.width) for q in PdfReader(p).pages]
    assert size(tmp_path / "sealed/x.pdf") == [102, 104] and size(tmp_path / "data/real/x_rest.pdf") == [100, 101, 103, 105] and h["pdf_pages"] == [3, 5] and seal.check("x", tmp_path)
    (tmp_path / "sealed/x.pdf").write_bytes(b"other"); assert not seal.check("x", tmp_path)

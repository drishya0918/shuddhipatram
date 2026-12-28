"""Two PDFs from the scored test pages. submission/errata.pdf: every figure we say does not add up, INCLUDING our false alarms, marked as such.
submission/worst_failures.pdf: our ten worst failures, each with the picture of the number and what Patram read. Usage: python scripts/errata_pdf.py"""
import base64, html, json, sys
from pathlib import Path
sys.path[:0] = [".", "src", "scripts"]
import cv2
import make_pdfs
from bench import evaluate as ev
from bench.make_pages import indian
from bench.synthetic_looks import Looker
from shuddhi import looks, proof
CSS = "@page{size:A4;margin:14mm}body{font:10.5pt/1.4 'Segoe UI','Nirmala UI',sans-serif;color:#1d2430}h1{font-size:18pt;margin:0 0 4pt}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #c9ced6;padding:5pt 7pt;text-align:left;vertical-align:middle}td.d,th.d{text-align:right;font-variant-numeric:tabular-nums}tr{break-inside:avoid}img{height:26pt;border:1px solid #d9dde3}.soft{color:#5b6472}"


def page(name, title, intro, head, rows, limit):
    h = make_pdfs.S / f"{name}.html"; cell = lambda x: f"<td class=d>{x[1]}</td>" if isinstance(x, tuple) else f"<td>{x}</td>"
    h.write_text(f"<!DOCTYPE html><html lang=en><meta charset=utf-8><title>{title}</title><style>{CSS}</style><h1>{title}</h1><p class=soft>{intro}</p><table><tr>{''.join(f'<th class=d>{x[1]}</th>' if isinstance(x, tuple) else f'<th>{x}</th>' for x in head)}</tr>{''.join('<tr>' + ''.join(map(cell, r)) + '</tr>' for r in rows)}</table>", encoding="utf-8"); make_pdfs.pdf(h, make_pdfs.S / f"{name}.pdf", limit); h.unlink()


def main(folder="data/s1/test", cache="cache/patram"):
    f = json.loads(ev.FROZEN.read_text()); prompts = ev.load_prompts(); rows = ev.collect(folder, cache, f["models"], f["settings"], prompts); cut = f["cuts"][ev.OURS]; whole, near = ev.readers_for(cache); sheet, bad, false = [], [], 0; n = lambda v: ("d", indian(v))
    for t, o, r in rows:
        if not r or not r.decoded: continue
        raw = (Path(folder) / t["file"]).read_bytes(); image = looks.load(raw); _, at = ev.places(t, whole.read(raw, prompts["page_parse_markdown"])["text"]); back = {c: k for k, c in at.items()}; w = tuple(t["wrong_cell"]) if t["wrong_cell"] else None
        def shot(c): return f'<img src="data:image/png;base64,{base64.b64encode(looks.crop(image, t["boxes"], looks.BLIND_A, *c)).decode()}">'
        def said(k): return ", ".join(f"{looks.NAMES[x.look]}: {html.escape(x.text or 'unclear')}" for x in r.reads[k])
        for k, c in sorted(at.items(), key=lambda x: x[1]):
            if r.verdicts[k][0] == "paper": real = c == w; false += not real; sheet.append([t["file"], t["labels"][c[0]], t["heads"][c[1] + 1], n(r.decoded.printed[k]), n(r.decoded.expected[k]), "" if real else "<b>our false alarm</b>"])
        for (i, j), (v, score, want) in o[ev.OURS].items():
            if score >= cut and v != t["printed"][i][j]: k = back[i, j]; bad.append((score, ["Accepted a wrong number", t["file"], shot((i, j)), n(t["printed"][i][j]), n(v), said(k)]))
        if w and w in back and r.verdicts[back[w]][0] != "paper": k = back[w]; bad.append((-1, [f"Missed a paper mistake ({r.verdicts[k][0]})", t["file"], shot(w), n(t["printed"][w[0]][w[1]]), n(r.decoded.printed[k]), said(k)]))
    bad = [x for _, x in sorted(bad, key=lambda x: -x[0])]; us = json.loads(Path("results/results.json").read_text())["methods"][ev.OURS]; assert len(sheet) - false == us["paper_found"] and false == us["paper_false"], (len(sheet), false)
    page("errata", "Errata sheet for the 36 test pages", f"Figures that do not add up, as printed. We changed none of them. {len(sheet)} entries, of which {false} is our own false alarm. We missed {us['paper_missed']} more. The pages are drawn by us, with invented names.", ["Page", "Line", "Column", ("d", "For (printed)"), ("d", "Read (adds up)"), ""], sheet, 2)
    page("worst_failures", "Our ten worst failures", f"Numbers we accepted that are wrong, most confident first. There were {us['wrong_count']} on the test pages; these are ten of them.", ["What went wrong", "Page", "The number", ("d", "Printed"), ("d", "We said"), "What Patram read"], bad[:10], 2)


if __name__ == "__main__": main()

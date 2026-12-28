"""Builds the demo's data from scored test pages. In: configs/frozen.yaml + saved Patram answers. Out: app/data/.
Picks pages that show different things, INCLUDING ones we got wrong. Usage: python scripts/build_demo.py"""
import hashlib, json, shutil, sys
from pathlib import Path
sys.path[:0] = [".", "src"]
import cv2
from bench import evaluate as ev
from bench.synthetic_looks import Looker
from shuddhi import pipeline, proof
from shuddhi.looks import BLIND_A, BLIND_B


def page_data(t, image, r, name, title, settings, look):
    f = proof.write(r, hashlib.sha256(image).hexdigest()); p = r.page; h, w = cv2.imdecode(__import__("numpy").frombuffer(image, "uint8"), 0).shape
    for k, c in enumerate(f["cells"]):
        x = p.cells[k]; row = p.rows[x.row]; c["line"] = next((s for s in row if any(a.isalpha() for a in s)), f"line {x.row + 1}")
        c["head"] = next((q[x.col] for q in p.rows if len(q) > x.col and any(a.isalpha() for a in q[x.col]) and not any(a.isdigit() for a in q[x.col])), f"column {x.col + 1}")
    boxes = [t["boxes"][look.row[c.row]][look.col[c.col]] if c.row in look.row and c.col in look.col else None for c in p.cells]; tied = {k for e in p.equations for k, _ in e.terms}
    for k, s in enumerate(f["slips"]):                            # what the rule would say with no margin cutoff, for the slider
        by = {q.look: q.digits for q in r.reads[k]}; s["open"], s["basis"] = pipeline.judge(p.cells[k].digits, [by.get(BLIND_A), by.get(BLIND_B)], r.decoded.printed[k], r.decoded.expected[k], r.decoded.margin[k], r.decoded.flag_margin[k], k in tied, {**settings, "margin_cut": 0})
        for q in ("runner_up", "flag_runner_up"): s.pop(q)
    return dict(name=name, title=title, image=name + ".jpg", width=w, height=h, boxes=boxes, **{k: f[k] for k in ("cells", "equations", "printed", "expected", "slips", "settings", "looks")})


def build(folder="data/s1/test", cache="cache/patram", frozen=ev.FROZEN, out="app/data", want=6):
    f = json.loads(Path(frozen).read_text()); prompts = ev.load_prompts(); rows = [(t, o, r) for t, o, r in ev.collect(folder, cache, f["models"], f["settings"], prompts) if r and r.decoded]; way = json.loads(Path("configs/reader.json").read_text())
    kinds = []
    for t, o, r in rows:
        image = (Path(folder) / t["file"]).read_bytes(); s = [v for v, _ in r.verdicts]; got = o[ev.OURS]
        wrong = sum(v != t["printed"][i][j] and score >= f["cuts"][ev.OURS] for (i, j), (v, score, _) in got.items()); kinds.append((t, r, dict(paper=s.count("paper"), fixed=s.count("repaired"), review=s.count("review") + s.count("abstain"), wrong=wrong, n=len(s))))
    picks, used = [], set()
    def take(title, key, ok):
        q = sorted((x for x in kinds if x[0]["file"] not in used and ok(x[2])), key=key, reverse=True)
        if q: used.add(q[0][0]["file"]); picks.append((title, *q[0]))
    take("Wrong total found", lambda x: (x[2]["paper"], x[2]["fixed"]), lambda c: c["paper"] and not c["wrong"]); take("Misreads repaired", lambda x: x[2]["fixed"], lambda c: c["fixed"] and not c["wrong"]); take("Too hard: sent to a person", lambda x: x[2]["review"] / x[2]["n"], lambda c: c["review"])
    take("Where we fail", lambda x: x[2]["wrong"], lambda c: c["wrong"]); take("Another wrong figure", lambda x: x[2]["paper"], lambda c: c["paper"]); take("A clean page", lambda x: -x[2]["review"], lambda c: not c["wrong"])
    shutil.rmtree(out, ignore_errors=True); Path(out).mkdir(parents=True); pages = []
    from shuddhi.patram import Patram
    near, whole = (Patram(offline=True, cache=cache, settings={**way, "max_tokens": m}) for m in (512, 8192))
    for n, (title, t, r, c) in enumerate(picks[:want]):
        image = (Path(folder) / t["file"]).read_bytes(); look = Looker(t["boxes"], image, whole.read(image, prompts["page_parse_markdown"])["text"], near); name = f"page{n + 1}"
        (Path(out) / f"{name}.jpg").write_bytes(image); pages.append(page_data(t, image, r, name, title, f["settings"], look)); (Path(out) / f"{name}_proof.json").write_text(json.dumps(proof.write(r, hashlib.sha256(image).hexdigest())), encoding="utf-8")
    (Path(out) / "pages.json").write_text(json.dumps(pages), encoding="utf-8"); return [(p["title"], c) for p, (*_, c) in zip(pages, picks)]


if __name__ == "__main__": print(*build(), sep="\n")

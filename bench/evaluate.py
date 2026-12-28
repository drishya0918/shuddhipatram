"""The evaluation. Every method sees the same saved Patram answers.
  python -m bench.evaluate tune    dev pages only: learns the error models, picks every cutoff, writes configs/frozen.yaml
  python -m bench.evaluate live    the same test pages, asking a running Patram server again; writes results/live.json, never results.json
  python -m bench.evaluate test    test pages, with the frozen settings: writes results/results.json and proof files
Right = the number PRINTED on the paper. A method that quietly writes the correct sum over a wrong printed total is wrong."""
import argparse, collections, hashlib, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from bench import phase0
from bench.synthetic_looks import Looker, look_pairs
from shuddhi import equations as eq, looks, pipeline, proof
from shuddhi.errors import learn
from shuddhi.grid import parse_table
from shuddhi.patram import CacheMiss, Patram

TARGET, FROZEN = .01, Path("configs/frozen.yaml")               # each method's cutoff: the most numbers accepted with at most 1% wrong on dev
ONCE, SURE, TOLD, VOTE, FIX, VOTEFIX, OURS = ("Patram once", "Patram once, own confidence", "Patram told to abstain", "3-look vote", "Patram once + totals repair", "3-look vote + totals repair", "Shuddhipatram")
ABLATIONS = {"no extra looks": dict(looks=False), "no blind looks": dict(blind=False), "every mix-up equally likely": dict(flat=True), "paper almost never wrong": dict(lam=14.)}


def places(t, text):
    """{number on Patram's page: (row, column) on the paper}. Uses the known answers, for SCORING only."""
    rows, cols = phase0.pair(t, parse_table(text)); page = eq.find(eq.rows_of(text)); wide = [i for i, r in enumerate(page.rows) if len(r) > 1]
    r, c = {wide[g]: i for i, g in rows.items() if g < len(wide)}, {c: j for j, c in cols.items()}; return page, {k: (r[x.row], c[x.col]) for k, x in enumerate(page.cells) if x.row in r and x.col in c}


def confidence(a, page):
    """Patram's own confidence in each number: the least sure token inside it. None if Patram's token chances were not saved."""
    if not a["logprobs"]: return None
    text, spans = "", []
    for token, lp in a["logprobs"]: spans.append((len(text), len(text) + len(token), lp)); text += token
    at, out = 0, []
    for c in page.cells:
        i = text.find(c.text, at); at = i + len(c.text) if i >= 0 else at
        out.append(min((lp for s, e, lp in spans if e > i and s < at), default=-9.) if i >= 0 else -9.)
    return out


def repair(page, values):
    """Totals repair, the known idea: a cell whose every equation is broken by the same amount gets the value that mends them all."""
    v = list(values); mine = collections.defaultdict(list)
    for e in page.equations:
        for k, c in e.terms: mine[k].append((e, c))
    for _ in range(8):
        for k, es in mine.items():
            new = set()
            for e, c in es:
                rest = [v[q] for q, _ in e.terms if q != k]
                if e.kind != "sum" or None in rest: new.add(None); continue
                s = sum(v[q] * w for q, w in e.terms if q != k); new.add(-s // c if s % c == 0 else None)
            if len(es) > 1 and len(new) == 1 and None not in new and new != {v[k]} and min(new) >= 0: v[k] = new.pop(); break
        else: break
    holds = lambda k: bool(mine[k]) and all(e.off(v) == 0 for e, _ in mine[k]); return v, [holds(k) for k in range(len(v))]


def our_score(r, k, s):
    """0 if the verdict rule would not accept this number at any cutoff, else its safety margin."""
    first, by = r.page.cells[k].digits, {x.look: x.digits for x in r.reads[k]}; tied = any(k == q for e in r.page.equations for q, _ in e.terms); d = r.decoded
    status, basis = pipeline.judge(first, [by.get(looks.BLIND_A), by.get(looks.BLIND_B)], d.printed[k], d.expected[k], d.margin[k], d.flag_margin[k], tied, {**s, "margin_cut": 0})
    return 0. if status in ("review", "abstain") else d.margin[k] if basis == "arithmetic" else s["cap"]


def run_page(t, image, readers, prompts, models, s, ablation=None):
    """{method: {place: (value, score, expected)}} for one page."""
    whole, near = readers; a = whole.read(image, prompts["page_parse_markdown"]); page, at = places(t, a["text"]); first = [c.value for c in page.cells]; look = Looker(t["boxes"], image, a["text"], near); out = {}
    put = lambda name, v, score, want=None: out.__setitem__(name, {at[k]: (v[k], float(score[k]), (want or v)[k]) for k in at if v[k] is not None and v[k] >= 0})
    opt = ablation or {}
    def again(kind, row, col, count): return None if opt.get("looks") is False or (opt.get("blind") is False and kind in looks.BLIND) else look(kind, row, col, count)
    use = {**s, "lam": opt.get("lam", s["lam"])}; r = pipeline.run(a["text"], [learn([])] * 5 if opt.get("flat") else models, use, again)
    if opt.get("blind") is False:                                 # without blind looks a suspected mistake cannot be confirmed; judge it on the flag margin alone
        tied = {k for e in page.equations for k, _ in e.terms}; score = [r.decoded.margin[k] if k in tied and (r.decoded.printed[k] == r.decoded.expected[k] or r.decoded.flag_margin[k] >= s["flag_cut"]) else 0. for k in range(len(first))]
    else: score = [our_score(r, k, use) for k in range(len(first))]
    if r.decoded: put(OURS, r.decoded.printed, score, r.decoded.expected)
    if ablation is not None: return out, r
    n = len(first); put(ONCE, first, [1.] * n); conf = confidence(a, page)
    if conf: put(SURE, first, conf)
    try: q = whole.read(image, prompts["abstain"]); p2, at2 = places(t, q["text"]); out[TOLD] = {at2[k]: (p2.cells[k].value, 1., p2.cells[k].value) for k in at2 if p2.cells[k].value is not None}
    except CacheMiss: pass
    votes = [[v] for v in first]
    for kind in (looks.ROW, looks.COLUMN):
        for x in sorted({c.row if kind == looks.ROW else c.col for c in page.cells}):
            group = [k for k, c in enumerate(page.cells) if (c.row if kind == looks.ROW else c.col) == x and c.row in look.row and c.col in look.col]
            got = look(kind, page.cells[group[0]].row, page.cells[group[0]].col, len(group)) if group else None
            if got:
                for k, x2 in zip(group, looks.numbers_in(got[1], len(group))): d = pipeline.digits(x2, page.cells[k].decimals); votes[k].append(int(d) if d else None)
    best = [collections.Counter(x for x in v if x is not None).most_common(1) for v in votes]; vote = [b[0][0] if b else None for b in best]; agree = [b[0][1] if b else 0 for b in best]; put(VOTE, vote, agree)
    for name, v, extra in ((FIX, first, conf or [0.] * n), (VOTEFIX, vote, agree)): w, ok = repair(page, v); put(name, w, [10. * o + e for o, e in zip(ok, extra)])
    return out, r


def measure(pages, name, cut):
    """pages: [(truth, {method: ...})]. Counts every printed number, also those Patram lost."""
    cells = right = acc = bad = perfect = found = false = silent = planted = 0; per = []
    for t, out in pages:
        got = out.get(name, {}); ok = here = wrong = 0; n = len(t["printed"]) * len(t["printed"][0])
        for (i, j), (v, score, want) in got.items():
            good = v == t["printed"][i][j]; ok += good; take = score >= cut; here += take; wrong += take and not good
            if take and name.startswith(OURS) and want != v: found += [i, j] == t["wrong_cell"]; false += [i, j] != t["wrong_cell"]
            if take and [i, j] == t["wrong_cell"] and v == t["true"][i][j]: silent += 1
        planted += t["wrong_cell"] is not None; cells += n; right += ok; acc += here; bad += wrong; perfect += ok == n; per.append((n, ok, here, wrong))
    d = dict(numbers=cells, right=right / cells, perfect_pages=perfect, pages=len(pages), accepted=acc / cells, wrong_among_accepted=bad / acc if acc else 0., accepted_count=acc, wrong_count=bad, silent_fixes=silent, planted=planted, cut=cut)
    if name.startswith(OURS): d.update(paper_found=found, paper_missed=planted - found, paper_false=false)
    return d, per


def curve(pages, name):
    s = sorted({x[1] for _, o in pages for x in o.get(name, {}).values()} - {0.}, reverse=True); s = s if len(s) <= 60 else [s[int(i)] for i in np.linspace(0, len(s) - 1, 60)]
    return [[c, m["accepted"], m["wrong_among_accepted"]] for c in s for m in [measure(pages, name, c)[0]]]


def choose(pages, name):
    """The cutoff that accepts most on dev with at most 1% wrong. If none does, the cutoff with the fewest wrong."""
    c = curve(pages, name); ok = [x for x in c if x[2] <= TARGET]; return (max(ok, key=lambda x: x[1]) if ok else min(c, key=lambda x: (x[2], -x[1])))[0] if c else 1e9


def bootstrap(a, b, rounds=2000):
    """95% range of (ours - theirs) for share right, share accepted and share wrong, resampling whole pages."""
    a, b, rng = np.array(a, float), np.array(b, float), np.random.default_rng(0); f = lambda x: np.array([x[1] / x[0], x[2] / x[0], x[3] / max(x[2], 1)])
    d = np.array([f(a[i].sum(0)) - f(b[i].sum(0)) for i in rng.integers(0, len(a), (rounds, len(a)))]); return {k: [float(q) for q in np.percentile(d[:, j], [2.5, 97.5])] for j, k in enumerate(("right", "accepted", "wrong_among_accepted"))}


def readers_for(cache, url=None):
    """Whole-page and crop reader: saved answers, or (with a url) a running Patram server, whose answers are kept apart from ours."""
    if url: return [Patram(url, cache=cache, max_tokens=m) for m in (8192, 512)]
    way = json.loads(Path("configs/reader.json").read_text()); return [Patram(offline=True, cache=cache, settings={**way, "max_tokens": m}) for m in (8192, 512)]


def collect(folder, cache, models, s, prompts, ablation=None, url=None):
    readers = readers_for(cache, url); T = json.loads((Path(folder) / "truth.json").read_text())
    def one(t):
        try: return t, *run_page(t, (Path(folder) / t["file"]).read_bytes(), readers, prompts, models, s, ablation)
        except CacheMiss: return t, {}, None
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as ex: return list(ex.map(one, T))


def load_prompts():
    sys.path[:0] = ["scripts"]; import pack_loop
    return {**json.loads(Path("configs/prompts.json").read_text(encoding="utf-8")), "abstain": pack_loop.ABSTAIN}


def tune(folder="data/s1/dev", cache="cache/patram", out=FROZEN):
    prompts, s = load_prompts(), json.loads(Path("configs/settings.json").read_text()); way = json.loads(Path("configs/reader.json").read_text()); near = Patram(offline=True, cache=cache, settings={**way, "max_tokens": 512}); whole = Patram(offline=True, cache=cache, settings=way)
    T = json.loads((Path(folder) / "truth.json").read_text()); pairs = {k: [] for k in range(5)}; read = 0
    for t in T:
        raw = (Path(folder) / t["file"]).read_bytes()
        try: text = whole.read(raw, prompts["page_parse_markdown"])["text"]
        except CacheMiss: continue
        read += 1; pairs[0] += [(str(t["printed"][i][j]), d) for i, r in enumerate(phase0.align(t, parse_table(text))) for j, (k, d) in enumerate(r) if k == "number"]
        for k, q in look_pairs(t, raw, near).items(): pairs[k] += q
    models = [learn(pairs[k]) for k in range(5)]; rows = collect(folder, cache, models, s, prompts); pages = [(t, o) for t, o, _ in rows if o]; cuts = {n: choose(pages, n) for n in (ONCE, SURE, VOTE, FIX, VOTEFIX, OURS)}; cuts[TOLD] = 1.     # it says itself when to abstain, so there is no cutoff to choose
    stats = {looks.NAMES[k]: dict(read=len(q), right=sum(a == b for a, b in q) / len(q) if q else None, blank=sum(b is None for _, b in q)) for k, q in pairs.items()}
    frozen = dict(note="Chosen on dev pages only. JSON is valid YAML.", dev_pages=read, settings={**s, "margin_cut": max(cuts[OURS], .01)}, cuts=cuts, models=models, looks_on_dev=stats, dev={n: measure(pages, n, cuts[n])[0] for n in cuts}); Path(out).write_text(json.dumps(frozen, indent=1)); return frozen


def test(folder="data/s1/test", cache="cache/patram", frozen=FROZEN, out="results/results.json", proofs="results/proofs", url=None):
    raw = Path(frozen).read_text(); f = json.loads(raw); prompts = load_prompts(); rows = collect(folder, cache, f["models"], f["settings"], prompts, url=url); pages = [(t, o) for t, o, _ in rows if o]; methods, per = {}, {}
    for n, c in f["cuts"].items(): methods[n], per[n] = measure(pages, n, c); methods[n]["curve"] = curve(pages, n)
    extra = {}
    for n, a in ABLATIONS.items(): q = [(t, o) for t, o, _ in collect(folder, cache, f["models"], f["settings"], prompts, a, url) if o]; extra[n] = measure(q, OURS, f["cuts"][OURS])[0]
    if proofs:
        Path(proofs).mkdir(parents=True, exist_ok=True)
        for t, _, r in rows:
            if r: (Path(proofs) / (Path(t["file"]).stem + ".json")).write_text(json.dumps(proof.write(r, hashlib.sha256((Path(folder) / t["file"]).read_bytes()).hexdigest())), encoding="utf-8")
    base = [n for n in (SURE, VOTE, FIX, VOTEFIX) if n in methods and methods[n]["accepted_count"]]; best = max(base, key=lambda n: methods[n]["right"]) if base else ONCE
    res = dict(precision=f"live server {url}" if url else "fp16 on 2x T4 (Patram's own format is bf16)", pages_read=len(pages), pages_in_set=len(rows), frozen_sha256=hashlib.sha256(raw.encode()).hexdigest(), methods=methods, best_baseline=best, versus_best=bootstrap(per[OURS], per[best]), ablations=extra, looks_per_page=float(np.mean([r.asked for *_, r in rows if r])) if rows else None)
    Path(out).parent.mkdir(parents=True, exist_ok=True); Path(out).write_text(json.dumps(res, indent=1)); return res


def show(m):
    print(f"{'method':32s} right   perfect  accepted  wrong among accepted  silent fixes")
    for n, x in m.items(): print(f"{n:32s} {x['right']:.3f}   {x['perfect_pages']:2d}/{x['pages']}    {x['accepted']:.3f}     {x['wrong_among_accepted']:.4f} ({x['wrong_count']}/{x['accepted_count']})     {x['silent_fixes']} of {x['planted']}" + (f"   paper: found {x['paper_found']}, missed {x['paper_missed']}, false {x['paper_false']}" if "paper_found" in x else ""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("do", choices=["tune", "test", "live"]); ap.add_argument("--url", default=os.environ.get("PATRAM_URL", "http://localhost:8000")); o = ap.parse_args()
    if o.do == "tune": f = tune(); print("DEV pages read:", f["dev_pages"], json.dumps(f["looks_on_dev"])); show(f["dev"]); print("cutoffs", f["cuts"])
    else: r = test(cache="cache/live", out="results/live.json", proofs=None, url=o.url) if o.do == "live" else test(); print("TEST pages:", r["pages_read"], "of", r["pages_in_set"]); show(r["methods"]); print("without one part of Shuddhipatram:"); show(r["ablations"]); print("best baseline:", r["best_baseline"], r["versus_best"])

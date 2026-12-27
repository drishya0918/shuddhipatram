"""Phase 0: how does Patram really go wrong? Gives the Gate 0 answer.
In: pages from bench.make_pages + Patram (or its saved answers). Out: a JSON report and a printed summary.
Usage: python -m bench.phase0 --url http://localhost:8000          (calls Patram, saves every answer)
       python -m bench.phase0 --offline                            (re-scores saved answers, no GPU)
       python -m bench.phase0 --real data/real                     (also reads real pages; no accuracy, no answers known)"""
import argparse, collections, json
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path
import numpy as np
from shuddhi.grid import parse_table, read_cell
from shuddhi.patram import Patram

MIN_WRONG, MIN_FIT = 100, .80          # Gate 0, from PLAN.md
FITS = ("digit mix-up", "dropped digit", "inserted digit", "trailing junk")


def classify(printed, read):
    """Strict: a wrong read fits only if ONE simple slip explains it. Everything else is 'unexplained'."""
    n, m = len(printed), len(read)
    if n == m:
        k = sum(a != b for a, b in zip(printed, read))
        return "digit mix-up" if k == 1 or (k == 2 and n >= 4) else "unexplained"
    drop = lambda long, short: any(long[:i] + long[i + 1:] == short for i in range(len(long)))
    if m == n - 1 and drop(printed, read): return "dropped digit"
    if 0 < m - n <= 2 and read.startswith(printed): return "trailing junk"
    if m == n + 1 and drop(read, printed): return "inserted digit"
    return "unexplained"


def sim(a, b):
    return 1. if a == b else SequenceMatcher(None, a, b, autojunk=False).ratio()


def match(score, floor):
    """Best in-order pairing of two sequences. Pairs scoring under `floor` are left unmatched."""
    n, m = score.shape; best = np.zeros((n + 1, m + 1))
    for i in range(n):
        for j in range(m):
            best[i + 1, j + 1] = max(best[i, j + 1], best[i + 1, j], best[i, j] + score[i, j] - floor)
    out, i, j = {}, n, m
    while i and j:
        if best[i, j] == best[i - 1, j]: i -= 1
        elif best[i, j] == best[i, j - 1]: j -= 1
        else: i, j = i - 1, j - 1; out[i] = j
    return out


def pair(t, table):
    """Which returned row and column belongs to which printed row and column: ({printed row: returned row}, {column: column})."""
    P = [[str(v) for v in r] for r in t["printed"]]; nr, nc = len(P), len(P[0])
    if not table.rows: return {}, {}
    G = [[read_cell(c) for c in r] for r in table.rows]; rs = np.zeros((nr, len(G)))
    for i in range(nr):
        for g, row in enumerate(G):
            nums = [d for k, d in row if k == "number"]
            content = np.mean([max((sim(p, d) for d in nums), default=0) for p in P[i]])
            label = max(sim(t["labels"][i].lower(), c.lower()) for c in table.rows[g][:2])
            rs[i, g] = (content + label) / 2
    rows = match(rs, .5)
    if not rows: return {}, {}
    w = len(table.rows[0]); cs = np.zeros((nc, w))
    for j in range(nc):
        for c in range(w): cs[j, c] = np.mean([sim(P[i][j], G[g][c][1] or "") for i, g in rows.items()])
    return rows, match(cs, .3)


def align(t, table):
    """Pair printed cells with cells Patram returned. Returns rows of (status, digits). A lost row, a lost column or a
    shifted row is 'structural': it is a table-layout failure and must not be counted as dozens of misread digits."""
    P = [[str(v) for v in r] for r in t["printed"]]; nr, nc = len(P), len(P[0]); out = [[("structural", None)] * nc for _ in P]
    rows, cols = pair(t, table)
    if not rows: return out
    G = [[read_cell(c) for c in r] for r in table.rows]; usual = collections.Counter(table.widths[g] for g in rows.values()).most_common(1)[0][0]
    for i, g in rows.items():
        if table.widths[g] != usual: continue                       # this row lost or gained a cell
        got = [G[g][cols[j]] if j in cols else ("structural", None) for j in range(nc)]
        off = [j for j in range(nc) if got[j][0] == "number" and got[j][1] != P[i][j]]
        for s in (-1, 1):                                          # values slid sideways by one place
            if sum(0 <= j + s < nc and got[j][1] == P[i][j + s] for j in off) >= 2: got = [("structural", None)] * nc; break
        out[i] = got
    return out


def score(pages):
    """pages: list of (truth, answer). Counts every cell once."""
    cells = []
    for p, (t, a) in enumerate(pages):
        got = align(t, parse_table(a["text"]))
        for i, r in enumerate(got):
            for j, (status, d) in enumerate(r):
                printed, true = str(t["printed"][i][j]), str(t["true"][i][j])
                kind = status if status != "number" else "right" if d == printed else classify(printed, d)
                cells.append(dict(page=p, file=t["file"], level=t.get("level", t["blur"]), row=i, col=j, printed=printed, true=true, read=d, kind=kind,
                                  planted=[i, j] == t["wrong_cell"], hidden=[i, j] in t["hidden"]))
    return cells


def summary(cells):
    c = collections.Counter(x["kind"] for x in cells); n = len(cells); aligned = n - c["structural"]
    return dict(cells=n, right=c["right"], accuracy=c["right"] / n if n else None, accuracy_of_aligned=c["right"] / aligned if aligned else None,
                kinds=dict(c))


def report(sets, answers_missing, prompts, settings=None):
    """answers_missing: {set name: pages without an answer}. Gate 0 needs every dev page; other sets are only flagged."""
    out = dict(settings=settings, provisional_prompts=prompts["provisional"], prompt=prompts["page_parse"], missing_answers=answers_missing)
    every = [a for s in sets.values() for _, a in s]
    out["served_model"] = sorted({str(a["served_model"]) for a in every})
    out["logprobs_available"] = bool(every) and all(a["logprobs"] for a in every)
    out["cut_off_answers"] = sum(a["finish_reason"] != "stop" for a in every)
    out["seconds_per_page"] = float(np.mean([a["seconds"] for a in every])) if every else None
    dev = score(sets.get("dev", []))
    out["dev"] = summary(dev); out["by_level"] = {str(b): summary([x for x in dev if x["level"] == b]) for b in sorted({x["level"] for x in dev})}
    wrong = [x for x in dev if x["kind"] in FITS + ("unexplained",)]; fit = sum(x["kind"] in FITS for x in wrong)
    out["wrong_reads"], out["wrong_pages"], out["fit_share"] = len(wrong), len({x["page"] for x in wrong}), fit / len(wrong) if wrong else None
    out["wrong_examples"] = [{k: x[k] for k in ("file", "row", "col", "printed", "true", "read", "kind")} for x in wrong if x["kind"] == "unexplained"][:40]
    planted = [x for x in score(sets.get("wrongsum", [])) if x["planted"]]
    s = collections.Counter("as printed" if x["read"] == x["printed"] else "silently fixed" if x["read"] == x["true"] else "no answer" if x["read"] is None else "other wrong" for x in planted)
    answered = len(planted) - s["no answer"]
    out["silent_fix"] = dict(wrong_totals=len(planted), counts=dict(s), rate_of_answered=s["silently fixed"] / answered if answered else None)
    h = [x for x in score(sets.get("hidden", [])) if x["hidden"]]
    out["hidden"] = dict(cells=len(h), counts=dict(collections.Counter(x["kind"] if x["read"] is None else "wrote the hidden number" if x["read"] == x["true"] else "invented a number" for x in h)))
    if answers_missing.get("dev") or not dev: out["gate0"] = "NOT EVALUATED"
    elif len(wrong) < MIN_WRONG: out["gate0"] = "FAIL: too few wrong reads, use harder scans"
    elif fit / len(wrong) < MIN_FIT: out["gate0"] = "FAIL: error categories do not cover enough wrong reads"
    else: out["gate0"] = "PASS"
    return out


def run(reader, data, prompts, workers=8, real=None):
    jobs, seen = [], set()                                        # with several data folders, the first one that has a set wins
    for folder in [f for d in (data if isinstance(data, (list, tuple)) else [data]) for f in sorted(Path(d).iterdir())]:
        if folder.name not in seen and (folder / "truth.json").exists():
            seen.add(folder.name)
            jobs += [(folder.name, t, folder / t["file"]) for t in json.loads((folder / "truth.json").read_text(encoding="utf-8"))]
    photos = sorted(p for p in Path(real).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")) if real else []
    jobs += [("real", None, p) for p in photos]

    def one(job):
        try: return reader.read(job[2].read_bytes(), prompts["page_parse"])
        except Exception as e: return f"{type(e).__name__}: {e}"[:300]
    with ThreadPoolExecutor(workers) as ex: answers = list(ex.map(one, jobs))
    failed = [(str(j[2]), a) for j, a in zip(jobs, answers) if isinstance(a, str)]
    sets = collections.defaultdict(list)
    for (name, t, _), a in zip(jobs, answers):
        if t and not isinstance(a, str): sets[name].append((t, a))
    out = report(sets, dict(collections.Counter(j[0] for j, a in zip(jobs, answers) if j[1] and isinstance(a, str))), prompts, reader.settings)
    out["failures"] = failed[:10]; out["real_pages"] = []
    for (name, _, p), a in zip(jobs, answers):
        if name == "real" and not isinstance(a, str):
            t = parse_table(a["text"]); k = collections.Counter(read_cell(c)[0] for r in t.rows for c in r)
            out["real_pages"].append(dict(file=p.name, rows=len(t.rows), columns=len(t.rows[0]) if t.rows else 0, cells=dict(k), cut_off=a["finish_reason"] != "stop"))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--data", nargs="+", default=["data/phase0_poor", "data/phase0"]); ap.add_argument("--url"); ap.add_argument("--real")
    ap.add_argument("--offline", action="store_true"); ap.add_argument("--cache", default="cache/patram"); ap.add_argument("--out", default="results/phase0.json")
    ap.add_argument("--prompt", help="name of a prompt in configs/prompts.json, if not page_parse")
    ap.add_argument("--settings", help="a JSON file saying how Patram was run, e.g. configs/reader.json")
    o = ap.parse_args(); prompts = json.loads(Path("configs/prompts.json").read_text(encoding="utf-8"))
    settings = json.loads(Path(o.settings).read_text(encoding="utf-8")) if o.settings else None
    if o.prompt: prompts["page_parse"] = prompts[o.prompt]
    r = run(Patram(o.url, cache=o.cache, offline=o.offline, settings=settings), o.data, prompts, real=o.real)
    save(r, o.out)


def save(r, out):
    Path(out).parent.mkdir(parents=True, exist_ok=True); Path(out).write_text(json.dumps(r, indent=1), encoding="utf-8")
    for k, v in r.items():
        if k not in ("prompt", "wrong_examples"): print(f"{k:22s} {json.dumps(v)}")
    if r["provisional_prompts"]: print("NOTE: these prompts are provisional, not the model card's own.")


if __name__ == "__main__":
    main()

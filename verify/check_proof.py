"""Checks a proof file without trusting the program that wrote it. Standard library only; uses nothing from src/.
It re-derives the digits, re-adds every equation, re-prices the answer and every runner-up, and re-applies the verdict rule.
It CANNOT show that no better explanation exists: for that, run the decoder again.
Usage: python verify/check_proof.py proof.json [more.json ...] [--cache cache/patram]"""
import hashlib, json, math, re, sys
from pathlib import Path

EPS = 2e-3


def digits(text, decimals):
    m = re.match(r"^\(?\s*(?:₹|rs\.?|inr)?\s*[-–−(]?\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*)(?:\.(\d{1,2}))?\s*(?:/-)?\s*\)?$", (text or "").strip(), re.I)
    if not m or (m[2] and not decimals): return None
    return m[1].replace(",", "") + ((m[2] or "").ljust(2, "0") if decimals else "")


def read_price(model, r, value):
    """-log chance of reading r when `value` is printed: right length, one dropped, one inserted, junk, one or two trailing extras."""
    mix, (ok, drop, add, junk, t1, t2) = model[:100], [-math.log(x) for x in model[100:]]; b = str(value); n, m, ten = len(b), len(r), math.log(10)
    pair = lambda x, y: sum(-math.log(mix[int(p) * 10 + int(q)]) for p, q in zip(x, y)); ways = [junk + ten * m]
    if n == m: ways.append(ok + pair(b, r))
    if n == m + 1: ways += [drop + math.log(n) + pair(b[:i] + b[i + 1:], r) for i in range(n)]
    if n == m - 1: ways += [add + math.log(m) + ten + pair(b, r[:i] + r[i + 1:]) for i in range(m)] + [t1 + ten + pair(b, r[:-1])]
    if n == m - 2: ways.append(t2 + 2 * ten + pair(b, r[:-2]))
    return min(ways)


def verdict(first, blind, slip, tied, words, s):
    a, b = blind; agree = a is not None and a == b; p, t = slip["printed"], slip["expected"]; nothing = first is None and a is None and b is None
    if not tied: return ("abstain", "none") if nothing else ("accept", "looks agree") if agree and first is not None and int(first) == int(a) else ("review", "none")
    if words and p != t: return "review", "none"
    if p < 0: return "abstain", "none"
    if agree and int(a) != p: return "review", "none"
    if p != t: return ("paper", "arithmetic") if agree and slip["margin"] >= s["margin_cut"] and slip["flag_margin"] >= s["flag_cut"] else ("review", "none")
    if slip["margin"] >= s["margin_cut"]: return ("accept" if first is not None and int(first) == p else "repaired"), "arithmetic"
    return ("abstain" if nothing else "review"), "none"


def check(f, cache=None):
    """Returns a list of problems. An empty list means every slip passed."""
    bad = []; cells, eqs, s = f["cells"], f["equations"], f["settings"]; n = len(cells); say = bad.append
    for i, m in enumerate(f["models"]):
        if len(m) != 106 or min(m) <= 0 or any(abs(sum(m[a * 10:a * 10 + 10]) - 1) > 1e-6 for a in range(10)) or max(m) > 1: say(f"error model {i} is not a set of chances")
    for k, c in enumerate(cells):
        for r in c["reads"]:
            if not c["words"] and r["digits"] != digits(r["text"], c["decimals"]) and not (r["digits"] and c["decimals"] and r["digits"] == digits(r["text"], 0)): say(f"number {k}: '{r['text']}' was not read as {r['digits']}")
            if cache and r["answer"] != "page":
                a = json.loads((Path(cache) / r["answer"][:2] / (r["answer"] + ".json")).read_text(encoding="utf-8")); again = hashlib.sha256(json.dumps([a["image_sha256"], a["prompt"], a["settings"]], sort_keys=True).encode()).hexdigest()
                if again != r["answer"] or (r["text"] and r["text"] not in re.sub(r"<[^>]*>", " ", a["text"])): say(f"number {k}: Patram's saved answer does not contain '{r['text']}'")
    if bad: return bad

    def adds_up(e, t):
        v = [t[k] for k, _ in e["terms"]]; x = sum(a * c for a, (_, c) in zip(v, e["terms"])) if e["kind"] == "sum" else v[0] * v[1] - e["scale"] * v[2]
        return abs(x) <= e["tolerance"]

    def price(p, t):
        total = 0.
        for k, c in enumerate(cells):
            r = [q for q in c["reads"] if q["digits"]]
            if r and p[k] >= 0: total += (1 + s["rho"] * (len(r) - 1)) / len(r) * sum(read_price(f["models"][q["look"]], q["digits"], p[k]) for q in r)
            total += s["lam"] * (p[k] != t[k])
        return total
    P, T = f["printed"], f["expected"]; tied = {k for e in eqs for k, _ in e["terms"]}
    for i, e in enumerate(eqs):
        if not adds_up(e, T): say(f"equation {i} does not hold for the expected numbers")
    cost = price(P, T)
    if abs(cost - f["cost"]) > EPS: say(f"the answer costs {cost:.4f}, not {f['cost']}")
    if sorted(x["cell"] for x in f["slips"]) != list(range(n)): say("there is not exactly one slip per number")
    for x in f["slips"]:
        k = x["cell"]; c = cells[k]; name = f"slip {k}: "
        if (x["printed"], x["expected"]) != (P[k], T[k]): say(name + "does not match the page answer")
        if x["equations"] != [i for i, e in enumerate(eqs) if k in [q for q, _ in e["terms"]]]: say(name + "lists the wrong equations")
        if not f["proven"] and (x["margin"] or x["flag_margin"]): say(name + "claims safety on a page whose answer is not proven")
        for margin, up, same, top in ((x["margin"], x["runner_up"], False, s["cap"]), (x["flag_margin"], x["flag_runner_up"], True, min(4, s["cap"]))):
            if not 0 <= margin <= top: say(name + "has an impossible margin")
            if up is None:
                if 0 < margin < top and f["margins_exact"]: say(name + "gives a margin but shows no runner-up")
                continue
            p, t = P[:], T[:]
            for j, (a, b) in up.items(): p[int(j)], t[int(j)] = a, b
            if (p[k] != t[k]) if same else (p[k] == P[k]): say(name + "has a runner-up that is not a rival")
            if not all(adds_up(e, t) for e in eqs): say(name + "has a runner-up that does not add up")
            gap = price(p, t) - cost
            if margin > gap + EPS or (f["margins_exact"] and margin < top and abs(margin - gap) > EPS): say(name + f"margin is {margin}, but the runner-up is {gap:.4f} away")
        by = {r["look"]: r["digits"] for r in c["reads"]}
        if (x["status"], x["basis"]) != verdict(by.get(0), (by.get(3), by.get(4)), x, k in tied, c["words"], s): say(name + f"'{x['status']}' does not follow from the evidence")
    return bad


if __name__ == "__main__":
    args = sys.argv[1:]; cache = args.pop(args.index("--cache") + 1) if "--cache" in args else None; files = [a for a in args if a != "--cache"]; failed = 0
    for name in files:
        problems = check(json.loads(Path(name).read_text(encoding="utf-8")), cache); failed += bool(problems); print("FAIL" if problems else "pass", name, *problems[:5], sep="\n   " if problems else " ")
    print(f"{len(files) - failed} of {len(files)} proof files pass"); sys.exit(bool(failed) or not files)

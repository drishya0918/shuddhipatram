"""Phase 3 exit test: of the equations the finder proposes, how many are real? (Goal: at least 95%.) And how many does it miss?
The readings are printed values with made-up slips, not Patram's. Usage: python -m bench.equation_test"""
import argparse, json, random, sys
from pathlib import Path
from bench.make_bills import bill, reprint
from bench.make_pages import A, B, change_digit, indian
from shuddhi.equations import find


def slip(rng, v):
    s = str(v); u = rng.random()
    if u < .7: return change_digit(rng, v)
    if u < .85 and len(s) > 2: i = rng.randrange(1, len(s)); return int(s[:i] + s[i + 1:])
    i = rng.randrange(1, len(s) + 1); return int(s[:i] + str(rng.randrange(10)) + s[i:])


def plain(rng):
    R, C = rng.randint(6, 14), rng.randint(3, 6); top = [rng.choice([300, 3000, 20000]) for _ in range(C)]; g = [[rng.randint(t // 10, t) for t in top] for _ in range(R)]
    g = [r + [sum(r)] for r in g]; g.append([sum(c) for c in zip(*g)]); heads = ["Village"] + rng.sample(["Males", "Females", "Wheat", "Rice", "Cotton", "Cattle", "Wells"], C) + ["Total"]
    rows = [heads] + [[a + b] + [indian(v) for v in r] for (a, b), r in zip(rng.sample([(a, b) for a in A for b in B], R), g)] + [["Total"] + [indian(v) for v in g[-1]]]; rows[R + 1:] = [["Total"] + [indian(v) for v in g[-1]]]
    E = [([(i, c) for c in range(1, C + 1)], (i, C + 1)) for i in range(1, R + 2)] + [([(i, c) for i in range(1, R + 1)], (R + 1, c)) for c in range(1, C + 2)]
    return rows, {(i + 1, c + 1): v for i, r in enumerate(g) for c, v in enumerate(r)}, E


def census(rng):
    """Tahsil blocks with subtotals; Persons = Males + Females for two groups; and an Area and Houses column that belong to no row sum."""
    rows, T, E, subs = [["Village", "Houses", "Persons", "Males", "Females", "Literate Persons", "Literate Males", "Literate Females"]], {}, [], []; w = 8
    def put(name, v): rows.append([name] + [indian(x) for x in v]); i = len(rows) - 1; T.update({(i, c + 1): x for c, x in enumerate(v)}); E.append(([(i, 3), (i, 4)], (i, 2))); E.append(([(i, 6), (i, 7)], (i, 5))); return i
    for b in range(rng.randint(2, 3)):
        first = len(rows)
        for _ in range(rng.randint(3, 6)): m, f, lm, lf = rng.randint(80, 2500), rng.randint(80, 2500), rng.randint(20, 900), rng.randint(10, 600); put(rng.choice(A) + rng.choice(B), [rng.randint(20, 900), m + f, m, f, lm + lf, lm, lf])
        block = range(first, len(rows)); i = put(f"Total Tahsil {b + 1}", [sum(T[k, c] for k in block) for c in range(1, w)]); subs.append(i); E += [([(k, c) for k in block], (i, c)) for c in range(1, w)]
    i = put("District Total", [sum(T[k, c] for k in subs) for c in range(1, w)]); E += [([(k, c) for k in subs], (i, c)) for c in range(1, w)]
    return rows, T, E


def bills(rng): return bill(rng)


def score(maker, n, noise, seed):
    rng = random.Random(seed); proposed = real = wanted = got = 0; bad = []
    for page_no in range(n):
        rows, T, E = maker(rng); rows = [list(r) for r in rows]
        if rng.random() < .4: k = rng.choice([k for k in T if len(rows[k[0]]) > 1]); rows[k[0]][k[1]] = reprint(rows[k[0]][k[1]], T[k], change_digit(rng, T[k])) if maker is bills else indian(change_digit(rng, T[k]))
        for k in T:
            if len(rows[k[0]]) > 1 and rng.random() < noise: v = slip(rng, T[k]); rows[k[0]][k[1]] = "[illegible]" if rng.random() < .1 else reprint(rows[k[0]][k[1]], T[k], v) if maker is bills else indian(v)
        p = find(rows); place = [(c.row, c.col) for c in p.cells]; truth = {frozenset(tuple(x[:2]) for x in e[1]) if maker is bills else frozenset(e[0] + [e[1]]) for e in E}; seen = set()
        for e in p.equations:
            where = frozenset(place[k] for k, _ in e.terms); ok = all(x in T for x in where) and e.off([T.get(x) for x in place]) == 0; proposed += 1; real += ok; seen.add(where)
            if not ok: bad.append((page_no, e.source, [p.cells[k].text for k, _ in e.terms][:5]))
        wanted += len(truth); got += len(truth & seen)
    return dict(pages=n, noise=noise, proposed=proposed, real=real, precision=real / proposed if proposed else None, wanted=wanted, found=got, recall=got / wanted), bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--pages", type=int, default=100); o = ap.parse_args(); P = R = 0
    for name, maker in (("plain tables", plain), ("census tables", census), ("bills", bills)):
        for noise in (0, .03, .1):
            s, bad = score(maker, o.pages, noise, 77); P += s["proposed"]; R += s["real"]; print(f"{name:14s} misread {noise:4.0%}  proposed {s['proposed']:5d}  real {s['precision']:.4f}  found {s['recall']:.4f} of {s['wanted']}")
            for b in bad[:2]: print("      not real:", b)
    print(f"all together: {R / P:.4f} of proposed equations are real"); sys.exit(R / P < .95)

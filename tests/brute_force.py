"""A slow, separate solver for tiny documents: tries every possible set of true values. Shares no code with the decoder.
Used only to check cpp/decoder.cpp. Usage: python -m tests.brute_force 500 [first seed]"""
import itertools, math, random, sys
import numpy as np
from shuddhi.decoder import decode, percent, product, same, total


def read_cost(look, r, b):
    """-log P(read r | printed b), written from the description of the error model."""
    M, (ok, drop, add, junk, t1, t2) = look; L = lambda p: -math.log(p); n, m = len(b), len(r)
    subs = lambda x, y: sum(L(M[int(p)][int(q)]) for p, q in zip(x, y)); ways = [L(junk) + m * math.log(10)]
    if n == m: ways.append(L(ok) + subs(b, r))
    if n == m + 1: ways += [L(drop) + math.log(n) + subs(b[:i] + b[i + 1:], r) for i in range(n)]
    if n == m - 1: ways += [L(add) + math.log(m) + math.log(10) + subs(b, r[:i] + r[i + 1:]) for i in range(m)] + [L(t1) + math.log(10) + subs(b, r[:-1])]
    if n == m - 2: ways.append(L(t2) + 2 * math.log(10) + subs(b, r[:-2]))
    return min(ways)


def look(rng):
    M = []
    for d in range(10):
        r = [rng.uniform(.002, .03) for _ in range(10)]; r[rng.randrange(10)] += rng.uniform(0, .25); r[d] = rng.uniform(.6, 2); s = sum(r); M.append([x / s for x in r])
    e = [rng.uniform(.6, .95)] + [rng.uniform(.005, .08) for _ in range(5)]; return M, [x / sum(e) for x in e]


def case(seed):
    """A tiny document: every allowed set of true values (rows of T), its equations, and noisy reads of a printed copy."""
    rng = random.Random(seed); kind = seed % 4; top = rng.choice([12, 20, 30]) if kind != 3 else rng.choice([60, 99])
    grid = lambda n: np.array([x for x in itertools.product(range(top + 1), repeat=n - 1) if sum(x) <= top]); more = lambda g: np.concatenate([np.c_[g[g.sum(1) + v <= top], np.full((g.sum(1) + v <= top).sum(), v)] for v in range(top + 1)])
    if kind == 0:                                              # 2 x 2 table with row totals, column totals, grand total
        g = more(grid(4)); a, b, c, d = g.T; T = np.c_[a, b, a + b, c, d, c + d, a + c, b + d, a + b + c + d]
        E = [total([0, 1], 2), total([3, 4], 5), total([6, 7], 8), total([0, 3], 6), total([1, 4], 7), total([2, 5], 8)]
    elif kind == 1:                                            # bill: 2 lines, subtotal, 9% + 9% tax, grand total, total in words
        q, r, u, v = rng.randint(1, 9), rng.randint(1, 30), rng.randint(1, 9), rng.randint(1, 30); sub = q * r + u * v; tax = (9 * sub + 50) // 100
        T = np.array([[q, r, q * r, u, v, u * v, sub, tax, tax, sub + 2 * tax, sub + 2 * tax]]); top = sub + 2 * tax + 20
        E = [product(0, 1, 2), product(3, 4, 5), total([2, 5], 6), percent(7, 6, 9), percent(8, 6, 9), total([6, 7, 8], 9), same(9, 10)]
    elif kind == 2:                                            # Persons = Males + Females; Total = Rural + Urban, in a column of five
        g = more(grid(4)); a, b, c, d = g.T; T = np.c_[a, b, a + b, c, d, c + d, a + b + c + d, a + b + c + d]; E = [total([0, 1], 2), total([3, 4], 5), total([2, 5], 6), same(6, 7)]
    else:                                                      # totals that share cells at random, values up to 99
        g = more(grid(3)); W = [rng.sample(range(3), 2) for _ in range(3)]; T = np.c_[g, *[g[:, w].sum(1) for w in W], g.sum(1)]
        E = [total(w, 3 + i) for i, w in enumerate(W)] + [total(range(3), 6)]
    true = T[rng.randrange(len(T))]; printed = [int(x) for x in true]
    if kind == 1: T = None                                     # bill_rows lists every bill instead
    for k in range(len(printed)):
        if rng.random() < .08: printed[k] = max(0, min(top, printed[k] + rng.choice([-10, -1, 1, 2, 10])))
    looks, cells = [look(rng) for _ in range(2)], []
    for p in printed:
        c = []
        for v in range(rng.choice([1, 1, 2, 3])):
            s = list(str(p)); u = rng.random()
            if u < .2: i = rng.randrange(len(s)); s[i] = str(rng.randrange(10))
            elif u < .25 and len(s) > 1: s.pop(rng.randrange(len(s)))
            elif u < .30: s.insert(rng.randrange(len(s) + 1), str(rng.randrange(10)))
            elif u < .36: s = []
            c.append((v % 2, "".join(s)))
        cells.append(c)
    return dict(seed=seed, kind=kind, T=T, top=top, looks=looks, cells=cells, equations=E, lam=rng.choice([3., 5., 9.]), rho=.3)


def bill_rows(top):
    """Every bill whose numbers all fit in 0..top, zero quantities included."""
    amount = {}
    for q in range(top + 1):
        for r in range(top + 1):
            if q * r <= top: amount.setdefault(q * r, []).append((q, r))
    return amount


def solve(c, cap=15.):
    """Best cost, and the margin of every cell for the printed value the decoder chose (added later through `ban`)."""
    top, lam = c["top"], c["lam"]; C = []
    for reads in c["cells"]:
        good = [(k, s) for k, s in reads if s]; w = (1 + c["rho"] * (len(good) - 1)) / len(good) if good else 0
        C.append(np.array([w * sum(read_cost(c["looks"][k], s, str(v)) for k, s in good) for v in range(top + 1)], float))
    g = [np.minimum(x, lam + x.min()) for x in C]

    def ban(k, f):
        o = C[k].copy(); o[f] = np.inf; return np.minimum(o, lam + o.min())
    if c["T"] is not None: T = c["T"]; best = lambda g: sum(g[k][T[:, k]] for k in range(T.shape[1])).min()
    else:
        amount = bill_rows(top)

        def best(g):                                           # the bill splits into parts, so all bills can be covered exactly
            line = [np.full(top + 1, np.inf), np.full(top + 1, np.inf)]
            for a, ways in amount.items():
                for i, (q, r, m) in enumerate(((0, 1, 2), (3, 4, 5))): line[i][a] = min(g[q][x] + g[r][y] for x, y in ways) + g[m][a]
            out = np.inf
            for s in range(top + 1):
                left = min(line[0][a] + line[1][s - a] for a in range(s + 1)) + g[6][s]; tax = [x for x in range(top + 1) if abs(9 * s - 100 * x) <= 50]
                out = min([out] + [left + g[7][x] + g[8][y] + g[9][s + x + y] + g[10][s + x + y] for x in tax for y in tax if s + x + y <= top])
            return out
    b = best(g)

    def price(story):                                          # cost of a full story {cell: (printed, expected)}
        return sum(C[k][p] + lam * (p != t) for k, (p, t) in enumerate(story) if p >= 0)
    return b, lambda k, f: min(cap, best(g[:k] + [ban(k, f)] + g[k + 1:]) - b), lambda k: min(cap, best(g[:k] + [C[k]] + g[k + 1:]) - b), price


def check(seed):
    c = case(seed)
    try: d = decode([(c["looks"], c["cells"], c["equations"])], workers=1, lam=c["lam"], rho=c["rho"], max_value=c["top"], cap=15., steps=5_000_000, margin_steps=1_000_000)[0]
    except RuntimeError as e: return seed, c["kind"], [str(e)[:80]]
    b, margin, innocent, price = solve(c)
    bad = [] if abs(d.cost - b) < 1e-3 else [("WRONG" if d.proven else "unproven") + f" cost {d.cost} should be {b:.6f}"]
    if not bad:
        for k, p in enumerate(d.printed):
            if p < 0: continue
            m = margin(k, p)                                   # a margin above the truth claims safety that is not there: never allowed
            if d.margin[k] > m + 1e-3: bad.append(f"WRONG cell {k} margin {d.margin[k]} is above {m:.6f}")
            elif d.margin[k] < m - 1e-3: bad.append(("unproven" if d.unproven_margins else "WRONG") + f" cell {k} margin {d.margin[k]} is below {m:.6f}")
    if not bad:                                                # flag margins, and the price of every runner-up shown as evidence
        for k in d.paper_mistakes:
            m = min(4., innocent(k))
            if d.flag_margin[k] > m + 1e-3: bad.append(f"WRONG flag {k} margin {d.flag_margin[k]} is above {m:.6f}")
            elif d.flag_margin[k] < m - 1e-3: bad.append(("unproven" if d.unproven_margins else "WRONG") + f" flag {k} margin {d.flag_margin[k]} is below {m:.6f}")
        story = list(zip(d.printed, d.expected))
        for name, ups, margins, top in (("runner-up", d.runner_up, d.margin, 15), ("flag runner-up", d.flag_runner_up, d.flag_margin, 4)):
            for k, up in enumerate(ups):
                if up is None: continue
                gap = price([up.get(i, x) for i, x in enumerate(story)]) - b
                if gap < margins[k] - 1e-3 or (not d.unproven_margins and margins[k] < top and abs(gap - margins[k]) > 1e-3): bad.append(f"WRONG {name} of {k} costs {gap:.6f}, margin {margins[k]}")
    return seed, c["kind"], bad


if __name__ == "__main__":
    from multiprocessing import Pool
    n, first = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 0
    with Pool(12) as pool: r = pool.map(check, range(first, first + n), chunksize=4)
    bad = [x for x in r if x[2]]; wrong = [x for x in bad if any(m.startswith(("WRONG", "decoder")) for m in x[2])]
    print(f"{n - len(bad)} of {n} tiny documents match brute force; {len(bad) - len(wrong)} stopped early and said so; {len(wrong)} WRONG")
    for x in wrong[:8] + bad[:8]: print(x[0], "kind", x[1], x[2][:2])
    sys.exit(bool(wrong))

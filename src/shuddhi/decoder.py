"""Python door to cpp/decoder.cpp.
In: pages, each with looks (error models), cells (lists of (look, digits)) and equations. Out: a Decoded per page.
`margin` stops counting at `cap`: 9 means "9 or more", which is as costly as one paper mistake.
Equations: total([parts], whole) | same(a, b) | percent(part, whole, rate) | product(a, b, c)."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

BINARY = Path(__file__).parents[2] / "out" / ("decoder.exe" if sys.platform == "win32" else "decoder")


def linear(terms, tol=0, add=0): return f"0 {tol} {add} {len(terms)} " + " ".join(f"{k} {a}" for k, a in terms)
def total(parts, whole, tol=0): return linear([(k, 1) for k in parts] + [(whole, -1)], tol)
def same(a, b): return linear([(a, 1), (b, -1)])


def percent(part, whole, rate):
    """part = rate% of whole, rounded to the nearest unit (either way on a half)."""
    r = Fraction(str(rate)) / 100
    return linear([(whole, r.numerator), (part, -r.denominator)], r.denominator // 2)


def product(a, b, c, scale=1):
    """a x b = c x scale, with c rounded to the nearest unit."""
    return f"1 {scale // 2} {a} {b} {c} {scale}"


@dataclass
class Decoded:
    printed: list; expected: list; margin: list; cost: float
    proven: bool; unproven_margins: int; steps: int
    flag_margin: list            # for a paper mistake: how much worse is the best story in which this cell is innocent? (stops at 4)
    runner_up: list              # per cell: that second-best story as {cell: (printed, expected)}, or None if none is within `cap`
    flag_runner_up: list

    @property
    def paper_mistakes(self): return [k for k, (p, t) in enumerate(zip(self.printed, self.expected)) if p != t]


def encode(looks, cells, equations, lam=9., rho=.3, cap=9., max_value=9_999_999, steps=200_000, margin_steps=20_000):
    out = [f"{len(cells)} {len(looks)} {lam} {rho} {cap} {max_value} {steps} {margin_steps}"]
    for mix, events in looks:
        mix = [[max(float(x), 1e-4) for x in r] for r in mix]; out.append(" ".join(f"{x / sum(r):.9g}" for r in mix for x in r) + " " + " ".join(f"{max(float(e), 1e-3):.9g}" for e in events))
    for c in cells: out.append(f"{len(c)} " + " ".join(f"{k} {s or '-'}" for k, s in c))
    return "\n".join(out + [str(len(equations))] + list(equations))


def decode(pages, workers=None, binary=None, **options):
    """pages: list of (looks, cells, equations). Same answer on every machine, whatever `workers` is."""
    def one(page):
        n = len(page[1]); r = subprocess.run([str(binary or BINARY)], input="1\n" + encode(*page, **options) + "\n", capture_output=True, text=True, timeout=600)
        a = r.stdout.split()
        if r.returncode or len(a) < 4 + 6 * n: raise RuntimeError(f"decoder failed: {r.stdout[:200]} {r.stderr[:200]}")
        v = [int(x) for x in a[4:4 + 2 * n]]; m = [float(x) for x in a[4 + 2 * n:4 + 4 * n]]; rest = iter(int(x) for x in a[4 + 4 * n:]); alt = []
        for _ in range(2 * n):
            q = next(rest); alt.append(None if q < 0 else {next(rest): (next(rest), next(rest)) for _ in range(q)})
        return Decoded(v[:n], v[n:], m[:n], float(a[0]), a[1] == "1", int(a[2]), int(a[3]), m[n:], alt[:n], alt[n:])
    with ThreadPoolExecutor(workers or max(1, (os.cpu_count() or 2) // 2)) as ex: return list(ex.map(one, pages))

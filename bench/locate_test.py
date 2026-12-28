"""Phase 2 exit test: does each found box hold the right number, whole, and no other? Goal: 98% of numbers. Uses drawn pages, where the true boxes are known.
A number is 'right' if its printed ink (the right part of the true cell) lies inside the found box, and the box does not reach a neighbour.
Usage: python -m bench.locate_test data/s1/dev"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from bench.make_pages import indian
from shuddhi import looks
from shuddhi.locate import locate


def one(a):
    folder, t = a; page = looks.load((Path(folder) / t["file"]).read_bytes()); B = t["boxes"]; R, C = len(B), len(B[0]); F = locate(page, R, C); n = R * C
    if F is None: return t["file"], t.get("level", t["blur"]), n, 0, 0
    ok = 0
    for i in range(R):
        for j in range(C):
            l, u, r, d = B[i][j]; wide = min(.95 * (r - l), 14 * len(indian(t["printed"][i][j]))); x0, x1, y = r - 12 - .8 * wide, r - 14, (u + d) / 2; fl, fu, fr, fd = F[i][j]
            after = B[i][j + 1][2] - 10 - min(.95 * (r - l), 13 * len(indian(t["printed"][i][j + 1]))) if j + 1 < C else page.shape[1]      # where the next number may begin
            ok += fl <= x0 and fr >= x1 and fu < y - .2 * (d - u) and fd > y + .2 * (d - u) and fu > u - .5 * (d - u) and fd < d + .5 * (d - u) and fl > l - .6 * (r - l) and fr < after + 4
    return t["file"], t.get("level", t["blur"]), n, n, ok


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        T = json.loads((Path(folder) / "truth.json").read_text())
        with ProcessPoolExecutor(8) as ex: rows = list(ex.map(one, [(folder, t) for t in T]))
        n, tried, ok = (sum(r[k] for r in rows) for k in (2, 3, 4)); print(f"{folder}: found a table on {sum(r[3] > 0 for r in rows)} of {len(rows)} pages; {ok} of {tried} boxes right ({ok / max(tried, 1):.3f}); {ok / n:.3f} of all numbers"); print("  refused:", [(r[0], r[1]) for r in rows if not r[3]], " imperfect:", [(r[0], r[1], r[4], r[3]) for r in rows if r[3] and r[4] < r[3]])

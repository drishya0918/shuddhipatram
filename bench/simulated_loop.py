"""Does the whole loop decide sensibly? Uses the PRETEND reader in tests/simulate.py, so these are not Patram results.
Usage: python -m bench.simulated_loop 60"""
import collections, json, os, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from shuddhi import pipeline
from tests.simulate import MODELS, page


def main(n):
    S = json.loads(Path("configs/settings.json").read_text()); rng = random.Random(606); pages = [page(rng) for _ in range(n)]
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as ex: results = list(ex.map(lambda a: pipeline.run(a[0], MODELS, S, a[1]), pages))
    c = collections.Counter(); bad = []; asked = cells = 0
    for i, (r, (_, _, P, T, planted)) in enumerate(zip(results, pages)):
        asked += r.asked
        for k, (x, (status, basis)) in enumerate(zip(r.page.cells, r.verdicts)):
            if x.words or (x.row, x.col) not in T: continue
            at = (x.row, x.col); cells += 1; c[status] += 1; wrong = r.decoded.printed[k] != P[at]
            if status in ("accept", "repaired", "paper") and wrong: c["WRONG " + status] += 1; bad.append((i, at, status, basis, "printed", P[at], "said", r.decoded.printed[k]))
            if status == "paper": c["paper: real" if at == planted else "paper: false alarm"] += 1
        c["planted"] += planted is not None
    ok = c["accept"] + c["repaired"] + c["paper"]; wrong = sum(v for k, v in c.items() if k.startswith("WRONG"))
    print(f"SIMULATED, not Patram: {n} pages, {cells} numbers, accepted {ok / cells:.3f}, wrong among accepted {wrong / ok:.4f}, extra looks per page {asked / n:.1f}"); print(dict(c)); [print("  ", b) for b in bad[:8]]


if __name__ == "__main__": main(int(sys.argv[1]) if len(sys.argv) > 1 else 60)

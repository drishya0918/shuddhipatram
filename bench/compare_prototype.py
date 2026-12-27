"""Phase 1 exit test, part 2: the new decoder against the prototype's, on the prototype's own saved reads.
These pages were read by a STAND-IN, not Patram. The numbers only show that the new decoder is as good as the old one.
The prototype's own numbers come from running prototype/evaluate.py built with plain -O3 (see docs/LOG.md).
Usage: python -m bench.compare_prototype [--quick]"""
import argparse, hashlib, importlib.util, json, sys, time
from pathlib import Path
import numpy as np
from shuddhi.decoder import decode, total

R, C, N = 8, 4, 45
spec = importlib.util.spec_from_file_location("proto", "prototype/evaluate.py"); proto = importlib.util.module_from_spec(spec); spec.loader.exec_module(proto)
EQUATIONS = [total([i * 5 + j for j in range(C)], i * 5 + C) for i in range(R + 1)] + [total([i * 5 + j for i in range(R)], R * 5 + j) for j in range(C + 1)]
LOG = []


def run_decoder(models, cells, lam, mit, rho=proto.RHO, it=0):
    """Same inputs and outputs as the prototype's function of this name, but using cpp/decoder.cpp."""
    start = time.time()
    pages = [([(m[0], m[1]) for m in models[p]], [[(v, r[:9]) for v, r in enumerate(c)] for c in cells[p]], EQUATIONS) for p in range(len(cells))]
    out = decode(pages, lam=lam, rho=rho, margin_steps=20_000 if mit else 0)
    LOG.append(dict(pages=len(out), seconds=round(time.time() - start, 1), unproven=sum(not d.proven for d in out), unproven_margins=sum(d.unproven_margins for d in out),
                    fingerprint=hashlib.sha256(json.dumps([[d.printed, d.expected, d.margin] for d in out]).encode()).hexdigest()[:16]))
    print(LOG[-1], file=sys.stderr, flush=True); res = {}
    for p, d in enumerate(out):
        v = np.array(d.printed); g = v.reshape(R + 1, C + 1); dr = g[:, C] - g[:, :C].sum(1); dc = g[R] - g[:R].sum(0)
        res[p] = dict(v=v, margin=np.array(d.margin), wrong=d.paper_mistakes, dr=-dr, dc=-dc, hits=8, cost=d.cost, explained=True)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--quick", action="store_true", help="one plain decode of the test pages only"); o = ap.parse_args()
    dev, test = json.load(open("prototype/data/dev.json")), json.load(open("prototype/data/test.json"))
    m = [proto.error_model([(str(v), r[j][0]) for g in dev for v, r in zip(g["printed"], g["reads"])], proto.PRIOR, 5, 5) for j in range(5)]
    if o.quick:
        D = run_decoder([m] * len(test), [[[r[0][0]] for r in g["reads"]] for g in test], 7, 0)
        print("one read, plain decode, numbers right:", np.mean([D[p]["v"] == np.array(g["printed"]) for p, g in enumerate(test)])); sys.exit()
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold, cross_val_predict
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    proto.run_decoder = run_decoder; a, b = proto.everything(dev, m), proto.everything(test, m)
    for k in ("decoder, no re-reads", "decoder + re-reads"):       # the prototype's own scoring, unchanged
        right = lambda pages, v: np.concatenate([v[p] == np.array(g["printed"]) for p, g in enumerate(pages)])
        y, z = right(dev, a[0][k][0]), right(test, b[0][k][0]); X, Z = np.vstack(a[0][k][1]), np.vstack(b[0][k][1]); mk = lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000))
        cv = cross_val_predict(mk(), X, y, cv=GroupKFold(10), groups=np.repeat(np.arange(len(dev)), N), method="predict_proba")[:, 1]
        c = [t for t in np.unique(cv) if (~y[cv >= t]).mean() <= .01]; ok = mk().fit(X, y).predict_proba(Z)[:, 1] >= (min(c) if c else 9)
        print(f"{k:24s} numbers right {z.mean():.4f}  perfect pages {z.reshape(-1, N).all(1).sum()}  accepted {ok.mean():.3f}  wrong among accepted {(~z[ok]).mean() if ok.any() else 0:.4f}")
    print("paper is wrong, no re-reads", proto.paper_wrong(test, b[1])); print("paper is wrong, with re-reads", proto.paper_wrong(test, b[2]), "reads per cell", round(b[3], 3))

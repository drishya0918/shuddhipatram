"""Reproduces the prototype results from saved reads. No GPU, no OCR.
Input: data/dev.json (settings and cutoffs come from here), data/test.json (scored once). Output: a printed table + results.json.
Usage: g++ -O3 -march=native -ffast-math -w decoder.cpp -o decoder && python evaluate.py"""
import json, sys, subprocess, collections, numpy as np
from concurrent.futures import ThreadPoolExecutor
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import cross_val_predict, GroupKFold
R, C, N = 8, 4, 45
LAM, RHO, FLAG_MARGIN = 9, .3, 2     # frozen on dev.json
PRIOR = (np.eye(10)*.9+(1-np.eye(10))*.1/9, np.array([.90, .03, .02, .02, .02, .01]))

def error_model(pairs, prior, a, ae):
    """How this reader goes wrong: digit mix-ups, and dropped / inserted / junk / trailing digits."""
    M, ev = prior[0]*a, np.array(prior[1])*ae
    for t, r in pairs:
        if not r: continue
        ham = lambda x: sum(p != q for p, q in zip(x, t))
        if len(t) == len(r): ev[0] += 1
        elif len(r) == len(t)-1: ev[1] += 1
        elif len(r) == len(t)+1: ev[4 if ham(r[:len(t)]) <= 1 else 2] += 1
        elif len(r) == len(t)+2 and ham(r[:len(t)]) <= 1: ev[5] += 1
        else: ev[3] += 1
        if len(r) == len(t) or (len(r) > len(t) and ham(r[:len(t)]) <= 1):
            for x, y in zip(t, r): M[int(x), int(y)] += 1
    return M/M.sum(1, keepdims=True), ev/ev.sum()

def run_decoder(models, cells, lam, mit, rho=RHO, it=300000):
    def one(m):
        M = np.maximum(m[0], 1e-4); M = M/M.sum(1, keepdims=True); e = np.maximum(m[1], 1e-3)
        return ' '.join(f'{x:.6g}' for x in M.ravel())+' '+' '.join(f'{x:.6g}' for x in e)
    ser = lambda p: ' '.join(one(m) for m in models[p])+' '+' '.join(f'{len(c)} '+' '.join(r[:9] or '-' for r in c) for c in cells[p])
    n = len(cells); halves = [list(range(0, n, 2)), list(range(1, n, 2))]; out = {}
    call = lambda q: subprocess.run(['./decoder', str(lam), str(it), str(mit), str(rho)], input=f'{len(q)}\n'+'\n'.join(map(ser, q)), capture_output=True, text=True).stdout.splitlines()
    with ThreadPoolExecutor(2) as ex:
        for q, lines in zip(halves, ex.map(call, halves)):
            for p, s in zip(q, lines):
                a = s.split(); dr, dc = np.array(a[92:101], int), np.array(a[101:106], int)
                e = [i*5+j for i in range(9) for j in range(5) if dr[i] and dr[i]*(1 if i < R else -1) == dc[j]*(1 if j < C else -1)]
                out[p] = dict(v=np.array(a[2:47], int), margin=np.array(a[47:92], float), wrong=e, dr=dr, dc=dc, hits=int(a[1]), cost=float(a[0]),
                              explained=len(e) == np.count_nonzero(dr) == np.count_nonzero(dc))
    return out

num = lambda s: int(s) if s else -1
def system(pages, base_models, lam, reread):
    first = [[[r[0][0]] for r in g['reads']] for g in pages]; five = [[[x[0] for x in r] for r in g['reads']] for g in pages]
    models = [base_models]*len(pages); D = run_decoder(models, first, lam, 0)
    models = [[error_model([(str(v), r[0]) for v, r in zip(D[p]['v'], first[p])], base_models[0], 8, 20)]+base_models[1:] for p in range(len(pages))]
    D = run_decoder(models, first, lam, 40000); used = np.zeros((len(pages), N), bool)
    for _ in range(2 if reread else 0):                      # go back and re-read only the doubtful cells
        for p, d in D.items():
            sus = (d['margin'] < 6) | np.isin(np.arange(N), d['wrong']) | (d['v'] != np.array([num(r[0]) for r in first[p]]))
            if not d['explained']: sus |= ((d['dr'] != 0)[:, None] | (d['dc'] != 0)[None, :]).ravel()
            used[p] |= sus
        D = run_decoder(models, [[five[p][k] if used[p, k] else first[p][k] for k in range(N)] for p in range(len(pages))], lam, 40000)
    return D, 1+4*used.mean()

def totals_repair(v):
    """The existing idea: one broken row x one broken column -> repair the crossing cell."""
    v = np.array(v).reshape(R+1, C+1).copy()
    for _ in range(6):
        dr, dc, done = v[:, C]-v[:, :C].sum(1), v[R]-v[:R].sum(0), False
        for i in np.nonzero(dr)[0]:
            for j in np.nonzero(dc)[0]:
                a, b = dr[i] if j < C else -dr[i], dc[j] if i < R else -dc[j]
                if a == b and v[i, j]+a >= 0: v[i, j] += a; done = True; break
            if done: break
        if not done: break
    dr, dc = v[:, C]-v[:, :C].sum(1), v[R]-v[:R].sum(0)
    return v.ravel(), ((dr == 0)[:, None] & (dc == 0)[None, :]).ravel()

def vote(g):
    o = []
    for r in g['reads']:
        c = collections.Counter(x[0] for x in r if x[0]); o.append(int(c.most_common(1)[0][0]) if c else -1)
    return np.array(o)

def everything(pages, m):
    one = [np.array([num(r[0][0]) for r in g['reads']]) for g in pages]; vt = [vote(g) for g in pages]
    pv = [totals_repair(v) for v in vt]; p1 = [totals_repair(v) for v in one]; dn, _ = system(pages, m, 7, False); da, cost = system(pages, m, LAM, True); n = range(len(pages))
    conf = [np.array([r[0][1] if r[0][0] else 0 for r in g['reads']]) for g in pages]; ag = [np.array([sum(x[0] == r[0][0] for x in r) for r in g['reads']]) for g in pages]
    def f(D): return [np.c_[conf[p], np.minimum(D[p]['margin'], 15), np.sqrt(np.clip(D[p]['margin'], 0, 15)), D[p]['v'] == one[p], np.full(N, np.minimum(D[p]['margin'], 15).mean()),
                            np.full(N, D[p]['hits']/8), np.full(N, min(D[p]['cost'], 200)/100), np.isin(np.arange(N), D[p]['wrong']), np.full(N, D[p]['explained'])] for p in n]
    return {'reader once, own confidence': (one, [np.c_[c] for c in conf]), '5-read vote': (vt, [np.c_[c, a] for c, a in zip(conf, ag)]),
            'reader once + totals repair': ([x[0] for x in p1], [np.c_[c, x[1], np.full(N, x[1].mean())] for c, x in zip(conf, p1)]),
            '5-read vote + totals repair': ([x[0] for x in pv], [np.c_[c, a, x[1], np.full(N, x[1].mean())] for c, a, x in zip(conf, ag, pv)]),
            'decoder, no re-reads': ([dn[p]['v'] for p in n], f(dn)), 'decoder + re-reads': ([da[p]['v'] for p in n], f(da))}, dn, da, cost

def paper_wrong(pages, D):
    tp = fp = fn = 0
    for p, g in enumerate(pages):
        k = g['wrong_cell']; e = [x for x in D[p]['wrong'] if D[p]['margin'][x] >= FLAG_MARGIN] if D[p]['explained'] else []
        tp += k is not None and k in e; fn += k is not None and k not in e; fp += sum(x != k for x in e)
    return dict(found=int(tp), missed=int(fn), false_alarms=int(fp))

if __name__ == '__main__':
    dev, test = json.load(open('data/dev.json')), json.load(open(f'data/{sys.argv[1] if len(sys.argv) > 1 else "test"}.json'))
    m = [error_model([(str(v), r[j][0]) for g in dev for v, r in zip(g['printed'], g['reads'])], PRIOR, 5, 5) for j in range(5)]
    A, B = everything(dev, m), everything(test, m); res = {}
    print(f'{"method":32s} numbers right  perfect pages  accepted  wrong among accepted')
    for k in B[0]:
        right = lambda pages, V: np.concatenate([V[p] == np.array(g['printed']) for p, g in enumerate(pages)])
        y, o = right(dev, A[0][k][0]), right(test, B[0][k][0]); X, Z = np.vstack(A[0][k][1]), np.vstack(B[0][k][1])
        mk = lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000)); cv = cross_val_predict(mk(), X, y, cv=GroupKFold(10), groups=np.repeat(np.arange(len(dev)), N), method='predict_proba')[:, 1]
        c = [t for t in np.unique(cv) if (~y[cv >= t]).mean() <= .01]; a = mk().fit(X, y).predict_proba(Z)[:, 1] >= (min(c) if c else 9)
        res[k] = dict(right=float(o.mean()), perfect=int(o.reshape(-1, N).all(1).sum()), pages=len(test), accepted=float(a.mean()), wrong=float((~o[a]).mean()) if a.any() else 0.)
        print(f'{k:32s} {res[k]["right"]:.3f}          {res[k]["perfect"]:3d}/{len(test)}        {res[k]["accepted"]:.3f}     {res[k]["wrong"]:.4f}')
    res['paper is wrong, no re-reads'], res['paper is wrong, with re-reads'], res['reads per cell'] = paper_wrong(test, B[1]), paper_wrong(test, B[2]), float(B[3])
    for k in list(res)[-3:]: print(k, res[k])
    json.dump(res, open('results.json', 'w'), indent=1)

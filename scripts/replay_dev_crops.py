"""Matches dev crop answers to their boxes by repeating the run in order (positions only)."""
import json,hashlib,sys,collections
from pathlib import Path
from bench.synthetic_looks import Looker
from shuddhi import looks,pipeline
m=json.loads(Path('out/kaggle/s1/data/manifest.json').read_text()); truth={hashlib.sha256((Path('data/s1/dev')/t['file']).read_bytes()).hexdigest():(Path('data/s1/dev')/t['file']).read_bytes() for t in json.loads(Path('data/s1/dev/truth.json').read_text())}
groups=[[]]
for l in open('out/live.txt',encoding='utf-8'):
    l=l.strip()
    if l.startswith('ANS '): groups[-1].append(json.loads(l[4:]))
    elif l.startswith('page ') and ' dev ' in l: groups.append([])
index={}; bad=0
for p,g in zip([p for p in m['pages'] if p['set']=='dev'],groups):
    h=p['image'][:-4]; raw=truth[h]; whole=g[0]; assert whole['image_sha256']==h; q=iter(g[1:]); have={}; d=index[h]={}; order=[]
    class R:
        def read(s,image,prompt,known=None): raise RuntimeError
    L=Looker(p['boxes'],raw,whole['text'],R()); blind=set()
    def ask(look,i,j):
        global bad
        key=f"{look},{0 if look==2 else i},{0 if look==1 else j}"
        if key in d: return have[key]
        a=next(q,None)
        if a is None or a['prompt']!=looks.PROMPTS[look]: bad+=1; raise SystemExit(f"out of step at {h[:8]} {key}")
        d[key]=a['image_sha256']; have[key]=a; return a
    def again(kind,row,col,count):
        if kind in looks.BLIND:
            if (row,col) not in blind and len(blind)>=m['blind_limit']: return None
            blind.add((row,col))
        i,j=L.row.get(row),L.col.get(col)
        if i is None or j is None: return None
        a=ask(kind,i,j); return a['key'],a['text']
    pipeline.run(whole['text'],m['models'],m['settings'],again)
    for i in range(len(p['boxes'])): ask(1,i,0)
    for j in range(len(p['boxes'][0])): ask(2,0,j)
    left=sum(1 for _ in q); print(h[:8],len(d),'left over',left)
Path('cache/crops.json').write_text(json.dumps(index))
K=json.loads(Path('out/cropindex/index_default.json').read_text()); same=sum(K[h].get(k)==v for h,d in index.items() for k,v in d.items()); print('agree with the other index',same,'of',sum(map(len,index.values())))
inv=collections.defaultdict(set); [inv[v].add((h,k)) for h,d in K.items() for k,v in d.items()]
print('contradictions:',sum(v in inv and (h,k) not in inv[v] for h,d in index.items() for k,v in d.items()))

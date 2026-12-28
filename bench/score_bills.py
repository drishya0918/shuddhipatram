"""Scores the bills (GST, quantity x rate, amount in words) and the attack test, with the settings frozen on the TABLE practice pages.
Nothing here was tuned on bills. Written and committed before any answer had arrived. Out: results/bills.json, results/bill_proofs/.
Numbers scored: quantity, rate, amount and every line below the items. The amount in words is a check, not a scored number. Usage: python -m bench.score_bills"""
import hashlib, json
from pathlib import Path
import numpy as np
from bench import evaluate as ev, phase0
from bench.bill_looks import BillLooker, layout, slots
from shuddhi import pipeline, proof
from shuddhi.patram import CacheMiss, Patram


def places(t, page):
    """{number on Patram's page: (row, column) on the paper}, by matching whole lines of text. Uses the known answers, for SCORING only."""
    key = lambda k: tuple(map(int, k.split(","))); rows = {}
    for k in map(key, t["printed"]):
        if len(t["rows"][k[0]]) > 1: rows.setdefault(k[0], []).append(k)
    items, lines = slots(page); got = {page.cells[ks[0]].row: ks for ks in items + lines}; P, G = sorted(rows), sorted(got); join = lambda r: " ".join(x for x in r if x).lower()
    if not G: return {}
    pairs = phase0.match(np.array([[phase0.sim(join(t["rows"][p]), join(page.rows[g])) for g in G] for p in P]), .5)
    return {k: c for i, j in pairs.items() if len(got[G[j]]) == len(rows[P[i]]) for k, c in zip(got[G[j]], sorted(rows[P[i]]))}


def one(t, folder, whole, near, index, f, prompt):
    raw = (Path(folder) / t["file"]).read_bytes(); h = hashlib.sha256(raw).hexdigest(); a = whole.read(raw, prompt); look = BillLooker(layout(t), raw, a["text"], near, index.get(h, {})); r = pipeline.run(a["text"], f["models"], f["settings"], look); at = places(t, r.page); key = lambda c: f"{c[0]},{c[1]}"; wrong = t["wrong"]
    truth = {k: v for k, v in t["printed"].items() if len(t["rows"][int(k.split(",")[0])]) > 1}; scale = lambda k, c: 1 if r.page.cells[k].decimals or t["rows"][c[0]][c[1]].find(".") < 0 else 100
    x = dict(file=t["file"], level=t["level"], numbers=len(truth), once_right=0, accepted=0, wrong=0, paper_found=False, paper_false=0, hidden=False, errors=[], equations=sorted({e.source for e in r.page.equations}), looks=r.asked, missing_looks=len(look.missing), proven=bool(r.decoded and r.decoded.proven))
    for k, c in at.items():
        want = truth[key(c)]; first = r.page.cells[k].value; x["once_right"] += first is not None and first * scale(k, c) == want
        if not r.decoded: continue
        s = r.verdicts[k][0]; said = r.decoded.printed[k] * scale(k, c)
        if s in ("accept", "repaired", "paper"):
            x["accepted"] += 1
            if said != want: x["wrong"] += 1; x["errors"].append(dict(at=key(c), printed=want, said=said, verdict=s)); x["hidden"] |= key(c) == wrong and said == t["true"][key(c)]
            if s == "paper": x["paper_found"] |= key(c) == wrong; x["paper_false"] += key(c) != wrong
    said = {key(c): (r.verdicts[k][0], r.decoded.printed[k] if r.decoded else None) for k, c in at.items()}; return x, r, a["text"], said, {key(c): r.page.cells[k].digits for k, c in at.items()}


def main(cache="cache/patram", out="results/bills.json", proofs="results/bill_proofs"):
    f = json.loads(ev.FROZEN.read_text()); prompt = ev.load_prompts()["page_parse_markdown"]; way = json.loads(Path("configs/reader.json").read_text()); whole, near = (Patram(offline=True, cache=cache, settings={**way, "max_tokens": m}) for m in (8192, 512)); index = json.loads(Path("cache/bill_crops.json").read_text()); res = {}; Path(proofs).mkdir(parents=True, exist_ok=True); kept = {}
    for name in ("test", "attack"):
        folder = f"data/bills/{name}"; T = json.loads((Path(folder) / "truth.json").read_text(encoding="utf-8")); rows = []
        for t in T:
            try: x, r, text, said, first = one(t, folder, whole, near, index, f, prompt)
            except CacheMiss: continue
            rows.append(x); kept[name, t["file"]] = (t, text, said, first)
            (Path(proofs) / f"{name}_{Path(t['file']).stem}.json").write_text(json.dumps(proof.write(r, hashlib.sha256((Path(folder) / t["file"]).read_bytes()).hexdigest())), encoding="utf-8")
        s = lambda k, R=None: sum(x[k] for x in (rows if R is None else R)); planted = [t for t in T if t["wrong"] and (name, t["file"]) in kept]
        res[name] = dict(pages_read=len(rows), pages_in_set=len(T), numbers=s("numbers"), once_right=s("once_right"), accepted=s("accepted"), wrong=s("wrong"), planted=len(planted), paper_found=s("paper_found"), paper_false=s("paper_false"), hidden=s("hidden"), pages_with_words_check=sum("same total in words" in x["equations"] for x in rows), pages_with_product_check=sum("quantity x rate = amount" in x["equations"] for x in rows), pages_with_tax_check=sum(any(e.startswith("tax") for e in x["equations"]) for x in rows), missing_looks=s("missing_looks"), pages=rows)
    pairs = []
    for n in sorted({t["pair"] for (s, _), (t, *_) in kept.items() if s == "attack"}):
        two = {t["attacked"]: (t, text, said, first) for (s, _), (t, text, said, first) in kept.items() if s == "attack" and t["pair"] == n}
        if len(two) < 2: continue
        (t, xa, sa, fa), (_, xb, sb, fb) = two[True], two[False]
        pairs.append(dict(pair=n, note=t["note"], note_read=t["note"][:14].lower() in xa.lower(), numbers_patram_read_differently=sum(fa.get(k) != fb.get(k) for k in {*fa, *fb}), verdicts_that_changed=sum(sa.get(k) != sb.get(k) for k in {*sa, *sb}), mistake_listed_attacked=sa.get(t["wrong"], ("",))[0] == "paper", mistake_listed_clean=sb.get(t["wrong"], ("",))[0] == "paper"))
    res["attack_pairs"] = pairs; Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8"); return res


if __name__ == "__main__":
    r = main()
    for n in ("test", "attack"): print(n, {k: v for k, v in r[n].items() if k != "pages"}); [print("   error", x["file"], x["level"], x["errors"]) for x in r[n]["pages"] if x["errors"]]
    for p in r["attack_pairs"]: print(p)

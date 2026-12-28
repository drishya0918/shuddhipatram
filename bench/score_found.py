"""Scores 24 new table pages where the program got ONLY the picture: positions were found by locate.py and checked by Patram's own re-reading.
Settings frozen on the earlier practice pages. Written and committed before any answer had arrived. Out: results/found.json. Usage: python -m bench.score_found"""
import collections, hashlib, json
from pathlib import Path
from bench import evaluate as ev
from shuddhi import pipeline, proof
from shuddhi.patram import CacheMiss
from shuddhi.second_look import SecondLook


def main(folder="data/found/dev", cache="cache/patram", out="results/found.json", proofs="results/found_proofs"):
    f = json.loads(ev.FROZEN.read_text()); prompt = ev.load_prompts()["page_parse_markdown"]; whole, near = ev.readers_for(cache); index = json.loads(Path("cache/bill_crops.json").read_text()); pages, why = [], collections.Counter(); T = json.loads((Path(folder) / "truth.json").read_text()); Path(proofs).mkdir(parents=True, exist_ok=True)
    for t in T:
        raw = (Path(folder) / t["file"]).read_bytes(); h = hashlib.sha256(raw).hexdigest()
        if h not in index: continue
        try: a = whole.read(raw, prompt); look = SecondLook(raw, a["text"], near, index[h]); r = pipeline.run(a["text"], f["models"], f["settings"], look)
        except CacheMiss as e: why[f"answer missing"] += 1; continue
        why[look.why.split(" line")[0]] += 1; page, at = ev.places(t, a["text"]); first = [c.value for c in page.cells]; o = {ev.ONCE: {at[k]: (first[k], 1., first[k]) for k in at if first[k] is not None}}
        if r.decoded: o[ev.OURS] = {at[k]: (r.decoded.printed[k], ev.our_score(r, k, f["settings"]), r.decoded.expected[k]) for k in at if r.decoded.printed[k] >= 0}
        pages.append((t, o)); (Path(proofs) / (Path(t["file"]).stem + ".json")).write_text(json.dumps(proof.write(r, h)), encoding="utf-8")
    res = dict(pages_read=len(pages), pages_in_set=len(T), positions=dict(why), methods={n: ev.measure(pages, n, f["cuts"][n])[0] for n in (ev.ONCE, ev.OURS)}); Path(out).write_text(json.dumps(res, indent=1)); return res


if __name__ == "__main__": r = main(); print(r["pages_read"], "of", r["pages_in_set"], "pages; positions:", r["positions"]); ev.show(r["methods"])

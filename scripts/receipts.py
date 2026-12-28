"""Scores the public CORD receipts (CC BY 4.0): one reading each, NO second look, because we do not find number positions on real photos.
A number counts as right if the same digits appear among the words people labelled on that receipt. Out: results/receipts.json.
Usage: python scripts/receipts.py [folder]"""
import collections, json, re, sys
from pathlib import Path
sys.path[:0] = [".", "src"]
from bench import evaluate as ev
from shuddhi import pipeline
from shuddhi.patram import CacheMiss, Patram

plain = lambda s: re.sub(r"\D", "", re.sub(r"[.,]00$", "", s.strip()))


def main(folder="data/real/cord", out="results/receipts.json", cache="cache/patram"):
    f = json.loads(ev.FROZEN.read_text()); prompts = ev.load_prompts(); whole = Patram(offline=True, cache=cache, settings=json.loads(Path("configs/reader.json").read_text())); rows = []; read = good = proved = bad = withsums = 0
    for t in json.loads((Path(folder) / "truth.json").read_text(encoding="utf-8")):
        try: a = whole.read((Path(folder) / t["file"]).read_bytes(), prompts["page_parse_markdown"])
        except CacheMiss: continue
        words = {plain(w["text"]) for l in t["truth"]["valid_line"] for w in l["words"]} - {""}; r = pipeline.run(a["text"], f["models"], f["settings"]); n = ok = p = x = 0
        for k, c in enumerate(r.page.cells):
            if c.digits is None or c.words or len(plain(c.text)) < 3: continue
            hit = plain(c.text) in words; n += 1; ok += hit
            if r.verdicts[k][0] in ("accept", "repaired"): p += 1; x += str(r.decoded.printed[k]) not in words and not (r.verdicts[k][0] == "accept" and hit)
        rows.append(dict(file=t["file"], numbers=n, in_labels=ok, proved=p, proved_not_in_labels=x)); read += n; good += ok; proved += p; bad += x; withsums += p > 0
    s = f"On {len(rows)} public CORD receipts (photos, one reading each, no second look), Patram returned {read} numbers of three or more digits and {good} of them match the dataset's labels. The receipt's own sums could prove {proved} numbers, on {withsums} receipts; {bad} of those {proved} are not in the labels." if rows else None
    Path(out).write_text(json.dumps(dict(source="naver-clova-ix/cord-v2, first test receipts, CC BY 4.0", receipts=len(rows), numbers=read, in_labels=good, proved=proved, proved_not_in_labels=bad, receipts_with_proof=withsums, per_receipt=rows, sentence=s), indent=1), encoding="utf-8"); return s


if __name__ == "__main__": print(main(*sys.argv[1:2]))

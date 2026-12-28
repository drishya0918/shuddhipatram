"""Scores the public CORD receipts (CC BY 4.0): one reading each, NO second look, because we do not find number positions on real photos.
Counts numbers of three or more digits in Patram's text, wherever they stand, against the words people labelled on that receipt, and how
many of them our own sums could prove. Out: results/receipts.json. Usage: python scripts/receipts.py [folder]"""
import collections, json, re, sys
from pathlib import Path
sys.path[:0] = [".", "src"]
from bench import evaluate as ev
from shuddhi import pipeline
from shuddhi.patram import CacheMiss, Patram


def numbers(text):
    """Digits of every number of three or more digits. Receipts here use both 25,000 and 25.000 for the same amount."""
    out = (re.sub(r"\D", "", re.sub(r"[.,]00$", "", x)) for x in re.findall(r"(?<![\w.,])\d[\d.,]*\d(?!\w)", text)); return collections.Counter(d for d in out if len(d) >= 3)


def main(folder="data/real/cord", out="results/receipts.json", cache="cache/patram"):
    f = json.loads(ev.FROZEN.read_text()); prompts = ev.load_prompts(); whole = Patram(offline=True, cache=cache, settings=json.loads(Path("configs/reader.json").read_text())); rows = []
    for t in json.loads((Path(folder) / "truth.json").read_text(encoding="utf-8")):
        try: a = whole.read((Path(folder) / t["file"]).read_bytes(), prompts["page_parse_markdown"])
        except CacheMiss: continue
        label = sum((numbers(" ".join(w["text"] for w in l["words"])) for l in t["truth"]["valid_line"]), collections.Counter()); got = numbers(a["text"]); r = pipeline.run(a["text"], f["models"], f["settings"])
        rows.append(dict(file=t["file"], labelled=label.total(), read=got.total(), match=(label & got).total(), proved=sum(v in ("accept", "repaired") for v, _ in r.verdicts)))
    s = {k: sum(r[k] for r in rows) for k in ("labelled", "read", "match", "proved")}
    text = f"We also ran {len(rows)} public CORD receipt photos, with one reading each. Patram found {s['match']} of the {s['labelled']} labelled numbers of three or more digits. Our sums proved {'none' if not s['proved'] else s['proved']} of them: Patram writes most of these receipts as plain lines, and we only look for sums in tables."
    Path(out).write_text(json.dumps(dict(source="naver-clova-ix/cord-v2, first test receipts, CC BY 4.0", receipts=len(rows), **s, per_receipt=rows, sentence=text), indent=1), encoding="utf-8"); return text


if __name__ == "__main__": print(main(*sys.argv[1:2]))

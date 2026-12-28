"""Finds the worst failures on the test pages: numbers we accepted that are wrong, and paper mistakes we missed.
Out: results/failures.json, with plain sentences built from the counts."""
import json, sys
from pathlib import Path
sys.path[:0] = [".", "src"]
from bench import evaluate as ev


def main(folder="data/s1/test", cache="cache/patram"):
    f = json.loads(ev.FROZEN.read_text()); rows = ev.collect(folder, cache, f["models"], f["settings"], ev.load_prompts()); cut = f["cuts"][ev.OURS]; wrong, missed, lost, unproven = [], [], 0, 0; levels = {}
    for t, o, r in rows:
        if not r: continue
        got = o[ev.OURS]; n = len(t["printed"]) * len(t["printed"][0]); lost += len(got) < n; unproven += r.decoded is not None and not r.decoded.proven; a = levels.setdefault(str(t["level"]), [0, 0, 0]); a[0] += n
        for (i, j), (v, score, want) in got.items():
            if score >= cut:
                a[1] += 1; a[2] += v != t["printed"][i][j]
                if v != t["printed"][i][j]: wrong.append(dict(file=t["file"], level=t["level"], row=i, col=j, printed=t["printed"][i][j], said=v, margin=score))
        w = t["wrong_cell"]
        if w and not (tuple(w) in got and got[tuple(w)][1] >= cut and got[tuple(w)][2] != got[tuple(w)][0]): missed.append(dict(file=t["file"], level=t["level"], cell=w))
    pages = {x["file"] for x in wrong}; share = {k: round(v[1] / v[0], 3) for k, v in sorted(levels.items())}; worst = min(share, key=share.get)
    lines = [f"{len(wrong)} accepted numbers were wrong, on {len(pages)} of {len(rows)} pages." if wrong else "No accepted number was wrong on the test pages. That does not mean it cannot happen: see the limits below.", f"Planted paper mistakes that were not flagged: {len(missed)}.", f"At the poorest scan quality with the fewest accepted (level {worst}) only {100 * share[worst]:.0f}% of numbers were accepted."] + ([f"Pages where the search could not prove its answer, so every number went to review: {unproven}."] if unproven else []) + ([f"Pages where Patram's table was missing numbers: {lost}."] if lost else [])
    Path("results/failures.json").write_text(json.dumps(dict(wrong=wrong, missed_paper_mistakes=missed, accepted_by_level=share, lines=lines, main=lines[0] if wrong else lines[2]), indent=1), encoding="utf-8"); return lines


if __name__ == "__main__": print(*main(), sep="\n")

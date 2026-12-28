"""The main chart: for every method, how much it accepted, how much of that was wrong, and how many paper mistakes it quietly hid.
In: results/results.json. Out: submission/snapshots/chart.png. Usage: python scripts/chart.py [results.json] [out.png]"""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path[:0] = [".", "src"]
from bench import evaluate as ev
BLUE, INK, SOFT, GREY = "#257de0", "#191919", "#666666", "#b4b4b4"


def draw(results="results/results.json", out="submission/snapshots/chart.png"):
    r = json.loads(Path(results).read_text()); m = r["methods"]; us = m[ev.OURS]; plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 12})
    names = [n for n in (ev.ONCE, ev.SURE, ev.TOLD, ev.VOTE, ev.FIX, ev.VOTEFIX) if n in m and m[n]["accepted_count"]] + [ev.OURS]; y = range(len(names))[::-1]; planted = us["planted"]
    panels = [("Accepted", "% of all printed numbers", lambda x: 100 * x["accepted"], lambda x: f"{100 * x['accepted']:.1f}%"), ("Wrong among accepted", "%, lower is better", lambda x: 100 * x["wrong_among_accepted"], lambda x: f"{100 * x['wrong_among_accepted']:.2f}%"),
              ("Paper mistakes silently hidden", f"of {planted}, lower is better", lambda x: x["silent_fixes"], lambda x: str(x["silent_fixes"]))]
    fig, axes = plt.subplots(1, 3, figsize=(12, 1.9 + .52 * len(names)), dpi=150, sharey=True)
    for ax, (title, unit, val, text) in zip(axes, panels):
        v = [val(m[n]) for n in names]; ax.barh(list(y), v, height=.5, color=[BLUE if n == ev.OURS else GREY for n in names]); top = max(v + [1e-9]); ax.set_xlim(0, top * 1.3)
        for q, n, x in zip(y, names, v): ax.text(x + top * .03, q, text(m[n]), va="center", color=INK, fontweight="bold" if n == ev.OURS else "normal")
        ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=INK, pad=26); ax.text(0, 1.03, unit, transform=ax.transAxes, color=SOFT, fontsize=11); ax.set_xticks([]); ax.tick_params(length=0)
        for s in ("top", "right", "bottom"): ax.spines[s].set_visible(False)
        ax.spines["left"].set_color("#d0d0d0")
    axes[0].set_yticks(list(y), names); [l.set_fontweight("bold") or l.set_color(INK) for l in axes[0].get_yticklabels() if l.get_text() == ev.OURS]
    found = f"{ev.OURS} listed {us['paper_found']} of the {planted} paper mistakes, with {us['paper_false']} false alarm{'' if us['paper_false'] == 1 else 's'}." ; fig.text(.012, .035, f"{r['pages_read']} pages drawn by us, {us['numbers']:,} numbers. {found} Cutoffs were chosen on separate pages.", color=SOFT, fontsize=11)
    fig.tight_layout(rect=(0, .07, 1, 1), w_pad=2.5); Path(out).parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, facecolor="white"); return out


if __name__ == "__main__": print(draw(*sys.argv[1:3]))

"""Fills every {{placeholder}} from the results files. No number is typed by hand. Fails if anything is left empty.
In: results/*.json, configs/frozen.yaml, templates. Out: README.md, submission/form.md, submission/writeup.md, submission/deck.html, submission/video_script.md."""
import json, re, subprocess, sys
from pathlib import Path
sys.path[:0] = [".", "src"]
from bench import evaluate as ev
pct = lambda x: f"{100 * x:.1f}%"; pp = lambda r: f"{100 * r[0]:+.1f} to {100 * r[1]:+.1f} points"

DEMO = lambda url: f"https://{url.split('/')[-2]}.github.io/{url.split('/')[-1]}/" if url else None


def table(m):
    out = ["| Method | Numbers right | Accepted | Wrong among accepted | Wrong totals silently fixed |", "|---|---|---|---|---|"]
    return "\n".join(out + [f"| {'**' + n + '**' if n == ev.OURS else n} | {pct(x['right'])} | {pct(x['accepted'])} | {pct(x['wrong_among_accepted'])} ({x['wrong_count']} of {x['accepted_count']}) | {x['silent_fixes']} of {x['planted']} |" for n, x in m.items()])


def values():
    r, f, g = (json.loads(Path(p).read_text()) for p in ("results/results.json", "configs/frozen.yaml", "results/phase0_page_parse_markdown.json")); m = r["methods"]; us, best, alone, k = m[ev.OURS], m[r["best_baseline"]], m[ev.SURE], g["dev"]["kinds"]; a = r["ablations"]
    url = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip().removesuffix(".git") or None; fails = json.loads(Path("results/failures.json").read_text(encoding="utf-8")); rc = json.loads(Path("results/receipts.json").read_text())
    return dict(s1_pages=r["pages_read"], s1_numbers=us["numbers"], dev_pages=f["dev_pages"], results_table=table(m), best_baseline=r["best_baseline"], accepted_pct=pct(us["accepted"]), wrong_pct=pct(us["wrong_among_accepted"]), patram_accepted_pct=pct(alone["accepted"]), patram_wrong_pct=pct(alone["wrong_among_accepted"]),
        baseline_accepted_pct=pct(best["accepted"]), baseline_wrong_pct=pct(best["wrong_among_accepted"]), diff_right=pp(r["versus_best"]["right"]), diff_accepted=pp(r["versus_best"]["accepted"]), diff_wrong=pp(r["versus_best"]["wrong_among_accepted"]),
        paper_sentence=f"It found {us['paper_found']} of {us['planted']} planted paper mistakes, with {us['paper_false']} false alarms.", ablation_table="\n".join(["| Without one part | Right | Accepted | Wrong among accepted | Paper mistakes found / false |", "|---|---|---|---|---|"] + [f"| {n} | {pct(x['right'])} | {pct(x['accepted'])} | {pct(x['wrong_among_accepted'])} | {x['paper_found']} / {x['paper_false']} |" for n, x in {"nothing removed": us, **a}.items()]),
        silent_pages=g["silent_fix"]["wrong_totals"], silent_as_printed=g["silent_fix"]["counts"].get("as printed", 0), silent_fixed=g["silent_fix"]["counts"].get("silently fixed", 0), hidden_cells=g["hidden"]["cells"], hidden_blank=g["hidden"]["counts"].get("blank", 0) + g["hidden"]["counts"].get("unreadable", 0),
        poor_cells=g["dev"]["cells"], poor_right=k["right"], poor_unreadable=k.get("unreadable", 0) + k.get("blank", 0), gate_fit=pct(g["fit_share"]), receipt_sentence=rc["sentence"], gate_fit_2=pct(json.loads(Path('results/phase0_s1_dev.json').read_text())['fit_share']), planted=us['planted'], patram_once_wrong_pct=pct(m[ev.ONCE]['wrong_among_accepted']), paper_found=us['paper_found'], hidden_by_rival=max(m[n]['silent_fixes'] for n in (ev.FIX, ev.VOTEFIX)), failure_items=''.join(f'<li>{x}</li>' for x in fails['lines']), demo_url=DEMO(url), failure_lines="\n".join("- " + x for x in fails["lines"]), main_failure_sentence=fails["main"], repo_url=url)


if __name__ == "__main__":
    v = values(); missing = []
    for src, dst in (("docs/templates/README.md", "README.md"), ("submission/form.template.md", "submission/form.md"), ("docs/templates/writeup.md", "submission/writeup.md"), ("docs/templates/deck.html", "submission/deck.html"), ("docs/templates/video.md", "submission/video_script.md")):
        t = Path(src).read_text(encoding="utf-8"); names = set(re.findall(r"{{(\w+)}}", t)); missing += [f"{src}: {n}" for n in names if v.get(n) is None]
        for n in names: t = t.replace("{{" + n + "}}", str(v[n]) if v.get(n) is not None else "{{" + n + "}}")
        Path(dst).write_text(t, encoding="utf-8", newline="\n"); print("wrote", dst)
    if missing: print("EMPTY:", *missing, sep="\n  "); sys.exit(1)

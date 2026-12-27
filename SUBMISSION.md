# SUBMISSION: every field on the form

`{{like_this}}` is filled by `scripts/fill_submission.py` from `results/results.json`. Do not type numbers in by hand. If a sentence turns out to be untrue, rewrite the sentence.

---

## Title

Shuddhipatram: the machine that writes the errata sheet for India's paper

## Theme

Track 3: Zero silent errors

## Description

**The problem.** A clerk or auditor checking a scanned table has two worries. Did the software misread a number? Or is the paper itself wrong? Today's tools mix the two up. Some even hide a wrong total by quietly reporting the right one.

**What we built.** Shuddhipatram (शुद्धिपत्रम्, "errata sheet") uses Patram 1.5 to read a page and then treats that page like a noisy radio signal. Row totals, column totals, GST and amounts in words are built-in checks. We search for the numbers that best explain everything Patram saw *and* everything that has to add up. When the answer is unsure, we ask Patram to look again at only the doubtful cells, one at a time, with the neighbours hidden.

**What you get for each number.** Accept, repaired, send for review, abstain, or "the paper does not add up". Every decision carries a proof slip that a separate small program can check.

**Results.** On {{s1_pages}} unseen test pages it accepted {{accepted_pct}}% of numbers, and {{wrong_among_accepted_pct}}% of those were wrong. Patram alone with its own confidence accepted {{patram_accepted_pct}}% at {{patram_wrong_pct}}% wrong. The best simple baseline, {{best_baseline_name}}, accepted {{baseline_accepted_pct}}% at {{baseline_wrong_pct}}% wrong. It found {{paper_found}} of {{paper_planted}} planted paper mistakes, with {{paper_false}} false alarms.

**The sealed test.** Old government volumes print their own list of mistakes. We locked those pages away, let the system write its own list, and only then opened the originals. It found {{errata_found}} of the {{errata_catchable}} mistakes that arithmetic can catch, and {{errata_new}} more that we confirmed by eye and that the publisher had not listed.

**How Patram is used.** Full-page parsing for structure, element parsing for tables, OCR 3.0 prompts to re-read a named row and column, and abstention as evidence that a cell is unreadable. Patram does all the reading.

**Where it fails.** Numbers that belong to no total cannot be proved. Two mistakes that cancel out cannot be seen. {{main_failure_sentence}}

**Who it is for.** Auditors, accounts offices, and researchers working with scanned public records.

**What already existed.** Using totals to check OCR is not new, and we compare against it. Our contribution is decoding the whole page at once with measured reading errors, separating a misread from a mistake on the paper, the sealed errata test, and the silent-fix rate.

## Instructions to run

```
git clone {{repo_url}} && cd shuddhipatram
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make build          # compiles the decoder (needs g++)
make eval           # prints every result from saved Patram outputs, no GPU needed
make verify         # checks every proof slip with the independent checker

# to run Patram yourself (24 GB GPU, Hugging Face access to Patram1.5-7B)
export HF_TOKEN=your_token
make serve
make eval-live
python -m shuddhi run path/to/your_document.pdf --out out/
```

Then open `out/errata.pdf` for the errata sheet and `out/page_1.png` for the marked-up page.

## Snapshots (JPG or PNG, up to 3 MB each)

1. A marked-up page: green, blue, amber and red, with the errata sheet beside it.
2. One number opened up: crops, what Patram said each time, the equations, the margin.
3. The main chart: share accepted against share wrong, all methods.
4. The sealed errata page beside our list, matches joined by lines.
5. The attack: hidden "approve this bill" text, and the unchanged verdict.

## Video, up to 3 minutes

| Time | On screen | Say |
|---|---|---|
| 0:00 to 0:20 | A bill whose printed total is wrong. A model reports a neat, correct total | "This bill is wrong. The AI just hid that." *(Use only if Phase 0 shows it happening. Otherwise open on a confident misread.)* |
| 0:20 to 0:40 | Two questions: did I misread it, or is the paper wrong? | The idea in one breath |
| 0:40 to 1:20 | Live: upload, marks appear, click one repaired number | How it proves a repair |
| 1:20 to 2:05 | The sealed envelope. Our list first, then the real errata page | Let it play without talking over the reveal |
| 2:05 to 2:30 | The main chart, then the failure gallery | The numbers, and where it fails |
| 2:30 to 2:50 | Hidden instruction attack; the independent checker passing | "Don't trust us. Run the checker." |
| 2:50 to 3:00 | Name, repo, demo link | Close |

## Presentation, 10 slides

1. This bill is wrong, and the AI hid it
2. Two questions nobody separates
3. A page is a noisy signal
4. How it decides, in one picture
5. Looking again, blind
6. Results: the main chart
7. The sealed errata test
8. Every number comes with a proof
9. Where it fails
10. Who uses it, and what comes next

## Write-up, 2 pages

1. Problem and user (5 lines)
2. Approach: looks, error model, decoder, verdicts (half a page, one diagram)
3. Results: one table, one chart
4. Sealed errata test
5. Failures, including the upgrades we dropped
6. Prior work and what is ours
7. Next steps

## Links to add

- Video URL: unlisted YouTube works; test it in a private window.
- Demo link: test it signed out and from a phone.
- Repository URL: public, with README, licence, results table and one GIF.

## Repo and CV text

**Repo description:** Reads documents with Patram 1.5, repairs misreads using the totals on the page, and lists the mistakes the paper itself contains.
**Topics:** document-ai, ocr, vision-language-model, error-correction, selective-prediction, patram, bharatgen, public-finance

**CV entry**
- Built a document-checking system on Patram 1.5 that separates misreads from errors on the paper; accepted {{accepted_pct}}% of numbers at {{wrong_among_accepted_pct}}% wrong on unseen pages.
- Wrote a C++ maximum-likelihood decoder over learned reading-error models and arithmetic constraints, with independently checkable proofs.
- Designed a sealed test using printed errata from public government volumes; recovered {{errata_found}} of {{errata_catchable}} catchable entries.

## Final check before pressing Submit

- [ ] No `{{` left anywhere in `submission/`
- [ ] Repo cloned fresh on another machine; `make eval` gives the same numbers
- [ ] Demo opened signed out, example loads, one upload works
- [ ] Video is under 3 minutes and plays signed out
- [ ] Write-up is 2 pages or fewer
- [ ] Zip files under 50 MB, snapshots under 3 MB
- [ ] No tokens, private documents or real ID, bank or medical records in the repo or its history
- [ ] Theme is Track 3

# Shuddhipatram (शुद्धिपत्रम्)

**Patram 1.5 reads a table. We check what has to add up, repair its misreads, and list the mistakes the paper itself contains.**
Entry for the Patram Innovision Hackathon by BharatGen, Track 3: Zero silent errors.

Every number gets one of: **accept**, **repaired** (accepted, with proof), **printed figure does not add up** (accepted as printed, and listed), **send for review**, **abstain**.

## Results on {{s1_pages}} unseen test pages

{{results_table}}

"Right" means the number printed on the paper, even when the paper is wrong. Cutoffs were chosen on {{dev_pages}} dev pages for at most 1% wrong, then frozen before any test page was scored. Against the strongest baseline ({{best_baseline}}), the difference in share accepted is {{diff_accepted}} (95% range, resampling pages).

{{limit_sentence}} {{paper_sentence}} {{hid_sentence}}

**What got worse.** We accept fewer numbers than every other method here, and get slightly fewer right overall than Patram read once. {{equal_sentence}}

![Share accepted against share wrong](submission/snapshots/chart.png)

**What these numbers are not.** The pages are drawn by us at six scan qualities, with invented names. Patram ran in fp16 on free GPUs, not in its own bf16 format. Real scans will be harder. See [failures](#where-it-fails).

## How it works

1. **Read.** Patram parses the whole page.
2. **Find.** We work out which numbers should add up: totals, subtotals, GST, quantity × rate, amounts in words. A pattern must hold on several lines, and is then applied to every line, including the ones where it fails.
3. **Decode.** An exact search finds the printed numbers and the fewest paper mistakes that best explain everything Patram saw. Costs are whole numbers, so every machine gives the same answer.
4. **Look again.** For doubtful numbers Patram re-reads the row, the column, and the number alone with nothing else visible.
5. **Decide.** Each verdict carries a proof file. [`verify/check_proof.py`](verify/check_proof.py) checks it with none of our other code.

Patram does all the reading. A test fails if any other OCR engine is imported.

## Run it

```
python -m venv .venv && source .venv/bin/activate      # Python 3.12 or newer
pip install -r requirements.txt
make build     # compiles the decoder (needs g++)
make eval      # prints every result from saved Patram answers, no GPU
make verify    # checks every proof file with the independent checker
make test      # everyday tests
make demo      # saved-run demo at http://localhost:8765
```

To run Patram again you need two 16 GB GPUs or one 24 GB GPU and access to `bharatgenai/Patram1.5-7B`. We used Kaggle: see [`deploy/kaggle/run_loop.py`](deploy/kaggle/run_loop.py). `deploy/modal_app.py` was written for a 24 GB GPU and has not been run.

## What we learned about Patram 1.5

- **It does not hide wrong totals.** On {{silent_pages}} clear pages with one wrong total each, it copied the wrong total {{silent_as_printed}} times and silently corrected it {{silent_fixed}} times.
- **It leaves blotted-out numbers blank:** {{hidden_blank}} of {{hidden_cells}}.
- **On poor scans it guesses.** Across {{poor_cells}} numbers on poor scans it marked {{poor_unreadable}} as unreadable, and read {{poor_right}} correctly.

## Where it fails

- Numbers in no total cannot be proved. We say so, and never call them proved.
- Two misreads that cancel out in the same line can be accepted.
- If Patram loses a row, we do not know which number is which, so nothing on that page is looked at again.
- When a page is too damaged for the search to prove its answer, every number on it goes to review.
- The test pages contain only tables with row and column totals. The checks for GST, quantity × rate and amounts in words are built, but were tried only on pretend readings, never on Patram's.
- Re-reading needs the position of each number. We know it for our own pages. We have **not** built this for real scans.
{{failure_lines}}

## What we planned and did not do

The sealed test on printed errata pages, photographed pages, live uploads in the demo, a test with hidden instructions on the page, SROIE receipts, an errata sheet as a PDF, a one-command live re-run (`eval-live`), linking totals across a book, and teaching Patram from its own proven repairs. Our dev pages failed our own gate twice: {{gate_fit}} and then, on milder pages, {{gate_fit_2}} of Patram's mistakes were one simple slip, against a goal of 80%. We went on anyway and say so here. [docs/LOG.md](docs/LOG.md) has every problem, including this one.

## Credits

[Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) by BharatGen (Apache 2.0). [CORD](https://huggingface.co/datasets/naver-clova-ix/cord-v2) receipts (CC BY 4.0). Using totals to check OCR is an existing idea, and we compare against our own version of it. We did not run or copy footcheck or ledgerfix-ocr.
Built with help from Claude Code. Licence: Apache 2.0.

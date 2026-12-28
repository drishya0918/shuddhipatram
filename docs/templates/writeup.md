# Shuddhipatram: the machine that writes the errata sheet

## Problem
A clerk or auditor checking a scanned table has two worries. Did the software misread a number? Or is the paper itself wrong? Tools that only make totals agree mix the two up, and can hide a wrong total by reporting the right one.

## Approach
A page is treated like a noisy signal. Row totals, column totals, GST and amounts in words are built-in checks. For each number we separate what is **printed** from what **should** be there, and search for the values that best explain every reading while all equations hold, with as few paper mistakes as possible.

- **Looks.** Patram 1.5 reads the whole page. For doubtful numbers it reads the row, the column, and the number alone, twice, with nothing else visible.
- **Error model.** How each look goes wrong is learned on dev pages: digit mix-ups, dropped digits, extra digits.
- **Decoder.** An exact search in C++ with whole-number costs. It is checked against brute force on tiny documents (`make oracle`). When it runs out of steps it says so, and the page goes to review.
- **Verdicts.** Each number has a safety margin: how much worse the next best explanation is. "The paper does not add up" also needs both blind looks to agree on the printed figure, and evidence that this cell and not its neighbour is at fault.
- **Proof.** Every verdict is written to a file that a separate short program checks.

## Results
{{s1_pages}} test pages, {{s1_numbers}} numbers, six scan qualities. Cutoffs were frozen on {{dev_pages}} dev pages before scoring.

{{results_table}}

{{limit_sentence}} {{paper_sentence}} {{hid_sentence}} Difference from the strongest baseline ({{best_baseline}}), 95% range over pages: share right {{diff_right}}, share accepted {{diff_accepted}}, share wrong among accepted {{diff_wrong}}.

![Chart](submission/snapshots/chart.png)

**What got worse.** We accept fewer numbers than every other method here, and get slightly fewer right overall than Patram read once. {{equal_sentence}}

{{ablation_table}}

{{parts_sentence}}

{{receipt_sentence}}

## What we learned about Patram
It copied {{silent_as_printed}} of {{silent_pages}} wrong totals exactly as printed and silently corrected {{silent_fixed}}. It left {{hidden_blank}} of {{hidden_cells}} blotted-out numbers blank. But on poor scans it guessed: of {{poor_cells}} numbers it read {{poor_right}} correctly and marked {{poor_unreadable}} as unreadable.

## Failures and limits
{{failure_lines}}
- Two misreads that cancel out in one line cannot be seen by sums. Numbers in no total cannot be proved.
- If Patram loses a row, nothing on that page is looked at again.
- All table pages are drawn by us. Finding number positions on real scans is not built, so re-reading does not work there yet.
- Our dev pages failed our own gate twice: {{gate_fit}} and then, on milder pages, {{gate_fit_2}} of mistakes were simple slips (goal 80%). We went on anyway.
- The test pages contain only tables with row and column totals. The checks for GST, quantity × rate and amounts in words are built, but were tried only on pretend readings, never on Patram's.
- Patram ran in fp16, not its own bf16 format.
- Dropped for lack of time: the sealed errata test, photographed pages, live uploads, the hidden-instruction attack test, SROIE receipts, whole-book decoding, self-teaching. We did not run footcheck or ledgerfix-ocr.

## Prior work and what is ours
Using totals to check OCR is not new, and we compare against it. Ours: decoding the whole page at once with measured reading errors, separating a misread from a mistake on the paper, blind re-reads, and proof files anyone can check.

## Next steps
Add Patram's own confidence to our decoder, since each knows something the other does not. Look for sums in plain lines as well as tables. Find number positions on real scans, then run the sealed test on old government volumes that print their own errata pages.

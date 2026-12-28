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
36 test pages, 2308 numbers, six scan qualities. Cutoffs were frozen on 24 dev pages before scoring.

| Method | Numbers right | Accepted | Wrong among accepted | Wrong totals silently fixed |
|---|---|---|---|---|
| Patram once | 94.2% | 100.0% | 5.8% (134 of 2308) | 0 of 22 |
| Patram once, own confidence | 94.2% | 93.2% | 2.5% (53 of 2152) | 0 of 22 |
| 3-look vote | 93.3% | 93.4% | 4.6% (99 of 2156) | 0 of 22 |
| Patram once + totals repair | 93.8% | 91.6% | 2.0% (42 of 2115) | 16 of 22 |
| 3-look vote + totals repair | 93.1% | 94.4% | 4.9% (106 of 2178) | 16 of 22 |
| **Shuddhipatram** | 93.3% | 84.1% | 0.7% (13 of 1941) | 1 of 22 |
| Patram told to abstain | 94.2% | 100.0% | 5.8% (134 of 2308) | 0 of 22 |

Cutoffs were chosen on practice pages to keep errors under 1.0%. On the test pages Shuddhipatram stayed under that limit (0.7%); all 4 other methods with a cutoff went over it. It found 11 of 22 planted paper mistakes, with 1 false alarm. It accepted a corrected figure without saying so for 1 of the 22 paper mistakes; totals repair did this for 16. Difference from the strongest baseline (Patram once, own confidence), 95% range over pages: share right -2.8 to +0.5 points, share accepted -18.0 to -2.0 points, share wrong among accepted -3.8 to -0.5 points.

![Chart](submission/snapshots/chart.png)

**What got worse.** We accept fewer numbers than every other method here, and get slightly fewer right overall than Patram read once. At an equal share accepted (84.2%), Patram's own confidence was wrong on 0.2% and we were wrong on 0.7%, so its confidence sorts sure from unsure numbers better than our margin does. That cutoff could only be picked with the answers in hand.

| Without one part | Right | Accepted | Wrong among accepted | Paper mistakes found / false |
|---|---|---|---|---|
| nothing removed | 93.3% | 84.1% | 0.7% | 11 / 1 |
| no extra looks | 93.8% | 86.9% | 1.5% | 0 / 0 |
| no blind looks | 94.1% | 84.4% | 0.6% | 10 / 1 |
| every mix-up equally likely | 93.1% | 80.7% | 0.4% | 12 / 1 |
| paper almost never wrong | 93.7% | 84.3% | 0.5% | 5 / 0 |

Not every part earned its place: without the two blind looks we got 84.4% accepted, 0.6% wrong, about the same as with them, and with every mix-up equally likely we got 80.7% accepted, 0.4% wrong. The extra looks and allowing for paper mistakes are what find those mistakes.

We also ran 25 public CORD receipt photos, with one reading each. Patram found 142 of the 159 labelled numbers of three or more digits. Our sums proved none of them: Patram writes most of these receipts as plain lines, and we only look for sums in tables.

## What we learned about Patram
It copied 40 of 40 wrong totals exactly as printed and silently corrected 0. It left 36 of 36 blotted-out numbers blank. But on poor scans it guessed: of 1929 numbers it read 720 correctly and marked 0 as unreadable.

## Failures and limits
- 13 accepted numbers were wrong, on 6 of 36 pages.
- Planted paper mistakes that were not flagged: 11.
- At the poorest scan quality with the fewest accepted (level 0.32) only 63% of numbers were accepted.
- Pages where the search could not prove its answer, so every number went to review: 2.
- Two misreads that cancel out in one line cannot be seen by sums. Numbers in no total cannot be proved.
- If Patram loses a row, nothing on that page is looked at again.
- All table pages are drawn by us. Finding number positions on real scans is not built, so re-reading does not work there yet.
- Our dev pages failed our own gate twice: 68.5% and then, on milder pages, 69.7% of mistakes were simple slips (goal 80%). We went on anyway.
- The test pages contain only tables with row and column totals. The checks for GST, quantity × rate and amounts in words are built, but were tried only on pretend readings, never on Patram's.
- Patram ran in fp16, not its own bf16 format.
- Dropped for lack of time: the sealed errata test, photographed pages, live uploads, the hidden-instruction attack test, SROIE receipts, whole-book decoding, self-teaching. We did not run footcheck or ledgerfix-ocr.

## Prior work and what is ours
Using totals to check OCR is not new, and we compare against it. Ours: decoding the whole page at once with measured reading errors, separating a misread from a mistake on the paper, blind re-reads, and proof files anyone can check.

## Next steps
Add Patram's own confidence to our decoder, since each knows something the other does not. Look for sums in plain lines as well as tables. Find number positions on real scans, then run the sealed test on old government volumes that print their own errata pages.

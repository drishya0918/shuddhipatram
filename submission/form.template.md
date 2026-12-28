## Title
Shuddhipatram: the machine that writes the errata sheet for India's paper

## Theme
Track 3: Zero silent errors

## Description

**The problem.** A clerk or auditor checking a scanned table has two worries. Did the software misread a number? Or is the paper itself wrong? Tools that only make totals agree mix the two up.

**What we built.** Shuddhipatram (शुद्धिपत्रम्, "errata sheet") uses Patram 1.5 to read a page and then treats that page like a noisy signal. Row totals, column totals, GST and amounts in words are built-in checks. We search for the numbers that best explain everything Patram saw and everything that has to add up. When the answer is unsure, Patram looks again at only the doubtful numbers, with the neighbours hidden.

**What you get for each number.** Accept, repaired, send for review, abstain, or "the paper does not add up". Every decision carries a proof file that a separate small program can check.

**Results.** On {{s1_pages}} unseen test pages it accepted {{accepted_pct}} of numbers, and {{wrong_pct}} of those were wrong. Patram read once and trusted fully was wrong on {{once_wrong_pct}}. {{limit_sentence}} {{paper_sentence}} {{hid_sentence}} The pages are drawn by us at six scan qualities.

**What we learned about Patram.** It never silently corrected a wrong total ({{silent_fixed}} of {{silent_pages}}). On poor scans it guesses instead of saying it cannot read. {{receipt_sentence}}

**How Patram is used.** Full-page parsing to Markdown, re-reading a row, a column or one number alone, and its blanks as evidence that a number is unreadable. Patram does all the reading.

**Where it fails.** {{equal_sentence}} Numbers that belong to no total cannot be proved. Two misreads that cancel out cannot be seen. Re-reading works on our own pages; finding number positions on real scans is not built yet. The test pages contain only tables with row and column totals. The checks for GST, quantity × rate and amounts in words are built, but were tried only on pretend readings, never on Patram's. {{main_failure_sentence}}

**Who it is for.** Auditors, accounts offices, and researchers working with scanned public records.

**What already existed.** Using totals to check OCR is not new, and we compare against it. Our contribution is decoding the whole page at once with measured reading errors, separating a misread from a mistake on the paper, blind re-reads, and checkable proofs.

## Instructions to run

```
git clone {{repo_url}} && cd {{repo_name}}
python -m venv .venv && source .venv/bin/activate      # Python 3.12 or newer
pip install -r requirements.txt
make build && make eval && make verify
make demo      # then open http://localhost:8765
```
`make eval` prints every result from saved Patram answers. No GPU is needed.

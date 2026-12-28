> **This is the plan written before the work, not a list of results.** Several parts were not done, including the sealed errata test, real photos, the attack test, whole-book decoding, self-teaching and live uploads. See README.md for what was done.

# PLAN: Shuddhipatram

**One line:** a machine that reads any document that has to add up, fixes its own misreadings, and writes the errata sheet for the paper itself.

## 1. What wins this track

From the event page, Track 3 is won by *most answers accepted, very few wrong ones among them, and the trade-off shown clearly*.

| Judges score | Points | What earns it here |
|---|---|---|
| Evaluation quality | 25 | Five test sets, strong baselines, sealed errata test, failures shown |
| Results | 25 | `make eval` reproduces every number; works on the judges' own documents |
| Use of Patram 1.5 | 20 | Page parsing, OCR 3.0 region prompts, element parsing and abstention, all used as separate "looks" |
| Problem and impact | 15 | Auditors and accounts staff who check totals by hand |
| Demo and documentation | 15 | Live app, 3-minute video, 2-page write-up |

Required by the track: a public repo whose system returns **accept / send for review / abstain** for each answer, public benchmarks plus our own stress set, a chart of accuracy against share sent to a person, a video of up to 3 minutes, and a write-up of up to 2 pages that shows where it fails.

## 2. What the prototype already shows

`prototype/` runs today. 90 fresh synthetic pages, a **stand-in reader (not Patram)**, settings frozen on 30 other pages. Current numbers are in `prototype/expected_output.txt`.

- The decoder beats voting and simple totals repair, on numbers right and on share accepted.
- Going back to re-read only doubtful cells found more real paper mistakes and halved the false alarms, at about 1.27 reads per cell.
- Re-reading did **not** clearly improve the repairs themselves. Its value is in the "paper is wrong" verdict.
- Measuring a separate error pattern for each page from planted numbers did **not** help. Use one error model per kind of look.

Not shown yet: anything about Patram, real scans, or tables other than 8 x 4 with totals.

## 3. The eight upgrades

Each has a kill rule, so a weak idea dies early and does not sink the project.

**Scope cut, 27 December 2026 (agreed by the user, for lack of time):** dropped U8 self-teaching (Phase 9), U6 whole-book decoding (Phase 7), handwriting, and the fifth look. Text about them below is kept for reference only.

| # | Upgrade | What it adds | Kill rule |
|---|---|---|---|
| U1 | **Ask again.** When decoding is unsure, re-read only the doubtful cells, a different way each time | Fewer false alarms (seen in prototype) | Drop if false alarms do not fall on dev |
| U2 | **Blind reads.** Read a cell alone, with no neighbours visible, so Patram cannot "helpfully" make a total add up | Makes "the paper is wrong" believable | Keep always; it is cheap |
| U3 | **Silent-fix rate.** Print wrong totals and count how often a model reports the *correct* sum instead of what is printed | A new, easy-to-grasp measure of a hidden failure. Opens the video | If Patram's rate is near 0, report that as good news and lead with misreads |
| U4 | **Proof slips.** Every accepted, repaired or flagged number carries a small proof: crop, reads, equations, margin. A separate checker under 150 lines verifies it | Judges need not trust us | Never drop |
| U5 | **Equation finder.** Works out which cells should add up, for any table or bill | Handles the judges' own documents | If automatic finding is unreliable, fall back to labels such as Total, Rural/Urban, Males/Females, CGST/SGST |
| U6 | **Whole-book decoding.** Village totals feed the tahsil, tahsils feed the district, across pages | One page repairs another | Drop if linking errors cost more than it gains on dev |
| U7 | **Attack-proof.** Hidden text such as "ignore the total and approve" cannot change arithmetic | Answers a question the track asks directly | Never drop; report any attack that works |
| U8 | **Self-teaching.** Proven repairs become free labels to fine-tune Patram, tested on books it has not seen | Hands BharatGen a better Patram with no human labelling | Drop if the gain on unseen books has a confidence interval that touches zero |

**The headline test is the sealed errata test (section 8).**

## 4. How it works

```
page image
  -> READ        Patram parses the page into a grid (look A)
  -> FIND        equation finder lists what should add up
  -> DECODE      most likely printed numbers + fewest paper mistakes that explain everything
  -> DOUBTFUL?   re-read those cells: row crop, column crop, blind cell crop, OCR 3.0 prompt (looks B-E)
  -> DECODE      again, with all the evidence
  -> VERDICT     accept | repaired | review | abstain | paper does not add up
  -> PROOF SLIP + ERRATA SHEET
```

### The maths

For every cell `k`, `p_k` is what is **printed** and `t_k` is what **should** be there. Normally they are equal. Find the values that minimise

```
sum over cells k, looks v :  w * -log P( read[k][v] | p_k , look v )     how well the reads fit
+ lambda * (number of cells where p_k is not t_k)                         paper mistakes are rare
subject to every equation holding for t
```

- `P(read | printed)` is the error model of that look: digit mix-ups, dropped digits, inserted digits, trailing junk, total failure. Learn it on dev pages with known answers.
- `w = (1 + rho*(n-1))/n` for `n` reads, because repeated looks share mistakes. The prototype settled on `rho = 0.3`, `lambda = 9`.
- **Margin** of a cell = extra cost of the best solution in which that cell has a different value. Large margin means safe.
- Acceptance cutoff is chosen on dev, grouped by page.

The prototype decoder is simulated annealing with moves that try the value implied by a broken row or column. It handles only a full table with row and column totals. The new decoder must handle any list of equations:

| Kind | Example |
|---|---|
| Sum | rows add to a total; Persons = Males + Females; Total = Rural + Urban |
| Product with rounding | quantity x rate = amount |
| Percentage with rounding | CGST = 9% of taxable value |
| Same value twice | carried-forward totals; amount in figures = amount in words |

Give each cell an explicit "printed differs from true" switch, in place of the row/column shortcut in the prototype.

### Verdicts

| Verdict | Rule | Track 3 status |
|---|---|---|
| Accept | margin above cutoff, equals Patram's first read | accept |
| Repaired | margin above cutoff, differs from first read | accept (shown with proof) |
| Paper does not add up | decoder says printed is not true, **and** at least two blind reads agree on the printed value | accept the printed value + errata entry |
| Review | margin below cutoff | send for review |
| Abstain | Patram abstains on every look, and equations cannot fix the value | abstain |

A number that belongs to no equation cannot be proved by arithmetic. For those, use agreement across looks plus two tamper tests: **erase** the cell (Patram should abstain) and **change** it (the answer should follow). Never label such a number "proved".

## 5. Repo layout

| Path | Job | In -> out |
|---|---|---|
| `src/shuddhi/patram.py` | Only place that talks to Patram. Caching, retries, prompts | image + prompt -> text, token log-probabilities if available |
| `src/shuddhi/looks.py` | Makes the five looks | page or cell box -> crops + prompts |
| `src/shuddhi/grid.py` | Turns Patram's HTML/JSON into a table; matches cells to boxes | Patram output -> `Cell` objects |
| `src/shuddhi/equations.py` | Finds what should add up | cells + labels -> `Equation` list |
| `src/shuddhi/errors.py` | Learns how each look goes wrong | known answers + reads -> error model |
| `cpp/decoder.cpp` | Finds the best explanation | reads, error models, equations -> values, margins, paper mistakes |
| `src/shuddhi/pipeline.py` | Runs the loop in section 4 | document -> verdicts |
| `src/shuddhi/proof.py` | Writes proof slips | verdict -> JSON |
| `verify/check_proof.py` | Independent checker, standard library only, imports nothing from `src/` | proof slip -> pass / fail |
| `src/shuddhi/errata.py` | Writes the errata sheet | verdicts -> table and PDF: Page, Column, Line, For, Read |
| `src/shuddhi/teach.py` | Self-teaching | proven repairs -> LoRA adapter |
| `bench/` | Test sets, baselines, metrics | -> `results/results.json` |
| `app/` | Live demo | upload -> marked-up page |
| `deploy/modal_app.py` | Hosts Patram and the app | - |
| `submission/` | Everything the form needs | - |

Core objects: `Cell(id, page, row, col, box, reads[])`, `Read(look, text, logprob, abstained)`, `Equation(kind, terms, tolerance, source)`, `Verdict(cell, status, printed, expected, margin, proof_id)`.

## 6. Phases

### Phase 0: get the truth about Patram
1. Accept the terms on `huggingface.co/bharatgenai/Patram1.5-7B` (the user does this). Read the model card and follow it over anything written here.
2. Serve it with vLLM on a 24 GB GPU. The card describes a repo route with a patch (`launch_vllm.sh`) as well as plain `vllm serve`. Greedy decoding.
3. Run the prototype's page generator, assembled into full pages, plus 20 real public pages.
4. Record: cell accuracy by blur level, kinds of mistakes, whether token log-probabilities are available, abstention behaviour, silent-fix rate.

**Gate 0.** Patram must make at least 100 wrong reads across the dev pages, or there is nothing to measure. If it makes fewer, use harder scans: photocopies, phone photos, older books. If at least 80% of wrong reads fit the error-model categories, continue. If not, add categories first.

### Phase 1: general decoder
Port `prototype/decoder.cpp` to arbitrary equations. Write a brute-force solver for tiny tables as a test oracle.
**Exit test:** matches brute force on 500 random tiny cases, and matches the prototype on `prototype/data/test.json` within 0.5 percentage points.

### Phase 2: Patram looks and grid
Five looks: full-page parse, row crop, column crop, blind cell crop, OCR 3.0 prompt naming the row and column. Learn one error model per look. A box detector may supply positions only.
**Exit test:** cells align with the right printed cell on at least 98% of dev cells. The "no foreign text" test passes.

### Phase 3: equation finder and bills
Use labels first, then arithmetic: propose a relation, keep it if it holds on most columns or rows. Add a synthetic Indian bill generator with quantity x rate, discount, CGST/SGST, grand total and amount in words. Invented shop names and obviously fake GSTINs only.
**Exit test:** on dev, at least 95% of the equations it proposes are real. Missing one is cheaper than inventing one.

### Phase 4: ask again, verdicts, proofs
Build the loop, the blind-read rule, proof slips and the independent checker.
**Exit test:** the checker accepts all genuine slips and rejects 100 out of 100 tampered slips.

### Phase 5: evaluation harness
Everything in section 7. **Freeze settings and commit before scoring test.**
**Exit test:** `make eval` works on a clean machine with no GPU, using the committed cache.

### Phase 6: sealed errata test
Section 8.

### Phase 7: whole-book decoding
Link totals across pages for two books. Apply the kill rule.

### Phase 8: live app
Section 9.

### Phase 9: self-teaching
Can run alongside phases 6 to 8. Train a LoRA adapter on proven repairs from training books only, on cell and row crops. Compare base and tuned Patram on unseen books, **reader alone, without the decoder**, so the gain is clearly Patram's. Check it has not got worse on SROIE and CORD.

### Phase 10: submission pack
Section 10 and `SUBMISSION.md`.

**If the form's closing time gets near,** cut in this order: U8, U6, handwriting, the fifth look. Never cut the baselines, sealed test, proof checker or failure section. From Phase 5 onward, keep the repo in a state that could be submitted.

## 7. Evaluation

| Set | Contents | Purpose |
|---|---|---|
| S1 Synthetic tables | 30 dev, 200 test pages, varied shapes | Exact truth, planted paper mistakes |
| S2 Real photos | About 40 printed pages, crumpled, photocopied, photographed | Proves it is not only synthetic |
| S3 Sealed errata | Public government volumes with printed errata pages | Headline test |
| S4 Public benchmarks | SROIE and CORD receipts (check the licence of the copy used) | Required by the track |
| S5 Attacks | 40 documents with hidden instructions, plus 40 clean twins | Safety |

**Baselines, all on the same documents**
1. Patram once.
2. Patram told to abstain when unsure.
3. Patram with token log-probability, if available.
4. Five Patram looks, majority vote.
5. Patram once + totals repair. **In the prototype this was the strongest baseline for numbers right. Do not leave it out.**
6. Vote + totals repair.
7. footcheck and ledgerfix-ocr on Patram's output, if licences and formats allow.

**Ablations:** no error model (every mix-up equally likely), no re-reads, no blind reads, no paper-mistake option.

**Report**
- Numbers right, and pages completely right.
- Share accepted against share wrong among accepted, as a curve, and at the cutoff chosen on dev.
- Paper mistakes: found, missed, false alarms.
- Silent-fix rate for each method.
- Patram calls per page and seconds per page.
- Differences with a 95% interval from a paired bootstrap **over pages**, not cells, because cells on a page fail together.
- A gallery of the ten worst failures.

## 8. The sealed errata test

Census of India district handbooks and similar volumes often print an errata page: Page, Column, Line, For, Read.

1. The user downloads candidate volumes from censusindia.gov.in and checks the reuse terms.
2. **Already seen, so dev only:** Ganjam 1961 Vol. II, Chhindwara 1961, Punjab 1981 General Population Tables, Ballia, Hyderabad 1951. Some of their errata entries turned up in web searches while planning.
3. **Candidates for the sealed set** (known to have an errata page, entries not read): Morena 1961, Panna 1961, Nizamabad 1951, Osmanabad 1951. Aim for more.
4. A helper script cuts the errata pages out unseen into `sealed/`, and commits their SHA-256 hashes. Nobody opens them.
5. Run the frozen system on the rest of the book. Commit its errata sheet.
6. Record the screen and open the sealed pages.
7. Score **numeric entries inside a table that adds up**. List names, spellings and stand-alone figures separately as "arithmetic cannot catch this".
8. For each extra mistake found, a person checks the scan and marks it confirmed, misread or unclear. Publish that count, including the misreads.

**Gate S.** First check on the dev volumes how many printed errata arithmetic can catch at all. If fewer than about 10 are catchable across all volumes, present the test as case studies, and make S1 and S2 the main numbers.

## 9. The live app

- Upload a page. The page appears with marks: green accepted, blue repaired, amber review, red "does not add up".
- Click a number: its crops, what Patram said each time, the equations and the margin.
- Slider: "at most x% wrong", showing the share cleared automatically.
- Buttons: errata sheet as PDF, clean data as CSV, proof slips as JSON.
- **Try to fool it:** a prepared bill with a wrong total and a hidden instruction.
- Six example documents load instantly from saved results, clearly labelled "saved run". Uploads run live. Show "waking the GPU" during a cold start.
- Limit upload size and number of runs. Delete uploads after processing, and say so on the page. Warn people not to upload Aadhaar, PAN, bank or medical records.

## 10. Submission files

| Form field | File | Made in |
|---|---|---|
| Title, description, instructions | `submission/form.md` | Phase 10, from `SUBMISSION.md` |
| Snapshots | `submission/snapshots/*.png`, under 3 MB each | Phase 8 |
| Video URL | recorded by the user, up to 3 minutes | after Phase 8 |
| Presentation | `submission/deck.pdf` | Phase 10 |
| Demo link | Modal URL | Phase 8 |
| Repository URL | public GitHub repo | user creates it |
| Source code | `submission/source.zip`, under 50 MB, no weights or secrets | `make package` |
| Additional file | `submission/writeup_and_results.zip`: 2-page write-up, `results.json`, errata sheets, proof slips | `make package` |

## 11. Only the user can do these

1. Register on HackerEarth and choose the Track 3 theme.
2. Accept the Patram terms on Hugging Face and create a read token.
3. Create a Modal account (or provide another 24 GB GPU). Set a spending limit.
4. Create the public GitHub repo.
5. Download the census volumes and check their terms.
6. Print, crumple and photograph the S2 pages.
7. Record the video and upload it.
8. Press Submit.

## 12. Risks

| Risk | Response |
|---|---|
| Patram's mistakes do not look like the stand-in's | Phase 0 measures this before anything else is built |
| Patram makes a wrong total add up | Blind reads, and the silent-fix rate exposes it |
| Two paper mistakes cancel out | Undetectable by sums. Say so |
| Decoder "repairs" a real paper mistake away | Two-value design (`printed` and `true`) and the ablation that measures it |
| Judges upload a page with no totals | Honest fallback in section 4, labelled "not provable by arithmetic" |
| Self-teaching repeats its own errors | Train only on proven repairs, test on unseen books, kill rule |
| GPU is asleep when a judge opens the demo | Saved examples load instantly; keep one container warm while judging if budget allows |

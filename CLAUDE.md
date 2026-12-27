# CLAUDE.md: rules for this repo

Project: **Shuddhipatram** (शुद्धिपत्रम्, "errata sheet"). Patram 1.5 reads a document. We decode the page, repair Patram's misreads, and list the mistakes the paper itself contains.
Entry for the Patram Innovision Hackathon by BharatGen, **Track 3: Zero silent errors**. The form closes **28 December 2026, 11:59 PM IST**.

Read `PLAN.md` before writing code. Work one phase at a time. A phase is finished only when its exit test passes.

## Rules that must never be broken

1. **Patram does all the reading.** Other tools may find boxes, crop, straighten or draw. No text from another OCR engine may reach the decoder in the real system. Keep a test that proves this.
2. **Never write a number by hand.** Every number in the README, deck, write-up, video captions and form comes from `results/results.json`. `scripts/fill_submission.py` fails if a placeholder is left empty.
3. **The prototype's numbers are not Patram's numbers.** `prototype/` used a stand-in reader on synthetic tables. Never quote them as project results.
4. **Tune on dev, score test once.** Freeze settings in `configs/frozen.yaml`, commit, then run test. If test is run again after a change, say so in `docs/LOG.md` and in the write-up.
5. **Safe data only.** Synthetic, public or clearly permitted documents. Never real Aadhaar, PAN, bank or medical records. Never train on benchmark test data.
6. **Never accuse anyone.** The output says "this figure does not add up". It never says fraud, scam or name of a culprit.
7. **Report failures.** Every result table shows what got worse as well as what got better.
8. **Do not copy code from footcheck, ledgerfix-ocr or OpenIndica-Census.** Run them as baselines if their licences allow, and credit them.

## Engineering

- Python 3.11+, `venv`, `requirements.txt` with pinned versions, `pyproject.toml`, `pytest`. C++17 for the decoder.
- Cache every Patram call on disk, keyed by image hash + prompt + settings. Commit the evaluation cache so judges can re-run without a GPU.
- Greedy decoding for Patram, fixed seeds everywhere.
- `make eval` must print the full results table from the cache. `make eval-live` calls Patram again.
- Small commits, imperative messages, noreply email. Never commit `.env`, tokens or private documents.
- Log every problem and its fix in `docs/LOG.md`.
- When you create a file, tell the user in two or three plain sentences what it does, what goes in, what comes out and why it is needed. Give the whole file at once.

## When to stop and ask the user

- Anything needing a login, token, payment or public posting (Hugging Face, Modal, GitHub, YouTube, HackerEarth).
- A gate in `PLAN.md` fails.
- You are about to open a sealed errata page.

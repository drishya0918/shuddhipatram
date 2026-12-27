# Log

## 27 December 2026

- **Phase 0 started.** Gate 0 is NOT EVALUATED: Patram has not been run yet.
- **No local GPU that can run full Patram** (see the correction below). It needs a rented 24 GB GPU.
- **Patram's prompts are behind the access gate.** The public model page names the features but gives no prompt text. `configs/prompts.json` is marked `provisional` until the gated example files are read; every report says so.
- **`launch_vllm.sh` starts Docker**, according to the model page. That may not work inside Modal, so its settings may have to be copied into a Modal image. To be checked once the file is readable.
- **Prototype error model is too forgiving for Gate 0.** It calls any same-length reading a digit mix-up. `bench/phase0.py` uses a strict rule: one simple slip, or it is "unexplained".
- **Layout failures are counted apart from wrong reads.** One lost row would otherwise look like many misread numbers and pass Gate 0 falsely.
- **Unreadable marks and blanks are not counted as wrong reads.** They are reported separately.
- **No `make` on this Windows PC**, and the local g++ is a 32-bit version 6.3. Use Docker for C++ work.
- **The prototype does not reproduce `expected_output.txt` exactly.** Baseline rows match. Decoder rows move with compiler flags alone (same machine, same code, same Python packages). "Decoder + re-reads", accepted / wrong among accepted: expected 0.973 / 0.0051; `-O3 -march=native -ffast-math` 0.933 / 0.0005; `-O3` 0.984 / 0.0093. These are prototype numbers from a stand-in reader, not Patram results.
  - Numbers right barely moves (0.978 to 0.980), so the decoding is steady. The acceptance cutoff is what moves: it is picked from only 30 dev pages.
  - Fix for Phase 1: use plain `-O3` (no `-ffast-math`) as the reference build, and choose the cutoff in a steadier way.
- **Correction: this PC does have an NVIDIA GPU**, an RTX 4060 Laptop with 8 GB. Windows lists it as not present, so it seems to be switched off. Patram's weights are about 15.5 GB, so the full model still does not fit. A shrunk 4-bit copy might, but it could make different mistakes, so it must not be used for Gate 0 or results.
- **Scope cut agreed by the user:** self-teaching, whole-book decoding, handwriting and the fifth look are dropped. See PLAN.md section 3.
- **Placeholder prompt replaced with Patram's own**, `Parse this document page to HTML code.`, from the gated example file. No Patram run was made with the placeholder.
- **Modal server written.** It patches vLLM 0.30.0 inside the image, as the model's own `register_arch.py` allows, so Docker-in-Modal is not needed. It has no public address. It has not been run yet.
- **The model repository's `generation_config.json` turns on random sampling** (temperature 0.2). Our client always sends temperature 0.
- **Modal refuses any app that mentions a GPU until the account has a payment method** (seen with A10G and L4). The weight copy is now its own GPU-free app, `deploy/download_weights.py`.
- **Background runs piped through `tail` hid a failure** by reporting exit code 0. Later runs keep the real exit code.
- **Gate 0 moves to Kaggle (user's choice)**, on two free T4 GPUs, with the model's own Transformers route. The Modal server stays in the repo, unused.
- **T4 cards have no native support for Patram's number format (bf16).** The first run compares fp16 and bf16 on a few pages, after a check against the model's own sample page. The precision used must be stated with the Gate 0 result.
- **How Patram was run is now part of every saved answer's key**, so answers from different setups cannot mix.
- **Gate 0 now needs every dev page, not every page.** Missing pages in the other sets are reported but do not block it.
- **Kaggle cannot host the live demo.** Still to be solved.

### Phase 1: general decoder (`cpp/decoder.cpp`)

All numbers here come from tiny made-up documents or the prototype's stand-in reads. **None are Patram results.**

- **Changed method:** exact search with whole-number costs instead of random moves. Windows (32-bit g++ 6.3) and Linux (g++ in python:3.13) gave the same fingerprint on the 90 prototype pages.
- **Exit test, part 1, brute force:** 500 tiny documents: 491 match fully, 9 ran out of steps and said so, 0 wrong. In those 9 the chosen answer has the right cost and the safety margin is reported too low, never too high.
- **Exit test, part 2, prototype within 0.5 points on numbers right:** no re-reads 0.9746 against 0.9785; with re-reads 0.9770 against 0.9800. Reference is the prototype built with plain `-O3`. Passed.
- **It failed first.** Earlier versions were 0.9 and then 0.7 points behind with re-reads. The gap was on 5 or 6 very badly misread pages where the search cannot finish. The decoder was improved while looking at these same 90 pages, so part 2 is not an independent test.
- **What got worse than the prototype:** numbers right is slightly lower, false "paper is wrong" flags rose from 17 to 29, and re-reads rose from 1.27 to 1.49 per cell. Flags need the two-blind-reads rule of Phase 4.
- **Bugs brute force caught:** rounded tax with a blank cell was called impossible; an unreadable cell hid a cheaper explanation; a product with both factors wrong claimed too much safety. All fixed.
- **Rule kept in code:** if the best answer on a page is not proven, every number on that page gets a safety margin of 0.

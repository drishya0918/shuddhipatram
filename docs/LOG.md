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

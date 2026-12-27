# Log

## 27 December 2026

- **Phase 0 started.** Gate 0 is NOT EVALUATED: Patram has not been run yet.
- **No local GPU.** This PC has Intel graphics only. Patram needs a rented 24 GB GPU.
- **Patram's prompts are behind the access gate.** The public model page names the features but gives no prompt text. `configs/prompts.json` is marked `provisional` until the gated example files are read; every report says so.
- **`launch_vllm.sh` starts Docker**, according to the model page. That may not work inside Modal, so its settings may have to be copied into a Modal image. To be checked once the file is readable.
- **Prototype error model is too forgiving for Gate 0.** It calls any same-length reading a digit mix-up. `bench/phase0.py` uses a strict rule: one simple slip, or it is "unexplained".
- **Layout failures are counted apart from wrong reads.** One lost row would otherwise look like many misread numbers and pass Gate 0 falsely.
- **Unreadable marks and blanks are not counted as wrong reads.** They are reported separately.
- **No `make` on this Windows PC**, and the local g++ is a 32-bit version 6.3. Use Docker for C++ work.

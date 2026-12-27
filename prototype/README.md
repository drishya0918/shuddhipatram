# Prototype

A small working version of the decoder, on synthetic tables, with a stand-in reader (RapidOCR). **These are not Patram results.**

| File | What it does |
|---|---|
| `make_pages.py` | Draws blurry tables with known answers, reads each cell five ways, saves the reads. Some pages carry a planted paper mistake. |
| `decoder.cpp` | Takes the reads and finds the most likely printed numbers, how safe each one is, and which cells the paper itself got wrong. |
| `evaluate.py` | Scores the decoder against simpler methods. Settings come from `data/dev.json`; `data/test.json` was scored after they were frozen. |
| `data/*.json` | Saved reads: 30 development pages and 90 test pages. |
| `expected_output.txt` | What `evaluate.py` should print. |

Run it (about 5 minutes on two CPU cores, no GPU):

```
pip install numpy scikit-learn
g++ -O3 -march=native -ffast-math -w decoder.cpp -o decoder
python evaluate.py
```

Tiny differences between machines are normal, because `-march=native` and `-ffast-math` change rounding.

Known limits: only tables of 8 rows and 4 columns with totals; at most one planted paper mistake per page; at 1.27 reads per cell it still raises 17 false alarms over 90 pages.

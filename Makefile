PY ?= python
export PYTHONPATH := src:.

build:            ## compile the decoder
	mkdir -p out && g++ -O3 -std=c++17 cpp/decoder.cpp -o out/decoder

eval: build       ## every result, from saved Patram answers
	$(PY) -m bench.evaluate test

eval-live: build  ## ask a running Patram server again (set PATRAM_URL); needs a GPU somewhere
	$(PY) -m bench.evaluate live

verify:           ## check every proof file with the independent checker
	$(PY) verify/check_proof.py results/proofs/*.json --cache cache/patram

test: build       ## everyday tests
	$(PY) -m pytest -q

oracle: build     ## 500 tiny documents against brute force
	$(PY) -m tests.brute_force 500

demo:             ## saved-run demo
	$(PY) -m http.server 8765 --directory app

submission:       ## fill every text from the results, then make pictures and PDFs
	$(PY) scripts/failures.py && $(PY) scripts/build_demo.py && $(PY) scripts/chart.py && $(PY) scripts/fill_submission.py
	$(PY) scripts/errata_pdf.py && $(PY) scripts/make_pdfs.py snapshots && $(PY) scripts/make_pdfs.py pdfs

package:          ## zips for upload, with a check for tokens
	$(PY) scripts/package.py

.PHONY: build eval eval-live verify test oracle demo submission package

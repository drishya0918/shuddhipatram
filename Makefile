PY ?= python
export PYTHONPATH := src:.

build:            ## compile the decoder
	mkdir -p out && g++ -O3 -std=c++17 cpp/decoder.cpp -o out/decoder

eval: build       ## every result, from saved Patram answers
	$(PY) -m bench.evaluate test

verify:           ## check every proof file with the independent checker
	$(PY) verify/check_proof.py results/proofs/*.json --cache cache/patram

test: build       ## everyday tests
	$(PY) -m pytest -q

oracle: build     ## 500 tiny documents against brute force
	$(PY) -m tests.brute_force 500

demo:             ## saved-run demo
	$(PY) -m http.server 8765 --directory app

.PHONY: build eval verify test oracle demo

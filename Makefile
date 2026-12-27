PY ?= python
export PYTHONPATH := src:.

build:            ## compile the decoder
	mkdir -p out && g++ -O3 -std=c++17 cpp/decoder.cpp -o out/decoder

test: build       ## everyday tests
	$(PY) -m pytest -q

oracle: build     ## Phase 1 exit test: 500 tiny documents against brute force
	$(PY) -m tests.brute_force 500

.PHONY: build test oracle

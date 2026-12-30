PYTHON ?= python3.13
export PYTHONPATH := .
export GOCACHE := $(CURDIR)/.cache/go
export MPLCONFIGDIR := $(CURDIR)/.cache/matplotlib
export XDG_CACHE_HOME := $(CURDIR)/.cache

.PHONY: build test fuzz benchmark tools profile report
build:
	mkdir -p bin
	go build -trimpath -o bin/u8rank ./cmd/u8rank

test: build
	test -z "$$(gofmt -l *.go cmd benchmarks/measure benchmarks/stream)"
	go vet ./...
	go test -count=1 ./...
	$(PYTHON) scripts/freeze.py
	$(PYTHON) tests/reference_test.py -v
	node js/test.mjs
	$(PYTHON) tests/interop.py
	$(PYTHON) tests/negative.py
	$(PYTHON) reference/math_model.py > .cache/capacity.csv
	$(PYTHON) tests/capacity.py
	$(PYTHON) scripts/demo.py --check
	$(PYTHON) tests/consumer.py

fuzz:
	go test -run='^$$' -fuzz=FuzzDecode -fuzztime=10s -parallel=2 .

tools: build
	go build -trimpath -o bin/measure ./benchmarks/measure
	go build -trimpath -o bin/stream ./benchmarks/stream

profile:
	go test -run='^$$' -bench=BenchmarkPaths -benchtime=250ms -benchmem -count=5 . > benchmarks/results/paths.txt

benchmark: tools
	$(PYTHON) reference/math_model.py > benchmarks/results/capacity.csv
	$(PYTHON) benchmarks/pilot.py > benchmarks/results/pilot-baselines.txt
	$(PYTHON) benchmarks/constraints.py
	$(MAKE) profile
	$(PYTHON) benchmarks/run.py
	$(PYTHON) benchmarks/memory.py
	$(MAKE) compression
	$(MAKE) report

report:
	$(PYTHON) benchmarks/report.py

.PHONY: compression
compression:
	$(PYTHON) benchmarks/transport.py
	$(PYTHON) benchmarks/compression_plot.py

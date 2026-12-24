SHELL := /bin/bash
export PATH := $(CURDIR)/.tools/bin:$(PATH)
export ANTT_CACHE_DIR := $(CURDIR)/.tools/proof-cache
RATTLE := .tools/rattle/rattle
JOBS ?= 2

.PHONY: solver demo test spec libraries setup bootstrap host proof check analyze verify paper status
setup:
	bash scripts/setup.sh

bootstrap: setup
	@if [[ ! -x $(RATTLE)/build/rattle ]]; then \
	    if pgrep -f "^/bin/bash \./bootstrap\.sh" >/dev/null; then echo "Bootstrap already running. Use make status."; exit 1; fi; \
	    set -eo pipefail; cd $(RATTLE); \
	    JOBS=$(JOBS) CARGO_BUILD_JOBS=6 RAYON_NUM_THREADS=6 nice -n 8 ./bootstrap.sh 2>&1 | tee ../../bootstrap.log; \
	fi

host:
	@mkdir -p .tools
	gcc -std=c11 -Wall -Wextra -Werror -O2 -fno-fast-math -ffp-contract=off -frounding-math checks/fp.c -lm -o .tools/fp-check
	.tools/fp-check

spec:
	@test -x .tools/bin/antt || { echo "AnTT needs bootstrap stage 0"; exit 1; }
	cd proof && antt check -j $(JOBS) --no-cache src/Solver

proof:
	@test -L proof/src/Reduction.antt && test proof/src/Reduction.antt -ef kernel/specs/Lib.antt
	@test -x .tools/bin/antt || { echo "AnTT needs bootstrap stage 0"; exit 1; }
	cd proof && antt check -j $(JOBS) --no-cache src

check: host proof

libraries:
	antt check -j $(JOBS) --no-cache $(RATTLE)/logic/semantics/ieee/tests/src
	antt check -j $(JOBS) --no-cache $(RATTLE)/logic/floats/src

analyze:
	bazel --batch build --nobuild //kernel:reduction //solver:solve

solver:
	bazel --batch build //solver:solve

demo: solver
	bazel-bin/solver/solve --square 3 0 2 1 1 -2 -3 3 -1 2 3 0 -1 1e-12
	bazel-bin/solver/solve 3 0 0 1 1 0 1.3877787807814457e-17

test: solver
	python3 -B checks/solver.py
	python3 -B checks/square.py

verify: check
	@test -x .tools/bin/rattle || { echo "Rattle bootstrap is incomplete"; exit 1; }
	bazel --batch build //kernel:reduction //solver:solve
	python3 -B checks/solver.py
	python3 -B checks/square.py

paper: verify
	python3 -B checks/check-solver.py

status:
	@tail -n 6 .tools/bootstrap.log
	@for tool in bazel antt rattle; do if [[ -x .tools/bin/$$tool ]]; then echo "$$tool available"; else echo "$$tool pending"; fi; done

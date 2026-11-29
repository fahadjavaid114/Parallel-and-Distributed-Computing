MPICC ?= mpicc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Wpedantic
PROGRAMS = q1a_chain q1b_ring q1c_exchange q2a_sum q2b_primes q2c_matvec
TARGETS = $(addprefix bin/,$(PROGRAMS))

.PHONY: all check
all: $(TARGETS)

bin/%: %.c common.h
	mkdir -p bin
	$(MPICC) $(CFLAGS) $< -o $@

check: all
	python3 verify.py


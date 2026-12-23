CXX ?= g++
CXXFLAGS ?= -std=c++20 -O3 -march=native -Wall
all: build/pilot build/cyclic build/forever build/scout build/checkplan build/policy build/dsweep build/replies build/initiative build/checkinitiative build/variation build/delay build/assemble build/reduce build/streamwide build/spread build/stream build/emitvec build/vector build/exact build/threshold build/seek build/sweep build/zone build/emit build/verify

build:
	mkdir -p build

build/exact: exact.cpp | build
	$(CXX) $(CXXFLAGS) -fopenmp $< -o $@

build/pack/exact: exact.cpp | build
	mkdir -p build/pack
	$(CXX) $(CXXFLAGS) -fopenmp -DEXACT_PACK=1 $< -lzstd -o $@

build/threshold: threshold.cpp attractor.hpp | build
	$(CXX) $(CXXFLAGS) -fopenmp $< -lzstd -o $@

build/seek: seek.cpp board.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/sweep: sweep.cpp dual.hpp attractor.hpp workbuf.hpp runs.hpp | build
	$(CXX) $(CXXFLAGS) -fopenmp $< -lzstd -o $@

build/zone: zone.cpp scout.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/audit: audit.cpp zone.cpp scout.hpp seek.cpp board.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

test: all build/audit build/auditvec build/auditwide build/auditend build/verifyboth build/verifyslow
	python3 test_verifier.py build/verify build/verifyboth build/verifyslow
	python3 test_batch.py
	python3 test_odds.py verifyboth verifyslow
	python3 test_initiative.py build
	python3 test_replies.py --all-checkers
	python3 test_lead.py --all-checkers
	python3 test_supplies.py --files
	python3 validate.py --deep

build/emit: zone.cpp scout.hpp journal.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) -DJOURNAL $< -o $@

build/verify: verify.cpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/vector: zone.cpp scout.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK $< -o $@

build/emitvec: zone.cpp scout.hpp journal.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK -DJOURNAL $< -o $@

build/auditvec: audit.cpp zone.cpp scout.hpp seek.cpp board.hpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK $< -o $@

build/stream: zone.cpp scout.hpp tape.hpp questions.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) -DJOURNAL -DTAPE -DVECTOR_BANK $< -o $@

build/reduce: reduce.cpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/assemble: assemble.cpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/spread: zone.cpp scout.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK -DSPREAD $< -o $@

build/streamwide: zone.cpp scout.hpp board.hpp tape.hpp questions.hpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK -DSPREAD -DJOURNAL -DTAPE $< -o $@

build/auditwide: audit.cpp zone.cpp scout.hpp board.hpp seek.cpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK -DSPREAD $< -o $@

build/verifyboth: verify.cpp | build
	$(CXX) $(CXXFLAGS) -DCHECK_BOTH $< -o $@

build/verifyslow: verify.cpp | build
	$(CXX) $(CXXFLAGS) -DSLOW_CHECK $< -o $@

build/auditend: auditend.cpp finale.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/delay: delay.cpp zone.cpp scout.hpp tape.hpp questions.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK $< -o $@

build/variation: variation.cpp board.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/auditprefix: auditprefix.cpp board.hpp verify.cpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

test-split: build/auditprefix
	python3 test_split.py

build/initiative: initiative.cpp board.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/checkinitiative: checkinitiative.cpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/replies: replies.cpp zone.cpp scout.hpp tape.hpp questions.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK $< -o $@

build/widex: exact.cpp | build
	$(CXX) $(CXXFLAGS) -fopenmp -DWIDE_EXACT $< -o $@

build/dsweep: dsweep.cpp dscore.hpp dwork.hpp dual.hpp attractor.hpp | build
	$(CXX) $(CXXFLAGS) -fopenmp $< -lzstd -o $@

test-distance: build/dsweep build/widex build/sweep
	python3 test_distance.py --large

test-buffers: build/threshold build/sweep test-runs
	python3 test_buffers.py --large

build/policy: policy.cpp exact.cpp | build
	$(CXX) $(CXXFLAGS) policy.cpp -lzstd -o $@

build/checkplan: checkplan.cpp | build
	$(CXX) $(CXXFLAGS) checkplan.cpp -o $@

test-policy: build/pack/exact build/exact build/policy build/checkplan
	python3 test_policy.py
	python3 test_mixed_policy.py
	python3 test_half.py --large

test-delay: build/verify build/delay
	python3 test_delay.py

test-teams: build/threshold build/sweep
	python3 test_teams.py --large

test-stocks: build/exact build/widex build/sweep build/threshold
	python3 test_stockboundary.py --large

.PHONY: test-policy test-delay test-buffers test-teams test-stocks

build/test_runs: test_runs.cpp runs.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

test-runs: build/test_runs
	build/test_runs

.PHONY: test-runs

build/safewall: safewall.cpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

test-safewall: build/safewall
	build/safewall

.PHONY: test-safewall

build/auditreserve: auditreserve.cpp finale.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

test-reserve: build/auditreserve
	python3 reserve.py
	@set -e; for nums in '9 20' '8 14' '7 10' '7 12' '6 8'; do \
		build/auditreserve $$nums 1 128; \
		build/auditreserve $$nums 2 10; \
	done

.PHONY: test-reserve

test-reuse: build/stream build/verify
	python3 test_reuse.py

.PHONY: test-reuse

build/auditobstacles: auditobstacles.cpp obstacles.hpp board.hpp finale.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

test-obstacles: build/auditobstacles build/verify
	python3 obstacles.py
	@set -e; for nums in '9 20' '8 14' '7 10' '6 8'; do \
		build/auditobstacles $$nums 1 32; \
		build/auditobstacles $$nums 2 4; \
	done
	zstd -qdc certificates/9-9-10-39.obstacles.qb.zst | build/verify
	zstd -qdc certificates/9-9-10-41.obstacles.qb.zst | build/verify

.PHONY: test-obstacles

.PHONY: test-pairwalls
test-pairwalls: build/sweep
	python3 test_pairwalls.py --large

.PHONY: test-steps
test-steps: build/stream build/verify
	python3 test_steps.py --full

# Optional fixed-width search for 7x7. Proofs use the ordinary checker.
build/seven/stream: zone.cpp scout.hpp board.hpp tape.hpp questions.hpp | build
	mkdir -p build/seven
	$(CXX) $(CXXFLAGS) -DFIXED_SEVEN -DVECTOR_BANK -DJOURNAL -DTAPE $< -o $@

build/seven/streamwide: zone.cpp scout.hpp board.hpp tape.hpp questions.hpp | build
	mkdir -p build/seven
	$(CXX) $(CXXFLAGS) -DFIXED_SEVEN -DVECTOR_BANK -DJOURNAL -DTAPE -DSPREAD $< -o $@

build/seven/cyclic: zone.cpp scout.hpp board.hpp tape.hpp questions.hpp | build
	mkdir -p build/seven
	$(CXX) $(CXXFLAGS) -DFIXED_SEVEN -DVECTOR_BANK -DJOURNAL -DCYCLE_BOUND -DTAPE -DSPREAD $< -o $@

.PHONY: test-preempt
test-preempt: build/stream build/verify
	python3 test_preempt.py --full
	python3 prevention.py

build/reachable: reachable.cpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/auditreachable: auditreachable.cpp board.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

.PHONY: test-reachable
test-reachable: build/reachable build/auditreachable
	python3 reachability.py --regenerate --audit --graphs

build/audit_distance_race: audit_distance_race.cpp distance_race.hpp obstacles.hpp finale.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

.PHONY: test-distance-race
test-distance-race: build/audit_distance_race build/verifyboth build/variation
	@set -e; for nums in '7 10' '7 20' '6 8' '8 14' '9 20' '4 6' '5 8' '3 3'; do \
		build/audit_distance_race $$nums 1 32; \
		build/audit_distance_race $$nums 2 4; \
	done
	build/audit_distance_race 5 7 3 2
	build/audit_distance_race 7 10 0 64
	zstd -qdc certificates/7-7-5-31.distance.qb.zst | build/verifyboth
	zstd -qdc certificates/7-7-5-33.distance.qb.zst | build/verifyboth
	zstd -qdc certificates/7-7-5-31.distance.qb.zst certificates/7-7-5-33.distance.qb.zst | build/variation | diff -u results/7-7-5.distance.moves -
	python3 replay.py results/7-7-5.distance.moves

.PHONY: test-guidance
test-guidance: build/seven/streamwide build/verifyboth
	python3 test_guidance.py --bin build/seven --verify build/verifyboth
.PHONY: test-import
test-import: build/seven/stream build/seven/streamwide build/verifyboth
	python3 test_import.py --bin build/seven --verify build/verifyboth

.PHONY: test-subset
test-subset: build/reduce build/stream build/streamwide build/verifyboth
	python3 test_subset.py --verify build/verifyboth

.PHONY: test-sprint
test-sprint: build/seven/stream build/verifyboth
	python3 test_sprint.py --bin build/seven --verify build/verifyboth --full

.PHONY: test-lookup
test-lookup: build/stream build/streamwide build/verify build/verifyboth
	python3 test_lookup.py --verify build/verifyboth

.PHONY: test-positions
test-positions: build/seven/streamwide build/verifyboth
	python3 test_positions.py --engine build/seven/streamwide --check build/verifyboth

.PHONY: test-fence test-counter-cache
test-fence: build/seven/streamwide build/verifyboth
	python3 test_fence.py --full
test-counter-cache: build/seven/stream build/verifyboth
	python3 test_counter_cache.py --full

.PHONY: test-assemble
test-assemble: build/stream build/streamwide build/verifyboth build/assemble
	python3 test_assemble.py

.PHONY: test-march
test-march: build/stream build/verifyboth
	python3 test_march.py

.PHONY: test-keep-hints
test-keep-hints: build/seven/stream build/seven/streamwide build/verifyboth
	python3 test_keep_hints.py --bin build/seven --verify build/verifyboth

.PHONY: test-replay-set
test-replay-set: build/seven/streamwide build/verifyboth
	python3 test_replay_set.py
	python3 replay_set.py recipes/consulted-48

build/scout: scout.cpp scout.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) -DFIXED_SEVEN $< -o $@

.PHONY: test-scout
test-scout: build/scout
	python3 test_scout.py --full

build/cyclic: zone.cpp scout.hpp board.hpp tape.hpp questions.hpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK -DJOURNAL -DTAPE -DSPREAD -DCYCLE_BOUND $< -o $@

build/forever: zone.cpp scout.hpp board.hpp tape.hpp questions.hpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK -DJOURNAL -DTAPE -DSPREAD -DINDEFINITE $< -o $@

.PHONY: test-forever
test-forever: build/forever build/verifyboth build/reduce
	python3 test_forever.py --full

.PHONY: test-cycles
test-cycles: build/cyclic build/verifyboth build/reduce
	python3 test_cycles.py --full

.PHONY: test-survey
test-survey: build/seven/stream build/verify
	python3 test_survey.py

.PHONY: test-defer
test-defer: build/seven/streamwide build/seven/stream build/verifyboth
	python3 -u test_defer.py --engines build/seven/streamwide build/seven/stream --verify build/verifyboth

.PHONY: test-import-order
test-import-order: build/stream build/streamwide build/seven/stream build/seven/streamwide build/verifyboth
	python3 test_import_order.py

build/pilot: pilot.cpp zone.cpp scout.hpp board.hpp | build
	$(CXX) $(CXXFLAGS) -DVECTOR_BANK -DFIXED_SEVEN $< -o $@

.PHONY: test-pilot
test-pilot: build/pilot build/seven/stream build/verifyboth
	python3 -u test_pilot.py

.PHONY: test-bank7
test-bank7: test_bank7.cpp zone.cpp scout.hpp board.hpp tape.hpp questions.hpp | build
	@set -e; for mode in '-DSPREAD' ''; do \
	    for simd in '' '-DPORTABLE_BANK'; do \
	        echo "Mode $$mode $$simd"; \
	        $(CXX) $(CXXFLAGS) -DFIXED_SEVEN -DVECTOR_BANK -DJOURNAL -DTAPE $$mode $$simd $< -o build/test_bank7; \
	        build/test_bank7; \
	    done; \
	done

.PHONY: test-narrow-positions
test-narrow-positions: build/seven/stream build/verifyboth
	python3 test_narrow_positions.py

.PHONY: test-reply-tree
test-reply-tree: build/seven/streamwide build/verifyboth
	python3 test_reply_tree.py

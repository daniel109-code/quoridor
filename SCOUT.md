# Which walls are worth trying?

In part of the 7×7 ten-wall search, one player must keep the other from winning too quickly. A wall that makes the other pawn take one extra step now can be worse than a wall that does nothing immediately but prepares a long detour next turn.

## What the smaller search asks

Treat one player as a runner. Keep the defending pawn fixed and let the defender try up to four or five walls. The other player can move the pawn or play a legal wall in response. Both players keep their actual wall inventories. Every runner turn costs one point. If the runner reaches the goal, scoring stops. When the defender stops or places the last wall in the test, add the length of the runner's shortest path, ignoring the other pawn. The runner minimizes this score and the defender maximizes it. All jumps during the search are real moves.

The score is only a way to rank moves. It sacrifices the defender's pawn moves and replaces all future play after the last wall with a distance. **It cannot prove a winner or a bound on the number of turns.** A separate search has to establish those facts with ordinary moves and a checked proof.

## Changes in this implementation

* **Ask a yes or no question.** A candidate only needs to reach the best score so far to stay in consideration. When it does, increase the threshold until the runner can refute it. This is a form of zero-window minimax. An ordinary step can save at most one unit of distance and a jump at most two, so the first lower bound after a wall is the new distance minus one. The last wall is scored immediately.
* **Try the direct obstructions first.** On the final turn the defender must cut a particular shortest path to improve the score. If the path survives, so does its length. Earlier in the test the search tries these walls first, then includes other preparations.
* **Group the runner's wall replies.** First deduct a wall without placing it. If the defender still reaches the required score, trace which walls could invalidate this strategy. Protect the geometry and both legal paths at each selected placement. A new wall cannot shorten an ordinary route. It can enable a diagonal move by blocking a jump, so protect the edge behind the opposing pawn in that situation. Try each potentially disruptive wall individually. This adapts the main solver's generalization to the smaller scoring problem.
* **Check the converse separately.** Mode 2 groups defensive placements when the runner can demonstrate a sufficiently quick reply and a short path. Combining it with the first grouping was slower on the test. Mode 1 is the usual setting.

## Measurements

On [ten selected difficult positions](proof-inputs/scout.lines) at depth four, the earlier scorer took 13.38 CPU seconds and examined 251,101,341 candidate wall placements. The new implementation scored the same 554 initial placements in 1.29 CPU seconds with 36,832,791 probes. The top choices alone took 1.00 CPU second and 24,976,586 probes. All 87 tied best moves were retained. These [measurements](results/scout-benchmark.log) include the benefit of dropping full move-sequence construction in the earlier code. They describe the ordering calculation on this sample.

For example, after **d6h e4h c6v e7**, depths four and five both selected **d3h**. The unrestricted P2 reply test [checked all 58 continuations](results/coverage-7-7-10-38.e4h-step-d3h.log) and [accepted 1,407,331 records](results/verify-7-7-10-38.e4h-step-d3h.log). P1 can prevent a forced P2 win through ply 38 from that position. The original attempt at e7 alone had stopped at 52.6 million visits. The new search took 5,435,669, including guidance for the following moves.

To use the ranking tool, build it with `make build/scout`. Give the wall depth, grouping mode and 1 for best only or 0 for all. Each line starts with the runner's player number and a legal history through the runner's last move. The output shows score and immediate path length for each candidate.

```sh
echo '2 d6h e4h c6v e7' | build/scout 4 1 1
python3 scout_hints.py --depth 4 d6h e4h c6v e7 d3h > /tmp/choices.lines
python3 strategy_hints.py --stock 10 /tmp/choices.lines > /tmp/choices.hints
make test-scout
```

[The tests](results/test-scout.log) compare all four modes and both output filters. A separate Python implementation checks 439 two-wall scores, including a position where a blocked jump enables a diagonal move.

## Changing plans during a search

A good delaying wall in the simplified race can fail in the full game. Computing a complete ranking at every turn is also expensive. I added a switch that spends time ranking walls only when the ordinary search gets stuck.

In the 7×7 tests below the restricted defender first gets **65,000** game search visits. If the attempt ends without a proof, the program scores walls using a four-wall lookahead. It tries up to three top-scoring placements. Each receives up to 1.3 million further game visits, subject to the overall cap. An unresolved position can return to the ordinary defense search afterward. The same procedure can operate again two plies deeper. A deeper call cannot extend the caller’s budget. The ranking visits are counted separately and their time is included in the solver timing.

A rank gives the order of the trials. The solver must still establish an ordinary defense in the real game and the separate program must check its evidence. Exhausting the search limit leaves the entry open.

### Two checks on difficult cases

All entries are attempts to prevent P2 from forcing a win through ply 38 with ten walls each. Each comparison uses the same initial guesses, the same order of the requested cases, and the same cap of 5,850,000 game visits per case. The first seven cases were used to choose the settings. I then tried the settings on fourteen other cases, all starting with **d6h e2h b6h**. Those were selected because the earlier solver had trouble with them. Performance on a random sample could be very different.

| Cases | Method | Checked defenses | Game visits | Proof records | Solver CPU seconds |
|---|---|---:|---:|---:|---:|
| First seven | Usual search | 1 | 36,444,926 | 8,923,556 | 37.168 |
| First seven | With ranking | 6 | 15,729,592 | 3,364,673 | 20.925 |
| Fourteen further cases | Usual search | 0 | 81,900,000 | 17,649,749 | 86.503 |
| Fourteen further cases | With ranking | 13 | 10,629,073 | 2,195,489 | 19.473 |

The [benchmark log](results/test-survey.log) includes the names of the cases the checker accepted. The first timing of the second comparison gave 79.49 and 19.73 CPU seconds. The table shows a fresh replay. Both runs had identical visit counts. CPU time varies on a shared machine and excludes the independent checker. The checker deliberately reports incomplete streams for these selected cases.

[All 63 replies](results/coverage-7-7-10-38.e2h-rank-b6h.log) after the same first three turns were then covered together. The final missing reply **d3v** was answered with **f6h**. Including suggestions from the earlier work, the complete search took **31,455,809** visits and the [checker accepted 7,708,837 records](results/verify-7-7-10-38.e2h-rank-b6h.log). The earlier search stopped at [49 of 63](results/coverage-7-7-10-38.e2h-quick-b6h.log) after 409,050,023 visits. This last comparison includes changes in suggestions as well as the new ranking.

### Reproduce the comparison

```sh
make test-survey
python3 test_survey.py --full
```

The brief test uses one hard case. The full test also compares the two groups above. The options `--scout 4`, `--burst 65000`, `--top 3`, `--spread-limit 20`, `--scout-first 0` and `--scout-ply 2` control the maximum lookahead, initial trial size, number of candidates, allowance multiplier, first eligible ply and last eligible ply. The ply numbers here are relative to the subproblem. Ordinary searches leave this behavior off.

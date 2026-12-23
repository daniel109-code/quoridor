# Trying a little of every defense

The first five moves are **d6h a5v b6h b4h f5h** on 7×7 with ten walls each. P2 plays **c2v** or **c4v**. Can P1 stop P2 from forcing a win by ply 38?

| P2 plays | P1 can answer | P2 choices after that | Result |
|---|---|---:|---|
| c2v | a3h | 49 | [All 49 defended](results/coverage-7-7-10-38.a5v-b4h-c2v-a3h.log) |
| c4v | a1h | 50 | [All 50 defended](results/coverage-7-7-10-38.a5v-b4h-c4v-a1h.log) |

Both choices are part of a [checked defense against all 56 replies](results/coverage-7-7-10-38.a5v-link-b4h.log) after the first five moves. P1 can handle [every reply after d6h a5v b6h](results/coverage-7-7-10-38.a5v-close-b6h.log). The deadline matters. Holding out for 38 plies leaves the eventual winner open.

## Why these moves appeared

A wall can be strong because of a later reply. The earlier solver [looks ahead for walls that delay one pawn](SCOUT.md). Here it spent a long time trying other walls. I tried ranking a move by how often a short search already finds an answer to the opponent's next move.

The general idea of reducing a field of contenders over multiple rounds is called successive halving. The scheduling, scoring and reuse of Quoridor defenses here are specific to this search.

1. For each legal defensive move, list the possible replies. Check pawn moves first, then sample walls in a deterministic order spread across the board. A defender who can reach the goal immediately takes it.
2. In the first round, try up to eight replies per move. Give the usual restricted defense search up to 235 visits per reply. A reply still open when time runs out contributes zero to the score. It may have a perfectly good defense.
3. Keep the 13 best moves. Extend to 17 replies, allowing up to 783 visits per unresolved reply. Keep the best four. For each of these, try every remaining reply with up to 2,350 visits apiece.
4. Rate a candidate by the fraction of replies answered, less 0.16 times the fraction of the visit budget used. An actual loss receives a penalty of 10. A search table shared across the trials lets similar moves benefit from each other. Completed tests carry forward between rounds.
5. Start the proof search over with the best move and any useful follow-up moves as ordering hints. The score, the eliminated candidates and the probe's internal conclusions all stay out of the proof. The checker still requires a reply to every legal move by the runner. If the best candidate fails, others remain available.

The two gaps had 53 and 54 candidate defenses. Trying the same cap of 2,350 on every reply of every candidate took 10,818,274 visits in a preliminary experiment. The three rounds selected the same two first choices in 842,049 visits. The final choices covered just 46 of 49 and 39 of 50 in the short tests, so completing the longer proofs was essential.

## Controlled comparison

Run `make test-pilot`. The [test transcript](results/test-pilot.log) covers input checks and three fresh solver runs on those two replies, each capped at 6.5 million visits per branch. No saved hints are loaded. The tests use the same positions and independent checker in every run.

| Ordering | Replies certified | Search visits including ranking | Solver CPU seconds including ranking |
|---|---:|---:|---:|
| Previous automatic wall ranking | 0 of 2 | 13,000,000 | 19.12 |
| Same ranking starting one level later | 0 of 2 | 13,000,000 | 16.34 |
| Later ranking with three rounds of tests | 2 of 2 | 4,526,140 | 6.68 |

The new run used 3,684,091 visits in the fresh search plus the 842,049 ranking visits. The two requested replies were deliberately selected out of 56, so the stream's overall status is `INCOMPLETE`. The checker emitted both individual coverage records. The separate complete parent proof above includes the other 54.

CPU time varies with hardware and load and excludes the independent verification. The two examples motivated this change. Performance on them cannot be extrapolated to all openings. For example, on 16 of 19 unsettled replies directly after d6h, the top move still had zero successful short tests. At that depth a longer or different kind of trial is needed.

## Reproduce the suggestions

```sh
make build/pilot
python3 pilot_hints.py --log ranking.txt d6h a5v b6h b4h f5h c2v >suggestions.lines
python3 strategy_hints.py --stock 10 suggestions.lines >suggestions.hints
```

The Python driver checks legality, whose turn it is and the reply counts. Choose a different finalist with `--rank 2`. For a P1 runner, use `--runner 1` with an odd `--deadline`, then use `--player 1` when encoding hints. The underlying `pilot` executable accepts a line containing the runner number, the absolute ply deadline, initial stock per player and a legal history ending with the runner's move. It handles 7×7 with stocks zero through ten. The seven optional numeric parameters in order are the first two reply counts, the two survivor counts, the final visit cap, the small counter-race cap and the stride for sampling wall slots.

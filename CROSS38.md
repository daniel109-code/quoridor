# Combining replies that reach the same position

On the 7×7 board with ten walls each, consider **d6h d4v c3h X a3h Y**. X and Y are P2's fourth and sixth plies in the history. Many choices are walls. If they can be exchanged legally, both orders reach the same board with the same supplies, side to play and remaining time. We check that equality after replaying both histories. Swapping a pawn move with a wall, or a wall paid for by a different player, can change the state.

The idea of a transposition is standard. Here we grouped the legal continuations before searching, then put the answers back into their different histories. The solver could also reuse a proof for nonidentical boards when every guard in the proof still held.

| Pattern | P2 choices of X tested | Histories | Distinct positions | Confirmed on first pass | After retries | Complete X groups |
|---|---:|---:|---:|---:|---:|---:|
| d6h d4v c3h X a3h Y | 30 | 1,695 | 1,278 | 1,206 | 1,262 | 15 |
| d6h c3v c6v X d3h Y | 38 | 2,071 | 1,402 | 1,312 | 1,367 | 20 |
| Total | 68 | 3,766 | 2,680 | 2,518 | 2,629 | 35 |

The two first passes took [15,902,730 visits](results/cross38.log). Grouping saved 1,086 duplicate starting positions, or 28.8% of the histories. The two counts measure different things. The savings in starting positions do not imply an equal percentage drop in runtime. The last column requires a defense for **every** legal Y. A partial set of answers cannot certify that X group.

The [replay](results/cross38-all.log) checks [five sets of searches](cross38.manifest) and confirms a defense through ply 38 against **all 1,936 replies** in the [35 complete groups](cross38.lines). Those groups are inside two openings. The [list of openings](frontier38.csv) counts only whole branches. A defense through a given ply sets a lower bound on when P2 might win.

```sh
make build/seven/stream build/verifyboth
bash check_cross38.sh --audit --verify build/verifyboth --csv reproduced-cross38.csv
cmp cross38.csv reproduced-cross38.csv
make test-narrow-positions
```

The position search has two optional modes for ordering defensive moves, `--defense direct` and `--defense reply`. Both require `--sign -1 --fence 0`. The latter runs a deeper initial trial and can rank alternative walls two plies later. A missed probe is inconclusive. The shared restricted search uses separate caches for each defender square. [Regression tests](results/test-narrow-positions.log) exercise four different defender squares and include corrupted streams and invalid settings.

# A winning wall and a drawing pawn move on 7×7

Each player has five walls. After **d2 d6 d3 d5 c1v**, P2 has a forced win. The choice on turn six matters.

| P2 plays | Outcome | Evidence |
|---|---|---|
| **d6h** | P2 wins by turn 60 | [All 69 replies](results/coverage-7-7-5-60.c1v-hold-d6h.log) and [4,945,235 checked records](results/verify-7-7-5-60.c1v-hold-d6h.log) |
| **d4** | Draw with perfect play | [All 73 replies](draw-entry.csv) and [21,021,732 checked records](results/draw-entry.log) |

Turn 60 counts from the beginning of the game. It is an upper bound on the time needed to win with d6h. We have no claim of optimal speed or of a unique winning move here.

On d4 the players are adjacent. P1 must jump to **d5** to avoid losing. For each of the other 72 legal moves, the independent checker found a strategy forcing a P2 win by turn 60. In 61 of them P2 can start by jumping straight to d2. Against d5 neither side can force a win at any deadline. The two reduced proofs that establish this have [1,218,987](results/verify-7-7-5-noloss.c1v-1.live.log) and [14,204,176](results/verify-7-7-5-noloss.c1v-2.live.log) records. P2 holds by placing **c5h**. P1 holds against every P2 move. These facts give both directions of the draw before the jump.

In the main workspace, run the following to regenerate and check the two sets of winning replies, verify the two unlimited defenses and independently enumerate the legal moves.

```sh
make build/seven/streamwide build/verifyboth
python3 draw_entry.py --csv reproduced-entry.csv
cmp draw-entry.csv reproduced-entry.csv
```

The alternative win at turn six is a separate branch. Its generator settings and proof digest are in [branches.csv](branches.csv) under `7-7-5-60.c1v-hold-d6h`. At the same point replacing c1v with **c1h** also gives P2 a win by turn 60, this time by playing **e5**. See [the proof check](results/verify-7-7-5-60.c1h-e5.log) and [all 72 replies](results/coverage-7-7-5-60.c1h-e5.log).

## Two draws after the jump

After **d2 d6 d3 d5 c1v d4 d5**, P2 is about to make the eighth move. Consider these two possible continuations.

| P2 plays | P1 answers | Result from here | Verified records preventing P1 from forcing a win | Verified records preventing P2 from forcing a win |
|---|---|---|---:|---:|
| c5h | e5 | Draw | 263,850 | 298,631 |
| d5h | c5 | Draw | 640,415 | 347,905 |

Each player has a strategy that prevents the other player from forcing a win, for as long as play continues. Combining those two strategies gives a draw. This assumes the usual convention in these calculations that unending play is a draw. We make no special rule about a particular number of repetitions.

This second table describes positions after nine plies. A ply is one turn by either player. The starting position of the five-wall game remains open. See [the record checks](results/draw7-check.log) and [the proof rule](INDEFINITE.md).

## What the proof looks like on a board

The files use d1 for the middle of the bottom row. P1 starts there and tries to reach row 7. P2 starts at d7 and tries to reach row 1. A move ending in h or v places a horizontal or vertical wall. For example, c5h blocks movement from row 5 to row 6 in columns c and d. A pawn can jump over the opposing pawn if the edge beyond it is clear. If the jump is blocked, a legal move around the side is possible.

In the first case, P1 has just stepped sideways to e5 because c5h blocks the path from d5 to d6. Following the two verified strategies gives

```text
P2    P1
e5h   f5
f4v   d3v
d3    c2h
c3    e5
```

Now P2 is on c3, P1 is on e5, and both have two walls left. The following four pawn moves return to exactly the same state.

```text
P2    P1
d3    d5
c3    e5
```

In the second case the two strategies enter a different loop, **e4 b3 e3 b4**. Each full example is [extracted from the proofs](results/draw7.log). The [turn table](draw7.csv) includes the byte positions of the supporting records in both uncompressed files. The loops illustrate play. The defense against every legal departure from the loop is what proves the result.

## Check the standalone download

The separate archive `Quoridor-7x7-draws.zip` (outside this checkout) covers the two nine-ply positions. It includes the four uncompressed .qb files. From the extracted directory, using a C++20 compiler and Python 3, run

```sh
mkdir -p build
c++ -O3 -std=c++20 -DCHECK_BOTH verify.cpp -o build/verifyboth
python3 draw7.py --csv reproduced.csv
cmp draw7.csv reproduced.csv
```

The same commands in the main workspace read .qb.zst files through zstd when the uncompressed copies are absent. The program checks the proof for each player, checks the exact game history, and then follows the two strategies until the position repeats. For example, the file ending in c5h-1 is the defense against a P1 win after c5h e5.

To generate the larger proofs again, run `make build/forever` in the main workspace and then `bash regenerate_draw.sh`. The latter compares SHA-256 digests with the original streams. The [regeneration log](results/regenerate-draw.log) records the comparison.

## Moving the fifth wall to a3v or b2h

Keep the first four moves **d2 d6 d3 d5**, then play a wall, **d4** and **d5**. The fifth move changes the result of that jump.

| First wall | Result after the jump | Evidence |
|---|---|---|
| c1v | Draw | P2 holds with c5h. Both defenses are checked above. |
| a3v | Draw | P2 holds with d5h. The [first defense](results/verify-7-7-5-noloss.a3v-1.live.log) and [second defense](results/verify-7-7-5-noloss.a3v-2.log) exclude a forced win by either player at any deadline. |
| b2h | P1 wins by ply 59 | The [winning strategy](results/verify-7-7-5-59.b2h-jump.log) covers [all 72 replies](results/coverage-7-7-5-59.b2h-jump.log). |

The **b2h** result improves an earlier [upper bound of 121 plies](results/verify-7-7-5-121.b2h-jump.log). The optimal time is unknown. A P2 player can also choose a different sixth move, so these results alone cannot decide the game after the first four moves.

After **a3v d4**, P1 has 72 options. The jump to d5 is the only one that saves the game. P2 wins by ply 60 against [67 of the other moves](recipes/a3v-replies/matches.log) in one proof stream and [the final four](recipes/a3v-replies-2/matches.log) in another. The [combined replay](results/draw-entry-a3v.log) verifies [all 72 moves](draw-entry-a3v.csv) with 73,028,664 records. A further draw occurs after **a3v d4 d5 d5h d3h**. Following both checked strategies leads to the four-move loop **d5 c5 d4 c4**. See the [move list](draw7-a3v.csv) and [check](results/draw7-a3v.log).

The following commands check the additional results in the main workspace.

```sh
make build/seven/streamwide build/verifyboth build/forever
python3 draw_entry.py --wall a3v --csv reproduced-a3v.csv
cmp draw-entry-a3v.csv reproduced-a3v.csv
python3 draw7.py --extra --csv reproduced-extra.csv
cmp draw7-a3v.csv reproduced-extra.csv
python3 replay_draw.py --extra
```

The two a3v defenses after the jump can also be regenerated using `python3 replay_draw.py`. The program checks the exact prefix, the proof digest, and the absence of unresolved repetition assumptions and finite deadlines.

## When moving a wall changes the jump

On a 7×7 board with five walls each, play **d2 d6 d3 d5 c3v**. P2 places a horizontal wall at either **c5h** or **e5h**. P1 replies **f2h**. P2 must now decide whether to approach on c5 or d4.

| Wall on move 6 | P2 moves to c5 | P2 moves to d4 |
|---|---|---|
| c5h | P2 wins against all 64 replies | P2 wins against all 64 replies |
| e5h | P2 wins against all 64 replies | Draw. Only P1's jump to d5 holds |

Every win in the table is guaranteed by ply 60. All times count individual moves from the original start. The wall location changes whether P2 can survive the jump **with a forced win**. After c5h and the jump, P2 plays **d4v** and can beat all 59 replies. After e5h and the jump, both players can avoid defeat. Starting from the latter position, one pair of defensive strategies plays **c5h e5 e4v e4** and can repeat **d5 e3 d4 e4**.

A second example begins **c1 d6 c5v d5 d4h e5 c2 f4v f3h**. The [side search](recipes/side-mined/matches.log) gives P2 a win with **b5h**. Playing **c3h** instead lets P1 reach a draw via **c3**. After P2 plays **c2v**, the two defenses can repeat **c2 d5 c3 e5**. This establishes the draw after c3. Other P1 replies to c3h have not been classified here.

The [comparison](jump-switch.csv) gives a response and a reference for each of the 315 choices. One reference reorders the two horizontal walls. The program checks that the move count, side to move, wall layout, supplies and both pawn squares agree. The [replay](results/jump-switch.log) checked 1,491,633 finite claims and the two defenses at the jump. The [five draw examples](results/draw7-more.log) use ten unbounded proofs, including the three examples below. The [sample lines](draw7-more.csv) illustrate the outcomes. Each player’s defense must work against every legal reply, so repeating one sample line alone would be insufficient.

```sh
python3 jump_switch.py --cycles reproduced-cycle.csv --csv reproduced-switch.csv
cmp jump-switch.csv reproduced-switch.csv
cmp jump-cycle.csv reproduced-cycle.csv
python3 draw7.py --more --csv reproduced-more.csv
cmp draw7-more.csv reproduced-more.csv
python3 replay_draw.py --more
python3 replay_set.py recipes/side-mined --verify build/verify
```

The [regeneration log](results/replay-draw-more.log) checks the source streams of all ten defenses against their recorded digests before compression and removal of unused records.

## Three exact draws after b2h and c5h

Start from **d2 d6 d3 d5 b2h c5h** with five walls apiece. Both players can prevent the other from winning after each of these continuations. The last column gives a possible four-move cycle that the two defenses eventually reach. The [full lines](draw7-more.csv) include the moves leading to each cycle.

| Continuation | Proof label | Eventual cycle |
|---|---|---|
| c3 d4 d2h d5v b1v | pivot-b1v | e3 b4 f3 b5 |
| d4 d3 d2h e3 e4 e5h f2h | pair-f2h | d5 c4 e5 c5 |
| e3 e5 f2h e5h f3 | pair-f3 | e5 f5 e4 f4 |

A player who chooses a draw can be giving up a win. In the first row, P1 can replace **b1v** by either **a3v** or **a5v** to force a win by ply 63. The [checked answers](recipes/center-counter-3/matches.log) at indices 0 and 1 refer to the first two lines of [this list](recipes/center-counter-3/games.lines). Replaying the search reproduces the [proof digest](results/pivot-win.log).

```sh
python3 replay_set.py recipes/center-counter-3 --verify build/verifyboth
```

These positions give counterexamples to suggested continuations for P2. The starting position still has other moves to consider.

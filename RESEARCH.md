# Quoridor, from the small variants to the standard board

**The 9×9 opening with ten walls each remains unresolved.** The strongest checked bounds in this snapshot exclude a [P1 forced win through ply 41](results/verify-9-9-10-41.batch.log) and a [P2 forced win through ply 44](results/verify-9-9-10-44.batch.log). A ply is one turn by one player. The earliest remaining possibilities are a P1 win by ply 43 or a P2 win by ply 46. A draw is also possible. These statements concern guarantees against perfect opposition. Actual games can end sooner.

The calculations fill all six question marks in [Grant Slatton’s results](https://grantslatton.com/solving-quoridor) and agree on the other 181 entries. The two exhaustive programs agree on the outcome after all 3,757 possible first moves across the 187 configurations. One program also calculates the exact time to a forced win under optimal play.

| Width × height | Walls per player | Winner | Exact plies | Fastest first move |
|---|---:|:---:|---:|---|
| 4×7 | 7, 8, 9 or 10 | P1 | 31 | c1 to c2 |
| 3×9 | 9 or 10 | P1 | 35 | b1 to b2 |

For example, on 4×7 with ten walls, the other winning first moves are b6h in 35 plies, b5h in 39 and a5v in 41. On 3×9 with ten each, a7v and b7v also win in 43. The 3×9 results were known independently of this calculation. See the references below.

With unequal stocks on **3×9**, P1 needs **six walls** to beat ten. Across all 121 allocations, P1 wins exactly if P1 has more walls than P2, P1 has at least six walls, or both have five. With [five against ten](results/rectangles/3-9-15.wdl) every opening loses. With [six against ten](results/rectangles/3-9-16.wdl) only b2 wins. For all 25 allocations giving each player six through ten, b2 is the only fastest move and wins in 35 plies. Even ten against six cannot beat that time. At six against ten, b2 already achieves it. With nine or ten each in any combination, the winner and duration agree for all 35 openings.

On **4×7**, P1 also needs exactly **six walls** to beat ten. With [five against ten](results/rectangles/4-7-15.wdl) every opening loses. With [six against ten](results/rectangles/4-7-16.wdl) only c2 wins. Across all 121 allocations, P1 wins exactly if P1 has more walls than P2, P1 has at least six walls, or both have the same number in {2, 4, 5}. The [allocation table](rectangles.csv) distinguishes computed outcomes from implications of leaving extra walls unused. Reproduce the [checks](results/rectangles.log) with `python3 rectangles.py --csv rectangles.csv`.

[Open the offline results table](overview.html) to select a board, see each opening and inspect example lines.

On **7×5 with ten walls each**, P1 wins. The winning openings are **d2, a1h, f1h, c4h, d4h, c3v and d3v**. All 44 others lose. The [full list](results/7-5-10.wdl) gives outcomes only. This sweep recorded 20,193,401,657,140 nonterminal positions, counting stock splits and turns, including positions that need not occur in actual play. An [independent check of the counts and final phase](results/boundary.log) matched all 21 layer sizes, 1,526 empty-board positions and 51 openings, using the saved one-wall tables.

See [the optimization summary](OPTIMIZATION.md) for the main shortcuts, measured gains and methods that performed worse in testing.

## Square boards

Each entry names the winning player. When present, the number gives the exact number of plies for the shortest guaranteed win. The winner minimizes time and the opponent maximizes it. A dash means unresolved here. The number above the column is the initial stock of **each** player.

| Size | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3×3 | P2 4 | P2 8 | P2 12 | P2 12 | P2 12 | P2 12 | P2 12 | P2 12 | P2 12 | P2 12 | P2 12 |
| 4×4 | P1 5 | P1 7 | P1 11 | P1 13 | P1 13 | P1 13 | P1 13 | P1 13 | P1 13 | P1 13 | P1 13 |
| 5×5 | P2 8 | P2 12 | P2 18 | P2 28 | P2 38 | P1 25 | P1 23 | P1 25 | P1 25 | P1 25 | P1 25 |
| 6×6 | P1 9 | P1 11 | P1 17 | P1 27 | P1 31 | **P1** | **P1** | — | — | — | **P1** |
| 7×7 | P2 12 | P2 16 | P2 22 | P2 30 | P2 42 | — | — | — | — | — | — |
| 8×8 | P1 13 | P1 15 | P1 21 | P1 35 | P1 45 | — | — | — | — | — | — |
| 9×9 | P2 16 | P2 20 | P2 26 | P2 36 | P2 46 | — | — | — | — | — | — |

On 6×6 with zero, one or two walls each, only d2 wins. With [three walls each](results/6-6-3.txt), two openings win. P1 can force a win in 27 plies by going forward to d2 and in 35 by moving sideways to c1. The other sideways move e1 loses. The [outcome calculation](results/6-6-3.wdl) agrees on all 53 openings. With [four walls each](results/6-6-4.wdl), d2 is again the only winning opening. It guarantees a win in 31 plies.

On **6×6 with five walls each**, P1 wins. Only **d2** wins among [all 53 openings](results/6-6-5.wdl). The sweep counted 2,087,866,113,844 nonterminal positions, including stock splits and turns. A [separate computation](results/boundary.log) checked all 11 layer sizes, 1,752 empty-board positions and 53 first moves from the saved one-wall data. The [checked strategy](results/verify-6-6-5-41.try.log) wins by **ply 41**. The search covered all 53 replies to d2 and the independent checker accepted 602,395,856 claims. The shortest guaranteed time remains unresolved. Regenerate the proof with `python3 queries.py 6-6-5-41`.

There is a short rule for P1’s **second move** in that game. Play **d3** unless P2 replied **c2h, d2h, c3h or b2v**. After any of those four replies, play **e2**. Using **c2** for all four works too. The first two walls make d3 illegal. The last two make d3 lose. With one through four walls each, d3 works whenever legal. These rules preserve a forced win with optimal continuation. They need not be fastest.

On **6×6 with six walls each**, P1 wins. Exactly **d2, e1h and d5h** win among [all 53 openings](results/6-6-6.wdl). With d2, play d3 unless P2's move is c2h, d2h, c3h, e3h, b2v or d2v. Play c2 against those six. The [full run](results/supplies/6-12.wlog) classified 7,647,311,626,724 positions at all nine initial stock splits totaling 12, including both turns. A [separate check](results/stock-boundary.log) confirmed the opening results. The shortest guaranteed win is unknown.

On **6×6 with ten walls each**, P1 wins. The four winning openings are **d2, a1h, e1h and d5h**. All [49 others](results/6-6-10.wdl) lose. The sweep counted 45,352,818,127,764 nonterminal positions, including stock splits and turns. A [separate check](results/six10check.log) matched the layout counts for 21 layers, then used the retained one-wall scores to recompute 1,752 empty-board positions and 53 first moves. The exact length of the win remains open.

A stronger [opening rule](FIRSTWALL.md) holds on 6×6 with one through six or ten walls each. P1 may advance straight ahead until P2 places the first wall. Among the 850 distinct first-wall positions when both start with five, only one requires P1 to reply with a wall. After d2 d5 d3 d4 d5 c5h, P1 can play c4h and win in exactly [13 further plies](results/6-6-5.wall.moves). The [reply table](firstwall.csv) includes a winning response for every first wall with five walls each. With ten each, all pawn replies lose in 23 of the 850 positions, including six of the initial replies to d2. In these cases the opening tables establish that a wall is required but do not identify which wall.

On **7×5 with ten each**, the opening d2 can require a wall on the next P1 turn. For example, after d2 d4, all four pawn moves lose. Exactly six walls win, namely a1h, c1h, d1h, f1h, c3v and d3v. See the [move table](pawnplan.csv) and [checks](results/pawnplan.log). To regenerate the table, run `python3 pawnplan.py --csv pawnplan.csv`. The table reads the zero- and one-wall positions saved by the outcome solver. A blank recommendation means every pawn move loses and the winning choice would require looking up a two-wall position.

The change at five walls on 5×5 illustrates why extrapolation from small stocks is unsafe. On 8×3 at three walls the root is drawn. Infinite play counts as a draw throughout this work.

For all 21 unresolved square entries in this table the offline results page also gives checked limits on how quickly each player could force a win. At ten walls each the limits through which P1 and P2 respectively cannot force victory are [33](results/verify-7-7-10-33.quickfold.log) and [36](results/verify-7-7-10-36.chain.log) on 7×7, and 33 and 38 on 8×8. The 9×9 bounds with ten walls are given at the top. In each case the earliest possible guarantee for either player is two plies beyond that player's own limit.

On **7×7 with nine walls each**, P1 can prevent a forced P2 win through [ply 36](results/nine36.log). Open d6h. The [response table](nine36.csv) combines 69 checked replies with a separate proof for e1h, answered by b6h. Use `python3 joined_defense.py --rebuild` to check both streams from scratch. A second, [single proof](results/verify-7-7-9-36.timed.log) covers [all 70 replies](nine36-timed.csv) in 58,961,516 claims and 217,967,922 node visits. Rebuild it with `python3 queries.py 7-7-9-36`.

On **7×7 with seven walls each**, P1 can open d6h to prevent a P2 win through [ply 34](results/verify-7-7-7-34.sustain.log). The [70 replies](seven34.csv) include 55 that can be answered with b6h. Check them with `python3 race36.py --stock 7 --ply 34 --method sustain`. The [counter-race method](SPRINT.md) explains how two searches share work.

On **7×7 with five walls each**, the [third-wall test](POSITIONS.md) classified [2,239 selected positions](third-wall.csv) after 11 moves. P2 can force a win by ply 60 in 2,238 cases. The [last one](results/verify-7-7-5-60.trapped.log) defeats that deadline. A separate [trap prevention test](FENCE.md) explains how to spot a wall that would add nine steps and stop it in advance. This is a test of possible opening lines. It leaves the game from the initial position open.

On **7×7 with ten walls each**, P1 cannot force a win through **ply 33**. Two searches covered all 75 openings. The [first](results/verify-7-7-10-33.race.log) took 328,431,544 visits. The [second](results/verify-7-7-10-33.quickfold.log) took 220,364,946 with different move hints, a different opening order and an earlier race test. Both give the same five exceptions to a c1h or d1h response. Answer c1h with d1v, d1h with c1v, c2h with e2h, d2h with b2h and d2 with d2h. Consult [all 75 replies](seven-progress.csv) for the other choices. To regenerate the second proof, use `python3 queries.py 7-7-10-33`. The earliest possible forced wins are 35 for P1 and 38 for P2. Neither limit establishes the winner.

P1 can open **d6h** to prevent P2 from forcing a win through **ply 36**. The [verified search](results/verify-7-7-10-36.chain.log) took 246,714,249 visits and the checker accepted 48,215,949 records. In [58 of the 70 replies](race36.csv) P1 can play b6h. The [remaining 12](results/race36.log) use c5h, c6v or e6v. Recheck the reply list with `python3 race36.py --csv reproduced.csv` or regenerate the search and proof with `python3 queries.py 7-7-10-36`.

For ply 38, the [opening table](frontier38.csv) lists verified branches after d6h and leaves open replies blank. It combines independent receipts from the [two partial searches and completed branches](results/frontier38.log). Regenerate the table with `python3 frontier38.py --csv frontier38.csv`. The table alone only audits those receipts.

After **d6h d3h c6v c4v f1h d2v f4h f5h**, P1 must play **f2v** to prevent P2 from forcing a win by ply 38. P2 wins by that deadline against all 39 alternatives, using e7 in 29 cases and f3v in ten. The [full replay](results/escape38.log) checked 19,510,714 claims. Run `python3 escape38.py --folder build/seven --csv escape38.csv` to verify [all 40 choices and all 34 replies to f2v](escape38.csv).

After **d6h d3h c6v c4v f1h d2v f4h f5h e2h**, P2 wins in exactly **29 more plies**. Only **e7** among 33 moves preserves that time. The [three-proof replay](results/breakthrough.log) covers [every move](breakthrough.csv), including all 35 replies to e7. Run `python3 breakthrough.py --csv breakthrough.csv` to check the result.

The [7×7 lookup table](BANK7.md) packs the 72 possible wall placements into nine bytes per mask. At five walls each and 48 slots, the table tracking sets of rival pawn positions uses 105.51 MiB, down from 147.72 MiB. The [four test configurations](results/test-bank7.log) agreed on all 256,000 lookups each.

The [three rounds of short tests](PILOT.md) found **a3h** and **a1h** in two branches that the earlier ordering missed. Including the trials, search visits fell from 13 million with both still open to 4.53 million with both checked. The [full branch](results/coverage-7-7-10-38.a5v-close-b6h.log) now covers all 63 P2 replies after **d6h a5v b6h** through ply 38.

The [automatic wall ranking](SCOUT.md#changing-plans-during-a-search) helped prove a defense through ply 38 after **d6h e2h b6h** in 31.5 million visits. The [full branch](results/coverage-7-7-10-38.e2h-rank-b6h.log) covers all 63 replies. In [14 difficult cases](results/test-survey.log), ranking solved 13 within the same visit limit where the earlier version solved none.

On the ten-wall board after **d6h a6h**, P1 can play **c6v** to keep P2 from forcing a win through ply 38. The [joined proof](MARCH.md) covers all 62 replies. After d6h b4h or d6h c4h, P1 can play b6h to obtain the same guarantee. The [wall-ranking search](SCOUT.md) helped close two further branches. [Replay instructions](REPLAY.md) explain how to reproduce a large proof from the moves the search actually used.

[Grouping move orders](CROSS38.md) on 7×7 with ten walls reduced two sets of 3,766 six-ply histories to 2,680 distinct positions. The [replay](results/cross38-all.log) establishes defenses through ply 38 for 35 complete groups.

The [central five-wall examples](PIVOT7.md) compare P1 wins, P2 wins and an indefinite defense after **d2 d6 d3 d5 b2h c5h e3**. One line has an exact P2 win in 45 more plies. [Three other lines](DRAW7.md#three-exact-draws-after-b2h-and-c5h) after the first six moves lead to draws. The [legality test](results/replay-speed.log) compares the original and accelerated Python implementations.

With **five walls each on 7×7**, P2 can answer two pawn moves with **d6** and **d5** and win by ply 60 against [nine of ten P1 sequences](SIDE7.md). Only **d2 then d3** remains open in that test. The [full replay](results/side7.log) covers [all 648 first-wall choices](side7.csv) outside the straight advance.

With **five walls each on 7×7**, P2 can force a win by ply 60 if P1 uses only the pawn on their first **three turns**. The [proof](THREE7.md) reduces 2,520 histories with a first wall on ply 7 to 360 positions. [All 360 passed](results/three7.log). From ply 7 onward P1 can play freely.

The earlier four-turn result handles the cases where P1 waits until ply 9 or later. The [argument and check instructions](FOUR7.md) cover [all 1,080 distinct first-wall positions](results/four7.log), with a [reply table](four7.csv). P1 is unrestricted starting on ply 9.

On 7×7 with five walls each, after **d2 d6 d3 d5 c2v d5h d4 d3 c4**, P2 wins by ply 60 via **c4h**. The [checker](repair7.py) confirms [all 63 replies](repair7.csv). On the alternative line **b5h b4 d2 d1h**, [P1 wins in exactly 30 further plies](results/repair7.log), ending on ply 43. The timing claim concerns the full four-move continuation. P2 could choose a different reply to b4.

On 7×7 with five walls each, the line **d2 d6 c5v d5 d4h e5 d3 f5 f4h f6 c3 c3h** leads to [a P2 win in exactly 52 more plies](OUTSIDE64.md). Of 61 P1 choices, only **b3** prevents a P2 win by ply 60. P2 answers with **a3h** to win by ply 64.

With five walls on 7×7, after **d2 d6 d3 d5 c3v**, P2 can play c5h or e5h. If P1 answers f2h, P2 wins by moving to c5 in both cases. Moving to d4 wins with c5h and draws with e5h. The [comparison](DRAW7.md#when-moving-a-wall-changes-the-jump) explains how P1’s jump to d5 changes the result. See the [315 checked choices](jump-switch.csv) and [two more exact draws](draw7-more.csv).

**A winning wall and a drawing move.** On 7×7 with five walls each, after d2 d6 d3 d5 c1v, P2 wins by turn 60 via **d6h**. Playing **d4** leads to a [draw](DRAW7.md). Only **d5** saves P1 among [73 moves](draw-entry.csv). The [unlimited defense checker](INDEFINITE.md) verifies that neither player can force a win after the jump. Two smaller examples are described in [the draw notes](DRAW7.md). After d2 d6 d3 d5 c1h, **e5** wins for P2 [by turn 60](results/verify-7-7-5-60.c1h-e5.log).

After **d2 d6 d3 d5 a3v d4**, the same jump to d5 is P1’s only saving move among 72. [Moving the wall to b2h](DRAW7.md#moving-the-fifth-wall-to-a3v-or-b2h) instead gives P1 a [forced win by turn 59](results/verify-7-7-5-59.b2h-jump.log) after the jump.

[Buffered proof output](BUFFER.md) cut the number of records sent to the checker by 53.4% on the 69-reply five-wall case after **d2 d6 d3 d5 c1v d6h**. The search tree was identical in all four trials.

The [deadline checker for repetitions](CYCLES.md) reduced the search by 47.93% in [four measurements](results/cycle-benchmark.log) on these drawn positions. The [test suite](results/test-cycles.log) covers 792 questions on nine complete small game graphs.

After **d2 d6 d3 d5 W d4 d5 d3 d6**, P2 wins by ply 60 for 44 of [66 first walls](rush-winners.csv). In the [other 22 cases](RUSH.md), P1 can force a win by ply 59 by going around the short end of the blocking wall. If W is a6h, the [exact finish](results/7-7-5.fastgoal.moves) is ply 25. For W equal to **f1h or b1h**, P2 can reverse the result by playing **d5h** on turn eight. That blocks d6 and [wins for P2 by ply 60](results/rush-rescue.log) against all 135 replies across the two starts.

After **d2 d6 d3 d5**, P2 can also force a win by turn 60 if P1 uses walls on turns five and seven. The [proof](CENTER_PAIRS.md) covers [all 4,920 such histories](center-pairs.csv), including 4,918 through turn 54. After c3v d4 d2h the reply d5h covers the last pair by reflection.

The [earlier defense tables](seven.csv) include replies from the checked proofs. Through ply 31, P2 plays c1h or d1h against 72 of the 75 openings. The exceptions are d2, c1h and d1h. P2 plays d2h, d1v and c1v respectively. To deny P2 a win through ply 34, P1 can open d6h and then play b6h against 57 of the 70 replies. Against c7 play b6h. Against e7 play e6v. The [verifier](verify.cpp) and [extraction script](seven.py) check all 75 openings in the first case and all 70 replies to d6h in the second. Reproduce the [checks](results/seven.log) with `python3 seven.py --csv reproduced.csv`. These strategies address different guarantees.

These [75 replies](seven-stocks.csv) also prevent P1 from forcing a win through ply 31 with seven, eight and nine walls each, and through 29 with six. Each stock has a separate checked proof. The [comparison](seven_stocks.py) checks the legal prefixes in all five transcripts. A [counting argument](REACHABILITY.md) gives 676,229,374,993,066,014 reachable nonterminal 7×7 positions with ten walls each.

The [counter-race search](SPRINT.md) gives complete denials of P2 through [ply 30 with six each](results/verify-7-7-6-30.sprint.log) and [ply 34 with eight each](results/verify-7-7-8-34.sprint.log). Both start with d6h. It also checks [all 63 replies](d5h.csv) after d6h d5h b6h with ten walls each at ply 36.

The [forward-step test](MARCH.md) proves two more defenses through ply 38 with ten walls each. The smaller [proof for ply 33](results/seven33.log) checks all 75 P1 openings. Regenerate its [response table](seven33.csv) with `python3 seven.py --first 33 --csv reproduced.csv`.

The [barrier test](CHAIN.md) settled the ten-wall branch **d6h f1h** through ply 36. After b6h, [56 of 64 P2 moves](f1h.csv) have a verified f6h reply. Use `python3 prevention.py --f1h --csv reproduced.csv` to check the table.

After **c6v d1h** on 7×7 with ten each, two checked defenses prevent a P1 forced win through ply 31. P2 plays b1h in 56 of 67 cases, including after e2v. For the other 11 moves see the [reply table](c6v.csv). The [first proof](certificates/7-7-10-31.c6v.side.qb.zst) uses occasional pawn steps along the home rank. The [second](certificates/7-7-10-31.c6v.setup.qb.zst) tries some preparatory walls. Run `python3 seven_branch.py --csv reproduced.csv` to [check both](results/seven-branch.log) and replay the four-ply prefixes.

Against the opening **d2**, the ten-wall defense reaches ply 33. P2 can play **d2h**, then use c2v in 59 of [71 legal continuations](d2h.csv). Check them with `python3 prevention.py --d2 --csv reproduced.csv`. The compact certificate ([verification log](results/verify-7-7-10-33.d2.live.log), proof file `certificates/7-7-10-33.d2.live.qb.zst` stored separately) has 1,394,458 claims. The [check of d2 and d2 d2h](results/d2h.log) verifies both prefixes and the replies. Regenerate the search with `python3 branches.py 7-7-10-33.d2`. This branch alone does not bound the other openings.

[Two deeper branches](prevention.csv) have independent checks for every next move. After **d2 d2h c3v**, P2 can answer b2h to deny P1 through ply 33. After **d6h c5h b6h d4v**, P1 can answer e6v to deny P2 through ply 36. Of the 55 replies to e6v, P1 can use a5h against 51. Use e4h against a5h, and a3h against e5h, a5v or b5v. Recheck both tables with `python3 prevention.py --csv reproduced.csv`. These guarantees require the specified earlier moves.

On **7×7 with five walls each**, [P1 cannot force a win through ply 49](results/verify-7-7-5-49.cyclic.log). In the [checked defense](defense7.csv), P2 plays d6 whenever legal. Against c6h, play e7. Against d6h, play c7. The verifier accepted 852,586,962 claims over all 75 openings. Regenerate the proof with `python3 queries.py 7-7-5-49` and extract the [reply table](results/defense7.log) from the coverage log with `python3 defense.py 49 --size 7 --csv reproduced.csv`.

After **d2 d6 d3 d5 c3v d4 d2h e3** the [complete list of 66 P1 choices](ninth.csv) has three ways to prevent P2 winning by ply 60. They are **c5v, d4 and f2h**. P2 wins by that deadline against all other moves. Run `python3 classify9.py` to recheck the [transcripts](results/ninth.log), or use `python3 classify9.py --rebuild` for full proof regeneration.

In two other branches P1 jumps over P2 from c3 to e3. After **c1 d6 c2 d5 c3 d4 c1h d3 e3**, P2 can jump back over P1 to **f3** and [win by ply 60](results/verify-7-7-5-60.over-c1h.log). Replacing c1h with d1h in that sequence gives P2 the option of [winning by ply 60 via c3](results/verify-7-7-5-60.over-d1h.log). Each proof covers 72 replies. Regenerate with `python3 branches.py 7-7-5-60.over-c1h 7-7-5-60.over-d1h`.

P1 can open d2 and [deny a forced P2 win through ply 52](results/verify-7-7-5-52.log). The checker accepted 322,531,324 claims. Reproduce the full result with `python3 queries.py 7-7-5-52`. The P2 deadline holds from the initial position regardless of the P2 reply.

After d2, the defense plays **d3** unless P2 blocks the step. Against c2h play e2. Against d2h play c2. On 9×9 the corresponding opening e2 is followed by **e3** unless blocked, by f2 against d2h and by d2 against e2h. These [206 three-ply prefixes](advance.csv) were read from the logs of the respective checked searches and reflected to get the matching replies. [The independent replay](advance.py) verifies coverage and legality. The continuation is essential to each guarantee. No uniqueness claim is made.

With **five walls each on 9×9**, opening e2 lets P1 prevent P2 from forcing a win through ply 54. The [checker](results/verify-9-9-5-54.log) accepted 630,808,934 claims in that search. After e2 e8 e3 e7 e4 e6, the verified defense plays d3h. The result holds against every legal P2 reply, including alternatives to the straight pawn advances. A [separate proof](results/verify-9-9-5-45.flip.log) with 335,004,355 checked claims excludes a P1 forced win through ply 45. This leaves the winner open. To repeat both checks, use `python3 queries.py 9-9-5-45 9-9-5-54`.

P2’s first reply in the defense through ply 45 is simple. **Play e8 when legal. Against d8h play f9. Against e8h play d9.** These replies are sufficient with the continuation strategy. No uniqueness claim is made. The [first-reply table](defense.csv) was read from the log of the checked search and completed by left-right reflection. [The script](defense.py) enumerates legal replies independently. To repeat that extraction use `python3 defense.py 45 --csv first-replies.csv`. The table gives a first move, while the proof stream regenerated above is what checks the rest of the strategy.

## What if one player has an extra wall?

On **9×9 and 7×7**, the winner is now determined for every pair of starting stocks with at least one stock **at most four**. P1 wins exactly when P1 has more walls. On 9×9 with four against three, for example, P1 can force a win in [35 plies](odds-lines/9-4-3.moves). The [unequal-stock table and proof](ODDS.md) also give cases on 6×6 and 8×8 where having one extra wall still loses. These results concern different initial inventories.

On **9×9 with six against five**, P1 can open e2 and force a win by ply 69. The [checker receipt](results/verify-odd-9-1-6-5-35.log) covers 216,557,761 claims. Consequently any standard-game P2 strategy for winning or delaying P1 through ply 69 must sometimes spend at least six walls. The corresponding minimum for a P1 win is at least five walls.

The **Separate wall counts** view on the [offline page](overview.html) covers all 121 allocations of zero to ten walls per side for each square from 3×3 to 9×9. [supplies.csv](supplies.csv) records the source of each conclusion. A blank winner is unresolved. The other views show equal-stock games.

| Board | P1 wins exactly in these cases |
|---|---|
| 3×3 | P1 has a wall and P2 has none. |
| 4×4 | P1 has at least one wall, or P2 has at most one. |
| 5×5 | P1 has at least five walls, or more walls than P2. |

The [two exhaustive solvers](results/test-supplies.log) agree on the winner after all 7,469 legal first moves across these 363 starting allocations. In every remaining case P2 wins. Exact durations are available for all 363 games. On 4×4 one wall against ten suffices for P1 to force a win in 19 plies. On 5×5 against ten, P1 loses in 26 plies with four walls and wins in 25 with five. A sixth wall cannot improve that 25-ply guarantee.

## What a successful P2 defense would require

On 9×9, if P2 never spends more walls than P1 has spent so far, [P1 wins in 33 plies with just three walls](REPLY.md). P2 is free to save wall replies for later. With a two-wall cap on P1 the result reverses and P2 wins in 26.

In a different test, P2 may freely answer P1 walls and may also play a wall after **one** P1 pawn move. P1 can still win by ply 41 with four walls. So any successful P2 defense in standard Quoridor has to allow at least two such replies on some line. [The proof and nine exact restricted games](REPLY.md) describe what this tells us about ordinary play.

For the [sixteen equal-stock cases](REPLY.md#how-far-ahead-must-the-winner-spend) on 6×6 through 9×9 with one to four walls each, I also computed the least the winner needs to spend ahead of the other player to achieve the optimal time. With one or two walls each, the winner can always wait for the other player to spend first. With three each the minimum lead is two walls on 6×6 and 7×7, and one wall on 8×8 and 9×9. With four each, 7×7 rises to a lead of **three**. The other three boards keep the same minimum lead as at three each.

## An endgame rule

On **9×9**, with p walls already on the board, [at least 21 − p new walls](SAFEWALL.md) can be selected together without disconnecting any previously connected squares. Individual routes can change. In particular a player with a spare wall can always spend it. While still on their home row, that player can prevent an opponent from winning in fewer turns than the ordinary shortest distance, even allowing jumps.

When the opponent has no walls left, a lead of **three steps if you move next, or four if they move next**, guarantees a win. Measure distance through the maze to the goal row while ignoring the other pawn. Both numbers are sharp. In the [worked example and proof](RACE.md), P2 is two steps ahead and moves first, yet P1 wins in 14 plies. After P2's only legal move, P2 is three steps ahead and still loses.

On 9×9 with **two defender walls in reserve**, a runner cannot force a finish faster than the ordinary walking distance unless the runner can jump immediately to a square two steps closer to goal. [The proof and a counterexample with just one wall](RESERVE.md) include all 67 legal defenses in the example. The bound also covers a runner who has walls.

The [two-wall race example](OBSTACLES.md) starts after 30 legal plies on 9×9. P1 has no stock, P2 has two walls left, and P1 can finish in exactly six P1 turns. The general race test uses a smaller game in which the opposing pawn is absent and every step must beat a deadline that prevents interference. It found 115,506 wins across 144 sample layouts. All met their deadlines in full play.

When the opponent **still has walls**, a route can sometimes be proved safe because every possible cut would break the path-preservation rule. The [protected-path proof](CORRIDOR.md) includes a 9×9 example with all ten opposing walls left and a check of 23,024 qualifying positions on small boards.

Once both players have used all their walls, the [short-race rule](RACE.md#an-exact-rule-for-short-races) decides every 9×9 position with either pawn within four steps of goal. The shorter path wins, with ties going to the player to move. The exception is a player who can jump immediately over the four-step leader and land three steps from their own goal. That player wins. The [checks](results/halfrace.log) include 55 diagonal exceptions.

Even [completely disjoint shortest paths](RACE.md#disjoint-shortest-paths-are-insufficient) can give the wrong race verdict. In one reachable position P1 is behind 6 steps to 5 but wins in 11 plies by jumping onto P2's route. A [linear-time test](RACE.md#a-contact-test-that-accounts-for-bends) checks possible interactions along all shortest paths. It proved 1,184,706 of 1,210,326 sampled outcomes, with every decision checked against full pawn play.

## Reading the evidence

- [openings.csv](openings.csv) lists every legal first move in Slatton’s table. Both programs checked the winner. The duration includes the first move and is blank for a draw. A 1 in the optimal column means the move achieves the best outcome and, for decisive games, the best duration for P1.
- [outcomes.csv](outcomes.csv) lists completed configurations. A blank duration indicates a draw or an outcome calculation without a distance. Where every first move was enumerated, the opening column lists optimal moves. With outcome data alone, all choices attaining the best outcome tie.
- [POLICY.md](POLICY.md) explains how to check both a forced win and the defense against a faster win for small boards. The [33 pairs](policies.csv) cover 3×3, 4×4 and 5×5 at every stock from zero to ten walls per player. The [strategy files](certificates) use two bytes per distinct decision before compression. The independent [checker](checkplan.cpp) expands every legal reply.
- [branches.csv](branches.csv) records conditional outcomes after named opening moves. Their horizons count plies from the initial position. Only those prefixes are covered.
- [bounds.csv](bounds.csv) lists separately checked finite-horizon claims. A positive proof by ply t and a negative proof through t − 2 for the same player establish exact length by turn parity. A negative query alone cannot establish the other player's victory.
- The files in [results](results) use width-height-stock as their names. The .txt files give worst-case lengths including the opening. The .wdl files give only outcomes. The .log and .wlog files report computations and checker verdicts.
- [lines](lines) contains one optimal play sequence for each of the twenty square games from 6×6 to 9×9 at stocks zero through four. These examples come from playing the short-win proof against the matching delaying proof. A single line does not cover alternative replies. The certificates do.
- [METHODS.md](METHODS.md) gives the rules, algorithms, proof formats and arguments behind the checker. [HORIZON.md](HORIZON.md) shows that if either player can force a win from the standard start, that player can do so within 139,893 plies. That proof is written mathematics with the arithmetic checked in Python.
- The proof checker has its own rules code. It reads no engine tables. It checks all required replies, budgets and proof conditions, and reconstructs paths. This is computational verification with a separate program. The new results here have not been formally verified in a proof assistant.

P1 starts on the low rank. P2 starts on the high rank. With even width both start just to the right of center. A move such as e2 is a pawn destination. The wall a1h closes the edges from a1 to a2 and b1 to b2. The wall a1v separates files a and b on ranks 1 and 2. A straight jump is mandatory when jumping over a pawn with a clear square behind it. When that jump is blocked, the two open lateral exits are available. Every wall must preserve both goal paths.

## Quick checks

Use a C++20 compiler and Python 3.10 or later. The source package includes small compressed certificates. The zstd command is needed to decompress them. These checks do not require a network connection or an AVX-512 processor.

```sh
make -f Makefile.portable -j2 CXX=c++
python3 article.py --require-both --openings openings.csv
python3 article.py --blanks --require-both
python3 replay.py --compare outcomes.csv
python3 horizon.py
python3 race.py
python3 halfrace.py
python3 corridor.py
python3 reply.py
python3 mirror.py
python3 boundary.py
python3 firstwall.py
python3 test_firstwall.py --bin portable
python3 test_verifier.py portable/verify
python3 test_batch.py --bin portable
python3 test_odds.py --bin portable
python3 test_replies.py --bin portable
python3 replyproofs.py --bin portable
python3 leads.py --bin portable
python3 leadfour.py
python3 test_supplies.py --bin portable --files
python3 policies.py --bin portable 3-3-2 4-4-5
python3 quickcheck.py --verify portable/verify
```

The first two Python commands parse saved results. To rerun both exhaustive engines for all six blanks on a Linux host with GCC, OpenMP, AVX-512 and the zstd development library, use a fresh destination directory. The distance computation for 4×7 with ten walls uses about 10 GB of memory. The portable target also builds a single-threaded version of exact.

```sh
make -j2
python3 article.py --blanks --run both --threads 4 --results rerun
build/exact 4 7 10 4
build/threshold 4 7 10 4
make test
```

The tests include a separate Python solver that builds the reachable graph and works backwards from the goals. It compares all openings on small boards. It also checks bounded queries and endgame distances in individual positions. Other tests change a move, mask, budget or reference and require the verifier to reject the corrupted example.

## Regenerating a search

Run the following from the root of the source tree. These examples use the portable build. Omit the folder option for the native Linux build. The larger searches can take substantial CPU time.

```sh
python3 queries.py --list
python3 queries.py --folder portable 9-9-3-34 9-9-3-36
python3 queries.py --folder portable --save generated 9-9-4-44 9-9-4-46
zstd -qdc generated/9-9-4-44.live.qb.zst | portable/verify
zstd -qdc generated/9-9-4-46.live.qb.zst | portable/verify
zstd -qdc generated/9-9-4-44.live.qb.zst generated/9-9-4-46.live.qb.zst | portable/variation
```

The variation program consumes two previously verified streams in that order. It loads the proof graphs in memory. Different valid strategies may lead to different plays of the same length. The supplied hints affect only move ordering. Every suggested move must be proved again.

The largest raw evidence streams were checked in a pipeline as they were produced. To keep the source package small it includes the checker receipts, regeneration code and small certificates. The eight larger four-wall certificates are distributed separately. To repeat the standard-board bounds with a standalone checker reading the search output directly, use the following command.

```sh
python3 queries.py --folder portable 9-9-10-41 9-9-10-44
```

## Conditional results

For a [7×7 race with one opposing wall](DISTANCE-RACE.md), a new distance and color test handles contact between the pawns. From [the position after move 19](results/7-7-5.distance.moves), P1 needs exactly seven more P1 turns. This example starts with five walls each.

For **6×6 with five walls each**, d2 d5 d3 permits P1 to force a win by ply 41. The [conditional proof](results/verify-6-6-5-41.center.log) covers every continuation after the first two plies.

For **7×7 with five walls each**, after d2 d6 d3 d5, the choice on ply five matters. Advancing to d4 lets P2 [jump to d3 and force a win by ply 52](results/verify-7-7-5-52.center.log). By playing **c2h**, P1 [prevents a forced P2 win by that deadline](results/verify-7-7-5-52.delay.log). The [checked search](results/stream-7-7-5-52.delay.log) uses c2h as the root move. After c2h, P2 can play **e5** and [finish by ply 54](results/verify-7-7-5-54.e5.log). Since P2 moves on even plies this gives an exact finish on ply 54 after **d2 d6 d3 d5 c2h**. It leaves earlier alternatives open.

Two more fifth moves can also be answered by ply 54. Against **c4h**, P2 plays **e5**. Against **d4h**, P2 plays **c5**. The first compressed proof ([verification log](results/verify-7-7-5-54.c4h.live.log), proof file `certificates/7-7-5-54.c4h.live.qb.zst` stored separately) has [2,775,387 independently checked claims](results/verify-7-7-5-54.c4h.live.log). Reproduce the original search with `python3 branches.py 7-7-5-54.c4h`. These two bounds do not establish an exact finish after those moves.

The [table after e5](e5.csv) covers all 71 legal continuations. P2 plays e4 in 66 cases. Play f5 against d4h, d5 against e4h, and d4v against c3h, f1v or d4. To reproduce the two sides of the bound use `python3 branches.py 7-7-5-52.delay 7-7-5-54.e5`. The [transcript](results/coverage-7-7-5-54.e5.log) comes from running the upper proof with `build/verify --watch-win`. Use `python3 e5.py --csv reproduced.csv` for the transcript and legality checks.

If P1 answers e5 with **d4**, P2 can force a win with **d4v** in exactly 47 more plies including that wall. The [upper proof](results/verify-7-7-5-54.e5-d4.log) reaches ply 54. The [lower proof](results/verify-7-7-5-52.e5-d4.log) excludes a forced finish through ply 52 for each of the 72 legal P2 choices. In this [delay strategy](e5-d4.csv), P1 plays d5 in 66 cases. Against d4v, P1 answers e2h. These are sufficient choices and need not be unique. Check every action with `python3 e5.py --lower --csv reproduced.csv` and regenerate both streams with `python3 branches.py 7-7-5-52.e5-d4 7-7-5-54.e5-d4`.

On **8×8 with five walls each**, after e2 e7 e3 e6 e4 e5 P1 can jump to e6 and force a win by ply 55. The checker accepted 13,864,348 claims.

On **9×9 with five walls each**, after e2 e8 e3 e7 e4 e6 e5, P2 can jump to e4 and force a win by ply 60. The [checker](results/verify-9-9-5-60.center.log) accepted 77,894,211 claims. P1 can choose a different seventh move, such as d3h. The result above for delaying P2 through ply 54 uses that wall.

On **9×9 with ten walls each**, P1 can open **d8h** and prevent a forced P2 win through ply 44. The [coverage log](results/coverage-9-9-10-44.batch.log) records all 126 legal P2 replies. The solver visited 1,309,703,210 search nodes. The independent checker verified [the starting position](results/verify-9-9-10-44.batch.log) with 363,152,433 claims. This is a guarantee of delay. It leaves the winner open.

P1’s next move in that defense is **e8v in 105 of 126 cases**. The other 21 use three different replies. For example, after d8h d9 play c8v, and after d8h f9 play f8h. The [full reply table](opening44.csv) comes from choices recorded in the search log. An [independent legality check](results/opening44.log) replays all 126 three-ply sequences. Reproduce the extraction with `python3 opening44.py --csv opening44.csv`. These moves need the continuing defense, and there may be other choices that work.

The check through 41 plies on the standard board processed [all 131 first moves](results/coverage-9-9-10-41.batch.log). The solver visited 1,962,181,836 search nodes. The independent checker verified 679,779,994 claims, including the final claim about the starting position. The archive includes the initial move suggestions, [stream digest](results/proof-9-9-10-41.raw.sha256), solver and verifier for regenerating this large proof.

On the **standard board**, P2 can reply d2h to e2 and prevent P1 from forcing a win through ply 43. Against d2v, P2 has a defense through ply 41 with d1h. After d8h e7v, P1 can play f8h to prevent P2 from forcing a win through ply 44. After d8h b7v, [e8v achieves the same delay](results/verify-9-9-10-44.d8h-b7v.log). Each horizon includes the moves already played.

To inspect the exact commands or regenerate selected branches, use the commands below. Each key uses the ply count in the full game. The checker reports the target's remaining turns at the end of the prefix. The script compares the result with the prefix, horizon and SHA-256 digest of the original stream.

```sh
python3 branches.py --folder portable --show
python3 branches.py --folder portable 9-9-10-41.d2v 9-9-10-43.e2
python3 branches.py --folder portable 7-7-5-52.center 9-9-10-44.d8h-e7v
```

## Out-of-core calculations

For exact distances on 6×6, the disk-backed solver can keep consecutive wall layers in a working directory. It supports big tables with up to 31 non-goal squares per side and requires AVX-512, OpenMP and Zstandard. Here the last four parameters leave the run uninterrupted, limit large input groups to two blocks after 25 MiB, and disable the extra compression audit. The test target compares this solver with the independent in-memory distances and the stock thresholds.

~~~sh
make test-distance
build/dsweep 6 6 3 3 cache663 1 3 25 0 25 2 0
~~~

The checkpointed outcome sweep is intended for boards that exceed the memory of the simple retrograde solver. The following are fresh-run examples. Reuse an existing compatible cache directory to resume. These computations can occupy tens of gigabytes and run many hours. The other programs never need a sweep cache to check proof files.

```sh
Q_OPENING_TABLE=seven.op1 build/sweep 7 5 10 3 cache75 1 2 dual 0 3 0 -1 0 44 2 3
Q_OPENING_TABLE=six5.op1 build/sweep 6 6 5 3 cache665 1 4 dual 0 5 0 -1 3 28 2 3
Q_SPARSE=1 Q_REUSE_MIB=512 Q_OPENING_TABLE=six10.op1 build/sweep 6 6 10 10 cache66 1 4 dual 0 6 0 -1 4 38 3 6
python3 count.py 6x6 7x7 8x8 9x9
```

Adding `Q_RUNS=1` before a sweep command enables an optional [run-length filter](METHODS.md#resuming-large-calculations). It is safe to change that setting on resume with this version of the reader. Use `make test-buffers` to check the filter and restarts.

The disk solver also supports `Q_SEQUENTIAL=1` or `2` for in-place propagation and `Q_PAIR_TABLE=table.pair` for saving all two-wall outcomes. With `Q_TOTAL` and `Q_OPENING_TABLE=table.op2`, the tables can be compared using `python3 pairwalls.py table.pair`. See [how the tables are checked](METHODS.md). Run `make test-pairwalls` to compare with small full game graphs and to test re-export.

To process independent blocks at the same time set `Q_TEAMS=3` and use three threads per team in the fourth argument. `Q_TEAM_FROM=3` limits this to prefixes with at least three walls so that the largest blocks still run one at a time. Memory use, including the `Q_REUSE_MIB` cache, scales with team count. `make test-teams` checks the saved files against a serial run, interrupts two test runs and checks the results after resuming.

The counting script counts geometrically compatible layouts before testing reachability. Standard 9×9 through 20 walls has 1,375,968,129,062,134,174,771 such layouts. This is why the larger searches use strategy proofs covering groups of related positions.

## Sources and scope

- [Grant Slatton's article](https://grantslatton.com/solving-quoridor) and [repository](https://github.com/grantslatton/quoridor-solving) supply the reference table, conventions and small-board problem. The original table is transcribed in slatton.txt.
- [napolocreed/quoridor_3x9](https://github.com/napolocreed/quoridor_3x9) reports the 3×9 results and describes the no-stalemate argument.
- [jh85/smallgames](https://github.com/jh85/smallgames/tree/main/quoridor) and [Not-Ethan/barricades](https://github.com/Not-Ethan/barricades) are precedents for solving smaller variants by wall layers.
- [1GeV/quoridor-research](https://github.com/1GeV/quoridor-research) has related work on delaying the standard opening, proof verification and a formal finite bound.

The programs in this package were written for this investigation. The underlying ideas of retrograde analysis, bounded minimax, memoization and proof checking have a long history. The table records the computations made here without claiming publication priority.

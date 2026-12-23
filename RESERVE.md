# When can a jump beat the ordinary distance?

On a standard 9×9 board, let D be the distance from a runner A to the goal row, using open edges but treating both pawns as transparent. One turn here means a turn by A. The defender B has **at least two walls left**.

**A cannot force a finish in fewer than D turns unless A moves next and can jump immediately to a square with distance D − 2.** A diagonal jump counts. The condition is necessary. A possible jump alone need not win.

For example, if it is B's turn, the D-turn lower bound always applies with two walls in reserve. With only one wall there are exceptions even if no jump is currently available. A [seven-ply example](#why-one-wall-can-fail) below shows both the need for the extra wall and the small size of the exceptional area.

## Why this holds

Fix the board at the start of the argument. Later walls can only remove edges. Use the [general one-jump bound](METHODS.md#why-jumps-save-at-most-one-turn-against-a-delaying-reply) and the [spare wall lemma](SAFEWALL.md). The latter guarantees a legal placement whenever B needs to spend one of the two walls.

A simple observation will be useful. To beat D, A's ordinary steps before the first jump must always decrease the original distance by one. Spending a wall or stepping without that decrease has already paid for the greatest possible subsequent jump saving. B can invoke the one-jump bound from there. Also, a first jump that advances less than two edges in distance cannot help against the one-jump defense. B returns to the takeoff square and alternates as in that proof. Through the jump itself the progress then costs at least a turn for each unit. A further interruption by A placing a wall or reentering the shuttle edge loses at least one unit of progress, which pays for the maximum saving still possible. In particular a jump that immediately ends the game early would have to decrease distance by two.

Color the board like a checkerboard. Call the colors aligned when the pawns have the **same color on A's turn** or **opposite colors on B's turn**. An ordinary step followed by a change of turn preserves alignment. A cannot start a jump on an aligned turn.

### With alignment, one wall suffices

B keeps moving by ordinary steps while possible. As long as A is trying for an early finish, the colors stay aligned. If B can win, B does so. The only possible problem is B having no ordinary step because B's sole neighbor is occupied by A.

Suppose B is on such a leaf v and A is at its neighbor u. B spends the reserved wall. The only edge out of v must stay open because B still needs a path to the opposite side. A cannot jump through v. If A is already one step from goal in the original graph, a finish before D is impossible. Otherwise A must take a strictly advancing step away from u. B now steps to u and can alternate on u–v.

Neither endpoint can be an intermediate vertex of any remaining strictly advancing walk. A has already left u. A leaf cannot be crossed on a shortest path. In applying this observation, the leaf has been a leaf from the start of this argument, since neither player has placed any wall up to B's forced wait. A cannot interrupt this defense profitably by spending a wall, moving back to u or making a jump without a two-unit advance. This establishes the D-turn bound.

### Without alignment

If B moves first, B places a wall. It is now A's turn with aligned colors. The new distance is at least D and B retains a wall. Apply the preceding argument.

If A moves first, an immediate two-unit jump is the stated exception. Otherwise the only move still needing consideration is an ordinary step decreasing distance by one. B can use the previous paragraph at the resulting position. Thus A needs at least 1 + (D − 1) turns.

### When one wall is enough without alignment

If B moves first with the same color as A, B can spend the single wall and then use the [checkerboard defense without another wall](METHODS.md#a-checkerboard-bound-away-from-the-home-row) provided A's next ordinary step cannot leave B without an ordinary reply. It suffices that the pawns are more than two edges apart or that B has two open exits after the placement. For the latter, if B has at least two open exits **before** the placement, a suitable spare exists. Three or more exits suffice as a wall removes at most one edge at a given square. For exactly two exits take two simultaneously safe walls, available on 9×9 with at most 19 walls down. They cannot both remove an exit, since their joint placement would isolate B. Choose one that removes neither.

If A moves first and has no immediate two-unit jump, the same reasoning works at separation greater than three before A steps or with two available B exits. One may use the distance through the maze or the more conservative Manhattan distance. There is also a separate [home-row guarantee](SAFEWALL.md#application-to-a-pawn-race).

The argument extends to any board whose total initial stock admits a guaranteed legal spare whenever B has a wall. On 6×6, 7×7, 8×8 and 9×9 the [junction count](SAFEWALL.md#checking-the-geometric-argument) guarantees safe extensions up to 8, 12, 15 and 21 total walls respectively. The two-exit refinement with one reserve uses a strict inequality between the starting total and that extension limit.

## Why one wall can fail

P1 starts toward rank 9. Play the following legal history from the standard starting position.

~~~text
 1. d1   f9
 2. c1   e9
 3. c2   f9
 4. c3   e9
 5. c4   e8
 6. c5   e7
 7. c6   e6
 8. d4v  e5
 9. e4h  e5v
10. c6h  f6h
11. d7v  e7v
12. c8h  f8h
13. a1h  a2h
14. a3h  a4h
15. a5h  a6h
16. a7h  a8h
17. h1h  h2h
~~~

P1 is at c6 with no walls. P2 is at e5 with one left. The pawns are three edges apart. P1's ordinary distance is five, and P1 cannot jump. Yet **P1 forces a finish in four turns**, beginning with d6. P2 is now on a leaf, with just one adjacent square, e6. P1 has reduced the ordinary distance to four.

* **P2 moves to e6.** The wall e5v blocks a straight jump from d6. P1 jumps diagonally to e7. If P2 jumps to e8, P1 can jump to e9. Otherwise P1 can walk through e8 to e9.
* **P2 uses the last wall.** P1 plays e6. P2 is forced to jump to e7. P1 jumps to e8. If P2 jumps to e9, P1 can finish by a diagonal jump to either side. Otherwise P1 steps to e9.

The edges d6–e6 and e6–e7–e8–e9 are protected by existing wall conflicts. A last wall cannot take them away. Hence the same example after d6 shows that even **when B moves first**, one wall can fail.

[The independent check](reserve.py) enumerates legal actions from these positions and performs bounded minimax, testing both the claimed time and the possibility of a faster finish. It verifies all [67 P2 replies](reserve.csv) after d6 and the histories leading to both positions. Run `python3 reserve.py --csv reserve.csv` to reproduce the [result](results/reserve.log).

## Testing the bound

Run `make test-reserve` to check the example and compare the bound against full minimax on 690 selected endgame layouts across four board sizes. The [endgame test](auditreserve.cpp) considers all nonterminal pawn pairs with paths to goal and both turns. The runner has no stock in this test and the defender has one or two walls left. The bound applies more generally as proved above. The sample includes the layout from the example. It also includes positions that may never occur from the standard start.

Across 3,280,850 cases the test [accepted every one of 3,134,200 applicable lower bounds](results/auditreserve.log). Of 97,714 cases on 9×9 with two defender walls, 97,113 had no immediate two-step jump. No faster win occurred in any of them. Of the 601 with such a jump, 66 actually gave a faster forced win. With one defender wall there were three faster wins without such a jump. These are counts of pawn pairs and turns, not independent samples of game histories.

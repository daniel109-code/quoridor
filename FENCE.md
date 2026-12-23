# Preventing a future wall in the five-wall game

On 7×7, start with **e1 d6 e2 d5 d2 d4 d2h d3 c3v e3 c5v**. This is P2's turn, with the pawn on e3. P2 wants to reach row 1. Treat the other pawn as transparent for a moment. The route e3–f3–f2–f1 needs just three steps. A single enemy wall at **f2h** would close both crossings down the right side. The route length would jump to **12**.

P2 can put a vertical wall at **f2v** right away. The vertical and horizontal walls would cross, so the f2h threat disappears. Both steps from f3 down to f1 are still open. This matters even if the pawn is far away from the player making the threat. The distance comparison identifies a promising action. Only a separate proof against every legal response establishes the win.

I added the following move-ordering rule to [the search](zone.cpp), selected with `--fence 13`.

1. Look at a shortest walk to the goal. Any wall that lengthens the shortest walk must cut this particular walk. Examine just those placements, requiring that both sides still have a path.
2. Keep the worst threat that adds at least four steps. Skip threats that cut the preferred next step itself, or that cease to add four steps once the player takes that step. This targets future traps that survive an immediate advance.
3. Try a legal wall that would conflict with the threat. This can be a crossing or an overlap. Choose one that preserves a short route and, if possible, also lengthens the rival's route. If that search fails, the usual alternatives remain available.

The default settings use this on the target player's turn in an unrestricted search, with a walk of length two to seven, each player holding at least two walls and the target holding at least as many. The ordinary walk ignores jumps. None of these filters is part of the proof checker.

## Controlled comparison

The [six test positions](test_fence.py) have the same walls and different rival pawn squares. All have walk lengths 3, 12 and 3 under the three conditions above. Each run has the same visit limit of 1,250,000 per question. P2's deadline is turn 60 from the opening, counting each player's action as one turn.

| Guidance | Checked wins | Search visits |
|---|---:|---:|
| Earlier move ordering | 0 of 6 | 7,500,000 |
| Specify f2v by hand | 5 of 6 | 1,869,621 |
| Automatic protection | 5 of 6 | 1,869,621 |
| Automatic protection with saved move suggestions | 6 of 6 | 553,160 |

The two middle rows generate identical proof bytes. In the last row, the suggestions come from previous searches on these positions, so 553,160 measures the cost of replay. The verifier checks 75,966 individual claims and confirms **f2v** works in every position. It reports an incomplete *game* because the file contains only six subgames. The six query results are complete. Run `make test-fence` to reproduce the [test](results/test-fence.log).

This example came from a wider [set of seven positions](extensions7.csv) after P1's first three turns were pawn moves. The proposed P2 continuations cover 469 of 470 replies. The exception after **e1 d6 e2 d5 e3 d4 c3v d3 d2h f3** is **f2h**. In this case [all 65 legal P2 replies](results/coverage-7-7-5-60.edge-trap.log) were [checked](results/verify-7-7-5-60.edge-trap.log) and none forces a win through turn 60. A different earlier P2 choice or more time may be needed. That failure concerns this particular continuation.

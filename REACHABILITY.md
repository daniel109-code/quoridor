# Which 7×7 positions can actually occur?

With ten walls each I get **676,229,374,993,066,014 reachable nonterminal states**. A state distinguishes both pawn locations, the positions and orientations of the walls, each player's remaining stock and whose turn is next. Reflections count separately. Wall ownership has no effect after placement. Game histories, repeat visits and finished games are excluded.

[Totals by supply](reachable.csv) · [Counts by walls placed](layout-counts.csv) · [Code](reachable.cpp) · [Checks](results/reachable.log)

The simpler path and overlap tests alone admit 676,230,153,268,473,998 states, an excess of 778,275,407,984. This is roughly 1.15 extra states per million. Discarding all unreachable states this way would have very little effect on the cost of a full sweep. Search needs to avoid whole families of reachable states too.

## A test using just the last move

Start with any configuration satisfying the following conditions.

* The pawns occupy different squares off their respective goal ranks. Each has a path to its own goal ignoring the other pawn.
* Wall placements are geometrically compatible. The spent stock totals exactly the number of walls on the board.
* Call the player who is due to move **O**. Call the other player **L**, for last mover. Let L have spent p walls and O have spent q.

On each of the square boards from 3×3 through 9×9, every such configuration is reachable if p is positive, or if both p and q are zero. When p is zero and q is positive, there is one more test. Keeping O fixed, could L have arrived at the current square by a legal pawn move from another nonterminal square? Include ordinary steps, straight jumps and diagonal jumps. If so, the position is reachable. If no such move exists, the position is impossible.

**Proof.** With no walls, a breadth first search reaches every pair of distinct nonterminal pawn positions with either side to play. The [small search](reachability.py) checks this from the specified center starting squares. On 7×7 there are 3,458 such states and the greatest minimum distance from the start is 21 plies. This allows an arbitrary choice of pawn positions and first actor just before the wall placements.

If p equals q and both are positive, start with the pawns at their final squares and place all the walls in alternating order O, L. Every subset of a legal final wall set keeps both chosen paths open.

For unequal stocks with p positive, use the player who places fewer walls as a shuttle. Choose a neighboring square next to that player's final square, excluding the player's goal rank and the other pawn. Even a corner in the grid with one goal rank removed has at least two neighbors. At most one is occupied. Among the final walls at most one cuts the chosen edge. Reserve this wall for L's very last move if it exists. Otherwise reserve any wall. Interchangeable wall ownership is essential here.

When p exceeds q, L places one wall. Repeat an O step followed by an L wall p minus q minus one times. Finish with q pairs of O wall, L wall. When q exceeds p, repeat O wall, L step q minus p times. Finish with p pairs of O wall, L wall. Choose the starting end of the shuttle by parity so it finishes on the desired square. Either end can reach the goal via the final square while that edge is open. The nonmoving pawn is always at its final square. All moves are legal and the last wall may now cut the shuttle edge.

Finally if p is zero and q is positive then the last move must have been a pawn move. Reverse any possible such move. The starting square in the reversed move also has a route to the goal because it connects through the traversed edges to the final square. Ignoring pawn occupancy for this path test is part of the rules. In the predecessor, the new last player has spent q positive walls, so the preceding construction applies. Append the pawn move. This proves necessity and sufficiency.

## Counting without enumerating histories

At layer i let S be the sum over compatible layouts of all distinct, path-valid, nonterminal ordered pawn pairs. Let M count those pairs where P2 as last mover has no possible incoming pawn move. The corresponding count for P1 is identical by reflecting the board vertically and swapping the players. With K walls per player the layer has 1 + min(i, 2K − i) possible stock splits. Multiply that number by S, subtract M if 1 ≤ i ≤ K, then double for the two choices of next player. Sum from zero through 2K. This accounts for every state exactly once.

The counting program scans the board one square at a time from bottom to top. It keeps only connectivity among components that touch the current boundary of the scan, along with which ones touch the bottom. At each junction it tries empty, horizontal or vertical, respecting neighbors. Polynomial coefficients record how many walls have been placed.

* To get S, choose P1's position as the scan passes it. Discard a partial layout if the marked component disappears before it reaches the top. For P2, keep the total number of candidate squares in each component and the total already connected to the bottom. Addition suffices when components join. Never select P1's own square or P2's goal rank. This avoids a separate full scan for every pair of squares.
* To get M, first count the cases where P2 has no neighbor outside its goal rank. Such a square must be on rank two and open toward rank one. No straight or diagonal jump can end there from a nonterminal square through a pawn on rank one. Second, if exactly one neighbor outside the goal rank exists, it must be occupied by P1. Check the three other directions around P1 for legal jump sources. Any other arrangement admits an ordinary predecessor. For this second count the two pawns share a component which must reach both ends of the board. The program matches the required local edges as the scan passes them, merging patterns with the same remaining tests.
* For an independent check with stationary starting pawns, count layouts twice. The first calculation tracks connected cells. The second tracks connected wall segments joining boundary arcs that separate either pawn from its goal. The totals agree layer by layer. For 7×7 up to 20 walls the total is **34,693,843,084,783**. Every order of placement works for these layouts because adding only a subset leaves both paths open.

The calculations use unsigned 64-bit counts for sizes up to seven. The independent [geometric count](count.py) gives 114,125,850,071,869 compatible layouts through 20 walls on 7×7. Any partial placement extends to a different completed layout by leaving the suffix empty. The unweighted counts, pawn choices and incoming-move tests stay below the integer limit. The final stock sums use Python integers.

## Reproduction

Run `python3 reachability.py --csv reproduced.csv --layers layers.csv` to apply the theorem to the [saved transfer tables](results/reachable.dat). To regenerate the tables, compare every coefficient with the saved data, directly enumerate millions of small layouts, and compare with forward searches from the real starts, use `make test-reachable`. The two independent cross-checks are [flood fill and move generation](auditreachable.cpp) and [full reachable-state search](validate.py). The complete 7×7 count is a transfer calculation. It does not involve visiting every state, and it does not determine the winner.

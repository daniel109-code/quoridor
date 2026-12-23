# A finite upper bound for a forced win in standard Quoridor

**If either player can force a win from the standard opening, that player can force it in at most 139,893 plies.** For P2 the bound rounds down to 139,892 by parity. This is a worst-case ceiling. It does not identify a winner, and a draw remains possible.

This argument builds on the division into fixed-wall phases used by [1GeV's Lean proof of a 215,082-ply bound](https://github.com/1GeV/quoridor-research/blob/main/research/ongoing/PhaseHorizon.lean). The first part gives an intermediate bound of 147,134 plies. The second part counts approaches to isolated goal squares, uses symmetry in the opening, and bounds the final pawn race. The main extra restriction relates two adjacent phases. In an optimal line a winning wall cannot have been available earlier with the very same effect. The proof below is mathematical, with a Python check of the counts. I have not formalized the new argument in Lean.

## Ranks and phases

Assume a player W can force a win against player L. Assign each winning state its least guaranteed number of remaining plies. This rank is finite. One way to see this is to grow the ordinary finite-game attractor from the terminal wins. Add W turns with at least one previously won successor and L turns with all successors previously won. Outside this attractor L can stay outside forever or win.

Follow a line on which W minimizes this rank and L maximizes it. The rank decreases by exactly one each ply. At W's turn no legal move can lead to a winning successor with rank strictly smaller than the next state on the line. At L's turn every legal move leads to a win for W of rank at most that of the next state. No position can recur. By following this line we measure the actual minimum worst-case guarantee for W.

Count one nonterminal position just before each move. Phase p consists of the positions with exactly p walls on the board. The move ending a phase is counted in that phase. Within a phase the layout and remaining stocks are fixed. The line has at most 21 phases.

## Which pawn pairs can occur

Call a pawn **poised** if it is one forward step from its goal row and that edge is open, ignoring occupancy. Whenever either pawn is poised the current phase has at most four plies left, including the next move.

To see this, name the poised square x and its goal neighbor z. On the poised player's turn a vacant z gives an immediate win. With z occupied, an open lateral edge from z gives a winning diagonal jump. An available immediate win must be taken on the optimal line, since W minimizes time and L never has a winning move.

The only way to deny both finishes is to occupy z with both lateral exits shut, counting a board boundary as shut. Walls shutting the lateral exits at z also shut them at x because they span both ranks. A wall move ends the phase. If the poised player moves a pawn instead, the only move is to retreat one square to r behind x. The other pawn can then only step from z to x or spend a wall. After the step the first pawn jumps from r over x to z and wins. The edge to r must exist in the trapped case because the occupant of z needs a path to its own goal.

If the other player moves first, a pawn move can at most create the trapped case just analyzed. A wall move or a terminal move ends the phase at once. This accounts for the fourth ply.

Discard the last four plies of each phase, or the whole phase if it is shorter. Call the remaining prefix regular. Let Uₚ and Vₚ count regular positions with W and L to move, respectively. Their difference in absolute value is at most one.

Let u and v be the numbers of open edges into W's and L's goals. Each starts at nine and is reduced by two per horizontal wall on the respective seam. At least one edge remains on each seam. The number of ordered pawn pairs that are nonterminal, distinct and free of poised pawns is

    M(u,v) = (72 − u)(72 − v) − (63 − u − v).

The subtraction excludes coincidences in the seven interior ranks. These pairs can only increase as a set when walls are added. In the empty phase, reflection about the central file preserves both the position value and its rank. The 3,924 possible pairs include 44 fixed pairs. At a given turn only (3,924 + 44)/2 = 1,984 reflection classes can occur.

## A home row with a single entrance

The exceptional count M(1,1) is 4,980. In this case only one square of W's home row is connected to the rest of the board by a forward edge. Call it the gate. The other eight squares are on two line segments extending from that gate, possibly cut further by walls. L can never be on W's home row in a nonterminal position. L cannot jump over W on any of these eight squares because there is no open edge to L from such a square.

W cannot take a pawn step to one of these eight squares and immediately reverse that step on W's next turn within the same phase. Between these steps L must have moved along an ordinary edge. L could now reverse that move and restore the earlier position. The return is legal because W is back on its original square. That reply goes to a larger rank, contrary to optimality.

Consequently any visit to a segment from the gate must continue outward until the phase ends. A phase may also start inside a segment and head toward the gate. Each of the eight squares can occur at most twice in W's own sequence of pawn locations. It accounts for at most two positions of each turn type in the phase. Entry by a jump landing on one of these squares is impossible for the same adjacency reason.

Excluding these eight squares leaves 4,980 − 8 × 71 = 4,412 pairs. For one turn type in one phase, add at most 16 exceptional occurrences. For one turn type in each of two successive phases with the same single gate, add at most 32. Both counts are below 4,840.

## The shortcut across a winning wall

Suppose phase p ends with W placing wall i. A regular W-turn pawn pair in phase p **cannot** occur as a regular L-turn pair in phase p + 1. If it did, W could have placed i at that earlier turn. The later position proves the placement preserves paths for precisely those two pawn squares. The existing walls, remaining stocks after placement and turn all agree. This skips at least one move and contradicts minimal rank. Trimming the suffix ensures we are not counting the wall's actual immediate transition.

Let Cₚ be the entries in the following table. They bound both Uₚ and Vₚ separately.

| p | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 through 20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cₚ | 1,984 | 4,048 | 4,176 | 4,304 | 4,436 | 4,568 | 4,704 | 4,840 |

The entries after the empty phase maximize M over u = 9 − 2i and v = 9 − 2j with i,j between zero and four and i + j ≤ p. The case (1,1) uses the separate bound above.

For a phase ending with a wall placed by W, disjointness and nesting of the ordinary pair sets give Uₚ + Vₚ₊₁ ≤ Cₚ₊₁. If both phases have (1,1), count the 4,412 ordinary pairs across both phases and add the 32 possible exceptional occurrences. There is only one possible exception to the inequality, the transition **into** (1,1). Its allowance is 4,980 − 4,840 = 140. Once both exit counts are one they cannot change again.

## Summing the bounds

Suppose W places a walls and L places b, giving n = a + b + 1 phases. Start with a bound of twice the sum of Cₚ over the phases for all regular plies. Pair the phases on either side of W's last wall, third-last wall, fifth-last wall and so on. These pairs are disjoint, even if W places walls on successive W turns.

For each selected transition, the two regular lengths sum to at most 2(Uₚ + Vₚ₊₁) + 2 by alternation. This saves at least 2(Cₚ − 1) from the starting bound, with one possible extra cost of 280 across the whole game. The wall with zero-based index j among W's placements occurs in a phase p ≥ j, and the capacities are nondecreasing. So a safe total, including the removed suffixes, is

    2 × (sum of C₀ through Cₙ₋₁ − sum of (Cⱼ − 1) for j = a−1, a−3, … ≥ 0 + 140) + 4n.

The maximum over 0 ≤ a,b ≤ 10 is attained at a = b = 10. The capacity sum is 95,980 and the guaranteed deduction is 22,595. Thus the bound is 2 × (95,980 − 22,595 + 140) + 84 = **147,134 plies**.

## Refinement using the last two steps

Orient W toward rank 9 and L toward rank 1. This time discard the last **five** plies from each phase and the last **120** plies of the whole line, taking the union of the deletions. Again call what remains regular. A regular position and the position one move later both have no poised pawn, and the next move must be a pawn move. A regular position has rank greater than 120.

Consider a square z on a goal row and the adjacent interior square s. Suppose the edge s–z is open but the neighboring files on this seam are closed or off the board. No later wall can close s–z because a wall spans two files. Call each open neighbor n of s other than z an approach. Name the player aiming for z the runner and the other player the opponent.

Suppose the runner stands on n with the move and the opponent is off s. Step to s. The opponent was unpoised and cannot win by jumping over a pawn on this rank near its own start. The runner can finish on the next turn unless the occupant of z is trapped as in the earlier argument. Even then the runner can force a win. Retreat and return until the occupant steps, jumps away or runs out of walls, as in the [protected-path proof](CORRIDOR.md#why-the-test-works). At most 2 + 1 + 10 runner turns are needed. If the opponent is on s instead, a straight jump to z wins when arriving from directly behind s. A lateral approach wins by diagonal jump if the straight continuation is shut or off the board.

If the opponent moves first, consider its actual move on the optimal line. It must move the pawn and leave neither pawn poised. The runner can now use the preceding argument. Thus, whenever the jump from n over s to z is guaranteed, **every** pair with the runner on n is excluded from regular play. If the runner is L the alternative would win for L. If the runner is W the rank would be at most 26, including the opponent's possible initial move.

When a lateral straight continuation is open, the only exception requires the opponent to occupy s at the runner's turn. The opponent must already be on s, take a step there, or jump there over n. Write N(t) for the at most four orthogonally adjacent squares of t without considering walls. All exceptional starting squares are in N(s) ∪ N(n), including s itself. There are at most eight, independent of the current walls.

## Deductions from a group of one or two phases

For a single phase, bound each turn type separately. For a pair separated by a W wall, bound the disjoint sets of earlier W turns and later L turns together. In either case start with M(u,v) from the **last** phase of the group. Write X = 72 − u, Y = 72 − v. A row is the set of possible pairs with one W square fixed. A column fixes an L square. An allowed row has at least Y − 1 pairs and a column at least X − 1. All the following deductions apply only when the indicated seam count is constant across the group. No wall can change which files are open on that seam without changing its count.

**When u = 1, deduct 2(Y − 8).** There is only one possible last step for W. If s has two or more approaches in the last phase, take two of them. They were open throughout the group. Exclude at least Y − 8 pairs in each row by the approach argument, counting the coincidence with n among the eight exceptions.

Suppose there is just one approach n throughout the group. The jump over s is then always possible, so exclude the entire row of n, at least Y − 1 pairs. For each open neighbor m of n other than s, open through the group, W on m excludes all L squares on ranks 5 through 9 outside N(n) ∪ N(m). This gives at least 45 − 8 = 37 more pairs for each m. If two such neighbors survive, these deductions more than suffice.

Indeed if L moves first it must move its pawn. It cannot jump over m or reach n. At W's turn n is vacant and L is still on rank 4 or higher. W follows m, n, s, z. Once W steps to n, cutting n–s would sever W's only route to the goal. The edge s–z is permanent. A jump over s is always available if L is there. L cannot win in two intervening turns. Two ordinary steps do not suffice, and any jump over n or s lands on rank 6 or higher. The trapped finish again costs at most one extra turn plus one per opposing wall.

If m is unique throughout the group, take a neighbor k of m other than n, open in the last phase if possible and otherwise in the first phase. For W on k exclude all L squares on ranks 6 through 9 outside N(m) ∪ N(k). This gives at least 36 − 8 = 28 more pairs. If L moves first it must move its pawn and cannot jump over k or reach m. At W's turn m is vacant and L is on rank 5 or higher. W takes the route k, m, n, s, z. Once W reaches m, neither m–n nor n–s can be cut. Both jumps over n and s are guaranteed since neither has another side exit. L cannot finish in three intervening turns. A jump over m lands on rank 5 or higher, a jump over n on rank 6 or higher, and a jump over s on rank 7 or higher. Even allowing the trapped finish, W needs at most 4 + 1 + 10 turns. This is within 30 plies. If the last phase has no such k, W cannot be anywhere except m in that phase of regular play, since all access to m except from n is cut off. In that case the exclusion for k only needs to hold in the first phase. If even the first phase has no such k, the row of any other W square on rank 5 can be excluded instead.

A change within a group from at least two approaches to one leaves at least Y − 8 exclusions by using the surviving n. Allow a shortfall of at most 63 for that event. If n is unique throughout but has at least two such neighbors m in the first phase and just one in the last, the shortfall is at most 2(Y − 8) − (Y − 1 + 37) ≤ 19. Each change can happen only once, since the seam is down to one opening and open edges can only disappear.

If the last phase has no approach, or only one approach n with no such m, it has no regular positions. Indeed W must be connected to z and cannot be on z, s or the sole n. In this case bound the earlier phase by itself. The arithmetic check confirms that a single earlier phase never costs more than the proposed group capacity.

**When v = 1, deduct 8(Y − 4).** The eight home-row squares from the first argument account for at most four occurrences each across the two turn types being combined. They have full rows of Y pairs because L cannot be on W's home row.

**When v = 3, deduct X − 3.** If one corner file is closed, the wall there also closes the next file. The same segment argument applies to at least two W home squares. The deduction 2(Y − 4) suffices. If both corner files are open, at least one of them has its neighboring file closed because there is only one other open file. Fix such a corner for the entire time v = 3. It gives a permanent edge into L's goal.

An approach n to that corner in the later phase works throughout the group. A sideways jump over s goes diagonally to z because the straight continuation is off the board. The column of n is excluded. It contains at least X − 1 pairs and overlaps at most two rows charged for u = 1. The extra exclusions for m and k use L squares on ranks 5 and above, while this column fixes L on rank 2 or 3.

If there is no approach in either phase, the corner and s form an isolated pair. For example, take z = a1, s = a2. The edge a2–a3 is closed by a2h, so a2v is impossible. Closing a2–b2 therefore requires a1v, which also closes a1–b1. W cannot be on either square because it needs a path to rank 9. Both rows are excluded. If the last approach disappears between paired phases, allow a shortfall of X − 3 ≤ 68. This can happen only once for the fixed corner.

The home rows just excluded are disjoint from the W rows near rank 9 used for u = 1. The deductions for v = 1 and v = 3 are mutually exclusive.

## The opening and the last phase

In phase zero the 1,984 reflection classes suffice for **both turns combined**. Exchange the pawns and reverse the ranks to map the W-turn classes onto the L-turn classes. The empty layout and equal wall stocks are preserved. A winning state for W maps to one won by L. Consequently each W-turn class on our line removes a distinct L-turn class from consideration. Reflection within a turn also preserves the win time, so each class can occur only once.

Phase 20 has no walls left. We show that at most **8,198** regular positions can occur there, or at most **7,514** if v = 1. This bound will be used when the phase is counted singly.

By the [short-race rule](RACE.md#an-exact-rule-for-short-races), both pawns must be at distance at least five from their respective goals in regular play. Let X and Y now count only the squares at **finite distance at least five** from the goals of W and L respectively. If either set is empty there are no regular positions in this phase. Otherwise each has excluded its own goal row, all its poised squares and at least one square at each of distances 2, 3 and 4 along a shortest path. Thus X ≤ 69 − u and Y ≤ 69 − v. If v = 1, also leave the eight private W home cells out of X, giving X ≤ 60. They are at least eight steps from W's goal and outside L's set. Allow at most 32 regular occurrences for them separately.

Let C be the intersection of the two sets and t its size. We have t ≥ X + Y − 81, or t ≥ X + Y − 73 when v = 1. At most 2(XY − t) states remain, since the pawns have two possible turns and cannot coincide. We next rule out some of these states.

### When contact is necessary

Take a state in this phase. As in the short-race proof, choose R as the player who would win by walking shortest paths ignoring occupancy, breaking ties in favor of the player to move. Write r for R's distance, o for the other player's distance, and s for 0 if R moves next and 1 otherwise. Let e be the distance from the other pawn to **R's** goal.

If the [path strategy](RACE.md#following-the-path) succeeds for R, the winner is known within 4r plies. Hence a state of rank greater than 4r must admit a way for the other player to win against this strategy. That requires an interaction. Write h = 1 when the pawns have opposite square colors and R moves first, or when they have the same color and the other player moves first. Otherwise put h = 0.

With h = 1 the other player cannot jump first. At each of their turns before first contact, both pawns have the same color. The [first-interaction argument](RACE.md#bounding-the-opponents-progress) therefore puts every subsequent Pⱼ at distance at most j + s − h from the other pawn's initial square. Using the last-interaction table as well gives two necessary inequalities

    e ≤ r + s − h        and        o ≤ r + s + 2 − h.

Now fix two distinct squares in C. There are four states, from the two assignments of pawns and two players to move. Among these four, the two inequalities rule out at least

* one state if the squares are of opposite colors, **plus**
* one state if the two distances to W's goal differ by at least two, or if the two distances to L's goal differ by at least two.

The [arithmetic check](horizon.py) tests this assertion for all four distance labels between 1 and 13 and both color relations. This is exhaustive. The tests compare only differences of two labels with integers between −3 and 3. Sort the four labels, reset the smallest to 1 and shrink each consecutive gap above four to four. This preserves all tests, including the choice of runner, while keeping the largest label at most 13.

### Counting the missing states

Both color classes in C have size at most 32 since C lies in the seven interior ranks. Thus there are at least 32 max(0,t − 32) opposite-color pairs. For states of rank greater than 4r the first deduction alone gives a count bounded by

    2(XY − t) − 32 max(0,t − 32) + 32 [v = 1].

This decreases with t, so its maximum is readily checked using the lower bounds on t. The maximum is 8,198, falling to 7,994 when either set has size at most 64 and to 7,346 when v = 1.

Any finite shortest path to a goal has length at most 72, since it cannot repeat a vertex or use a goal vertex before its final step. Therefore the deductions certainly hold above rank 288. There can be at most 168 regular positions of ranks 121 through 288. For a smaller set size of at most 64 this gives at most 7,994 + 168 = 8,162 positions, or at most 7,346 + 168 = 7,514 when v = 1.

Suppose both sets have size at least 65. If both distances are at most 30 everywhere in their respective sets, all regular ranks already exceed 4r and we are done. Otherwise a single shortest path in one set includes distinct distance labels 5 through 31. At most 81 − 65 of those 27 squares can lie outside the other set. Choose eight in C with distinct labels to this same goal. For every other square of C, at most three of those labels can be within one of its distance. The second deduction therefore removes at least 5(t − 8) more states of rank above 288. There is no double counting because each such pair has exactly one of the chosen eight squares. Since t ≥ 49, this saves at least 205 states, more than the 168 intervening ranks. Thus 8,198 suffices in every case.

## Checking the refined total

For any given sequence of wall placements, take the cheapest grouping into individual phases and pairs separated by a W wall. Count a single phase at twice its adjusted capacity, with the opening and final improvements above. A pair costs twice the adjusted group capacity plus two for alternation. Handle the three possible shortfalls separately.

The [arithmetic check](horizon.py) maximizes this minimum over sequences by dynamic programming. Keep the two minimum costs B and A for each sequence, respectively including and omitting its last phase. Start with (1,984, 0). Append a phase of single cost S. The new pair is (B + S, B) if L placed the wall. If W placed it and the double cost is D, the new pair is (min(B + S, A + D), B).

The state indices count the walls placed by W and L and the two open seam counts. For each set of indices, discard a cost pair if another is at least as large in both coordinates, since the updates are monotone in both costs. Reversing one placement decreases one wall count by one and restores either no seam edges or two edges on one seam. Each wall count is at most ten and each seam count starts at nine. Permitting geometrically impossible placement orders only enlarges the maximum.

The maximum is 139,368 before the three possible shortfalls and trimmed suffixes. The bound is therefore

    139,368 + 2(63 + 19 + 68) + 5 × 21 + 120 = 139,893 plies.

Run `python3 horizon.py` to check the counts. The [saved output](results/horizon.log) gives the intermediate bounds.

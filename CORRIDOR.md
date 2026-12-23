# A race the opponent cannot block

**Even with ten walls left, an opponent can be unable to block a route.** Here is an example in standard Quoridor. After these ten pairs of moves, P1 can finish with e7, e8, e9 against every reply.

~~~text
 1. e2   f9
 2. e3   g9
 3. e4   h9
 4. e5   i9
 5. e6   h9
 6. d6v  i9
 7. e6v  h9
 8. d8v  i9
 9. e8v  h9
10. d5h  i9
~~~

P1 is in a one-file passage. The vertical walls make it impossible to put a horizontal wall across the exit between e8 and e9. The gap between e7 and e8 looks more dangerous. Neither d7h nor e7h crosses an existing wall. But either would leave the P1 pawn trapped, since d5h seals the other end of the passage. Both placements are illegal until P1 has passed the gap. P2 is too far away to interfere by moving its pawn.

The [example checker](corridor.py) validates the history and examines 228 pawn replies and 12,461 legal wall replies across both P2 turns. All 12,576 resulting lines end with the same three P1 moves. This example demonstrates a finish in a reachable position. P2 can deviate much earlier in actual play.

## A general test

Call the player trying to finish R, the opponent O, and let s be zero if R moves next and one otherwise. Consider boards at least four ranks high. Pick a simple open path P₀, P₁, …, Pᵣ from R's square to the first square on R's goal row. Let o be O's shortest distance to its own goal ignoring the other pawn. The test allows O any number of remaining walls.

1. For each directed edge Pⱼ to Pⱼ₊₁, look at the walls that could cut it without overlapping or crossing an existing wall. Every such wall, added alone to the present layout, must disconnect **Pⱼ** from R's goal. If R moves next, omit the first edge from this test.
2. At every bend Pⱼ, the square straight beyond Pⱼ when arriving from Pⱼ₋₁ must be off the board or blocked from Pⱼ by an existing wall.
3. Require **o > r + s**.

Then R can force a win without using another wall. R needs at most r of its own turns if it never faces a trapped goal occupant as described below. Otherwise a safe bound is r + 1 + b of its own turns, where b is O's initial number of walls remaining in this position.

## Why the test works

**The remaining route stays open.** Suppose a legal wall first cuts the untraversed suffix of the route. Let j index the earliest edge it cuts in that suffix. R's present square is still connected to Pⱼ. The test says the new wall would disconnect Pⱼ from the goal even without any other walls added since the test. Additional walls can only remove edges. R would have no path to goal, violating the rules. If R moves first it passes the exempt edge before O can act.

**The pawn can follow the route.** When the next square is empty, take it. When O occupies the next internal square, R jumps to the following square. This is a straight jump on a straight segment. At a bend it is a legal diagonal because the straight jump is blocked. The two edges needed for the jump are still open. Reaching the goal earlier also suffices.

**An occupied finish cannot stop R.** Write z for Pᵣ and x for Pᵣ₋₁. If O occupies z, an open lateral edge from z gives R a winning diagonal. Otherwise both lateral edges from x are also shut, since each board edge or vertical wall sealing z seals the corresponding side of x. O needs a path from z to its own goal, so the edges z to x and x to the square u immediately behind x must stay open while O stays on z.

R retreats from x to u. If O steps to x, R jumps to z and wins. If O places a wall, R returns to x. O can now jump out to u, leaving z open, or spend a wall to stay on z. The jump to u cannot itself win on a board of at least four ranks. Repeat as necessary. Each O wall in this sequence costs R at most one more turn beyond the one extra retreat needed against a pawn move. O cannot keep waiting forever.

**O cannot win the race first.** Work in the graph present when the test was run. It contains every edge used later. Call an O jump or an R jump over O an encounter. Before the trapped finish, R always advances at least one path index on its turns. Without encounters O has at most r − 1 + s ordinary moves before R wins.

At the first encounter, O's starting square has a walk to every later path vertex Pⱼ of length at most j + s. Indeed, if O jumps over R at Pᵢ, O has already had at most i + s − 1 moves. Add the step onto Pᵢ and follow the path. If R jumps over O at Pᵢ, O has reached Pᵢ in at most i − 1 + s moves. Spending a turn on a wall cannot increase the number of pawn steps taken.

Now suppose O wins before R. There is a last encounter, since we already handled the case of none. Once the trapped finish begins O cannot win, so we need only consider the ordinary route. If O jumps over R at Pⱼ, the landing is one edge from Pⱼ. O has at most r − j − 1 further moves before R finishes. Even if the jump wins immediately, the walk just constructed reaches O's goal within

    (j + s) + 1 + (r − j − 1) = r + s

edges. If R jumps over O at Pⱼ, O is already on Pⱼ and has at most r − j − 1 more moves. Either case contradicts o > r + s.

## Verification

Run the following commands with assertions enabled.

~~~sh
python3 corridor.py --example
python3 corridor.py --graphs
~~~

The graph test finds qualifying shortest paths independently of the search engine. It compares each prediction with a full retrograde solution of the reachable positions, including all wall placements by both players. The [no-wall race bound](RACE.md) handles a different situation in which the route may have bends with open straight continuations.

Across 679,906 reachable states in eleven games, the test applied 23,024 times against an opponent with walls. All 23,024 passed the outcome and time checks. Of these, 5,824 had a qualifying path using the disconnection test on at least one edge. See the [complete counts](results/corridor.log).

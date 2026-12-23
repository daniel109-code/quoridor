# Winning a race against a pawn that still has walls

The runner can sometimes ignore their own wall stock. The other player can still walk, jump or place any remaining walls. The [earlier deadline test](OBSTACLES.md) chose paths avoiding all contact. Here I allow either player to jump. I keep two facts about the opposing pawn between turns, a lower bound on its distance to its goal and its checkerboard color. For the actual move both pawn locations are known.

## A 7×7 example

Start with five walls each and play

~~~text
 1. d2   d6
 2. d3   d5
 3. d4   e5
 4. d5   c5
 5. b5   a5
 6. d1h  d2h
 7. a4h  d4h
 8. b5h  e5h
 9. a6h  f1v
10. b4v
~~~

P1 is on b5 without walls. P2 is on a5, has one wall and moves next. The pawns touch. P2's ordinary route to rank one takes ten steps. The new test certifies a P1 win in **seven more P1 turns**. The earlier separation test misses this win. Separate [six-turn](certificates/7-7-5-31.distance.qb.zst) and [seven-turn](certificates/7-7-5-33.distance.qb.zst) proofs show that seven is optimal from this position. One [longest continuation](results/7-7-5.distance.moves) starts with P2 moving to a6, continues with a5 b6 a6 c6 b6 a6 c6 c6h d6 a5 e6 a6, then ends on e7.

## A recurrence with small tables

Fix the walls. R wants to reach the top. O wants the bottom and has b walls left. Ignore occupancy when measuring distance. The following tables store sets of R squares. The index c is O's square color. Each guarantee covers **every** legal O position on that color at distance at least k from its goal.

* S(k,c) gives a win on R's turn using at most k + b more R moves.
* B(k,c) gives a win on O's turn using at most k + b − 1 more R moves.

The goal rank is always marked complete. At k = 0 mark only that rank. For each k ≥ 1 first calculate B, then S. Retain all successes from the preceding index. Use induction on b, then k. Every dependency in these rules has already been calculated.

### When O moves

O can spend a wall. Require the R square to lie in the child S(k,c) for every wall that leaves R a path. A wall cannot bring O closer or change its color. The child has b − 1 walls remaining, giving the required time. Tests may include a wall that would block O's own path. This extra restriction can only miss a success.

An ordinary O step changes its color and leaves distance at least k − 1. Require the R square to lie in S(k − 1, opposite color). This condition excludes every nonterminal square when k = 1.

A jump keeps O's color. If any qualifying O square can be adjacent, require S(k − 1,c) too. There is one extra danger. O might jump from distance k to k − 2. Check the possible sources and legal straight or fallback diagonal landings around R. If any such jump is possible, also require S(k − 2,c). This handles a jump directly to goal because no nonterminal R square passes S(0,c). A jump traverses exactly two edges, so no other jump reduces the distance below k − 1.

### When R moves

Look at neighbors of R in B(k,c). If there are two or more, at least one must be empty. Take an empty one. If the sole choice cannot contain a qualifying O pawn, use it. If O might be there, check that R can also jump over it onto a square in B(k,c). In all cases a move leaves a guarantee of at most k + b − 1 additional R turns.

There is one more case for boards of height at least four. A rival on the destination goal can be jumped sideways onto another goal square if either exit is open. If both are shut, the same walls or board edge close both side exits of the approach square. O needs a route to the opposite end, so the two edges directly back from the goal must remain open. R can retreat one square. If O moves, it must step onto the approach square and R jumps to goal. If O spends a wall, return to the approach square. O must either jump back past R, leaving the finish open, or spend another wall and restore the initial situation with two walls fewer. The O jump cannot reach its own goal at this height. Induction gives at most b + 2 R moves, so k ≥ 2 suffices.

Every branch is either a finish or has a strictly smaller remaining turn allowance after R moves. Induction on the ordered table construction rules out relying on a circular strategy.

## Measurements

I implemented the sets as bit masks in [distance_race.hpp](distance_race.hpp). A shift compares all the relevant squares at once. The [test program](audit_distance_race.cpp) reconstructs the top-level recurrence with individual pawn moves and compares every certified win with [full minimax](finale.hpp), including the turn limit. One variant deliberately ignores color.

For one or two walls left, the [test log](results/test-distance-race.log) covers 841,718 pawn pairs and turns over 288 sampled layouts. Of 237,164 actual runner wins, the separation method found 137,968, the new rule found 199,573, and the union found 208,213. Remembering the color gained 6,790 over the version that ignores it. There were no incorrect wins or time bounds in the sample. The calls with zero or three walls are separate tests.

On 32 sampled 7×7 layouts with nine walls placed and one wall left, the new rule found 25,434 of 30,415 wins. The separation rule found 17,181, including 967 the new rule missed. These are counts for the tested endgames. The full-game benefit depends on which positions search visits and which are already easy.

Reproduce the sample, scalar checks, two proof checks and line replay with `make test-distance-race`. All results concern a specific endgame or a sufficient condition. Failure of the test leaves the position unresolved.

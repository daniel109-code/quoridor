# How far ahead is safe in a pawn race?

**If the other player has run out of walls, a three-step lead guarantees a win when you move next. A four-step lead guarantees a win when the other player moves next.** Both thresholds are sharp even on a standard 9×9 board reached from the usual starting position.

Distances here are shortest paths through the open edges to a player's own goal, ignoring the other pawn. The test only needs two breadth-first searches. It is a sufficient test. Many smaller leads also win. The statement says nothing about a lead against an opponent who can still play a wall.

## A legal example for both thresholds

After the first 31 plies below, all 20 walls have been played. P1 starts each numbered pair, and P2 follows.

~~~text
 1. e2   e8
 2. e3   e7
 3. e4   e6
 4. e5   e4
 5. d5   e5
 6. d6   f2h
 7. a3h  d4h
 8. b5h  e5h
 9. e6h  h6h
10. c7h  e8h
11. g8h  b1v
12. d1v  h2v
13. e4v  f4v
14. g5v  c6v
15. d6v  a7v
16. b7v
~~~

| Position | To move | P1 distance | P2 distance | Perfect play |
|---|---|---:|---:|---|
| P1 on d6, P2 on e5 | P2 | 8 | 6 | P1 in 14 plies |
| After the only move, d5 | P1 | 8 | 5 | P1 in 13 plies |

In the second position P1 jumps diagonally to **c5**. The wall d4h prevents a straight jump. This is P1's only winning move. P2 cannot benefit from the tempting jump to b5, since P1 then jumps over P2 to a5. One line under best play from the first position is

~~~text
16.      d5
17. c5   e5
18. b5   d5
19. a5   c5
20. a6   c4
21. a7   c3
22. a8   c2
23. a9
~~~

Run `python3 race.py` to check the history and both outcomes. It builds the fixed-layout game graph for every legal pawn pair, propagates exact win times backwards from the goals and leaves any unresolved cycles drawn. It checks the inequality below on all 6,008 positions in this layout that meet its hypothesis and replays the history and continuation with a separate rules program. The proof of the general inequality follows.

## Proof

Let R be the runner and O the opponent without walls. Write r and o for their respective distances, and let s be zero if R moves next and one if O moves next. Suppose

    o > r + s + 2.

Fix a shortest path P₀, P₁, …, Pᵣ for R, starting at its current square. R will spend no walls. The layout therefore remains fixed. For clarity, the proof is for the usual rectangular grid with at least three ranks.

### Following the path

From Pᵢ step to Pᵢ₊₁ whenever it is empty. If O occupies that next square and R can jump to Pᵢ₊₂, do so. At a bend, if R cannot jump to Pᵢ₊₂, the only reason is that a straight jump is available. Take that jump. It lands one edge from Pᵢ₊₁. On O's intervening turn O must move off Pᵢ₊₁, since it cannot place a wall. R can then step back onto Pᵢ₊₁. Take any earlier finish that occurs along this strategy.

There is one end case. When O occupies Pᵣ, a legal sideways jump from Pᵣ₋₁ finishes immediately. If neither side exit is open, both lateral edges at Pᵣ₋₁ are also closed by the same walls or the board edge. R retreats one square directly away from the goal. This edge must be open because O has a path to the opposite goal. O can only step to Pᵣ₋₁. R jumps over O onto Pᵣ and wins. The intervening step by O cannot reach its own goal on a board of at least three ranks.

Thus R needs at most 2r of its own turns if O does not win first. The same applies to a shortest path with bends or a path that initially moves away from the goal.

### Bounding the opponent's progress

Call either an O jump or an R turn with the intended next path square occupied an interaction. If O could win before R without any interaction, it would do so with at most r − 1 + s ordinary moves. This contradicts the assumed distance.

At the first interaction we obtain a useful distance bound from O's **starting square** to every future path vertex Pⱼ.

- If O is about to jump over R at Pᵢ, O has already made i + s − 1 ordinary moves. One more edge would reach Pᵢ. Following the path from there puts Pⱼ at distance at most j + s for every j ≥ i.
- If R is at Pᵢ and its next square is occupied, O has reached Pᵢ₊₁ in i + s ordinary moves. This puts Pⱼ at distance at most j + s − 1 for every j ≥ i + 1.

Both arguments use ordinary walks in the fixed graph. They hold regardless of how many more encounters occur.

Now suppose O wins before R. Consider the **last** interaction up to and including that win. After it O only takes ordinary steps. An interaction that already forces R's finish cannot give O a win, so we can omit the terminal trap above.

| Last interaction | O's distance from Pⱼ just after it | Remaining O steps before R would finish |
|---|---:|---:|
| O jumps over R on Pⱼ | 1 | at most r − j − 1 |
| O jumps over R during the detour around Pⱼ | at most 2 | at most r − j |
| R jumps past O on Pⱼ to Pⱼ₊₁ | 0 | at most r − j − 1 |
| R overshoots O on Pⱼ at a bend | 0 | at most r − j + 1 |

In the second row, R has just jumped over Pⱼ and needs one turn to return. O ends its jump adjacent to the detour square, which is itself adjacent to Pⱼ. In the fourth row O has the extra turn before that return. The index j in every row lies in the range of the first-interaction bound, since R advances along the path apart from the one-step detours.

Join the walk from O's start to Pⱼ, a walk to O's location immediately after the last interaction, and O's remaining ordinary steps to the goal. The longest of the four bounds on this walk is

    (j + s) + 2 + (r − j) = r + s + 2.

This contradicts o > r + s + 2. Hence R wins, within at most 4r − 1 + s plies. The examples above show that equality in the distance condition can lose in either move order.

## An exact rule for short races

With **all walls spent**, if either pawn on a 9×9 board has distance at most four, the following rule determines the winner.

1. Pick the pawn with the shorter distance. In a tie, pick the player to move.
2. That player wins unless the shorter distance is four and the *other* player can jump immediately to a square with distance three to their own goal. In that case the other player wins by jumping. Check diagonal jumps as well as straight ones.

For instance, take this legal sequence from the standard opening.

~~~text
 1. e2   e8
 2. e3   e7
 3. e4   e6
 4. d4   e5
 5. d5   e4h
 6. c4v  f6h
 7. f7h  a1h
 8. a2h  a3h
 9. a4h  a5h
10. a6h  a7h
11. a8h  h1h
12. h2h  h3h
13. h4h  h5h
14. h6h  h7h
15. h8h
~~~

P1 on d5 has distance four. P2 on e5 has distance five. P2 can jump to d4 because c4v shuts the straight continuation. This is the only winning move. P2 wins in seven plies, for instance with **d4 d6 d3 d7 d2 d8 d1**. The other diagonal jump to d6 loses.

### Proof of the short-race rule

On a board of height H ≥ 3 let R be the player picked in step 1, with distance r. Suppose H ≥ 2r + 1. The exceptional jump can only occur at H = 2r + 1, when O moves first and can jump to a square of distance r − 1. Except for this jump, R wins in at most 2r of its own turns. As before, R can leave any spare walls unplayed if O has none. For the reverse verdict in the exceptional case both wall stocks must be empty.

Orient R toward rank H. Fix any shortest path for R and follow the strategy above. O needs at least r + s ordinary steps to win, so must interact to finish before R. The rank of Pⱼ is at least H − r + j. Compare the minimum number of steps to rank 1 with the time left in each row of the last-interaction table.

| Last interaction | Steps O still needs, at least | Steps available, at most |
|---|---:|---:|
| O jumps over R on Pⱼ | H − r + j − 2 | r − j − 1 |
| O jumps over R during the detour around Pⱼ | H − r + j − 3 | r − j |
| R jumps past O on Pⱼ | H − r + j − 1 | r − j − 1 |
| R overshoots O on Pⱼ at a bend | H − r + j − 1 | r − j + 1 |

The last two rows are impossible, since j ≥ 1 there. In the second row j ≥ 1 as well. Equality would require H = 2r + 1, j = 1 and both edges from P₁ through the detour square to O's landing to run down the board. The straight overshoot then came from P₀ directly above P₁. But P₁ has exactly r − 1 ranks and r − 1 steps to go, so the path must go straight back through P₀. A shortest path cannot do this.

This leaves only the first row with H = 2r + 1 and j = 0. O would have to jump on the opening move over R on the middle rank, land one rank closer to rank 1 and have distance r − 1. Conversely, if that jump is possible, O takes it. For r = 1 the jump wins at once. Otherwise O now has the shorter path. The inequality for the new runner is strict, H > 2(r − 1) + 1, so the argument just given guarantees O the win. Including the jump, at most 1 + 4(r − 1) plies suffice. On 9×9 this is 13 plies, while the ordinary case needs at most 16.

### Check the calculations

Run `python3 halfrace.py`. It replays examples of straight and diagonal exceptions, then solves every legal nonterminal pawn pair and turn on 128 layouts with all 20 walls spent. Each layout can be reached from the opening. The test includes all pawn pairs that have paths to their goals, even if a particular pair has no known history on that layout.

The [check](results/halfrace.log) covers 695,346 of 1,210,326 positions by the rule, including 36,870 ties and 255 jump exceptions, 55 of them diagonal. The sample uses a fixed random seed and gives a reproducible test. The argument above is what extends the result to all wall layouts.

## Disjoint shortest paths are insufficient

The two pawns can have **no common square on any pair of shortest paths**, yet the player who should lose a race by distance can force a win. Consider the following history from the ordinary 9×9 opening.

~~~text
 1. d1   e8
 2. e1   e7
 3. e2   e6
 4. e3   e5
 5. e4   d5
 6. e5   f5
 7. a2v  g3v
 8. e1h  f1v
 9. a5h  h4h
10. b7h  b3h
11. c8h  g6v
12. f6v  a8h
13. e7h  g8h
14. e2v  b6h
15. e4h  a4v
16. a7v  h2h
~~~

P1 is on e5 and needs six ordinary steps. Every shortest path uses only **d5, e5, d6, e6, d7, e7, d8, e8 and e9**. P2 is on f5 with a unique five-step path **f5 g5 g4 g3 g2 g1**. P1 moving first loses with either d5 or e6. Instead P1 wins in 11 plies with **g5**. This jump occupies the very next square of P2's route. P2 must jump straight through to h5 if jumping over P1 and cannot turn the corner to g4. One optimal line is

~~~text
17. g5   e5
18. g6   d5
19. g7   d4
20. g8   d3
21. f8   d2
22. f9
~~~

The [test](separation.py) gives two further examples with the same walls. In one, neither pawn can jump immediately and both distances are six. P2 moves first from f6, yet every move loses in 12 plies. In the other, P1 needs a diagonal jump to g5. All three histories and optimal continuations replay legally.

I investigated this question after reading the separation test in [Titanium's endgame code](https://github.com/titaniummachine1/titanium-engine/blob/main/src/titanium/endgame/cert_bridge.rs). The example concerns the mathematical shortcut on its own. It does not depend on which tests a particular engine enables in live play.

## A contact test that accounts for bends

Here is a sufficient test for the ordinary race verdict. Take R as the shorter-distance runner, with ties going to the player to move. As above, R has distance r, O has distance o, and s is one when O moves first and zero otherwise. We have o ≥ r + s. O must be out of walls. R may leave any spare walls unplayed.

For each square z compute three ordinary graph distances

* a(z) from the starting square of O,
* b(z) to O's goal,
* k(z) to R's goal.

Unreachable distances are infinite. Set h to one if the pawns are on different checkerboard colors and R moves first, or on the same color and O moves first. Otherwise set h to zero.

Choose a shortest path for R. At each nonfinal vertex z = Pⱼ, put k = k(z) = r − j. Mark z as vulnerable if any of the following tests succeeds. The last two tests depend on how the path goes through z. A jump always respects the compulsory straight jump and the fallback diagonal rule.

* **O jumps over R at z.** Some legal jump over z from a neighbor where O could still be playing lands on a square v with b(v) ≤ k − 1.
* **R jumps along the path.** For j ≥ 1 and z off O's goal, R facing O on z can jump from Pⱼ₋₁ to Pⱼ₊₁, and b(z) ≤ k − 1.
* **R overshoots a bend.** For j ≥ 1 and z off O's goal, a compulsory straight jump from Pⱼ₋₁ over z takes R off the path to u without winning immediately. Either b(z) ≤ k + 1 or a legal O jump from z over u lands at some v with b(v) ≤ k.

If **some shortest path** has

    a(z) + k(z) > r + s − h

at every vulnerable vertex, R wins in at most 4r − 1 + s plies.

### Why the test works

Follow this path by the strategy earlier in this note. With no interaction O can make at most r − 1 + s steps before the finish. Thus a defeat requires an interaction. At the first one, the [first-contact argument](#bounding-the-opponents-progress) puts every subsequent Pⱼ within j + s ordinary steps of O's start. If h = 1, O cannot jump first. Just before every O move until contact the two pawns are on the same color. First contact then comes when R's next square is occupied, giving the stronger bound j + s − 1. In either case

    a(Pⱼ) + k(Pⱼ) ≤ j + s − h + r − j = r + s − h.

Now consider the last interaction on any line where O wins. Each of the four rows of the earlier table marks the corresponding vertex as vulnerable. The first test handles a jump over R on the route. The second handles R passing over O along the route. The third handles both an overshoot followed by ordinary moves and a jump over R during the detour. The terminal trap cannot give O a win. Thus this last interaction contradicts the strict inequality at a vulnerable vertex.

### How to check every shortest path at once

Orient edges toward decreasing k. At each vertex and for each possible incoming edge, keep the largest achievable minimum of a(z) + k(z) over vulnerable points in the suffix of a shortest path. An empty minimum is infinity. Process vertices in increasing order of k. Try each outgoing edge and take its suffix value, reduced to a(z) + k(z) if that is smaller and the local test marks z. Choose the largest result. At the start there is no incoming edge, so only the first test applies there. On a grid of bounded degree this takes linear time in the number of squares, including all three distance searches.

Run `python3 separation.py` for the [checks](results/separation.log). On the same 1,210,326 positions as the short-race test, the contact test decided **1,184,706** positions, each in agreement with full retrograde play. Of these, 264,954 were beyond both earlier criteria, with both distances above four and o ≤ r + s + 2. The naive verdict was wrong on 15 of 807,534 positions with disjoint shortest paths. The test declined all 15. The coverage rate describes this sample, not the distribution of positions under optimal play.

# Winning choices after b2h on the 7×7 board

Each player starts with five walls. Count every individual action as one ply. The common opening here is **d2 d6 d3 d5 b2h c5h e3**. The first player is on e3 and the second on d5. The players have four walls each. The results below are about particular continuations. P2 still has other legal replies to e3.

## If P2 moves to e5

P1 wins by ply 63 with **d2h**. The [reply list](pivot7.csv) covers all 65 P2 moves after the wall. It also checks the alternative **e4**. P1 wins by ply 63 after 67 of the 68 replies to e4. In the remaining case, P2 jumps to e3. P1 can answer d2h and avoid defeat indefinitely. This last result leaves open whether P1 can force a win after the jump.

The proof of that defense came from a different order of moves. Starting after **d2 d6 d3 d5 b2h c5h**, compare these sequences.

- e3 e5 e4 e3 d2h
- d4 d3 d2h e3 e4

In the second line P2 jumps over P1 to d3. After the five actions both routes put P1 on e4, P2 on e3 and the same three walls on the board. The counts left in hand and the side to play agree. The [checker](pivot7.py) replays both routes, checks the unbounded defense and redoes both finite proof searches. It [accepted 5,144,304 records](results/pivot7.log).

## If P2 plays d4 and P1 answers e4

The wall that P2 places next can reverse the result. The following entries are guaranteed outcomes from the ends of the listed lines. If the result is given as “by”, a shorter win could exist.

| P2 wall | Next moves in order | Result |
|---|---|---|
| f4v | f5h | P1 wins by ply 63 |
| f4v | e5 e5h | P2 wins by ply 64 |
| e4v | a5v | P1 wins by ply 63 |
| e5h | f4 d3 | P2 wins by ply 64 |
| e5h | d2h | P2 wins on ply 56 by playing c4 |

For the first four conclusions [the checker](pivot_switch.py) validated 248 possible replies and [568,506 records](results/pivot-switch.log). The two P2 moves in **d4 e4 W** can also be played in reverse order here. Each [equivalent line](pivot-switch.csv) is checked separately for legality.

For the last row, the first proof establishes a win with **c4**. The other proofs rule out a win through ply 54 both before and after c4. Only P2 can win on an even ply. The [pair of bounds](pivot-cross.csv) establishes a win in 45 further plies before c4 and 44 after it. The [checker](pivot_cross.py) accepted [2,542,607 records](results/pivot-cross.log). These bounds refer to the game after d2h. They do not set a duration for the initial position.

### How the moves turned up

The searches used the standard idea of transpositions, which identifies histories reaching the same game state. The search programs written for this project also reuse strategies across different wall arrangements when a proof specifies which walls have to be present or absent. Here it helped to reverse the objective. Looking for P2 wins on a large set of positions exposed failed attacks. Turning the board around in the search engine gave us suggested ways for P1 to exploit them.

Two such moves were **f5h** and **a5v**. They were found among attempts to certify P2's replies in [one search](recipes/pivot-intercept/search.log). A new search with P1 as the target checked every legal P2 reply to both walls, including moves that never appeared in that failed attack. This took [385,236 visits](recipes/pivot-returns/recipe.json). A failed search on its own cannot establish the result.

## Reproduce the checks

Use a C++20 build with Python 3 and zstd. The default commands check the actual proof streams and compare the replay digests. The short CSVs help inspect the results.

```sh
make build/seven/streamwide build/seven/cyclic build/verifyboth
python3 pivot7.py --csv reproduced-pivot.csv
cmp pivot7.csv reproduced-pivot.csv
python3 pivot_switch.py --csv reproduced-switch.csv
cmp pivot-switch.csv reproduced-switch.csv
python3 pivot_cross.py --parent --csv reproduced-cross.csv
cmp pivot-cross.csv reproduced-cross.csv
```

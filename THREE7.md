# The first three turns on 7×7

**With five walls each, if P1 moves the pawn on their first three turns, P2 can force a win by ply 60.** From ply 7 onwards P1 can make any legal move, including placing all five walls. A ply is one turn by either player. This result leaves the winner of the unrestricted game open.

P2 plays d6 and d5, then advances again to d4 or jumps to d3 if P1 is on d4. If P1 takes another pawn turn, the [four-turn proof](FOUR7.md) already supplies a winning strategy. The new cases are the 2,520 ways to put down the first wall on ply 7. These produce just 360 different positions after merging equal states and left-right reflections. The player on move, both inventories and the time left must also agree.

The new [response table](three7.csv) contains 257 direct proof references for those 360 positions. For each of the other 103, the program plays one chosen P2 move and verifies every legal P1 answer. Seven positions further down require doing this once more. The [full run](results/three7.log) covers 7,097 distinct positions in this extra part of the proof.

| How a position closes | Count |
|---|---:|
| The proof checker already established the win from this state | 2,614 |
| It is a legal reply from an earlier proved P1 turn | 3,425 |
| One P2 move reaches a previously proved P1 turn | 5 |
| P2 has an immediate goal | 943 |
| P2 makes a move and we check every P1 answer | 110 |

An example of the second row is a game that reaches an earlier proof by playing the two walls in the opposite order. It is the equality of the resulting state that matters. The program tests the actual move in the proposed order, including both players' paths to the goal. The turn budget must still suffice.

One stubborn position arose after **c1 d6 c2 d5 c3 d4 d2v d3 d4 d2 c1h**. P2 is one rank from the goal and only needs to cross a wall. A winning move is to **retreat to d3**. The [branch checker](results/verify-7-7-5-60.turn.log) covers [all 68 replies](results/coverage-7-7-5-60.turn.log) after the retreat. Its reduced proof supplies record 29,443,471 to the table.

## Recheck

From the workspace with the certificates present, run

```sh
make build/verifyboth
python3 -u three_plan.py \
  --branch 7-7-5-60.back 7-7-5-60.turn 7-7-5-60.over-c1h 7-7-5-60.over-d1h \
  --choices three-choices.lines --folder certificates/three-60 certificates/three-last \
  --csv /tmp/three7.csv
cmp /tmp/three7.csv three7.csv
```

The check takes the four-turn proof through the verifier again, including its 65,252,749 claims. It also checks 162,712,513 claims in 106 more streams. These are counts of records read, including work that may recur across files. The program reconstructs the moves for the extra cases from [legal game histories](three-choices.lines). These choices only guide the search. Each one used in the proof is checked against every reply. Use the command above without the scheduling options `--draft` or `--selected`, both of which intentionally return incomplete status.

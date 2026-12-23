# The first two pawn turns on 7×7

**With five walls each, P2 can force a win by ply 60 against nine of the ten ways P1 can start with two pawn moves.** P2 answers the first pawn move with **d6** and the second with **d5**. The one sequence left open in this calculation is **d2 then d3**. A ply is one turn by one player, counted from the start.

In particular, if P1 wants to avoid this loss after opening c1 or e1 and seeing d6, the next move must be a wall. Even the straight d2 then d3 sequence needs a wall on the third P1 turn to avoid the [three-turn result](THREE7.md). This leaves open the outcome with a wall on any of P1's first three turns.

## Enumerating the choices

P1 starts at d1 and P2 at d7. Moving the pawn twice can bring P1 to one of six squares. Count visits by their actual move order, then combine mirror images and equal boards.

| P1 after two turns | Number of move sequences | Example P1 moves | Result with d6 and d5 |
|---|---:|---|---|
| b1 or f1 | 2 | c1 then b1 | P2 wins |
| c2 or e2 | 4 | d2 then c2 | P2 wins |
| d1 | 3 | c1 then d1 | P2 wins |
| d3 | 1 | d2 then d3 | Open |

On each of the first nine lines, P1 can next move the pawn or place a wall. The pawn moves are covered by replaying the complete argument for the first three turns. For the other case, P1 still has all 72 wall placements. The [648 histories](side7.csv) reduce to three boards times 72 choices before checking further symmetry. The [continuation table](side-proof.csv) lists 10,969 distinct positions used to close these lines.

The proof can reuse an answer from a different move order when the pawns, walls, remaining stocks and turn match and enough time remains. If the earlier proof covered a position with P1 to move, it covers **every legal P1 response**, including the exact move needed to reach the new position. Otherwise the program has to give a winning move for P2 and check all legal replies to it.

## Rechecking the result

Run the following from the project directory with Python 3, zstd and a C++20 compiler on a machine that supports the native build.

    make build/seven/streamwide build/verify
    bash check_side.sh

The [replay log](results/side7.log) begins with the four-turn defense, covering 65,252,749 proof records. It then checks 507,856,586 further records from 131 files, including 25 regenerated searches taking 1,791,978,583 visits. Each regenerated stream must agree with the original digest and each checked answer. Finally the program tests all 648 cases and requires an empty queue of missing proofs. On success it writes the two CSV files and prints the final completion message. There is no opening win claim for the unrestricted game in this test.

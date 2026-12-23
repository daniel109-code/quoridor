# When the sprint to d6 works

Take a 7×7 board with five walls per player. Play

    d2 d6 d3 d5 W d4 d5 d3 d6

Here W is P1's first wall. P2 goes to d4, P1 jumps over that pawn from d3 to d5, then each advances. The next turn belongs to P2, who has 26 more turns through ply 60. There are exactly 66 choices of W compatible with this sequence. A wall named c6h runs across files c and d between ranks 6 and 7. A wall named c2v runs between c and d along ranks 2 and 3.

**In 22 cases, P1 can force a win by ply 59.** They are

    a1h a6h b1h b1v b2h b2v c1h c1v c2h c2v c3v

and their left-right reflections. There is a simple way to remember P1's first answer. P1 threatens to take d7 and win immediately. P2 can only prevent that by putting c6h or d6h in the way. Step around the short end of the wall, to e6 against c6h or c6 against d6h. Both answers lead to a forced P1 win in all 22 cases. The original [delay check](rush.csv) only ruled out a P2 win through ply 60. A second search proved the [actual winners](rush-winners.csv) by requiring P1 to reach the goal.

**In 44 cases, P2 can force a win by ply 60.** In 42 of these, P2 puts c6h or d6h in the way. If P1 had already put one of those two walls down, P2 can instead advance to d2. See the [full table](rush.csv) for a sufficient reply in each case. Other moves could work too.

### One exact finish

With **a6h** as W, P1 can guarantee a win in **exactly 16 more plies** after reaching d6. P2 plays next. A [win proof](results/verify-7-7-5-25.fastgoal.log) shows P1 can win on the eighth remaining P1 turn. A [defense](results/verify-7-7-5-23.fastgoal.log) shows P2 can survive the seventh. One [optimal continuation](results/7-7-5.fastgoal.moves) ends with P1 walking from e6 to f6, g6 and g7 after a series of wall placements and pawn moves by P2.

## How to check it

Run from the solver directory with Python 3, a C++20 compiler and zstd.

    make build/verifyboth
    python3 rush.py --csv reproduced.csv
    cmp rush.csv reproduced.csv
    python3 rush_winners.py --csv winners.csv
    cmp rush-winners.csv winners.csv
    zstd -qdc certificates/7-7-5-23.fastgoal.live.qb.zst | build/verifyboth
    zstd -qdc certificates/7-7-5-25.fastgoal.live.qb.zst | build/verifyboth

The [replay](results/rush.log) checks all 9,930,063 proof records in the relevant files in `certificates/rush-60` and `certificates/deny-60`. The independent checker validates each inference and the board at the end of each requested history. The script tests every possible W and every legal P2 reply, including whether d7 wins. It checks the two evasions as separate positions in the denial proofs. The reflected positions have the same wall budgets and turn. A flipped row cites the original record and marks the reflection.

The [winner replay](results/rush-winners.log) checks 7,696,112 records in `certificates/rush-60` and `certificates/counter-59`. These include the claims for the two recommended counter-moves after a block. Deadlines are upper bounds, except where a separate defense establishes a matching lower bound.

This calculation tests just one candidate for P2's first two replies to W. Changing an earlier move can avoid the trap. For example, after c2h on turn five, the [e5 proof](results/verify-7-7-5-54.e5.log) guarantees P2 a win by ply 54.

## How P2 can stop two of the winning sprints

Take the same start through **d2 d6 d3 d5 W d4 d5**, with W equal to **f1h** or **b1h**. At that point P1 has jumped from d3 to d5. P2 is on d4. Stepping forward to d3 would allow P1 to reach d6 and force a win. Instead, **d5h wins for P2** in both cases. This wall goes immediately above P1. It blocks the route from d5 to d6 and the adjacent route from e5 to e6.

The [check](results/rush-rescue.log) covers all 68 replies for f1h and all 67 for b1h. The two histories in which P1 adds the other wall lead to the same position. That leaves [134 distinct positions](rush-rescue.csv) up to reflection. P2 can win by ply 60 in each of them. The deadline gives an upper bound on the time needed.

To recheck, run the following in the solver directory. This regenerates the four batches, validates 19,503,255 records, checks the two move lists and writes the answer table.

    make build/seven/streamwide build/verify
    bash check_rush_moves.sh

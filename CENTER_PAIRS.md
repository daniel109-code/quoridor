# Two walls after the central opening on 7×7

**With five walls each, P2 can force a win by turn 60 if play starts d2 d6 d3 d5 and P1 places a wall on each of turns five and seven.** Each player's action counts as one turn. P1 has all legal options from turn nine onward. This is a conditional win. It leaves open both the best time and what happens if P1 chooses a different opening or alternates wall placements with pawn moves.

P2 plays d4 on turn six, with four exceptions. Against c2h or c4h, P2 plays e5. Against d2h or d4h, P2 plays c5. Turn eight depends on both walls. Look up the first seven moves in the [reply table](center-pairs.csv). The [replay](results/center-pairs.log) checked 49,273,918 claims covering all 4,920 legal histories.

## Why the number of cases shrinks

There are 72 places for a first wall and between 68 and 69 for a second wall. Two walls can overlap or cross, so the count is less than 72 squared. The order can sometimes be ignored. As an example, a1h d4 a2h and a2h d4 a1h lead to the same position. P2 jumps to d2 in either case. Mirroring across the center file helps too. These two reductions leave 1,378 distinct positions.

Changing the order can change P2's move. The checker can sometimes wait one more turn to find a valid match.

| Turn | First history | Second history |
|---|---|---|
| 5 | e2h | c2h |
| 6 | d4 | e5 |
| 7 | c2h | e2h |
| 8 | **e4** | **e4** |

The two P2 pawns are on different squares on turn seven. After e4 the positions agree exactly. P1 is on d3 with three walls left, P2 on e4 with five, and P1 moves next. The wall locations and the number of turns available agree too. A single proof can handle both histories because P1 has the same options in each. The `join_after_reply` column records both uses of this argument, including the mirror image.

A proof claim can cover multiple positions if its strategy only needs certain walls present or absent. In total the 4,920 rows refer to 937 distinct pairs of proof file and record number. Each of those records depends on earlier verified claims.

## The last two cases

Forty proof files establish a turn-54 guarantee for 4,918 histories. The two gaps are reflections of each other. After **c3v d4 d2h**, P2 plays **d5h**. After **d3v d4 c2h**, P2 plays **c5h**. A move recorded in a long, unfinished search suggested this choice. I tested it again from the exact position and [checked every one of the 62 P1 replies](results/coverage-7-7-5-60.right.log). This proves a turn-60 guarantee. It leaves open whether the two cases also work by turn 54.

The extra search produced 7,164,327 claims. Tracing backward from the conclusion and keeping just the claims that support it left 1,282,421. The smaller file ([verification log](results/verify-7-7-5-60.right.live.log), proof file `certificates/7-7-5-60.right.live.qb.zst` stored separately) was checked again.

## Repeat the check

Run these commands from the workspace with the proof files in `certificates/pairs-54/` and the extra file in `certificates/`. They require a C++20 compiler, Python and zstd.

```sh
make build/verifyboth
python3 center_pairs.py --csv reproduced-pairs.csv
cmp center-pairs.csv reproduced-pairs.csv
```

The Python program reconstructs the legal histories, independently checks moves and joins, and invokes the C++ checker on the decompressed proof streams. It returns success only when every required case passes. The optional `--draft` setting uses saved data to schedule the next jobs, always exits with a nonzero status and cannot certify a result.

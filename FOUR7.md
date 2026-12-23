# How early must P1 be prepared to play a wall?

On 7×7 with five walls each, **P2 can force a win by ply 60 if P1 spends the first four P1 turns on pawn moves.** Starting on ply 9, P1 can make any legal move. This improves the [previous result](LATE.md), which allowed the first wall on ply 11. One ply is a single move by one player. The unrestricted winner and the fastest possible win remain open.

## A strategy until the first wall

P2 advances down the d file, jumping if necessary and taking a win as soon as possible. Every P1 pawn move is considered. If P1 keeps moving, 1,217 histories end in a P2 win by ply 12. Among the games still going when P1 places a first wall, 8,856 histories stop at this decision on ply 9 and 22,752 on ply 11.

Two different histories can reach the same board. We compare pawn squares, placed walls, remaining supplies, player on move and time. We also use the left-right symmetry of the board. The 31,608 histories then require 1,080 distinct answers. Here is how the [check](results/four7.log) covers them.

| Reason P2 can win | Positions |
|---|---:|
| A legal move to the goal is available immediately | 665 |
| Exchange the two walls as explained below | 339 |
| Use a checked search proof | 76 |

The [opening table](pawnfront.csv) covers the pawn decisions. The [first-wall table](four7.csv) gives a response and a proof reference, sometimes with both orientations of a position. A table entry by itself only tells you one move.

## Why exchange works

For example, after **c1 d6 b1 d5 a1 d4 a2 d3**, P2 is two steps from winning. Suppose P1 places a1h. P2 goes to d2. Most moves allow an immediate P2 win. What if P1 plays **c1h** to cut off d1?

Compare the last three moves of the two sequences.

| P1 | P2 | P1 |
|---|---|---|
| a1h | d2 | c1h |
| c1h | d2 | a1h |

Both orders are legal, and every part of the resulting position agrees. A proof that P2 wins by playing d2 against c1h has to handle **every** P1 reply, including a1h. This already covers the first order. If the proof against c1h had used a different P2 move, we could not infer this. If P1 occupies d1, even a vertical wall can affect a sideways jump. The [exchange checker](lasttwo.py) enumerates legal replies explicitly. Across these 339 positions it checks 23,697 immediate wins and 658 exchanges.

## Recheck from the workspace

Use a C++20 compiler, Python 3.10+ and the zstd command. The direct proofs are in the workspace, including a partial stream at the stronger ply 54 cutoff. The standalone verifier establishes exactly which continuations a partial stream proves. The driver requires full coverage of all necessary cases before reporting success.

```sh
g++ -std=c++20 -O3 -DCHECK_BOTH verify.cpp -o verify-four
python3 pawnfront.py --verify "$PWD/verify-four" --after 8 --audit --exchange \
  --folder certificates/wait-four \
  --branch certificates/7-7-5-60.b3-final.live.qb.zst \
  --branch certificates/7-7-5-60.c4-final.live.qb.zst \
  --branch certificates/7-7-5-60.c2-final.live.qb.zst \
  --prior-54 certificates/7-7-5-54.c3-c4-d3.part.qb.zst \
  --plan check-four.csv --edges check-edges.csv
cmp four7.csv check-four.csv
cmp pawnfront.csv check-edges.csv
```

This checks 65,252,749 proof records. The Python driver generates openings and tests the exchange rule. Audit mode cross-checks moves using a second rules implementation. The result requires no assumption that P2 keeps advancing down the d file after the first wall.

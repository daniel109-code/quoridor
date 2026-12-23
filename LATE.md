# The first wall on 7×7

With five walls per player, **if the first player only moves their pawn on their first five turns, the second player can win by ply 60**. A ply is one turn by one player. Starting on ply 11 both players have every ordinary choice. This is a sufficient strategy for P2 in a restricted opening. The time need not be optimal. Whether P2 can force a win with an earlier first wall is open.

## Why this eliminates a group of openings

P1 starts on d1 and wants to get to rank 7. P2 starts on d7 and wants to get to rank 1. Until P1 spends a wall, P2 goes straight down the d file, jumping over P1 if necessary, or takes a winning move whenever available. This reaches the goal by ply 12 if P1 never plays a wall. Even if P1 occupies the square right at the edge, a legal jump sideways can win.

There are 1,217 histories that finish with no wall. P2 wins one on ply 8, 128 on ply 10 and 1,088 on ply 12. On the 316 histories still running just before ply 11, P1 can choose any of 72 first walls. This gives another 22,752 histories ending at that decision.

Two histories can reuse a proof when their wall layout, pawn squares, remaining walls, player to act and time agree, including after a left to right reflection. This reduces 22,752 histories to 540 positions. In 525 P2 can finish immediately. A wall like c1h, across the last step from d2 to d1, can save P1 for now. There are only 15 distinct cases left. The nine compressed files in this package prove P2 can win from all 15 against **every** subsequent legal defense. No assumption about future movement down the central file is needed in those proofs.

## Check the result

On a 64-bit Linux system with Python 3.10+, GNU C++ and the zstd command, run from the extracted directory.

```sh
sha256sum -c SHA256SUMS
g++ -std=c++20 -O3 -DCHECK_BOTH verify.cpp -o verify
python3 pawnfront.py --verify "$PWD/verify" --folder certificates/wait-five --after 10 --audit --plan check.csv --edges edges.csv
cmp late7.csv check.csv
cmp pawnfront.csv edges.csv
```

The Python driver checks the opening tree. A second implementation checks legal moves in audit mode. The standalone C++ program reads the saved proof records and verifies their premises. Each file covers a selection of responses, so the checker reports a partial file and names the moves proved. The driver requires coverage of every necessary case after grouping, independently of the search's reported coverage. Removing required files results in an incomplete report and nonzero exit status.

The two tables show a representative sequence per position and its earlier pawn choices. In `late7.csv`, `goal` marks a final step. A record number points to a verified continuation in the named file. Reflected positions use reflected moves. The opening tables alone contain no strategy for all later turns. A square is given by file and rank. A wall is named by the lower left of the four squares it touches, with h for horizontal and v for vertical.

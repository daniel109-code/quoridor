# A straight opening on 6×6

For **one through six or ten walls each**, P1 can preserve a forced win by advancing straight up the d-file until P2 places the first wall. Jump when necessary. If a pawn occupies d6, jump diagonally onto either open goal square. If P2 keeps moving a pawn, P1 wins by ply 9.

This is a strategy for the opening. It need not minimize the length of the game. P1 must still play well after P2 places a wall.

With ten each, three wall openings also preserve a forced win. These are **a1h, e1h and d5h**. After d2 d5, P1 can play d3 or any of c1h, e1h, d4h and c4v. After d2 d5 d3 d4, the winning moves are d5, c1h, c2h, d2h and d1v.

## How to answer the first wall

Use the [reply table](firstwall.csv). Find the row for the starting stock, pawn squares and first wall. A nonempty recommendation is one winning move. A blank means P1 needs a wall and the table does not identify a winning one. The next column lists every winning pawn move. There are 1,850 possible histories leading to a first wall and 850 distinct positions for each stock. The first column of figures below counts positions, without weighting them by the number of histories.

| Walls each | No legal forward move | Can advance, but doing so loses | Must play a wall |
|---:|---:|---:|---:|
| 1 | 34 | 2 | 0 |
| 2 | 34 | 1 | 0 |
| 3 | 34 | 2 | 0 |
| 4 | 34 | 0 | 0 |
| 5 | 34 | 4 | 1 |
| 6 | 34 | 14 | 7 |
| 10 | 34 | 22 | 23 |

The last column can overlap the first two. For instance, with five walls each there are exactly four cases where advancing is legal but loses.

| P1 | P2 | P2's first wall | A winning reply |
|---|---|---|---|
| d2 | d6 | b2v or c3h | e2 |
| d4 | e5 | c5h | e4 |
| d4 | e5 | e5h | c4 |

### Seven mandatory wall replies with six each

A two-move rule covers all seven positions. Play **c1h** when P1 is on **d3** and **c4h** when P1 is on **d5**. Neither wall works in all seven cases. The [winning walls](wall-replies.csv) were calculated from the retained two-wall positions. A [separate program](pairwalls.py) also used these positions to reconstruct the one-wall outcomes in [876,000 cases](results/wall-replies.log), covering every starting split with 12 walls in total and at most ten per player.

To check the picks, run `python3 pairwalls.py --csv wall-replies.csv`. The table also gives several winning walls for the exceptional five-wall position, using the stronger result against an opponent with two extra walls.

### Six mandatory wall replies on turn two with ten each

After d2, P1 must play a wall on the next turn if P2 plays **c2h, c3h, e5h, a2v, b2v or c2v**. This follows by checking all legal pawn moves from the saved one-wall matrices. The position is a forced P1 win but every pawn move loses. To inspect these six positions, filter [the first-wall table](firstwall.csv) to ten walls each, P1 on d2, P2 on d6 and no winning pawn move.

### The sole forced wall at five each

After **d2 d5 d3 d4 d5 c5h**, P1 cannot win by moving a pawn. P1 can force a win with **c4h**. Exactly 13 further plies are needed from this position, counting c4h as the first of them. One line meeting the bound is

~~~text
 1. d2   d5
 2. d3   d4
 3. d5   c5h
 4. c4h  d3
 5. c2h  e3
 6. e2h  e5h
 7. b3v  d3
 8. c5   c3
 9. b5   d3
10. b6
~~~

Both [the win](certificates/6-6-5-19.wall.qb.zst) and [the defense against a faster win](certificates/6-6-5-17.wall.qb.zst) are conditional on those first six plies. The 19-ply length does not apply to the starting position. A [separate replay](results/6-6-5.wall.moves) matches the decisions of the two strategies.

## What about playing the first wall ourselves?

After **d2 d5** the only winning move with five each is d3, even considering all 50 walls. After **d2 d5 d3 d4**, either jumping to d5 or playing c2h wins. No other move wins. The same statements hold with four each.

The position of the first wall matters on other boards as well. On **7×5 with ten walls each** P1 wins the ordinary game, but cannot win while leaving the first wall to P2. For example, after d2 d4, the six winning walls are a1h, c1h, d1h, f1h, c3v and d3v. Every pawn move loses.

## How these conclusions were checked

The [calculation](firstwall.py) starts from the zero-wall and one-wall outcome files written by the full stock sweeps. For every position without walls, a pawn move has its ordinary successor and each wall leads to the outcome in the one-wall table. An opponent winning outcome is read by reversing the ranks, exchanging players and using the other stock allocation. Taking the least winning sets, with unresolved cycles counted as draws, recovers every empty-board result. Repeating the calculation with only forward pawn moves for P1 until the first wall checks the opening plan. Enumerating all of P2's alternatives and using the one-wall data then checks the replies to each placement. The first-wall data can establish when no pawn move wins. The specific c4h recommendation in that case comes from the two deeper proofs.

Run these commands from the source directory to see all the results, query an arbitrary legal sequence of pawn moves, and check the exceptional case. The position query lists the outcomes of every legal move, including a first wall.

~~~sh
python3 firstwall.py
python3 firstwall.py results/6-6-5.op1 d2 d5 d3 d4
python3 firstwall.py --replies checked.csv
cmp firstwall.csv checked.csv
make -f Makefile.portable portable/verify portable/variation portable/streamwide
python3 test_firstwall.py --bin portable --regenerate
~~~

The [test program](test_firstwall.py) also supports `--graphs` with the native `build/sweep` program. It compares opening outcomes with a separate graph solver including games in which either player is forbidden to initiate wall play. The comparison covers every reachable position with at most one wall placed in the listed test games. See the [test output](results/test-firstwall.log).

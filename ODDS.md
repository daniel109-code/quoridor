# How much is one extra wall worth?

These games use the usual starting squares and every ordinary legal move. Only the initial stocks differ. The aim is to test how sensitive the outcome is to resources. Where the equal game at the lower stock is settled, the extra stock goes to the player who loses that game.

Each heading gives a pair of numbers of walls. On **6×6 and 8×8 the larger stock goes to P2**. On **7×7 and 9×9 it goes to P1**. Entries with links have an exact length and one optimal line, including the opening. A ≤ sign gives only a guaranteed upper bound. An empty entry indicates no verdict in this table.

| Board | 0 and 1 | 1 and 2 | 2 and 3 | 3 and 4 | 4 and 5 | 5 and 6 |
|---|---|---|---|---|---|---|
| 6×6 | [P1 in 11](odds-lines/6-0-1.moves) | [P2 in 16](odds-lines/6-1-2.moves) | [P2 in 24](odds-lines/6-2-3.moves) | [P2 in 30](odds-lines/6-3-4.moves) | | |
| 7×7 | [P1 in 13](odds-lines/7-1-0.moves) | [P1 in 17](odds-lines/7-2-1.moves) | [P1 in 21](odds-lines/7-3-2.moves) | [P1 in 29](odds-lines/7-4-3.moves) | P1 ≤ 65 | |
| 8×8 | [P1 in 15](odds-lines/8-0-1.moves) | [P1 in 21](odds-lines/8-1-2.moves) | [P2 in 26](odds-lines/8-2-3.moves) | [P2 in 34](odds-lines/8-3-4.moves) | | |
| 9×9 | [P1 in 17](odds-lines/9-1-0.moves) | [P1 in 21](odds-lines/9-2-1.moves) | [P1 in 25](odds-lines/9-3-2.moves) | [P1 in 35](odds-lines/9-4-3.moves) | P1 ≤ 47 | P1 ≤ 69 |

For example, on 8×8 a second wall for P2 still leaves P1 a win when P1 has one. Moving both inventories up by one changes the winner. The linked games show how different the critical continuations are even after the same five moves.

## What follows by monotonicity

If a strategy works with a walls against b, it still works with a larger own stock or a smaller opposing stock. Ignore unused walls and answer the opponent as in the original strategy. Every move the opponent can make is still included in that strategy. The same turn bound holds, though the fastest win could be shorter.

On **9×9 and 7×7** these results, combined with the [equal-stock results](RESEARCH.md), settle the winner whenever **at least one player has four walls or fewer**. In these cases P1 wins precisely when P1 has more walls than P2.

- For P2 stock b ≤ 4 and P1 stock above b, use the win for P1 with b + 1 against b.
- For P1 stock a ≤ 4 and P2 stock at least a, use the P2 win with a against a.

This reasoning also holds when the larger inventory is ten. It does **not** answer the ten-against-ten question. Increasing both stocks can change the winner, as on 5×5.

On 9×9 with **six walls for P1 and five for P2**, P1 can force a win by ply **69** with e2. The [checker receipt](results/verify-odd-9-1-6-5-35.log) covers 216,557,761 claims. The search examined 666,323,602 nodes. This establishes five more winners, since the argument also applies with seven through ten for P1 against five for P2. The exact length at six against five remains open.

Two necessary conditions follow for the **standard opening**.

- A winning P1 strategy must use **at least five** walls on some line. Otherwise P1 could play that strategy with four walls. A four-wall P2 can defeat it.
- A winning P2 strategy must use **at least six** walls on some line. Otherwise P2 could play that strategy with five walls. A six-wall P1 can defeat it. In fact P2 cannot even delay P1 through ply 69 while using at most five walls throughout.

Both statements allow different choices of wall on different lines. A player with a capped strategy can keep track of the larger nominal stock internally. The opponent's moves remain legal because a move depends on the acting player's stock and the board. Neither statement identifies the winner of the standard opening.

## Looking up any pair of wall counts

The **Separate wall counts** tab in the [offline results](overview.html) lets you select a board from 3×3 to 9×9, then choose P1’s stock by row and P2’s by column. The [full stock spreadsheet](supplies.csv) gives a separate row for each of the 847 choices. Its source fields use the order side, P1 stock, P2 stock. For example, `9-5-4` means a 9×9 board with five walls for P1 and four for P2.

An outcome and its fastest known guarantee can have different sources. The outcome source is a nearby allocation that proves the winner. The upper source has the strongest applicable finish guarantee. The lower sources show how a player can be denied a quick victory. A blank field means no claim of that type. For example, if the upper source gives P1 a win by 35 and the P1 lower source excludes P1 through 33, the exact length is 35. A guaranteed defense against P1 proves the same delay with fewer walls for P1 or more for P2.

The three smaller squares were also swept with every stock split. There are no draws among these starting positions.

| Board | P1 wins if and only if |
|---|---|
| 3×3 | P1 has at least one wall and P2 has zero. |
| 4×4 | P1 has at least one wall or P2 has at most one. |
| 5×5 | P1 has at least five walls or P1 has more than P2. |

These rules cover starting supplies from zero through ten. The three boards include exact times for every allocation. Across the 363 games, two different [exhaustive solvers agree](results/test-supplies.log) on the outcomes of all 7,469 legal first moves. On 5×5 P1 can win against ten in 25 plies using just five walls. With only four, P2 wins in 26.

The 5×5 numbers below give the exact plies under perfect opposition. Rows give P1’s initial walls and columns give P2’s. The rule above identifies the winner. Equal results for larger starting stocks have been grouped.

| P1 \ P2 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 through 10 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 8 | 8 | 8 | 8 | 8 | 8 | 8 | 8 |
| 1 | 9 | 12 | 12 | 12 | 12 | 12 | 12 | 12 |
| 2 | 9 | 13 | 18 | 18 | 18 | 18 | 18 | 18 |
| 3 | 9 | 13 | 17 | 28 | 24 | 22 | 22 | 22 |
| 4 | 9 | 13 | 17 | 23 | 38 | 34 | 26 | 26 |
| 5 | 9 | 13 | 17 | 21 | 21 | 25 | 25 | 25 |
| 6 through 10 | 9 | 13 | 17 | 21 | 21 | 23 | 23 | 25 |

In [the allocation results](results/supplies), filenames give board size and total walls. For example the `stocks 5 10` section of [5-15.wdl](results/supplies/5-15.wdl) gives every possible first move on 5×5 with those inventories. Reproduce one small allocation sweep in a fresh directory, or check the saved data, with

~~~sh
python3 supplies.py --csv reproduced.csv
python3 test_supplies.py --bin portable --files
python3 supplies.py --run exact --folder portable --size 4 --total 11 --destination replayed
~~~

## Evidence

[odds.csv](odds.csv) lists every checked bound with the actual P1 and P2 stocks, the certificate hash and the checker receipt. Each exact result has two proofs. The winning strategy guarantees a finish by the stated ply. A delaying strategy defeats every attempt by the winner to finish two plies earlier. The two sides move on alternate plies, so there is no intervening finish time for that player.

To regenerate the two proofs for four against three on 9×9, check both with an independent rules implementation, match their hashes, extract an optimal line and replay it, run the following in the source directory.

~~~sh
make -f Makefile.portable -j2
python3 odds.py --folder portable --lines examples 9-4-3
python3 replay.py examples/9-4-3.moves
python3 test_odds.py --bin portable
~~~

Use `python3 odds.py --folder portable 9-6-5` for the six-against-five proof. Use `python3 odds.py --all --folder portable` to regenerate the whole inventory. Add `--lines examples` for line extraction. Line extraction for large cases stores both proof graphs in memory. The verifier alone can check each in a stream.

The small-graph test separately enumerates 171,322 reachable positions from twelve unequal starts, uses retrograde analysis to classify them and checks 449 bounded searches at the start and after all 139 nonterminal first moves. It also checks reductions and tests 1,350 malformed or impossible initial conditions.

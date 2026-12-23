# Why a 60-move cutoff missed a forced win

On 7×7 with five walls apiece, consider this legal opening.

```text
P1    d2   c5v  d4h  d3   f4h  c3
P2    d6   d5   e5   f5   f6   c3h
```

The columns are pairs of consecutive turns. P1 is on c3 with two walls left. P2 is on f6 with four. P1 moves next. Each pawn wants to reach the opposite edge. A ply is one move by one player.

**P2 wins in exactly 52 more plies.** The game can be forced to finish on ply 64, counting from the empty board. This number is for the position after the twelve moves above. It says nothing about whether either player could do better by departing from this opening.

* P1 has [61 legal replies](outside-entry.csv). With 60 of them P2 can force a win by ply 60. The bound is an upper limit, so an individual reply may lose sooner.
* P1's remaining option is **b3**. P2 can win by playing **a3h** and reaching the goal by ply 64, 51 plies after b3. P1 can prevent a P2 win through ply 62 even if P2 tries another move. P2 only moves on even plies. The two bounds therefore meet.
* A search capped at ply 60 cannot prove a win here. Extending the cutoff for the one difficult position leaves all 60 earlier proofs valid.

## Evidence

Run from the project directory with Python 3, zstd and the C++20 checker and solvers.

```sh
make build/seven/streamwide build/seven/cyclic build/verifyboth
python3 outside_entry.py --csv outside-entry.csv
python3 outside64.py --csv outside64.csv
```

[The combined replay](results/outside-entry.log) checks 229,474 claims. It independently generates the 61 legal moves, assigns every winning proof to its actual position and rechecks the timing claim for b3. [The shorter replay](results/outside64.log) checks just the two bounds following b3. The second player gets 25 turns after b3 before or on ply 62 and 26 by ply 64.

The solver first found a longer continuation, then narrowed the deadline by testing intermediate even values. A timeout cannot establish a lower bound. Only a checked defensive strategy for the other side can do that. The checker for [repeated positions](CYCLES.md) permits a defender to use a loop while making sure the argument accounts for every possible exit.

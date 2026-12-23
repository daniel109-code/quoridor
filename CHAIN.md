# Extending a barrier on 7×7

In the ten-wall game P1 can answer **f1h** after **d6h** by playing **b6h**. From there P1 can prevent a forced P2 win through ply 36. P2 still has 64 legal replies on the fourth turn. The [full list](f1h.csv) gives a checked answer to every one.

## The move that shortened the search

After d6h f1h b6h, the two upper walls block the downward edges in files b, c, d and e. Here is that part of the board. A dot between rows denotes an open edge.

```text
    a  b  c  d  e  f  g
7   ·  ·  ·  2  ·  ·  ·
    .  ━━━━  ━━━━  .  .
6   ·  ·  ·  ·  ·  ·  ·
```

If P2 places c1v, try **f6h**. It leaves a single way out along the upper edge, through file a. From d7 the ordinary distance to rank 1 is still nine. The old shortest route already used the opening on the left. What changes is the ability to escape to the right when more walls appear on the left.

```text
    a  b  c  d  e  f  g
7   ·  ←  ←  2  ·  ·  ·
    ↓  ━━━━  ━━━━  ━━━━
6   ·  ·  ·  ·  ·  ·  ·
```

A short look ahead at possible delays suggested the extension. The ordering heuristic in [chain7.py](chain7.py) tells the search to try completing that row. It does not declare any result, and it may suggest an illegal move. The engine considers a suggestion only when usable and the verifier checks the resulting game proof. After c1v, [f6h](results/verify-7-7-10-36.pivot-f6h.log) and [e6v](results/verify-7-7-10-36.pivot-e6v.log) both work.

## When the pattern needs a different reply

After d6h f1h b6h, **56 of 64** P2 moves have a verified f6h reply. Here are the other eight entries in this particular proof.

| P2 plays | P1 can play |
| --- | --- |
| f6h | a5h |
| a6v or c6v | d1h |
| f6v, b5v or b3v | c6v |
| c7 | a6v |
| e7 | e6v |

A [controlled comparison](results/test-chain.log) held the search settings and 293,413 earlier suggestions fixed. The search took 89,979,558 visits without the new f6h hints and 2,980,653 with them, a reduction of 96.69% for this one branch. The verifier checked both proofs. This percentage applies only to the work on d6h f1h, measured in search visits. The [independent check](results/f1h.log) verifies the continuation both before and after the b6h choice.

```sh
python3 test_chain.py --replay
python3 prevention.py --f1h --verify build/verifyboth --csv reproduced.csv
cmp f1h.csv reproduced.csv
python3 branches.py 7-7-10-36.f1h-chain 7-7-10-36.pivot-f6h 7-7-10-36.pivot-e6v
```

## The whole opening

The [complete defense](results/verify-7-7-10-36.chain.log) now covers [all 70 P2 replies](race36.csv) to d6h. It took 246,714,249 visits and 48,215,949 proof records, including the initial d6h choice. The separate branch check has one fewer record. After 58 of the replies P1 can play b6h. The [other 12](results/race36.log) use three different responses. Run `python3 race36.py` to check the opening transcript and `python3 queries.py 7-7-10-36` to regenerate the complete proof. This rules out a forced P2 win through ply 36. It leaves the eventual winner open.

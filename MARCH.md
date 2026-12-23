# Keeping a wall for later

The task here is to prevent P2 from forcing a win on 7×7 with ten walls each by ply 38. The deadline matters. P1 can meet the objective by winning first, or by keeping P2 from winning for long enough.

The restricted search normally tries to interrupt P2's shortest path. It can also try preparations and the [short race search](SPRINT.md). If these fail, one more idea is to move P1's pawn forward now. That can force P2 to spend a turn blocking. P1 still has the wall it would have spent and can use it once P2 has committed to a route.

The new option `--march 3` allows at most three such steps along a search path. Each must be a legal step on a current shortest path. The limit resets when the solver backs out of the branch. By default P1 must have 2–9 walls, be able to walk to its goal in at most the number of P2 turns left, and have a route at most as long as P2's. An alternate setting `--march-first 1 --march-gap 3` permits one remaining wall and replaces the last test with the requirement that P2's walk be at most three steps shorter than the clock. The distances ignore the pawns. They select candidates only.

Every move P2 could make still requires coverage. A failed search is inconclusive. The independent proof checker has no rule for trusting the shortcut.

## Two controlled tests

Both start with d6h a6h c6v e7 f4h c4v. The next two turns are shown below. With the shortcut off, the restricted search ran out of candidates on both tests.

| Next moves | Visits before giving up | Visits with the shortcut | Successful P1 reply | Claims checked |
|---|---:|---:|---|---:|
| f2h c1v | 409,162 | 687,926 | e5h | 208,993 |
| e5h c1v | 773,046 | 999,169 | e2h | 270,106 |

These are improvements in coverage. Both successful runs do more work. In the first example, the suggested move was d3h, but the eventual proof starts with e5h. The extra steps enter later. The second example uses the alternate setting above. The same extension has failed in other positions, including f2h c2v on the same initial line.

    make test-march

The [test log](results/test-march.log) contains the settings, accepted counts and proof digests. The test also checks that the solver rejects twelve invalid option combinations.

## Joining the search back to the opening

With ten walls each on 7×7, start with **d6h a6h**. P1 can now play **c6v** to keep P2 from forcing a win through ply 38. The proof includes all P2 replies to c6v. If P2 moves to e7, P1 can put up f4h. If P2 then plays c4v, P1 answers e5h. The following three runs establish those claims, working backwards toward the opening.

| P1 last played | Remaining P2 turns | P2 choices checked | Search visits | Claims checked, including imported work |
|---|---:|---:|---:|---:|
| [e5h](results/verify-7-7-10-38.a6h-step-e5h.log) | 16 | 52 of 52 | 10,330,166 | 2,076,379 |
| [f4h](results/verify-7-7-10-38.a6h-link-f4h.log) | 17 | 59 of 59 | 2,484,596 | 1,828,958 |
| [c6v](results/verify-7-7-10-38.a6h-link-c6v.log) | 18 | 62 of 62 | 70,838,083 | 16,556,130 |

The earlier [single search](results/coverage-7-7-10-38.a6h-joined.log) covered 61 of 62 replies. Its only gap was e7. To avoid repeating that search, each new stage imports the previous proof after removing unused claims. The visits column counts only new searches. The checker reads the imported claims again. It would reject an invalid shortcut even if all later inferences used it correctly.

    make build/verifyboth
    zstd -qdc certificates/7-7-10-38.a6h-link-c6v.live.qb.zst | build/verifyboth --watch-deny

The shortened proof ([verification log](results/verify-7-7-10-38.a6h-link-c6v.live.log), proof file `certificates/7-7-10-38.a6h-link-c6v.live.qb.zst` stored separately) is self-contained. Its header specifies the position and the remaining number of P2 turns. No conclusion about a win after ply 38 follows from this defense.

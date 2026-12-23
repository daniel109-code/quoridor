# When the defender should start running

On a 7×7 board with ten walls each, consider the question of whether the second player can guarantee a win by ply 36. A ply is one move by one player. Here is a branch in which the type of defense changes.

~~~text
1. d6h  d5h
2. b6h  c6v
3. f4h  d4v
4. f2h  d2v
5. e3h  f1h
~~~

Both pawns are still on their starting squares. Each player has used half their walls. P2 has 13 moves left to meet the deadline. The shortest open route to P2's goal already takes 13 steps, ignoring the other pawn. P1 can just play **d2**. The [25-claim certificate](certificates/7-7-10-36.race10.live.qb.zst) checks the defense without spending a single additional P1 wall. Distance alone would be insufficient evidence. A jump could save a move, and P2 can still place walls.

## The search change

A strategy to prevent a win by a deadline can be much simpler than the best all-round strategy. The earlier limited search tried blocking the attacker's shortest path, preparing a second obstruction, preempting an opposing wall or moving sideways. Several real positions defeated that limited menu of choices.

When the attacker's walking distance is at least the number of moves left, and the defender is no farther from finishing than that number, the search can switch to a small ordinary game search. It tries either pawn or wall moves. By default it uses up to 500 visits per attempt with a cache shared across attempts. It keeps both inventories, the board and the exact deadline. It only returns a defense when the full set of replies has been accounted for. A timeout gives no conclusion.

The phases are selectable. The first runs after the other choices failed. The second runs before trying them. The fourth runs after direct blocks fail, before trying more elaborate walls. The switches can be combined. Increasing the slack tries the switch earlier. Whether it pays depends on the position.

### A controlled test

Each row holds the earlier moves, the supplied move suggestions, the checker and the deadline fixed. Only the search option changes. The rows use the first six moves above, with either f4h or f3h on P1's third turn. A visit includes visits made inside the small secondary search.

| Third P1 move | Without the switch | Phase 1 | Phase 4 | All phases, one move of slack and a 1,500 visit allowance |
|---|---:|---:|---:|---:|
| f4h | Undecided after 163,816 | 381 | 214 | 11,561 |
| f3h | Undecided after 334,785 | 366,079 | 362,306 | 73,498 |

Every number in the last three columns led to a verified defense against a P2 win by ply 36. The f3h result shows why there is no universal speedup factor. The limited search without the switch ran out of moves to try. Run `make test-sprint` to reproduce the [test](results/test-sprint.log).

### What the checks prove

* In the full game with six walls each, opening d6h prevents a P2 guarantee through [ply 30](results/verify-7-7-6-30.sprint.log). The search made 11,297,177 visits. An earlier 50-million-visit run had left this open. The new run also used updated move suggestions.
* With eight walls each, the same opening prevents a P2 guarantee through [ply 34](results/verify-7-7-8-34.sprint.log). This time the checker accepted 7,388,814 claims.
* With ten each, after **d6h d5h**, P1 can use b6h to prevent a P2 win through ply 36. [All 63 continuations](d5h.csv) were rechecked with that wall in place. P1 can use e6v in 50 cases. Verify this with `python3 prevention.py --d5h`.
* Against **d2h** as P1's first move, P2 can play b2h to deny P1 through ply 33. These are the [68 continuations](after-d2h.csv). Against **b2v**, P2 can play d1h, with [66 continuations](after-b2v.csv). Run `python3 prevention.py --reply d2h` or `python3 prevention.py --reply b2v`.

These statements concern specified deadlines. Allowing extra time can change the outcome.

### Sharing work between searches

The short counter-race tries moves that the main search usually skips. It can return a checked defense to the main search. I also made its intermediate results available to later attempts. The optional `--pool` argument is a sum of the following flags.

| Flag | What changes |
|---:|---|
| 1 | Save a successful defense in the main pattern cache. |
| 2 | Use the main exact-position table for both searches. |
| 4 | Read matching defenses from the main pattern cache for the home square. |
| 8 | Send intermediate defenses back to that cache on the home square. |
| 16 | Increase the short search's pattern capacity from 8 to 24 per group. |

All uses still require compatible walls, supplies, pawn squares, side to play and remaining time. [Tests on 64 combinations](results/test-counter-cache.log) replay the proofs and also reject four invalid settings. Use `make test-counter-cache`.

The main search formerly reserved an entire table whenever the defending pawn reached a new square. I changed this to allocate just the groups of entries that get used. With seven walls each after **d6h c1v**, Linux peak resident memory for the solver fell from **617,764 KiB to 165,424 KiB** in otherwise identical runs. The proof streams had the [same SHA-256 digest](results/proof-7-7-7-34.c1v-sustain-1.raw.sha256) and the [checker accepted 9,395,984 claims](results/verify-7-7-7-34.c1v-sustain-1.log). That saves memory on this branch. Other branches can use different amounts.

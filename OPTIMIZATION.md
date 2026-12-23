# Making the Quoridor search smaller

A full scan through 20 walls on 9×9 would encounter about 1.38 × 10²¹ geometrically compatible layouts. At a hypothetical billion layouts a second this alone would take about 44,000 years, even before checking paths, pawn locations, turns or unused walls. This estimate describes the size of one method. It gives no useful prediction of how long a strategy proof will take.

The investigation uses two approaches. A complete table gives answers after arbitrary moves when a board is small enough. A strategy proof covers only what is needed to establish one statement about the opening. The latter is the main approach on 9×9.

## Switching strategies during search

The [counter-race test](SPRINT.md) tries running for the goal when wall placements fail to slow the opponent. It combines two search routines that share a proof stream. An incomplete search can also yield usable results for another opening. The [new checker option](METHODS.md#short-counter-races-and-multiple-proof-requests) scans many openings at once and checks their actual positions against every accepted proof record. Positions reached in [different move orders](ORDER.md) can share the result.

## A measured example

For the **same 7×7 game with four walls each**, P2 can force a win by ply 42. A separate proof rules out a guarantee by ply 40. Compare the searches for the winning half of that result.

| Search | Nodes visited | Proof claims written |
|---|---:|---:|
| [Initial proof search](results/stream-7-7-4-42.log) | 183,197,657 | 19,055,963 |
| [Replay with recorded move suggestions](results/replay-7-7-4-42.log) | 40,946,165 | 4,498,052 |
| [Also try replies from neighboring moves](results/rebut-benchmark.log) | 30,795,927 | No stream in this timing trial |

The replay reduced the number of nodes by about 78%. It still proved every move it used. Discovering the moves in the first place took work, so that reduction applies to the replay. The first two searches differed in some implementation details too. Removing unused claims from the replay left [2,565,879 verified claims](results/verify-7-7-4-42.live.log). A short line of best play alone could never establish this guarantee.

## Which move should the solver try next?

Ordering moves using previous games or similar positions is an established idea. The particular distance, voting rule and cutoffs below are choices made here. They are only used to suggest moves. The proof still has to work against every legal response.

Suppose two positions have the same pawns and the same player to move. The files containing the winning moves might refer to different wall layouts. For each pair of pawn locations and side to move, `--similar 3` retains up to 96 recent successful choices from branches that took at least 15 further visits. Both players must still have at least two walls. When the current search has spent at least 12 visits without success, the remaining candidates get votes from those earlier cases.

* Count two points of difference for each wall present on just one board. Count two more if its slot cuts either of the two current shortest walking paths.
* Add one point per wall of stock difference for either player. A smaller score gives more influence. Each extra point halves the vote.
* Skip moves that have been tried or are unavailable, differences above 50 and cases more than 15 points worse than the closest seen so far. If one move has at least one quarter of the total weight, try it next. An illegal wall or a losing choice still fails in the usual way.

For example, adding a wall far from both paths and spending one wall costs three points. Placing the wall on one of the paths costs five. The first example gets four times the weight. This is a rule of thumb. A distant wall can matter much later.

The [same-input 7×7 test](results/similar-benchmark.log) for the four-wall P2 win by ply 42 took 56,207,523 visits without voting and 41,838,901 with it, a reduction of 25.6%. The respective CPU times were 89.08 and 65.03 seconds. Both used the same saved suggestions, a smaller cache than the earlier examples, and the same independent checker. A version limited to pawn suggestions took 45,668,333 visits. Voting can also slow a search down. Reproduce the two main runs with `python3 test_guidance.py --large`.

## When the best block takes two moves

Consider ten walls each on 7×7. The search first tried to prevent an early win by placing a wall across the runner’s current shortest route. That works in many positions. It can miss a good reply when the runner can switch to a second route just as short.

I tried two further options after the direct blocks failed.

* A defender can step sideways along the home rank. This can prevent a forced jump, change where a runner can finish, or keep a useful wall for later. The program tries an actual legal move and reconsiders every response.
* A defender can place a wall away from the runner’s chosen route. I evaluated these choices by letting the runner take a shortest step, then finding the best direct block on the following turn. I ranked the first wall by the least delay across the runner’s best steps. Only the ordering uses this assumption. The resulting proof still has to cover every legal move, including a retreat or a wall.

After **c6v d1h e2v**, the search limited to direct blocks left the position open after 1,294,576 visits. The two wider searches [both found b1h](results/test-steps.log) in fewer than 75,000 visits each. Across all 75 openings, I separately checked a [side-step proof](results/verify-7-7-10-31.side.log) and a [preparatory-wall proof](results/verify-7-7-10-31.setup.log) that P1 cannot guarantee a win by ply 31. They took 45,842,485 and 15,732,154 node visits respectively. The second run also had more move suggestions from previous searches, so the difference cannot be attributed entirely to the wall ordering.

## Using failed blocks to find a better wall

On 7×7 with ten walls each, suppose the first four moves are **d6h c5h b6h d4v**. I wanted to keep P2 from guaranteeing a win by ply 36. After trying a wall right across P2’s route, the search can get stuck on an opposing wall. It now remembers which placement caused trouble. When several attempts fail, it can rank walls that would make those placements illegal by crossing them or overlapping them. It then tests those defenses from the earlier position, including every legal response. The failed attempts supply suggestions only.

| Move suggestions from previous searches | Without the new ordering | With it |
|---|---:|---:|
| Same saved file for both searches | Unresolved after 5,951,899 visits | e6v in 28,420 visits |
| None | Unresolved at the 1,800,000 visit limit | e6v in 86,576 visits |

The [receipt](results/test-preempt.log) records all four searches. The [55 checked continuations](prevention.csv) include a5h by P2, answered by e4h. On this particular prefix the new search found a solution. A timed-out search does not tell us how fast another method could be, or whether the same gain will occur from the start.

## What changed on the standard board

Suppose the attacker has spent a wall and an earlier calculation charged the cost without specifying the wall. When the attack names a placement, I keep track of it through later turns. The solver can look up the earlier line even after both players place more walls. It uses a previous proof directly only if all its conditions still hold. Otherwise it can try the old move first and prove it again on the changed board. The first version retained the earliest such wall. I also tested removing several of these walls at once from the lookup key.

The [independent checker accepted all the following comparisons](results/test-reuse.log). Each row compares the same question about a forced win in the standard game. The last column includes both search and checking time, measured as CPU seconds on the shared machine.

| Ruled out | Original nodes | Nodes with reuse | Saved | CPU seconds before → after |
|---|---:|---:|---:|---:|
| P1 by ply 33 | 959,837 | 378,375 | 61% | 4.93 → 1.86 |
| P2 by ply 36 | 285,961 | 137,166 | 52% | 1.15 → 0.49 |
| P2 by ply 38 | 1,515,992 | 803,309 | 47% | 6.65 → 2.90 |
| P1 by ply 35 | 4,801,272 | 1,568,144 | 67% | 19.78 → 6.45 |

The [multi-wall trial](results/test-prior.log) compared looking up the earliest placement alone with looking up groups of earlier placements. Both used the same move ordering and memory limits within the trial. For P1 through ply 35 the search shrank from 2,303,241 nodes to 1,679,807. For P2 through 38 and 40, it went from 1,439,549 to 976,782 and from 10,822,804 to 6,152,099 respectively. All six proofs passed the independent checker.

These are measurements at the stated deadlines. They do not predict the cost of proving an eventual winner.

## How a strategy avoids searching everything

1. **Ask one precise question.** Can the target force a win within d of its own turns? A positive answer needs one choice by the target followed by evidence for every legal reply. A negative answer reverses those roles. A negative answer at a finite depth does not settle the eventual winner. Checking both sides of a two-ply interval for the same winning player proves the exact time.
2. **Reuse earlier proofs.** The same pawn positions, layout, turn and budgets can arise by many move orders. Match full keys after indexing by a hash. Reuse earlier victories within a tighter deadline and earlier defenses through a longer deadline. A player may always leave surplus walls unused. Mirrored positions can use mirrored strategies.
3. **Record only the walls a proof needs.** Each claim has a set of required walls and a set that must be absent. Preserve the edges of a chosen walk, the support for a jump or the pair of paths proving a wall legal. Local detours around a new wall can be cheaper to preserve than entire paths. Remove unnecessary conditions by retesting. Check many candidate claims and replies together using bit operations.
4. **Group the opponent's choices.** For a wall reply, charge one wall and a turn, then try the resulting position without naming the placement. All actual placements that preserve that proof are covered. Check the exceptions. A successful response to a specific wall can also cover others. Some claims additionally cover a set of opponent pawn locations.
5. **Delay commitment.** A separate defensive search keeps count of walls already spent but still unspecified. When a proposed defense might conflict with one, it proves alternatives for the affected placements. In the ordinary search some orders of two moves can be exchanged around a common response. A proof must preserve the turn, wall counts, positions and legality, including any newly available jumps.
6. **Use endgame arguments.** Shortest distance, checkerboard colors and shuttling away from all shortest routes give lower bounds. Forced steps, jump landings, detours and protected paths give upper bounds. The [pawn-race](RACE.md), [protected path](CORRIDOR.md) and [spare wall](SAFEWALL.md) arguments each have specific hypotheses. Some are research results tested separately from the main search.
7. **Try the likely move first.** Reuse hints from closely related depths, openings and stocks. Try replies that succeeded against another legal choice. Order walls by delay, with optional lookahead at the next obstruction. Narrow searches restrict only the side for which a single successful choice suffices. Failure to find that choice reports an unresolved search.
8. **Separate experiments from evidence.** I tried learned move rankings, learned position scores and proof-number search, which favors branches estimated to need fewer unresolved descendants. They sometimes improved difficult subpositions. On [five complete three-wall searches](results/proof-number-benchmark.log), the two tested splitting configurations each visited more nodes than direct search. They are experimental tools. No score or probability is accepted as evidence of a win.
9. **Split, stream and check.** Split a universal opening into independent replies or share a cache across a batch. A checker enumerates the required replies independently. Save proof records in order, recycling slots once no live references remain. Discard unreachable records in small enough proofs. For especially large computations, send the stream straight to the checker, retain a digest and record the inputs for regeneration.

## How the complete-table solver saves work

* Work back from the highest wall count. A new wall leads to a solved layer. Solve pawn moves to a fixed point on the current layout, leaving unresolved cycles drawn where appropriate.
* On a fixed total inventory, more walls for P1 and fewer for P2 cannot invalidate a P1 win. Store the boundary between winning and other splits. Also compute a second boundary for nonloss so that draws remain distinct.
* The disk-based solver can now start with a total stock below twice the individual cap. The large later layers do the same work for many initial allocations. For example, when twelve walls are split between players who can start with at most ten, all nine allocations from 2–10 through 10–2 share one table. With six or more walls already placed, no remaining stock can exceed six anyway.
* Fold layouts by reflection. Omit pawn squares with no path to goal. Use bitsets for edges, paths, walls and jump masks. Vector instructions update many opposing pawn locations in parallel. Two halves of a vector compute wins and nonlosses together on supported board sizes.
* Partition by a subset of wall slots. Read only the child blocks needed at each step, accumulating partial minima and maxima. Reuse buffers. Save checkpoints before releasing obsolete inputs. Independent blocks with the same prefix wall count can run at once.
* Store small differences between reflected tables, keeping exceptional draw data separately. Order squares by distance and traverse alternate rows in opposite directions. Optionally encode repeated bytes with a bitmap of run starts before compression. In [one sample of 607,100 layouts](results/teams-benchmark.log), parallel blocks and the compression change cut elapsed time from 16.86 to 7.89 seconds, with a 2% increase in output bytes. Shared-machine timings vary. [Restart tests](results/test-teams.log) matched 1,753 files exactly.

## What makes the remaining problem hard

The most expensive cases occur when both players still have walls. A move far from the shortest path may block a wall the other player will need later. Each possible reply can add different requirements to a proof until it applies to only one layout. Two separated shortest paths can even conceal a decisive jump with no walls left. Combining groups of attacking pawn locations with still-unspecified walls in a defensive search saved only about 1.5% of the nodes in one test through ply 31. At ply 35 the grouping could even increase the work.

Two more useful shortcuts come from distinguishing a wall that is already in place from a conflicting wall. If the defender wanted the exact wall that the opponent has already placed, the defender can sometimes [spend a spare](SAFEWALL.md#using-a-spare-during-a-defense) and continue with the same proof. Also, a detour found for one possible obstruction can be used for all single obstructions that leave it clear. On a 9×9 test denying P1 a forced win by ply 35, the [comparison](results/test-delay.log) went from 2,394,952 nodes and 500,469 claims to 2,038,226 nodes and 474,903 claims with both shortcuts. All versions passed the checker. The harder problem is obtaining savings that grow with the number of uncommitted walls.

## When more reuse hurts

I tried looking up successful continuations one move ahead in the cache. On [five three-wall searches](results/cache-test.log), the ordinary search visited 2,225,146 nodes. Looking up pawn moves first cut this to 2,050,127. Trying cached walls first doubled it to 4,471,440. Waiting until the preferred pawn move failed before consulting those walls brought it back to 2,174,339. The savings over the original search were then just 2.3%. These trials used different move orders and shared CPU time with other work. I kept the original search for the full proofs.

A likely reason is that an immediately available proof may depend on many particular walls. Using it can make the parent proof so specific that it no longer covers other replies. I then ranked cached proofs by the number of wall requirements they would add to a parent proof. On those same five problems, a version also ranking groups of replies by coverage per new requirement cut the count to 2,016,675 nodes. Its run took 4.30 CPU seconds compared with 3.42 for the baseline in that trial. These figures are for search alone and exclude checking. I retained the simpler search.

The [two-wall jump bound](RESERVE.md) ruled out a faster finish in 97,113 of 97,714 sampled positions on 9×9 with two defender walls and no runner walls. That coverage is impressive in isolation, but existing search rules already handle many of those cases. The best of five trial settings by node count changed 2,225,146 nodes to 2,219,835 across the same three-wall benchmarks. This saves only 0.24%. The full searches still use the existing rules.

See [the methods](METHODS.md) for proof rules, encodings, invariants and test commands, and [the results](RESEARCH.md) for the distinction between solved games, time bounds and conditional lines.

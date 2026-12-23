# When does the second player have to play a wall?

On 9×9 with ten walls each, **any P2 strategy that avoids losing must sometimes spend more walls than P1 has spent so far**. It must also include a line on which P2 places a wall immediately after a P1 pawn move at least twice. These are two separate requirements. They need not occur in the same game and the second does not require the two wall moves to be consecutive.

The checks establish these facts by giving P1 strategies against each restricted family of P2 replies. In the unrestricted game P2 can violate either restriction. The standard opening's winner is still unresolved.

## What happens if P2 saves replies?

Give P2 one wall reply each time P1 places a wall. It can be used immediately or saved for later. On any turn P2 may make a legal pawn move instead. A reply can be any legal wall anywhere on the board. The rule only limits the **cumulative count** of P2 walls, which cannot exceed the P1 count at any time.

P1 can win in [33 plies with three walls](reply-lines/1-3-0.moves). The first six moves of this example are e2 e8 e3 e7 e4 e6, followed by **d2h**. P2 saves the reply to P1's third wall on turn 9 and spends it on h8h five turns later. Even with that freedom, P2 loses. If P1 uses at most two walls, [P2 can force a win in 26 plies](reply-lines/1-2-0.moves). Thus **three is the minimum sufficient number for P1** against this restriction.

The 33-ply strategy is recorded as [933 P1 decisions](certificates/reply3.bank). A separate checker considered 1,956 pawn replies and 57,917 wall replies, solved 57,714 pawn races and verified 392 direct finishes. It makes no assumption that a pawn follows its shortest path.

## What happens if P2 can initiate a wall just once?

Under a different restriction P2 can answer each P1 wall by any legal move, but can place a wall immediately after a P1 pawn move on at most one occasion in the whole game. P2 chooses when to use that opportunity.

With that rule P1 can win by **ply 41 using only four walls**, starting with e2. A [compact proof](certificates/responses-2-4-1-upper.qb.zst) has 17,115 claims. With only three P1 walls, [P2 wins in 38 plies](reply-lines/2-3-1.moves). So four P1 walls are necessary and sufficient here.

In particular, after e2 we know an unrestricted P2 can delay P1 through ply 43. The 41-ply strategy shows why such a defense must sometimes respond to P1 pawn moves with walls at least twice.

## Comparing the restrictions

An extra reply is a wall P2 may place at its discretion. Under the **saved** rule, each P1 wall adds another such reply. Under the **immediate** rule, the reply earned from a P1 wall expires if unused that turn. With no extras, the latter requires P2 to answer every P1 pawn move by moving its own pawn.

| P1 wall cap | Extra replies | Saved | Immediate |
|---:|---:|---|---|
| 1 | 0 | [P2 in 20](reply-lines/1-1-0.moves) | [P2 in 20](reply-lines/2-1-0.moves) |
| 2 | 0 | [P2 in 26](reply-lines/1-2-0.moves) | [P1 in 23](reply-lines/2-2-0.moves) |
| 3 | 0 | [P1 in 33](reply-lines/1-3-0.moves) | P1 by 23 using two |
| 2 | 1 | [P2 in 26](reply-lines/1-2-1.moves) | [P2 in 26](reply-lines/2-2-1.moves) |
| 3 | 1 | [P2 in 36](reply-lines/1-3-1.moves) | [P2 in 38](reply-lines/2-3-1.moves) |

Every linked result in this table has a proof of victory by the stated time and a separate proof excluding a finish two plies earlier. The links show one optimal sequence per game. See [the certificate index](reply-games.csv) for the actual proofs. The statements about P1 winning with a cap below ten extend to P1 starting with ten by leaving the other walls unused. P2 victories at a given P1 cap do not establish P2 victory against higher caps.

The saved rule is easier for P2 to meet. For example, with two walls each and no extras, the ability to save a single reply makes the difference between losing in 23 plies and winning in 26.

## A short strategy with immediate replies and no extras

Suppose P2 always follows a P1 pawn move with a pawn move. P2 can answer a wall with any legal move. **P1 can win in 23 plies using two walls.** The following short plan covers all replies. In ordinary play with two walls each, P2 wins in 26 plies. In [one optimal line](lines/9-9-2.moves), P2 answers e5 with d5h.

Each numbered pair below gives P1's move followed by P2's move. Follow the line as long as P2 stays on it.

~~~text
1. e2  e8
2. e3  e7
3. e4  e6
4. d3h
~~~

There are just five P2 replies to d3h that need further instructions. The table gives the rest of the plan. Parentheses show the P2 reply required for P1 to continue in that row.

| P2 plays on turn 4 | P1’s plan, with P2 replies in parentheses |
|---|---|
| d4h | f4 (f6) f5 (f4) f3h |
| d5h | e5 (f6) e4h |
| d6h, d7h or d8h | e5 (e4) e6 (f4) f3h |

**As soon as P2 deviates, or after P2 answers the last wall in a row, P1 can finish using only pawn moves.** Under the restriction P2 then has to do the same. Play that race by ordinary minimax including all jumps. Taking the shortest unoccupied path blindly is unsafe, as the [race example](RACE.md) illustrates.

There are 18 P1 decisions before the races. A direct [Python check](reply.py) expands all 62 pawn replies and 708 wall replies to these decisions. Of the 770 replies, 17 continue to another decision and 753 lead to pawn races. P1 wins every race in time, including the opening moves in the count. One sequence requiring the full 23 plies under this particular plan starts with

~~~text
1. e2   e8
2. e3   e7
3. e4   e6
4. d3h  d4h
5. f4   f6
6. f5   f4
7. f3h  e5h
~~~

The separate delaying proof for P2 excludes a forced P1 win through ply 21 when P1 has at most two walls.

## Starting with a wall

The other [checked strategy](certificates/reply3.init) starts with d2v. It uses up to three walls and wins by ply 27 under the same restriction. Its first move also gives a short counterexample to a narrower family of mirroring rules. Suppose P2 must answer a wall with a legal image under either horizontal reflection, vertical reflection or a half turn. The transformation can change after each wall. P2 may still choose any pawn move after a pawn move.

After d2v, P2 has three permitted replies. P1 advances up the central file, taking any immediate win. Use a second wall in the following circumstances.

| P2's first wall | P1 and P2 positions at the start of P1's turn | P1's second wall | Possible P2 wall replies |
|---|---|---|---|
| d7v | e6 and e3 | e1h | d8h or e8h |
| e2v | e6 and e3 | d1h | d8h or e8h |
| e7v | e3 and e7 | e2h | d7h |

Finish by optimal pawn play after the second wall pair. The [mirror check](mirror.py) covers 940 earlier pawn replies and the five final layouts. The guarantee in that narrower case is 21 plies.

## Reproducing the checks

Run the two small Python checks without optimization flags so their assertions stay active.

~~~sh
python3 reply.py
python3 mirror.py
~~~

An independent C++ checker reads strategies from the start position. For every prescribed P1 decision it enumerates all P2 replies allowed by the hypothesis. It rechecks paths, overlaps, crossings, occupied squares, straight and diagonal jumps and stocks. Missing decisions have to be winning pawn races under the remaining time. It reuses three previously checked positions for the shorter strategy, so it actually solves 750 races. The tests regenerate both strategies and reject 12 altered proofs.

~~~sh
make -f Makefile.portable portable/initiative portable/checkinitiative
portable/checkinitiative < certificates/reply2.init
portable/checkinitiative < certificates/reply3.init
python3 test_initiative.py portable
~~~

The search takes a P1 wall limit, a limit on P2 walls after P1 pawn moves, and a bound in P1 turns. Optional arguments set a node budget (zero means unlimited) and the P1 opening. The second program retains only rules reached from the opening.

~~~sh
portable/initiative 2 0 12 | portable/checkinitiative short.init
portable/initiative 3 0 14 0 d2v | portable/checkinitiative other.init
~~~

The first line of each strategy file gives those three bounds after the marker `INIT1`. The marker `BANK1` uses the saved rule, where the allowance increases by one after P1 plays a wall and P2 replies with a pawn. Each subsequent row lists horizontal and vertical wall bitsets in hexadecimal, the two pawn squares, remaining P1 and P2 stocks, the remaining allowance for P2 wall replies to pawn moves, the number of P1 turns used as a guarantee, and the chosen action. Squares and walls are in row-major order starting at a1. Vertical walls add 64 and pawn moves add 128. Action 255 requests the pawn-race check.

The verifier starts with all ten P2 walls. If P1 can spend at most m more walls, P2 can spend at most m walls in response plus its remaining allowance after pawn moves. Discarding any excess above that sum in the table key preserves every permitted reply.

## Checking the bounds

Use these commands to check the stored graphs and regenerate example lines. The last two examples check the saved strategy and the 41-ply upper bound separately.

~~~sh
make -f Makefile.portable portable/replies portable/verify portable/variation portable/reduce portable/checkinitiative
python3 replyproofs.py --bin portable
python3 replyproofs.py --bin portable --rerun 1-3-0
python3 test_replies.py --bin portable
portable/checkinitiative < certificates/reply3.bank
zstd -qdc certificates/responses-2-4-1-upper.qb.zst | portable/verify
~~~

The three numbers in a key such as `1-3-0` give the reply rule (1 for saved and 2 for immediate), the P1 wall cap and the extra replies for P2. The checker reads the actual rules from the header of each proof file. See [the format description](METHODS.md) for the credit accounting.

To produce a fresh upper bound for the fourth-wall case, the following search uses move-ordering hints. Only freshly verified moves contribute to its proof.

~~~sh
portable/replies immediate 9 9 4 1 1 21 --positive --bits 17 --slots 16 --hints hints/immediate-4-1.hints | portable/verify
~~~

## How far ahead must the winner spend?

In the ordinary game, measure the lead in spending as **the winner’s walls placed so far minus the opponent’s**. For each starting position below, the number in the table is the smallest nonnegative limit the winner can keep on that lead throughout the game while still guaranteeing the fastest possible win. The opponent is unrestricted.

| Board | Winner | One each | Two each | Three each | Four each |
|---|---|---:|---:|---:|---:|
| 6×6 | P1 | [0](lead-lines/6-1.moves) | [0](lead-lines/6-2.moves) | [2](lead-lines/6-3.moves) | **2** |
| 7×7 | P2 | [0](lead-lines/7-1.moves) | [0](lead-lines/7-2.moves) | [2](lead-lines/7-3.moves) | **3** |
| 8×8 | P1 | [0](lead-lines/8-1.moves) | [0](lead-lines/8-2.moves) | [1](lead-lines/8-3.moves) | **1** |
| 9×9 | P2 | [0](lead-lines/9-1.moves) | [0](lead-lines/9-2.moves) | [1](lead-lines/9-3.moves) | **1** |

For example, on 7×7 with three walls each, P2 can force a win in 30 plies. Keeping the lead at one throughout would miss that deadline against some P1 response. Keeping it at two suffices. On 9×9 with three each, a lead of one suffices for the optimal 36-ply guarantee. Restricting P2 to one wall after a pawn move anywhere in the game would still delay that guarantee to at least 38 plies, even with access to a fourth wall. These two limits distinguish spending ahead from spending a saved reply.

On 7×7 with four each, even a two-wall lead cannot secure the fastest 42-ply win. A three-wall lead suffices. On 9×9, P2 can force the 46-ply win with just a one-wall lead, but would miss the deadline if required to wait for P1 to spend first every time. These limits apply to the fastest win. A smaller lead might still win more slowly.

The links in the first three columns show example games. A particular line need not realize the maximum lead used across the whole winning strategy. The [first three stocks](leads.csv) and [fourth stock](leadfour.csv) have a winning proof for every entry, plus a proof that a one-unit tighter limit misses the deadline whenever the entry is positive. Each winning proof also passes the ordinary game checker.

~~~sh
make -f Makefile.portable portable/replies portable/verify portable/variation portable/reduce
python3 leads.py --bin portable
python3 test_lead.py --bin portable
python3 leadfour.py
python3 leadfour.py --bin portable --rerun 6
~~~

Add `--rerun` to the first Python command to regenerate its claims. The last two commands check the four-wall receipts and regenerate the two 6×6 proofs. Omit the final 6 to repeat all four sizes. Four-wall searches use temporary compressed streams and can take several minutes. Only their receipts, hashes, hints and reproduction code are included in the source package. The [format description](METHODS.md) gives the checks for each decision.

# Verifying that a win can never be forced

Previously the checker could certify that a player could not force a win by a specified turn. A limit of 80, 800 or even 8,000 turns might miss a longer win. To prove a draw we need a way to reason about indefinite play.

The underlying idea is the familiar safety condition for games with cycles. The defender wins or keeps the opponent from reaching the goal forever. The implementation here adds a new certificate format, **QP12**, to account for cycles in the presence of partial board descriptions, variable wall inventories and sets of possible pawn locations.

## A repetition creates an obligation

Suppose the search is trying to prove a defense from S, follows some moves, and finds S again. It temporarily supposes that S is defensible. It records that assumption explicitly, with both pawn locations, exact layout, side to play and stock limits. The assumption alone proves nothing.

For ordinary moves the checker uses the same legal-move tests as for a finite proof. A defending choice needs one legal successor. On the attacking player's turn every possible legal move has to be covered. Every unresolved assumption used by a successor is also an obligation of the parent. This includes references to earlier proofs kept in memory.

An ordinary step can discharge an obligation when it has just verified a defense of the very position in question. The positions must have the same pawns and side to play. The new proof must cover the exact wall layout, require at most the defending stock available in the assumption, and tolerate at least the attacking stock specified there. Mirroring a proof does not count as taking a step. Repeating an assumption also cannot discharge it.

## Why this proves a defense forever

For any integer n, read a conditional proof as follows. If its pending assumptions can withstand n more plies, so can its conclusion. If it is a real move, having the assumptions for n − 1 plies suffices, since the current move takes one ply. The ordinary rules that group several legal replies also carry out a real move. A pure reflection simply transfers the same guarantee.

Now consider a step proving S that discharges an assumption about S. At zero plies a nonterminal position cannot already be won. For n positive, apply the same conclusion for n − 1 to supply that assumption, and then apply the checked step. This is induction on n. Other pending assumptions stay attached to the record. With no pending assumptions at the root, the defense works for every finite n. In a finite, finitely branching game, any strategy that forces eventual victory also forces it in bounded time. Otherwise the tree of nonterminal replies contains an infinite branch.

## Binary checks

The QP12 header includes the board dimensions, stock, target player, the tag 120, a history length and the moves in the target player's coordinates. The record layout is that of QP7. The value −120 marks an unbounded candidate. An assumption uses action −110, no children, no route, a single pawn pair and an exact legal layout. It creates a pending obligation in the checker. A finite clock anywhere in the ancestry of a conclusion disqualifies that conclusion. Distance cutoffs cannot establish safety for an unbounded tag, since there are at most 81 squares and a player must have a path to the goal. The checker rejects a root unless its entire proof is free of both time dependence and unresolved obligations.

The search itself can still use a depth cutoff to limit its work. A cutoff in a discarded line is harmless. It cannot reach an accepted indefinite defense.

Run `make test-forever` for the [cross-check](results/test-forever.log). This compares against 268 queries in nine independently solved Python graphs and the known 8×3 draw. The rejection tests include a bare assumption, a zero-move cycle through two reflections, wrong board masks, overlapping walls, invalid stock and short finite proofs. The [7×7 examples](DRAW7.md) combine two independent defenses for each starting history.

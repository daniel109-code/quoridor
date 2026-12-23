# How the results are obtained

The question is whether one player can force a win from the initial position against **every** legal reply. Each row of the game table fixes a width, a height, and an initial wall stock **per player**. A ply is one turn by one player. A first-player win must have odd length and a second-player win must have even length. If neither player can force a win, the value is a draw. Infinite play counts as a draw.

## Rules and notation

The first player (P1) starts on rank 1 and aims for rank H. The second player (P2) starts on rank H and aims for rank 1. Both start in file ⌊W/2⌋ when files are numbered from zero. On even widths this picks the file just to the right of center. A vertical reflection changes the row numbering to the convention in Slatton's source. Files run from a at the left. Thus c2 on a 4×7 board means P1 advanced one square from c1.

A turn moves a pawn one square orthogonally or places one two-edge wall. Moving toward an adjacent opponent across an open edge produces a straight jump if the next edge is open. If a wall or the board edge prevents the straight jump, either open perpendicular exit from the opposing pawn is available. Walls may meet, but may neither cross at their centers nor cover a common edge. A wall must preserve a path to the appropriate goal for **each** pawn, ignoring the other pawn. The notation a1h closes the edges from a1 to a2 and b1 to b2. The notation a1v closes a1 to b1 and a2 to b2.

For H ≥ 3 a legal nonterminal position always has a pawn move. Otherwise the mover would have to be adjacent only to the opponent, who in turn would have no open exit other than the mover's square. Such a component of two adjacent squares cannot reach both goal rows. This observation also appears in the [3×9 project](https://github.com/napolocreed/quoridor_3x9/blob/main/emitter/STALEMATE_THEOREM.md).

## Complete wall layers

Both retrograde programs enumerate all geometrically nonoverlapping wall sets up to the total budget. A flood from each goal, with both pawns absent, gives the allowed squares for each pawn. Pawn moves keep the wall set fixed. A wall move leads to a set with exactly one more wall. Solve sets from most walls to least, retaining an adjacent pair of layers. A horizontal reflection of the whole board preserves every transition and the value. Only one representative layout per reflection pair is needed.

### Distance to a forced win

`exact.cpp` uses one value per position, including the division of remaining stock between players and whose turn it is. A P1 win in t further P1 turns has value 255 − t. A P2 win in t further P2 turns has value t. Value 128 represents an unresolved position. A terminal win needs zero further moves. P1 maximizes this value and P2 minimizes it. A transition costs one turn for the eventual winner if that player just moved. The program aborts on a distance that would collide with the reserved value.

Exits into the next wall layer are already solved. Within each layout and stock division, start all nonterminals unresolved and update the two sides in turn until stable. Each newly certified win has a winning move to a previously certified win or answers to all opposing moves. Its sign cannot reverse. Once a win has been found, the bound on its distance can improve as more winning moves become known. At the fixed point neither side can force a win from a still unresolved position. Otherwise a winning strategy with a shortest finite bound would have been recognized by induction on that bound. The remaining positions are draws. Winning strategies in a finite reachability game always have finite bounds, for example by the standard attractor construction.

The output includes the opening move in its ply count. The winning side minimizes time, and the losing side maximizes it. Results for different openings can therefore be compared directly.

The optional target `make build/pack/exact` uses lossless compression to reduce peak RAM. All positions within one layout are solved together. Completed layouts can be compressed while the previous layer is still needed for random access. The program frees the previous layer before restoring the new one. Zstandard checks each chunk's checksum on decompression. Running `build/pack/exact W H K threads` uses the same recurrence and output format as the ordinary executable.

### A threshold for every division of stock

`threshold.cpp` and `sweep.cpp` use the independent implementation in `attractor.hpp`. They compute outcomes only. Fix a layout with ℓ walls, total remaining stock S = 2K − ℓ, and P1 stock a in [lo, hi], where lo = max(0, K − ℓ) and hi = min(K, S). At fixed board, pawns, and turn, a win for P1 at a is also a win at a + 1 when that division is possible. P1 can imitate the same winning policy, and every opposing play with fewer walls was already available. Wall ownership after placement is irrelevant.

Thus P1's winning allocations form a suffix of the interval. Store its first index T, relative to lo. The sentinel hi − lo + 1 means that the suffix is empty. The recurrence takes the minimum threshold over P1 choices and the maximum over P2 choices. For pawn moves the relative stock stays the same. For wall moves translate the child's threshold back to the parent's coordinates.

| Wall count before the move | P1 places | P2 places |
|---|---|---|
| ℓ < K | Keep the child threshold | Subtract one, with a floor of zero |
| ℓ ≥ K | Add one, capped at the sentinel | Keep the child threshold |

In the second row, P1 cannot place at zero stock and P2 cannot place when P1 holds all remaining walls. The shifted thresholds include those endpoints correctly. Goal states are fixed. Initializing every other threshold to the sentinel and iterating until stable computes the least set from which P1 can force the goal. The finite-strategy argument above proves completeness. A reflection in the horizontal center line together with exchanging player roles computes P2's winning suffix in its own stock coordinate. The gap, if any, is the interval of draws.

The implementation stores both side-to-move thresholds in one byte per pawn pair. AVX-512 instructions evaluate the possible opposing squares together. `sweep` partitions the wall slots into a prefix and suffix to keep memory bounded. In a layer, it processes prefixes by increasing number of walls. Once prefix p is finished, the child block at the same prefix can only be needed by a strict subset of p, already processed. It can therefore be deleted. Checkpoints allow resuming a partial layer with the same partition. The optional folded disk representation predicts the reflected threshold by complementation and saves the residual. This preserves drawn positions exactly.

The entry count in a sweep log sums eligible, distinct, nonterminal pawn pairs over turn and stock divisions. It includes positions that may be unreachable from the starting square. These counts do not estimate how many distinct positions perfect play will encounter.

### Several starting allocations in one sweep

Set `Q_TOTAL=T` for `sweep` to enumerate all starting stocks a and T − a, with neither above K. At layer ℓ there are S = T − ℓ walls remaining. The feasible P1 interval is [max(0, S − K), min(K, S)]. In the threshold rule above, compare ℓ + (2K − T) with K in place of ℓ. Disk keys still describe the physical walls only. A nonzero change in the initial stock total also changes the checkpoint identifier.

`Q_OPENING_TABLE` writes OP2 when a total is supplied. After the ASCII header `OP2 W H K T` and a line break, a byte gives two four-bit thresholds for each ordered pair of distinct pawns in row-major order outside their own goals. The high nibble is for P1 to play. The low nibble is for P2 to play. The blocks list each horizontal wall, then each vertical wall, then the empty board. The byte order within each wall block is the same as OP1. Use `python3 stockboundary.py file.op2` alongside the output files `file.wdl` and `file.wlog`. The script independently checks counts and symmetries and reconstructs the empty-board fixed point as a pair of sets for each allocation. For positive even totals, add `--extract directory` to project the equal split and write the corresponding OP1 data. Its stock index is shifted down by the difference in the two interval minima, clipping to the projected range including its sentinel.

For a second boundary, set `Q_PAIR_TABLE=table.pair`. The sweep exports every compatible unordered pair of walls in lexicographic order at the end of layer two. The ASCII header `PAIR1 W H K T` ends in a newline. Wall indices are bytes, with horizontal walls numbered from 0, then vertical walls numbered from M = (W−1)(H−1), in row-major order. Each pair of indices precedes one OP2-style block for that pair. The byte 255 is reserved for positions missing a route to a goal, so the number of stocks in the layer must be less than 15. To export from a saved layer without running more layers, add `Q_PAIRS_ONLY=1` and use the original total, board, prefix and directory. Use `python3 pairwalls.py table.pair` with the corresponding `table.op2` file to reconstruct every one-wall entry. The Python check uses sets of winning allocations and independently calculates wall conflicts, reachability, pawn moves, jumps and the fixed point. Only exact two-wall states with the right turn qualify as evidence for wall replies. Swapping the order of the walls also changes who played first if the turn is changed, and that would invalidate the inference.

In the dual kernel `Q_SEQUENTIAL=1` visits the P1 pawn squares in decreasing index order and `Q_SEQUENTIAL=2` visits them in increasing order. After computing A[x] from Z, each immediately updates Z[x] from A[x]. Both thresholds are monotone, with the opposite orientation using the reversed order. A full pass without a change to Z establishes the same fixed point as the default two separate passes. In a 6×6 layer sample with 706,844 layouts, the default took 2,669,027 rounds across layouts. Decreasing and increasing order took 1,956,107 and 2,292,170. All output hashes agreed. Fewer rounds do not always mean faster execution. The increasing order was fastest on this sample.

## Searching the larger games

`seek.cpp` and `zone.cpp` ask whether a target player A can force a win within d of **A's own turns**. B denotes the other player. Reflecting the board vertically when the target is P2 lets A always move toward the high-numbered goal. From the start, d turns means 2d − 1 plies for P1 and 2d plies for P2.

A positive result gives a strategy against every legal opposing action. A negative result gives a strategy for the opponent to avoid a target win through this horizon. The latter can include delaying until time runs out. It gives no conclusion about who wins eventually. A win at d and a refutation at d − 1 establish the exact shortest guarantee. An interrupted or inconclusive search prints UNKNOWN.

Ordinary bounded minimax is an OR over A's moves and an AND over B's replies. The horizon decreases after each A action, including a wall. A successful answer needs a single move on A's turns and all replies on B's turns. For a negative answer the roles are reversed. Both engines use exact keys in their position caches. A hash collision can evict a result, but cannot make the search accept a different position. The most useful shortcut here is to reason about many wall placements at once.

### A proof can describe many positions

Consider a proof for fixed pawns and a fixed turn. Record two sets of wall slots. Every wall in `on` must be present. Every slot in `off` must be empty. Every legal position satisfying those conditions can share the proof. Only the walls that a selected strategy might actually spend need to be held by the side supporting the claim. The other side can have up to the number considered in the proof. `zone.cpp` caches these more general claims and can use one even for a different wall layout. `seek.cpp` uses a simpler form where existing walls stay in place.

* A chosen pawn step needs its edge protected. A jump needs both edges protected. A diagonal jump also needs proof that the straight jump is blocked.
* A chosen wall needs its own slot and all conflicting slots vacant. It must leave paths to both goals. Protecting both paths suffices. Another option is to protect detours around both edges deleted by the new wall. In that case any preexisting goal walk can be rerouted.
* For opposing pawn moves consider every step or jump that could be legal on any matching layout. Removing walls might open a straight step. Adding one behind the pawn might enable diagonals.
* For opposing walls, first try the next position after charging the opponent one wall but leaving the layout alone. This is purely an auxiliary query. If it gives a proof, that same proof covers **every legal placement** in a slot outside its `off` set. Explicitly consider the remaining placements. A conflicting slot or a slot blocking either goal path even with only the required walls in place can be excluded.
* Combine the requirements of every necessary branch by taking unions of wall conditions. At a wall move the move itself supplies that wall in the child. No requirement for it to have been present at the parent is needed.

An optional simplification, `--trim`, removes walls from a distance witness one at a time, retaining a removal only if the resulting distance still proves the bound. The `--narrow` option tries a restricted list of B's defensive walls, so it can quickly find some negative proofs. If no such choice works it may return UNKNOWN. A negative conclusion still requires coverage of all A actions. The proof checker has no move-ordering or candidate-list heuristic.

### Why jumps save at most one turn against a delaying reply

Measure A's shortest distance D to any goal vertex in the initial open-edge graph for the position, treating pawns as transparent. B can ensure that A takes at least D − 1 further A turns, or never wins. This is a strategy statement. A cooperating B could allow more jumps.

Until A's first jump, each A turn advances at most one edge in that graph. A new wall can only remove edges. Suppose A jumps along the two-edge walk u, y, v over B at y. This includes a diagonal jump. If A reaches the goal, the extra saving is just one. Otherwise B steps to u on the edge just crossed, winning if that is B's goal. Now both pawns occupy the same color of the checkerboard at the start of A's turn.

B shuttles on the edge u–y. Each ordinary step changes color, so as long as both players keep stepping, A cannot jump at the start of a turn. There are three possible interruptions.

1. If A spends a wall, that turn pays back the one extra edge gained by the jump. Start the argument afresh after any legal B reply.
2. If A enters the unoccupied end of the shuttle edge, at least two A turns have elapsed since leaving u. The pawn is now at distance at most one from u in the original graph. Again start afresh after B's reply.
3. If A finishes, the last segment has saved at most one edge.

The shuttling step remains legal until an interruption. Every completed segment has an initial-graph walk no longer than the A turns it used. Concatenating the walks, the final segment can save at most one edge. If B initially has the move, B may first take any legal action.

A stronger version applies if B is on A's goal row and has an open edge along that row. B shuttles there. A jump over B can then only start adjacent to the goal, where a single ordinary edge in the transparent graph would already suffice. If A first spends a wall, the previous bound applies from there and the wall has paid for the extra edge. Under these conditions B can ensure at least D turns.

### A checkerboard bound away from the home row

Color the board like a checkerboard. Suppose the pawns have the **same color if A moves first**, or **opposite colors if B moves first**. Suppose also that B can take an ordinary one-edge step on B's first turn, whatever first step A chooses. Then B can make A take at least D turns. This works anywhere on the board, with any wall stocks.

The first-step condition is automatic if the Manhattan distance between the pawns exceeds two when A starts or one when B starts. B has at least one incident edge by path legality. If the pawns are closer, two open edges incident to B also suffice since A can occupy at most one neighboring square.

To prove the bound, only consider continued play in which A decreases the original transparent distance to the goal by exactly one on every turn before a jump. If A spends a wall or takes an ordinary step without this decrease, that turn pays for the greatest possible subsequent jump saving by the preceding argument. B then uses that argument for the rest of the game.

While both players step ordinarily, the colors at the start of each A turn agree, so A cannot jump. B chooses any ordinary step to a vertex with at least two open incident edges if possible, otherwise any ordinary step. A winning B step always suffices.

Suppose for the first time B has no ordinary step while A still has time to finish within D − 1 A turns. By the first-step condition this is at least B's second turn. The square B now occupies must have a single neighbor v, occupied by A. At the previous B turn, B must have stepped from v. A has since stepped from some u to v along a shortest path. The transparent distance from v to A's goal is at least two, since A is still trying to save one turn and has a turn left. A shortest path forward from v therefore continues through some w and then another vertex. The square w has at least two incident edges, and w differs from u since their distances to A's goal differ by two. At B's previous turn w was an available ordinary step from v. This contradicts B's choice of a square with only one incident edge. Thus B can keep A from jumping long enough.

The first-step condition matters. On 3×3 with a1h and a2h, put A at b2 and B at a2, with no walls left and B to move. The only exit from a2 is occupied. B must jump to c2. A can then jump diagonally via c2 to c3, attaining a two-edge goal in one turn.

In the ordinary proof formats from QP3 onward, action −100 invokes this rule for a negative claim. The verifier checks the distance with only required walls, the colors, the separation and any needed guaranteed open edges. For a group of pawn squares it repeats the test at each square. `--colors 7` enables both turns and the close-range case. The Python retrograde test checks the necessary exception against every decisive reachable position in the small test games.

### A shuttle clear of all shortest paths

Suppose A needs at least d + 1 ordinary steps in the graph containing only the mandatory walls. For each vertex v, compute the distance from A to v plus the distance from v to the goal. Call v safe if the sum exceeds d + 1, or v is itself a goal vertex. Exclude A's current square. No safe vertex can be an intermediate vertex of a goal walk of at most d + 1 edges. Adding walls preserves this fact.

B starts on y. Suppose there is a guaranteed open walk y, z, v with both z and v safe. The endpoint v may equal y. If A moves first, also require that y is safe or that A cannot jump over B on the first turn. Then B can deny a forced win by A within d turns.

The only distance needing an argument is exactly d + 1. Until A's first jump, only ordinary steps reducing the original distance by one can matter. A wall or another step pays for the maximum saving of one turn in the one-jump argument. B first moves to z and then alternates on z–v. An A pawn still following a shortest walk cannot occupy the next shuttle square before reaching the goal. If A ends this sequence by a jump, the intermediate vertex is safe by the starting condition or the shuttle condition. Thus the two edges of the jump cannot both advance on a shortest walk.

After such a jump B uses the one-jump strategy, first returning to the takeoff square. While this shuttle lasts there can be no second jump, so A cannot overcome the missing advance. If A interrupts by spending a wall, the segment has lost at least a turn compared with its length. If A interrupts by reentering a shuttle square, at least two turns from takeoff have advanced at most one edge. In either case the one-jump bound from the new position suffices.

Action −101 invokes this rule in a negative claim. The checker searches for a walk using only guaranteed open edges. `--refuge 15` enables the rule on either turn with an optional approach step and a reduced mandatory wall set. The Python test also evaluates the condition directly on reachable positions and compares it with their exact winning times.

### Winning races with an opposing stock

The [obstacle game](OBSTACLES.md) gives an alternative sufficient test for the runner. The opponent can pass or place a wall, but the runner must keep ahead of the actual pawn with room to avoid a jump. See `make test-obstacles` for the separate experiment. It does not change the move generator or proof checker.

### Fixed routes

When the opposing side has no walls left, a proposed route for the other player can be checked with a small reachability computation. Keep all possible opposing squares at each index of the route. Step to the next listed vertex, or jump to the following one on contact if permitted. After each nonterminal step, propagate every possible opposing pawn reply. Reject the route if any required step can be illegal or any opposing reply can win. The search uses a backward version of this test. The standalone verifier propagates forward.

## The standalone proof files

`verify.cpp` is separate from all engines. It reads a stream of claims in dependency order, reconstructs the board edges and conflicts from the dimensions and verifies the logical obligations. It uses no engine headers, search caches, stored game values, or move ordering. It assumes the two delay arguments just proved. No external libraries are needed for the uncompressed checker.

The first line has the format `QP1 W H K target d` or `QP2 W H K target d`. Both versions use one-based claim numbers in postorder. A record is a line of whitespace-separated fields.

```
x y turn t r c onH onV offH offV action count (action reference)* pathLength vertex*
```

* Squares are zero-based, row major, in the normalized position with A going toward the high rank. Turn 1 means A to act. Turn 0 means B.
* Positive t proves that A can win in at most t A turns. Negative t proves B can prevent such a win for at least −t A turns. The side proving the claim needs at most r walls and covers opposition up to c walls.
* The four wall masks are hexadecimal. Within an orientation the index of the lower-left anchor (column i, row j, both zero-based) is j(W − 1) + i.
* Horizontal wall actions are numbered from 0, vertical actions from 64 and pawn destinations from 128. Link 255 can cover multiple wall replies. The action field −1 is used where a single chosen action is unnecessary. QP2 also permits action −2 with link 255 for a checked left–right reflection of an earlier claim.
* A nonempty route lists the successive vertices including the origin and destination. Elementary distance and immediate-goal claims need no earlier records.

The trailer `end N` must match the record count. The last record must cover the given initial square pair, empty board, initial turn, equal stock and claimed horizon. Each earlier reference points strictly backward. For a chosen action the checker requires a move legal throughout the parent conditions. For a universal branch it requires all replies that might be legal under those conditions. Child wall requirements must follow from the parent requirements together with the move. The checker separately verifies the turn, pawn locations, time and wall budget at every transition. Induction on the record number then proves the root claim.

## Additional proof rules and streaming

### Moving the last wall later

Suppose the side whose moves must all be covered has exactly one wall left. Call that side B for this argument, and its opponent A. Neither pawn is adjacent to the other. Suppose every legal B pawn move n is answered by the same ordinary A step m. Its destination is distinct from and nonadjacent to B's original square.

Consider any legal B wall i that does not cut the step m. A plays m. If this ends the game, the reply already suffices. Otherwise B is out of walls, so the next action must be a pawn move n. This move was also legal from the original position, since neither the new nor the old A square is adjacent to B and a wall can only close edges. The three actions i, m, n therefore reach the same position as n, m, i. In the latter order the wall remains legal, since both pawns have paths in the final position, and neither earlier pawn move places a wall. The two orders spend the same stock and the same number of turns. The proof for n followed by m covers i as a reply there. Only walls across m need separate answers at the original node.

The `--shift` option enables this rule. QP3 retains the QP2 format and encodes this case with action −3 − z at a universal node, where z is the common reply's destination. The checker verifies the reply in every applicable pawn child, verifies the nonadjacency conditions, and still checks the walls across the step.

### A common wall reply

Keep the nonadjacency and final opposing wall assumptions. Suppose every opposing pawn move n is answered by placement of the same wall M. Consider any opposing wall i for which M can still be placed legally. After i, M the opponent has to make a pawn move n. Neither wall has moved either pawn, so this move was an ordinary step available before the walls too. If the step wins immediately, it already won as the first move and the original proof could not have succeeded.

In the order n, M, i the proof already requires a legal M. The final placement i is legal because it conflicts with no wall and reaches precisely the legal position obtained by i, M, n. The two orders have identical remaining stocks, pawn squares, side to play and time cost. The proof of n, M therefore covers the continuation after all three actions.

The option `--fuse 3` tries this argument for both players. An action of −128 − M records the common wall in an ordinary universal claim. A pawn child must prove that exact chosen action. For each possible i without a direct answer, the checker verifies M's legality after i over all covered layouts, including conflicts and goal paths. The checker rejects an omitted crossing, overlapping or identical placement whenever it is legal and has no separate answer.

### Binary proof streams

QP4 uses the same obligations as QP3. The text header is followed by a newline and little-endian binary records. Each record specifies a storage slot for the result of its check. The checker may replace a previously verified claim in that slot, but only after it has verified the new one against existing slots. References must be to initialized slots distinct from the destination. The solver recycles slots when its last reference is released. The verifier never relies on the solver's reference counts.

| Field | Bytes |
|---|---|
| Destination slot | 4 |
| x, y, turn, signed t, r, c | 1 each |
| Signed action | 2 |
| onH, onV, offH, offV | 8 each |
| Link count | 1 |
| Each link's action and source slot | 1 and 4 |
| Path length, followed by its vertices | 1 each |

Slot zero signals the trailer, followed by the four-byte root slot and eight-byte record count. The checker requires end of file. The stream may contain checked claims that turn out to be unused. A positive stream can omit negative claims and vice versa because the proof of a given sign refers only to the same sign.

QP5 adds a prefix length and a sequence of normalized action numbers at the end of the header line. Its depth is the number of target turns **remaining after that prefix**. The checker replays the actions from the empty board, validates both paths after each wall, checks stock and rejects a line containing a terminal position. It reports `ACCEPT_BRANCH` and the checked sequence. A single such receipt applies only to its branch. The `split.py` driver independently enumerates the required set of replies and checks every receipt before announcing an aggregate result. The driver requires at least three files and four ranks. In its default mode the first universal turn is either the very first move or a reply to the central advance. All wall placements are then legal when stock is positive. The only pawn moves are one square forward, left, or right. In odd widths, reflection around the starting file pairs the lateral moves and wall placements. In even widths, the driver tests every reply.

If P1 chooses the opening as part of the proof, `--opening` can specify any legal first move. For this mode the driver enumerates all P2 replies without reflection. It tests adjacency with closed edges removed, rejects walls sharing an anchor or an edge with a previous wall and floods from each pawn to its goal to check legality. The pawns remain at least two ranks apart before the reply. The driver compares each receipt's dimensions, stock, target, remaining time, claim and sequence to the expected values. A subset selected with `--part` cannot establish the opening result by itself.

### Reusing a proof for several wall choices

At a node requiring all replies, suppose placing wall i produces an already proved position. If the child claim does not require i, it can also prove any other legal placement j that it permits. The two plays differ only in the slot occupied by the new wall. A child requiring i can still be used for i. The `--sibling` search saves the replies it can cover this way. The checker tests implications against the supplied links without relying on search order. Slots incompatible with a required wall can also be omitted from a forbidden set, as done by `--exclude`.

### Reusing a proof for several pawn squares

The programs `spread` and `streamwide` also track a set of possible squares of the opposing pawn for a given strategy. For a positive proof this is B. For a negative proof it is A. In all cases the fixed pawn belongs to the player supporting the claim. Only legal, nonterminal positions matching all conditions are included.

* A chosen ordinary step works for every square covered after the step except one where the destination would be occupied. A chosen jump is restricted to the square of the jumped pawn.
* For a chosen wall, a detour around each removed edge preserves connectivity from any starting square. Otherwise the proof can use the opposing pawn's path to cover squares along that path.
* At a universal node, take the union of the opponent landings covered by the pawn replies. Any added opposing square needs all its possible moves in that union. It also needs coverage by every necessary wall reply. The implementation uses conservative tests for contact between pawns.
* A route proof or a distance bound can cover many different starting squares at once. The validator reconstructs the route or lower bound from the board.

QP6 and QP7 encode this extension of QP4 and QP5 respectively. Eleven little-endian bytes immediately after offV specify the bit set of extra opposing squares. Square indices are the same as for moves. The base pair (x,y) is always included. The fast checker processes many implications in one bit set. Compile `make build/verifyboth` for additional comparisons with the slower per-square implementation.

### Cycles in winning searches

With `--loop`, a repetition through pawn moves alone can be used as a conditional refutation. If a target win from a position is possible, there is a strategy minimizing the maximum number of target turns until success. A strategy returning to that position after consuming a target turn cannot be such a shortest strategy. A node that uses this argument records the earliest unresolved ancestor on which the argument depends. Its negative result cannot enter the cache until the dependency has been discharged at that ancestor. The absence of any wall move on the cycle follows from the unchanged total remaining stock. This option is used only for positive proof streams. These streams contain an acyclic proof of the win and require no repetition rule in the checker.

### Reducing certificates

An accepted stream can include correct subproofs that were explored but were unnecessary for the final strategy. `reduce.cpp` follows references backwards from the last claim and then rewrites the stream with just those dependencies and renumbered slots. The reduction is optional. Its implementation is outside the trusted checker. Every distributed reduced certificate can be verified directly with `verify.cpp`.

### Two thresholds in a single sweep

For at most 31 non-goal squares, the `dual` option in `sweep` computes two fixed points in parallel. The lower half of an AVX-512 vector starts with only known wins for P1. The upper half starts with every nonterminal in P1's nonlosing set. The same max/min rule shrinks this second set until it stabilizes. Its complement consists of positions from which P2 forces a win. The difference of the two thresholds is the number of stock divisions producing draws. The folded file format saves the first threshold together with the difference in the reflected orientation. Only layouts with nonzero differences need extra storage for the second threshold during ordinary single-orientation reads. Both values are retained where they differ. The `audit` option recomputes both orientations separately and checks the packed thresholds and the draw differences byte for byte.

## Shortening and checking the larger searches

### Which choices affect the proof

The `--bulk` option compares the available walls at a universal node to a batch of earlier claims. To prove a reply to placement i, every wall required by the child must be on the parent board or be i. The child cannot forbid i. Other forbidden slots must already be absent or conflict with i. The ordinary verifier checks each implication. The faster verifier computes the set of all qualifying i at once.

A chosen wall must leave both pawns a path. A witness can consist of two goal paths, or of detours connecting the endpoints of both cut edges through guaranteed open edges. In the latter case the old paths can be repaired wherever the new wall would cut them. The `--bridge` option gives preference to witnesses whose edges are already protected by the child. It tries short local detours and weighted paths. A weight counts possible new blocking slots. The checker recomputes connectivity from the claimed mask.

The `--trim-routes` and `--trim-steps` options try to remove unnecessary walls from a claim. A removal must preserve the route check or leave all possible opponent moves covered. The move check includes any diagonal jump that becomes available when the square beyond a pawn might be blocked.

A search can save choices at expensive subtrees with `--write-hints` and `--hint-cost`. On replay, `--hints` changes the first action tried at the matching position. The hint supplies no value or win condition. Stock, horizon, legality and all opposing replies must be checked afresh. With `--forward-hints` a pawn hint from the position cache is ignored if it disagrees with the forward step on the current shortest path. The `--escape` option retries large conditional cycle arguments without repetition cutoffs so their results can be reused.

The `--rebut 15` option tries a wall that answered an earlier choice at the same node. The four bits carry a response from an auxiliary pass to a wall, from one wall to another, from a pawn move to a wall, and from one pawn move to another. As with the saved suggestions, every attempt must still supply a valid proof. In a restricted defense, `--miss n` reserves a table of 2ⁿ failed attempts. A hit returns an unknown result. The option `--ahead b` also examines the best second obstruction for a short list of defensive walls when at least b defensive walls remain. The ranking ignores the intervening opposing action. The actual proof must answer it in full.

### Reusing paths and checking one opening at a time

A shortest path remains shortest when more edges are closed away from it. Its length stays feasible and no shorter path can be created by deleting edges. The default `--relay 15` shares such paths between consecutive positions. It retains a route only if the pawn is still on its original square and none of the crossed edges changed. This speeds up legality checks and the construction of path witnesses. With `--relay 0` those paths can be recomputed instead. The verifier computes its own reachability information.

With `--ahead` active, `--plan 1` extends the ranking by a further obstruction at high stock. `--mix` controls its weight and `--threshold` the minimum remaining defensive stock for that extension. The setting `--plan 9` also examines immediate walls that do less damage than the best choice. The `--quick 3` setting gives tied candidates the same deviation cost as the first and reduces subsequent penalties above one by one. These flags concern the order and extent of the restricted search. The checker has no access to the rankings or estimated values.

For a universal node, `--batch` enumerates **every legal action** and tests the resulting positions one at a time in a shared cache. Use it at the root of a P1 negative claim or P2 positive claim, or at a suitable point after `--line`. An optional `--limit` now applies separately to each action. `--prefer` and `--postpone` change the order. The proof processor still has to verify a single ordinary universal claim with all the required children. A known valid result can sometimes serve a second opening immediately by reflection.

With `--first-out path` the solver also writes a separate QP5 or QP7 continuation for the first action tested. It can do this for the first action because no earlier replies are needed as dependencies. This stream has its own opening sequence, remaining time and final reference. If that first attempt fails, the reference is zero and the independent checker rejects the file. The main batch can proceed regardless of that first result.

The options `verify --watch-deny` and `verify --watch-win` ask the checker to replay the prefix and independently list the immediate opposing moves. As each record passes, the checker removes every remaining move whose child is covered by the record. It checks wall conditions, pawn locations, turn, target deadline and both stocks. Diagnostics go to standard error. The final result still requires an ordinary root or branch check. An incomplete batch has a zero final reference and is rejected by the ordinary checker. In monitor mode the checker reports INCOMPLETE with a nonzero exit status. `test_batch.py` checks both successful runs and damaged or incomplete streams, including one with exactly the central pawn step missing.

For example, the following verifies the complete response set after an opening wall in a short search. The depth argument here is **remaining turns for P2**. The first turn was P1's, so the end of P2's eleventh turn is ply 22 of the whole game.

```sh
set -o pipefail
build/stream 9 9 10 2 11 11 --batch --narrow 7 --trim --sibling --bulk 1 --exclude --bridge 7 --ahead 7 --proof - --line d8h | build/verify --watch-deny
```

When P1 gets to **choose** the opening, one checked continuation after that move suffices. This applies to proving a P1 win or denying a P2 win within a bound. `promote.py` adds a single chosen-opening record and converts a one-move QP5 or QP7 continuation into an ordinary QP4 or QP6 stream. Run the entire result through the ordinary checker. It verifies the first move and the link to the continuation. In this example the proof through ply 22 starts at the initial position.

```sh
set -o pipefail
build/stream 9 9 10 2 11 11 --batch --narrow 7 --trim --sibling --bulk 1 --exclude --bridge 7 --ahead 7 --proof - --line d8h | python3 promote.py d8h | build/verify
```

In the two cases where the strategy belongs to P2, the proof must cover every legal P1 opening.


### Carrying over a wall choice

In a restricted defensive search, `--reuse-wall 7` also probes the position obtained by removing the earliest attack wall that followed an auxiliary pass. At that prior search point the attacker had already been charged for the wall. The key must match the full reduced layout, both pawns, both stocks and the side to play. The stored horizon must cover the present one. When the added wall is immaterial the previous proof applies. Otherwise try the old move on the actual board, rechecking legality and all descendants. The option changes no verification rule.

With `--reuse-wall 7 --all-prior 15`, the solver remembers the set of all attacking walls whose explicit examination followed such a charged pass. Bit 1 probes a table key with the whole set removed. Bit 2 removes each single wall in turn. Bit 4 leaves just one of these walls. Bit 8 removes the earliest and one additional wall. The key must match both stocks, turn, pawns and remaining layout, and the proof must cover the actual board and deadline. The alternative is to try its move with a fresh search on the actual board. `python3 test_reuse.py --sets --large` checks the resulting certificates.

The option is a bit mask. Bit 1 tries a defense suggested by the time or layout lookup. Bit 2 carries one attack wall through later play to permit the extra lookup. Bit 4 keeps the first such wall instead of replacing it each time. Bit 8 tries a sibling suggestion when the first is missing or geometrically blocked. Bit 16 gives priority to the pass response among those suggestions. For the last two see also `--rebut`. Use `python3 test_reuse.py --large --all-modes` for the [checked comparison](results/test-reuse.log).

### Two route extensions

A route can still work when its last vertex is occupied. A runner about to cross the final edge can jump diagonally along the goal row if the lateral edge is protected. The checker looks for a guaranteed legal finish. This is the first bit of `--bounce`.

The second bit handles a bend. Suppose the rival stands on the next vertex u and the route turns at u. If a straight jump is blocked, the protected turn is a valid diagonal jump. If the straight jump is compulsory, the runner takes it. Unless that jump finishes the game, the rival must move away from u because it has no walls. The runner can return along the open edge to u. This costs one extra runner turn compared to the unoccupied route. Both rival replies must be safe, one after the jump and another after the return. The checker propagates the worst number of runner turns for every reachable pair of route index and opposing square. The index increases even in the return case. A possible early win by the rival invalidates the certificate.

## Postponing the location of an attack wall

`delay.cpp` looks for proofs that a designated player A cannot force the goal within d further A turns. It uses a restricted defense by B, so a failed search says nothing about the winner. The checker verifies a successful proof without running the search. All statements are about perfect information. The word “hidden” describes information the proof does not need yet. Both players can see every wall.

The board is oriented so that A runs upward. B stays on the central square of the top row until a terminal argument applies. The test allows A every ordinary step through the currently open edges, even a goal step onto B's square. This covers all real opportunities to jump. With B on the goal row, A has already reached an ordinary goal opportunity before any such jump. A has no reason to be credited with an earlier finish.

A QP8 claim applies to any legal position made of two disjoint sets of walls.

* The visible set must include the required slots and avoid the forbidden slots.
* Up to h further walls can occur anywhere, even in forbidden slots. All the usual geometric and path restrictions apply to the full layout.

The header and records use the QP4 layout with h in the byte otherwise used for y. B's square is fixed. The signed horizon is negative. The stock fields give the minimum B stock and maximum A stock covered.

### Attack turns

All possible ordinary pawn steps must be answered. Removing the extra walls can only expose more ordinary steps. An A wall is answered by spending one A turn and one A wall and raising h by one. The new claim covers every possible legal placement. If the transparent distance alone already rules out a finish after this expenditure, the wall link can be omitted. Link 255 denotes the case of a new unspecified wall.

### Defense turns

For a selected B wall i, the main link 255 proves the next A turn with i visible, one fewer B wall and the same h. First check that i is legal against the visible layout. A hidden wall could spoil the action by conflict or by cutting a needed path. For each exception j the proof can supply a link labeled j. This link exposes j, reduces h by one and proves the *same* B turn with unchanged time and stocks. B may choose a different action in that case.

The checker establishes that i remains legal whenever no exception is present. It looks for a guaranteed pair of goal paths or two detours. If only one extra wall is possible, it can also examine each possible blocker separately. A wall outside the protected paths and the conflict set cannot affect this test. Any purported exception already disconnecting a pawn even before i is impossible in a legal position.

With one unknown wall, the search can retain several alternative witnesses for legality. Each witness is a pair of detours or a pair of goal paths. If placing i would fail on a path test, the one unknown wall must hit every witness. The option `--bypass 1` intersects the remaining candidate slots with the blockers of each new witness, always retaining geometric conflicts. This reduces repeated work in the generator. The independent checker reconstructs paths and tests possible single blockers on its own.

On 9×9 with at most ten walls each, there is a further shortcut when the requested slot i is itself hidden. The proof may expose that wall and spend one of B's walls on a [legal spare](SAFEWALL.md#using-a-spare-during-a-defense). The visible set gains i and the hidden count does not grow. The ordinary main successor already establishes the resulting position. The option `--covered 1` uses that rule. A different wall crossing or overlapping i is still a conflict and needs a separate answer.

Action −3 denotes a case distinction without a move. Its base link 255 covers up to h − 1 unknown walls. With exactly h such walls, any one can be exposed. A wall permitted by the base can be made visible at once. For a forbidden slot a separate proof with that slot visible may be supplied. Fewer than h uncovered possible slots cannot contain all h walls. This proves coverage without enumerating every h-element set.

### Moving a wall back into the unknown set

A child proof permitting H unknown walls can be used with h ≤ H when at most H − h visible walls might violate the child's forbidden mask. Move those exceptions into the child's unknown set. The actual board and both inventories stay unchanged. Required walls must still be visible. The checker counts each possible offending slot, including any newly placed or exposed wall. A slot already counted as a possible visible exception is not charged twice when distinguishing cases. The search option `--absorb` bounds how far ahead it looks for such claims. Memoized search failures can only cause a tactic to be skipped. They never supply proof links.

### Closing a defense

The one-jump lower bound works on the visible board because adding obstacles cannot shorten a transparent path. To use the stronger goal-row shuttle bound, the checker needs at least one free lateral edge. Either a single such edge has no possible hidden blocker, or there are more protected lateral edges than unknown walls. A single legal vertical wall can block only one of the two lateral edges. When A is out of walls and no location is unknown, B may instead give a checked route to its own goal.

QP8 action −102 is enabled only on 9×9 with starting stocks at most ten, at least one B wall in reserve and transparent distance greater than the horizon. The defender can use the [spare-wall color argument](SAFEWALL.md#application-to-a-pawn-race). The search option is `--spare 1`. The two wall-ordering options `--ahead` and `--plan` use the same lookahead as in the direct search. They have no effect on the proof rules.

To compare these optimizations, run `python3 test_delay.py --large` after building `build/delay` and `build/verify`. The [recorded trial](results/test-delay.log) includes CPU time in both programs. Shared-machine timings vary. Optionally add `--through40` for two larger cases or specify `--checker verifyboth` for a checker with two independent distance implementations.

### When the home-row square has no lateral exit

QP8 action −4 adds a distance certificate for which the lateral shuttle is unnecessary. Write D for A's distance to any goal vertex in the indicated graph, ignoring the other pawn. Let z be B's initial square on that goal row. If A is to act, put u = 1. Otherwise put u = 0. For a requested horizon d the rule requires D > d and either of the following facts.

* d + 1 and u have different parity.
* The distance from A to z is greater than d + 1.

Only the case D = d + 1 needs a new argument. Extra walls can only increase the two distances. The ordinary goal-row argument suffices whenever B actually has an open lateral edge. Otherwise the only open edge from z runs to the square x one rank inwards. It must be open because B has a goal path. The lateral exits from x are also closed, since each wall closing an exit at z spans x's rank.

B alternates along the edge z–x until the first interruption. If A spends a wall, this compensates for the one possible jump saving in the general distance argument. If A steps onto the unoccupied x, A has already spent at least D − 1 turns, since x is adjacent to a goal. There is no earlier ordinary entry to z. A jump over B at z could only start at x. A jump over B at x must come from the inward neighbor of x and finish on z. These observations also cover an initially occupied x, which would mean D ≤ 1.

Thus the only possible finish within d turns would be that last jump, on A's turn D − 1, using a shortest path of length D ending at z. B would have to be at x after an odd number of turns on the shuttle. This number is D − 2 if A started and D − 1 if B started. In either case the parity of D must equal u. Either test in the rule excludes such a finish.

The default checker computes distances in parallel over a bit set of reached vertices. The edge masks are built from the checker's own wall pairs. The slow checker uses a FIFO queue. The comparison build requires both computations to agree. The Python retrograde test additionally checks the jump lower bound and both necessary conditions for an early finish against exact winning distances.

## Example lines

The optional variation reader follows a previously checked pair of QP4, QP5, QP6, QP7 or unprefixed QP9 streams. For QP5 and QP7, it requires identical prefixes, charges the moves already played and starts consulting the strategies at the conditional position. A line with a prefix establishes no claim about optimality before that point. It keeps both proof graphs. At each move it consults the side selecting a move in its proof, and follows a matching response link in the other proof. When a last wall is deferred, it records the original position, waits for the common answer and following pawn step, then traverses those three moves in their equivalent order. On a certified route the indicated steps are used until contact requires a jump. After the lower horizon has elapsed, any legal delaying reply suffices because the upper strategy already guarantees the next finish. The separate replay script checks paths, legal steps, walls, the terminal player and the number of plies using an explicit graph of squares.

### Permuting the pawn table on disk

The `reorder` argument to sweep selects a reversible disk representation. Mode 0 keeps the ordinary order. Mode 1 tests a prefix of each primary file and sorts when it saves at least three percent in the trial. Mode 2 always sorts eligible primary files. Modes 3 and 4 use the same trial and always-sort policies as modes 1 and 2, respectively, and reverse alternate rows as described below. Two header bits record whether the data was sorted and whether the alternate rows were reversed. This allows resuming a checkpoint created by an earlier mode. For each layout independently order the two sets of eligible pawn squares by increasing distance to their respective goal, breaking ties by square number. For modes 3 and 4, also reverse the row order and traverse the columns backwards for odd rows in the new order. Apply the resulting row and column permutations before compression and invert them after decompression. The two thresholds stored in each byte stay together. The draw residual files retain their original ordering. This requires no approximation to the thresholds or distances. Six [6×6 test slices](results/snake.log) compressed to 2,695,875 bytes in mode 4 (codec 3 in that log) compared with 2,911,773 in mode 2 (codec 1). The [restart tests](results/v15pool.log) used smaller frames to exercise mode changes and resumed in a different mode for 24 of the 30 runs. All 30 matched the in-memory solver for every opening.

### Holding fewer child tables in memory

The `pool_from_MiB` and `pool_width` sweep arguments set a block size threshold in MiB and the number of child groups to read together. A threshold of 0 disables batching. A negative threshold enables it on every nonempty block except the root. When a block meets the threshold, the solver reads groups of child tables for prefix wall moves, keeping the minimum and maximum thresholds so far in the output buffer. It releases each group before reading the next. Suffix wall moves all lead to one child block and are evaluated last. Taking successive minima and maxima gives the same answer as comparing all choices simultaneously. Only then does the solver shift stock coordinates and solve the pawn moves. This changes neither the saved file format nor the set of replies.

The optional final argument `codec_workers` controls how many independent 4 MiB frames can be compressed or decompressed concurrently. The default uses a single worker. Checksums, frame order and the checkpoint format stay the same. In the permutation step, a row of up to 32 bytes can be rearranged in one vector operation. Masks keep the reads and writes inside that row. The [frame tests](results/parallel-check.log) compared both decoded outputs and encoded files. The [permutation tests](results/vector-permute.log) checked the sorted and restored bytes of eight real 6×6 blocks.

### Resuming large calculations

In dual mode, `Q_SPARSE=1` stores a companion file as a list of layout indices and one difference matrix per indexed layout. An omitted index means its second threshold equals its first threshold everywhere. The primary file is unchanged. The reader detects the format from the file header, including in checkpoints with a mix of old and new blocks.

`Q_REUSE_MIB` limits the total space held in a pool of inactive memory buffers. It does not cap memory in use. `Q_HUGE=1` additionally asks the Linux kernel for transparent huge pages for aligned buffers of at least 2 MiB. `Q_REUSE_STATS=1` prints the cumulative byte requests and how many bytes the pool supplied. These settings affect memory management only.

`Q_RUNS=1` filters primary blocks of at least 1,024 bytes before compression. In each frame one bit for every byte in a full group of 64 marks the start of a run of equal bytes. The first byte starts a run and a run can cross a group boundary. The bitmaps come first, followed by the new values in order and any tail shorter than 64 bytes. Prefix sums within each group select the correct value for every byte on decoding. A four-byte tag and, only in case of a size match with an unfiltered frame, a single zero pad byte distinguish this representation. Decoding selects the format from the saved header. New blocks can use either setting on resume. The older readers cannot interpret a filtered block.

`make test-buffers` checks the saved opening tables and game outcomes after a restart. The [test log](results/test-buffers.log) records 72 comparisons across six games, including switching the filter on and off. It also checks rejection of six damaged residual files and twelve damaged primary files. A separate scalar encoder agrees byte for byte with the vector filter in all 36,963 tests, including 4,043 cases needing padding.

`Q_TEAMS=N` runs up to N independent prefix blocks concurrently. Each uses the requested number of OpenMP threads. The default is one team. `Q_TEAM_FROM` gives the minimum prefix wall count for parallel blocks and defaults to one. Within a group of equal wall count each block reads its own next-layer block for suffix placements and only heavier next-layer prefixes for prefix placements. Reflections preserve prefix wall count, and each orbit is assigned to one worker. This lets the coordinator retire a completed run of consecutive blocks and remove those inputs safely while other blocks in the group are still running. At most twice the team count can be in flight or pending a checkpoint. Only the coordinator writes the checkpoint. Work done past the last committed range is repeated on restart.

The [restart test](results/test-teams.log) matched 1,753 checkpoint files byte for byte across six games, including two forced interruptions. A [benchmark](results/teams-benchmark.log) on 11 blocks in the ten-wall layer of 6×6 with ten walls each covered 607,100 layouts. A single team of eight threads using compression level 4 took 16.86 seconds. Three teams of three with that compression took 11.20 seconds. Level 2 with the run filter and three teams took 7.89 seconds, with file sizes increasing from 51.06 to 52.09 MB. All 11 checksums agreed across all six trials. Timings on a shared machine vary with concurrent searches. The benchmark read actual saved child frames and discarded output after compression.

### Disk-backed exact win lengths

The `dsweep` solver uses the same prefix order as `sweep` and the distance recurrence of `exact.cpp`. It processes **two allocations** of the remaining walls in the two halves of one vector. Each allocation has a P1-turn matrix followed by a P2-turn matrix. Rows are indexed by P1 squares and columns by P2 squares. Within a layout, the allocations run in order of increasing P1 stock. When adding a wall, map the stock index to the next layer by adding the change in the lower stock endpoint and subtracting one if P1 played the wall. A child allocation outside its stock interval contributes no move. The two sides use opposite neutral sentinels. An illegal coincident pawn pair is excluded during iteration and filled with the draw marker for storage.

Vertical reflection swaps the players. To restore a reflected block, transpose the two pawn axes and reflect their squares, reverse the stock order, exchange the two turns and replace every decisive value v by 255 − v. Draws stay at 128. This requires all decisive durations to fit in 126 winner turns. The program aborts on overflow.

The command layout is

~~~text
dsweep W H K threads directory [prefix_columns] [zstd_level] [codec] [stop_after_layer] [pool_from_MiB] [pool_width] [audit]
~~~

By default codec 25 compares the two goal distances in the maze, ignoring occupancy. Predict the closer pawn will win, breaking ties in favor of the player to move. Store the duration minus the **actual** winner's goal distance modulo 127. Add 127 if the predicted winner differs from the computed winner. Code 254 is a draw, and the known coincident squares may be filled with zero. These transformations are reversible. The prediction changes storage size only. Modes 9 and 1 additionally order rows and columns by increasing goal distance. Mode 9 uses masked vector operations and 1 uses scalar operations. Mode −1 skips the transformation entirely. A nonzero audit argument round-trips each block before writing. File headers store the codec used for that block and separate the checkpoints from outcome-only runs.

The [distance test](test_distance.py) compares every root and every opening against a wider build of the independent, in-memory program, then checks the winners against the threshold sweep. It varies batching and resumes with different encodings, including an 8×3 draw. The in-memory reference is compiled with `-DWIDE_EXACT` to fit 6×6 and 7×5 in the square masks. Its original 32-square build is still the default.

### Checking the final layer separately

For boards with at least three files and one wall each, `Q_OPENING_TABLE` can name an output file. The sweep writes a header `OP1 W H K` and one block for each wall, horizontally oriented placements first, in increasing rank and file within each orientation. The last block holds the empty layout. For each nonterminal P1 square in row-major order, loop over the nonterminal P2 squares in the same order, omitting coincidences. Each byte gives the P1-turn threshold in its high nibble and the P2-turn threshold in its low nibble. A single wall cannot disconnect any square from its goal on these boards.

[boundary.py](boundary.py) reads these one-wall tables and rebuilds the empty-board attractor by explicit set expansion. It uses independent pawn move generation and compares both turn types for every pawn pair as well as all opening moves. Separately, it counts symmetric placements directly by enumerating palindromic rows. The number of layouts with left-right reflection identified must equal half the sum of the raw count and the number fixed by reflection. These checks cover counting, reflection and the last recurrence. They assume the win thresholds in the one-wall tables are correct.

## Unequal initial stocks

In the wide search, `--target-stock a --opponent-stock b` sets the actual supplies of the target and the other player. Give the maximum of the two as the positional stock argument. Equal supplies use the existing formats. Different supplies use a QP9 header.

~~~text
QP9 width height maximum target depth P1stock P2stock length [moves...]
~~~

The records are identical to QP6. The wall counts in the header are in original player order, regardless of which player the proof targets. The checker validates the counts, converts them to target order and replays all prefix actions, charging each wall to the player who placed it. The root must apply to the resulting stocks, pawn squares, layout and side to move. A positive proof requires at most the target's remaining walls and covers at least the opponent's remaining supply. A negative proof requires at most the opponent's remaining supply and covers at least the target's.

An empty prefix gives an `ACCEPT_ODDS` result. A nonempty one gives `ACCEPT_ODDS_BRANCH`, scoped to the indicated continuation with the indicated number of target turns still available. See [the unequal-stock table](ODDS.md) for claims, hashes and instructions.

## Exhaustive sweeps at fixed total stock

With a maximum K for each player, either exhaustive executable accepts an optional `--total T` after the thread count, for 0 ≤ T ≤ 2K. It outputs every starting split with that total and both inventories at most K. The usual command with neither flag nor total still computes the single equal-stock game.

One can implement this by treating 2K − T stock units as already spent, with no associated changes on the board. If l walls are actually on the board, the total consumed is j = 2K − T + l. The number consumed by P1 ranges from max(0, j − K) through min(K, j). P2 has consumed the balance. A P1 wall increments P1's consumed count, and a P2 wall leaves it unchanged. Either move increases j by one. The distance solver uses these indices directly. The threshold solver uses j for stock arithmetic while retaining l for the physical layout. It uses the stock of the second player as the test value after reflecting the board to read the P2 winning region.

At l = 0, the root and every opening can be read separately for each initial split. Every wall opening charges the wall to P1. Only allocations where P1 actually has a wall include those openings. Both programs disallow negative inventories, even though several allocations share one table. Tests compare all equal splits to ordinary runs, recompute small unequal games with the reachable graph, and verify monotonicity on all common first moves as well as the starting positions.

## Limited wall replies

`replies.cpp` uses the ordinary board engine with an additional constraint on when P2 can spend a wall. It supports both signs for both targets. The checker requires a distinct QP10 header so that this family stays separate from the unrestricted results.

~~~text
QP10 width height capacity target depth rule firstStock extra
~~~

`firstStock` is P1's initial wall cap. P2 starts with ten walls, subject to the given reply rule. The sum of the P1 cap and P2's extra allowance must be at most ten, so the credit count always accounts for the physical limit. Each P1 wall permits one P2 reply. In rule 1 the permission can be saved. In rule 2 it expires at the end of that P2 turn. Extras can always be saved.

A state has a P1 stock and a P2 credit count. In the saved rule, start the count at `extra`. Add one per P1 wall, subtract one per P2 wall, and leave the count unchanged on pawn moves. In the immediate rule, start the count at `2 × extra`. The number of pairs of credits is the number of extras remaining. The low bit records whether P2 can respond for free this turn. As before add one credit after a P1 wall. After any P2 turn, subtract one for a wall or zero for a pawn move and clear the low bit. Placing a wall requires a positive count. This spends the expiring permission first whenever both types are available. Spending an extra instead could only reduce future options. A P1 turn always begins with an even number of credits in this mode.

Capacity is a bound on either counter, equal to `firstStock + extra` in rule 1 or `max(firstStock, 2 × extra + 1)` in rule 2. The record layout agrees with QP6. The proof player's required resource and the opponent's maximum resource each refer to that player's actual type of counter. The sign of the claim and choice of target determine which player has the proof. The verifier applies the counter transitions to the two endpoints, checking that the successor needs no more of the proof player's resource and accepts at least as much of the opponent's. These inequalities are sufficient because the transitions are monotone in both counts. In rule 2 the checker rejects odd counts on P1 turns. The sum of three times the current P1 stock and the P2 count strictly decreases on a wall move. This prevents a credited reply from looking like a return to the same phase in the loop detection code.

The saved rule allows the common pawn response shortcut when exactly one opposing wall is currently available. Reordering two pawn moves and the one wall preserves the final balances because neither pawn move changes a balance. The immediate rule disables this shortcut. Neither rule uses the common wall shortcut. For a fixed route that uses no further walls, a P2 balance of zero stays at zero.

`test_replies.py` compares the result with a separately built reachable graph, using a pair consisting of the number of replies and an expiration flag. It tests both signs, shrinks the proofs, checks example lines, and corrupts the headers. The `BANK1` strategy in `certificates/reply3.bank` also has a different verification path. The checker `checkinitiative.cpp` expands legal P2 replies directly and solves the final pawn races. It neither reads QP10 nor uses the search engine's board code.

## A limit on when the target may spend

The `lead` rule in `replies.cpp` uses equal initial stocks, with only the target constrained. Say A is the target and B is the opponent. Let a and b be their remaining stocks. A has played b − a more walls than B. With limit L, A may place a wall only if b − a < L before playing it. B may place a wall whenever the normal rules allow. The header is

~~~text
QP11 width height stock target depth L
~~~

Records follow the QP6 layout. At a positive claim with required target stock r and opposing ceiling c, a ≥ r and b ≤ c. A chosen wall must satisfy c − r < L. A negative claim with required B stock r and target ceiling c instead gives b ≥ r and a ≤ c. All A walls can be omitted if r − c ≥ L. Otherwise the ordinary counterplay check still applies. These endpoints are sufficient because increasing the target stock or decreasing the opposing stock relaxes the restriction. In the proof, requiring a certain number of walls in hand need not mean that all of them will be spent.

The exchange of three moves in a deferred reply also respects the limit. In the real order i, m, n an opposing wall i is played before the common response m. In the checked order n, m, i it is played afterward. If i belongs to A it was legal in the real order, and any B wall played in between can only loosen the limit. If m is an A wall, the checked order has it placed before B's wall and is the harder order for A. The last stocks and pawn positions agree.

Every victory in QP11 is also a victory with unrestricted stocks and ordinary timing. `leads.py` checks this directly for each stored victory by replacing the header with QP6 and passing the same proof records through the ordinary checker. For the larger four-wall cases, `leadfour.py --rerun` performs this check while regenerating the raw proof and verifying its SHA-256 digest. A denial under QP11 applies only to the stated restriction. The tests in `test_lead.py` also compare both signs with a separate graph evaluation, alter legal limits, check invalid limits and replay the selected example lines.

## Independent small-board strategy checks

The [small-board certificates](POLICY.md) follow only the decisions needed for a win or delay, starting from the actual opening. The strategy generator reads the distance layers. A [separate checker](checkplan.cpp) rebuilds the game states from actions and rejects any missing or illegal reply. The format is QPC1, separate from the QP family for the larger search engines.

Two endgame arguments can also be checked without search-engine code. The [distance proof](RACE.md) gives sharp sufficient leads against an opponent with no walls, and an exact rule for short races after the last wall. The [protected-path test](CORRIDOR.md) applies when the opponent can still place walls.


## Wall setups and defensive pawn moves

In restricted searches, the defending player normally tries walls intersecting the attacker's current shortest path. All attacking moves must still be covered. Failure to find a defense under the restriction is inconclusive.

* With `--pivot-last 9`, a defender with one through nine walls left can try a pawn move along the attacker's goal rank after direct cuts fail. The default `--pivot-budget 1` limits the number of these fallback attempts on a path. Explicit advice can nominate a pawn move earlier. Each additional defender square has a separate cache, allocated only when that square is reached.
* With `--setup 2 --setup-last 6`, a defender with two through six walls left can try up to two walls outside the chosen path after direct cuts fail. For each such candidate consider shortest-path advances still possible. Rank the candidate by the least favorable of the best projected delays from a further wall after each advance. This heuristic ignores several possible responses. Every chosen move still has to work against the full legal response set.
* Both methods generate ordinary proofs. The independent checker needs no information about either restriction. The search can fail even with a valid defense if a necessary choice was omitted. The failure table caches these misses only for ordering and abandonment.

For a reproducible example use `python3 test_steps.py`. After c6v d1h e2v on 7×7 with ten walls each, a direct cut search of this form ran out of candidates after 1,294,576 nodes. Allowing a later step found a defense with b1h in 68,852 nodes. Trying preparatory walls also found b1h, in 74,852 nodes. The complete c6v branches both verified and agree on every first reply after c6v d1h.

### Preventing a troublesome response

With `--preempt 3`, the restricted solver records the first unresolved attacking wall following each attempted defensive wall. After suggested and direct cuts fail, it can test up to three unused defenses that would forbid those responses. For each of the observed attacks it adds 11 points for the first, 6 for the next two, then 3 per later attack, to each crossing or overlapping alternative. A crossing earns one extra point. Earlier attacks generally arose against higher-ranked defenses. The default allows one such fallback per search path, with three through nine defensive walls left. The ranking never proves an attack would win, nor is the defending move accepted until every legal attack is accounted for. The output uses the same QP4 and QP5 rules.

Run `make test-preempt` to compare searches with and without the extra choices on one ten-wall position and verify two sets of continuations. The program `prevention.py` first checks the original branch. It removes the final choice record, moves that exact choice into the fixed prefix and checks the resulting branch under the same time limit. This exposes the individual responses. An independent move generator in `replay.py` checks the listed moves and the count.

The optional targets `build/seven/stream` and `build/seven/streamwide` specialize the cell masks to a single 64-bit word. They check that the board is 7×7. Wall masks are still separate for each orientation, and the proof format and external verifier are unchanged.

## Ordering, partial runs and reflection on 7×7

The options below change search order or give up on selected branches. Every accepted proof uses the existing local verification rules.

* `--similar 3` uses votes from earlier positions with the same pawns and side to move. Bit 1 enables the target's choices and bit 2 the opponent's. See [the formula and measurements](OPTIMIZATION.md).
* During `--batch`, `--warm 15` tries wall openings first, puts reflected pairs next to each other, starts the cache with a search where one wall was spent without disclosing its slot, and keeps each actual wall available for later probes of that earlier position. The four bits in that order are independent. Every root response is checked with the actual board.
* `--fold` can skip the second member of a pair only when both pawns are on the center file and the current layout is symmetric. The output cites the proof for its reflection and the checker validates the transformation. A timeout on one side leaves both unresolved.
* `--member MOVE` selects individual replies for an exploratory run. If anything is left open, the output has no final proof slot. The ordinary checker rejects it. A watcher can report individual covered moves and exits with status 3 on incomplete output. Counters may include extra moves covered by a more general claim.
* `--avoid FILE` reads rows with horizontal mask, vertical mask, packed state, and signed horizon. The masks are hexadecimal. Each listed position has the opposite sign from the goal. The search may abandon a matching position at an implied bound. It cannot attach a proof to an abandonment. With a deliberately incorrect exclusion the two-wall test leaves one out of 75 openings unresolved. The checker refuses to accept a win.

Run `make test-guidance` for the [small proof and failure tests](results/test-guidance.log).

## Reusing an entire proof

A saved move suggestion gives the solver a place to start. A saved proof can settle a position outright. In either case the checker must verify the whole final argument. Reaching the same position by exchanging a wall move with a pawn move is helpful only if both histories are legal and the turn, wall supplies and deadline still fit.

In the 7×7 game with two walls each, each of these histories leaves the same two pawns, the same player to move and the same wall.

* d2 d6 d3 d5 c4h
* d2 d6 c4h d5 d3
* c4h d6 d2 d5 d3

`--include-proof FILE` reads an uncompressed ordinary proof. For `streamwide` the input is QP6 or QP7. For `stream` it is QP4 or QP5. The proof must have the requested sign, side and board dimensions. Its stock cannot exceed the new stock. The solver copies all claims and replaces every reference with an equivalent live reference in the new output. It indexes the root by pawn positions and turn. It also checks the reflected position, writing an explicit reflection inference when needed. `--include-weight N` indexes additional claims with at least N nodes in the corresponding unshared tree, up to 256 additional entries per row. It does not change the proof format. A match also requires compatible wall masks, stock and horizon. Unlike the heuristic suggestion file, each reused claim has a complete chain of evidence.

The [tests](results/test-import.log) reproduce the reordered histories and their reflections using one new search visit each. A negative test puts one pawn on a goal in an imported premise. The file is syntactically valid and the independent checker rejects the game claim. Another pair checks that the solver does not borrow a claim with a mismatched layout or deadline. Run `make test-import` to repeat them.

The large test reflects d2 d6 d3 d5 c2h e5 d4 into d2 d6 d3 d5 d2h c5 d4. In the latter position P2 can force the same finish using c4v. The new proof has 6,160,770 records, one more than its source. Importing and checking the records still takes time. The only saving here is in finding the strategy. Use `python3 test_import.py --large` with the separate five-wall proof ([verification log](results/verify-7-7-5-54.e5-d4.live.log), proof file `certificates/7-7-5-54.e5-d4.live.qb.zst` stored separately) present.

## Short counter-races and multiple proof requests

The [counter-race experiment](SPRINT.md) changes the search, with the original certificate rules. The numeric options `--sprint 1`, `--sprint 2` and `--sprint 4` select when to try the unrestricted secondary search in a limited defense. Its cache is separate and its completed subclaims share the verification stream. Every promoted answer is checked against the exact time, layout and stock. `--pace` controls the visit allowance, `--slack` relaxes the attacker's distance threshold and `--margin` tightens the defender's distance threshold. These limits affect discovery only.

A separate verifier option `--lookup FILE` checks a batch of concrete positions against all fully checked records in a QP4 through QP7 stream. The text file starts with `QL1 width height stock target sign count`. A positive sign requests target wins. A negative sign asks for denials. Each line contains a positive number of remaining target turns, a prefix length and that many normalized actions, in the same encoding as QP5 or QP7. The verifier replays the prefix, checks both inventories, legality and nontermination, and calculates the position and turn. It groups requests by the fixed pawn. It compares all remaining fields of a claim before reporting a match, including allowed locations for the other pawn, time, supplies and the required and forbidden walls. A reported reply of −1 means no particular first action is extracted. The input requests do not supply any premises.

The verifier still checks every incoming record. As in the single opening monitor, an incomplete collection exits with code 3 and cannot certify the root. A malformed stream is rejected. For permanent results a matching record can be extracted along with its dependencies using `reduce mark-set` and `reduce copy-set`, then checked under the relevant opening. Run `make test-lookup` to reproduce [the cross-check](results/test-lookup.log).

[Group queries](POSITIONS.md) extend verification to searches from independent legal prefixes in a single shared run. Run `make test-positions` for the short reproducibility and rejection tests.

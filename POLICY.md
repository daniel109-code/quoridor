# Checking both optimal play and its duration

A pair of strategy files can establish an exact win time without storing the solver's tables. One strategy wins by the reported turn. The other prevents a win by the same player one turn earlier. The second player gets one move for every two plies, so the two claims differ by two plies.

Each file stores just two bytes for each distinct decision or distance shortcut before compression. The [standalone checker](checkplan.cpp) reconstructs the board at every decision, verifies the selected move and generates **every legal reply**. It tests that the paths to both goals remain open. It includes no solver source files and needs no opening book.

The [inventory](policies.csv) covers **all 33 equal-stock starts** on 3×3, 4×4 and 5×5 from zero through ten walls per player. In [one complete pass](results/policies.log) the checker processed 82,289,314 decision records, expanded 237,932,036 replies and replayed 499 plies across the 33 examples. Repeated positions are merged within each proof. The counts measure proof size, not the number of unique legal game states.

## Check a pair

A C++20 compiler and the zstd command suffice to check the individual files. For example, on 4×4 with five walls each, P1 can finish in seven P1 turns. P2 can deny a finish in six.

~~~sh
make -f Makefile.portable portable/checkplan
zstd -qdc certificates/plan-4-4-5-upper.qpc.zst | portable/checkplan
zstd -qdc certificates/plan-4-4-5-lower.qpc.zst | portable/checkplan
~~~

For one or more complete pairs, the Python driver also checks the headers and replays the example lines. Without game names it processes every pair. The [inventory](policies.csv) gives a SHA-256 digest of each **uncompressed** file. To compare it independently, use

~~~sh
python3 policies.py --bin portable --csv verified.csv
diff -u policies.csv verified.csv
~~~

The example lines in [policy-lines](policy-lines) come from the distance tables. There can be several equally fast optimal moves. The examples illustrate one play sequence. The two decision files are the evidence for the claimed time.

## Proof format

A file begins with the ASCII line `QPC1 W H K P S D` and a line feed. W and H are the dimensions. Each player starts with K walls. P is the target player, 1 or 2. D counts the target's remaining turns. A sign S of 1 gives P a winning strategy. A sign of −1 gives the other player a strategy to keep P from winning within D turns.

At a decision by the strategy side, read a one-byte rank t followed by a one-byte action. For a win, t is at most the incoming budget and the strategy must win within t of its own turns. For a denial, t is at least the requested limit and the strategy must prevent a win through t target turns. Ranks run from 1 to 126.

* With M = (W − 1)(H − 1), slots 0 to M − 1 are horizontal walls in increasing rank and then increasing file. The next M slots are vertical walls in the same order.
* A pawn destination is 64 plus the square index. Square zero is a1. Indices advance one per file, then continue on the next rank.
* Byte 255 on a denial invokes the [one-jump bound](METHODS.md#why-jumps-save-at-most-one-turn-against-a-delaying-reply). The checker requires the target to be more than t + 1 edges from its goal, ignoring both pawn bodies in the distance calculation.

For a strategy by P2, first expand every legal P1 opening. Otherwise start at P1's initial decision. At each strategy turn, require a legal action or the checked distance shortcut. A goal reached by the strategy ends that branch. Otherwise expand the opponent's legal pawn destinations in ascending order, then all legal walls in ascending slot order. An opponent goal is a failure. Every nonterminal strategy decision followed by one reply uses one target turn, so the next request is t − 1. In a denial a request of zero needs no further decision. This includes the case where P1 is the target and its opening consumed its last turn. In a winning proof time cannot run out before the strategy reaches the goal.

### Order and reuse

Process decisions by increasing number of walls already placed. Within that layer process in order of first discovery. A decision is identified by its layout, the two ordered pawn squares and the number of walls P1 spent. The turn is always the strategy side's. P2's spending follows from the total. Before recording an identity, keep the lexicographically smaller of the original and the horizontal reflection of the triple (wall bit mask, P1 square, P2 square).

Multiple incoming requests use the tightest one. After the decision has been read, every later request for the same identity must be covered by its stored rank. A winning proof cannot have a cycle because the ranks strictly decrease. In a denial a repeated decision is harmless. By induction on the target turns to be denied, its certified reply covers the remaining shorter request. The checker rejects missing records and trailing bytes.

The format currently supports up to 32 squares and 24 wall anchors. The larger-board proofs use the separate formats in [METHODS.md](METHODS.md).

## Reproduce the search

With GCC, OpenMP and the zstd development library installed, use

~~~sh
make build/pack/exact build/policy build/checkplan
python3 policies.py --rerun 4-4-5
make test-policy
~~~

The driver creates a temporary directory, computes all distance layers, checks that the root and every opening agree with the archived values, generates both policies and verifies them against the archived pair. To keep the layers for further study, set `Q_KEEP` to a new directory when running `build/pack/exact`. For example

~~~sh
Q_KEEP=layers445 build/pack/exact 4 4 5 1
Q_LINE=example445.moves build/policy 4 4 5 layers445 1 8 0 > win445.qpc
build/checkplan --dump decisions445.txt < win445.qpc
~~~

The last three generator arguments are the sign, the preference for breaking optimal ties, and the optional record limit. Preference 8 favors forward steps. A zero limit is unlimited. The diagnostic dump gives the hexadecimal layout mask, P1 and P2 squares, P1 walls spent, rank and action.

The [tests](results/test-policy.log) compare the opening and all moves at the root with an independent Python graph solver for 12 games. The tests also check valid lines and reject corrupted ranks, invalid moves, time limits, file lengths, headers and compressed table checksums.

## Strategies with different initial wall counts

A QPC2 file starts with `QPC2 W H A B target sign bound`. A is P1's starting stock and B is P2's. The remaining bytes have the same meaning as in QPC1. The checker uses each player's own starting stock directly and enumerates every legal action of the opposing player. Internally, the table generator processes all allocations of the same total at once. The position in the table for P1 spending s walls uses the index s + K − A in the original stock coordinates. The proof, examples and independent checker always count actual placements.

A winning strategy still works when the winner gets extra walls or the loser starts with fewer. A defense preventing a win by a deadline still works when the defender gets extra walls or the attacker has fewer. If the two strategies concern opposite corners of a rectangle of starting stocks, the same exact time can follow for the whole rectangle.

For example, produce a policy with P1 starting with two and P2 with one.

~~~sh
Q_KEEP=layers3321 build/pack/exact 3 3 3 1 --total 3
Q_LINE=example3321.moves build/policy 3 3 3 layers3321 1 8 0 --stocks 2 1 > win3321.qpc
build/checkplan < win3321.qpc
python3 replay.py example3321.moves
~~~

The [unequal-stock tests](results/test-mixed-policy.log) compare all 264 openings in 28 full game graphs, check both policies and lines for each and reject 616 damaged claims. Run both test suites using `make test-policy`.

## Cutting memory use during generation

Use `Q_HALF=1` for the policy generator to keep only one orientation of each pair of distance tables related by rank reflection and exchange of the players. A lookup using the opposite orientation swaps the pawn locations, turns, initial inventories and remaining stocks. It reverses the winner while preserving the number of winner turns to the finish. The order of decision records is unchanged.

With `Q_HALF=2` the generator also checks all nonterminal scores against the discarded orientation. The [symmetry tests](results/test-half.log) exercise all three settings on 21 games, including unequal stocks. Both strategies and the example play were byte-for-byte identical for all 21. The verifier works directly on the decisions and needs neither table orientation.

The generator stores each live decision once with a 32-bit link to the next decision in its hash bucket. It first checks the highest-priority moves and stops when the first move attaining the optimal score is found. The checker uses its own table of positions and rank requirements. It compares the full compressed identity on a hit, so a hash collision cannot merge different decisions.


On POSIX hosts `Q_MAP=1` makes the score tables file-backed during policy generation. This lets the kernel reclaim cold pages. The generator needs temporary space for two successive uncompressed layers. `Q_HALF=1` also works with this setting. Both options leave the strategy file format unchanged.

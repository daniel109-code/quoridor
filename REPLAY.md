# Keeping only the move suggestions that were used

The solver can try a move because an earlier search recommended it. Any attempted move still has to work against every legal reply. Reusing the opening guides from several runs can require copying millions of suggestions into the next proof package.

The new `--keep-hints` option records each suggestion the solver actually consults, once, at its first use. A large file can suggest several moves for the same position. The last suggestion takes precedence when the file is loaded. Each lookup checks the full board key before using an entry. Each saved item contains that key and a move. It contains no evaluation or claim about the result.

In the [48-position test](results/consulted-48.log) on 7×7 with five walls each, the large hint file occupied 214,850,405 bytes. Keeping only consulted suggestions brought that down to **265,375 bytes**. Lossless compression then reduced it to **44,717 bytes**. These sizes describe the move guide alone. The solver still needed 2,415,371 visits to answer 46 questions, with two left open. It issued 554,111 proof claims. A fresh run using the small guide produced the same SHA-256 digest and all the same checked answers.

## Reproducing the result

Run the following commands in the solver directory. They need a C++20 compiler and zstd. The native build targets an x86 processor with AVX-512.

    make build/seven/streamwide build/verifyboth
    python3 replay_set.py recipes/consulted-48
    make test-keep-hints

The [six additional tests](results/test-keep-hints.log) compare the actual bytes of each proof before and after thinning its guidance. They exercise ordinary and restricted search, wins and denials, duplicate suggestions, unused suggestions, empty inputs and protection of existing output files.

## Checking a replay

A folder holds legal histories, a compressed suggestion file, search settings, a proof digest and a list of the questions the checker answered. The solver runs again from scratch. Its new proof flows into the independent checker and the digest calculator. The driver requires that every new answer match the original check, including the record at which the checker encountered it. It compares the digest and search counts as well. All these conditions are verified in addition to the logical checks on the proof itself.

These are deliberately partial searches. A result becomes evidence only for an individual history the checker confirms. No number of unchecked histories can be silently counted toward a win from the initial board.

## Playing back searches with different supplies

`replay_set.py` accepts `--stock` for the number of initial walls per player and `--defer-mib` for [buffered proof output](BUFFER.md). Older recipes default to five walls each and immediate publication. Both parameters are recorded for a new search and used again on replay. A five-wall strategy cannot use a ten-wall receipt. The [recipe tests](results/test-replay-set.log) exercise both players and both signs at five and ten walls and reject 72 altered result sets.

## Matching record numbers across builds

After a search imports a proof it can reuse the storage slots of the imported claims it no longer needs. Originally the standard library's deque destructor chose the release order. The compiler builds used different sizes for the board bit masks. This changed the number of records that fit in a deque block. The independent checkers accepted both streams, but subsequent records sometimes had different numbers.

The solver now releases those references in explicit groups of six for QP6 and QP7 or seven for QP4 and QP5. This matches the earlier 7×7 build. The numbers only control the order of reuse. The checker still verifies the actual content of each record and the references it cites. Run `make test-import-order` to compare [eight pairs of streams](results/test-import-order.log) across the general and the 7×7 builds, with and without deferred output.

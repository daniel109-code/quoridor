# Quoridor proof search on Apple Silicon

This package contains C++20 source for a native command-line search, a separate proof checker, a small-board distance solver, and Python utilities. It uses standard CPU instructions. The proof search can run independent branches on multiple cores and has no GPU dependency. The largest whole-board table generator in the full research tree uses x86 AVX-512 and is excluded from this portable package.

I tested this build on a 64-bit Linux host with the AVX-512 search path disabled. I have not run it on a physical Mac. The benchmark measures the speed of the machine that runs it. There is no remote access, charge or network service involved.

## Quick start

Use Terminal in the extracted directory. The prerequisites are a modern C++20 compiler such as Apple Clang from the Xcode command line tools, Make and Python 3.9 or later.

```sh
make -f Makefile.portable -j4 CXX=c++
python3 bench.py --workers 4
```

The benchmark solves the same fixed 9×9 three-wall query once, then once per worker in parallel. Each run should establish the second-player win by 36 plies. Compare wall time for one query and aggregate nodes per second for independent work. CPU time helps separate search speed from contention on a shared machine. Additional workers help only until the CPU or memory bandwidth is saturated. The default table sizes keep the benchmark small.

## Check a complete result

```sh
python3 split.py 9 9 1 2 10 win --jobs 4 --bits 14 --slots 8
python3 split.py 9 9 1 2 9 deny --jobs 4 --bits 14 --slots 8
```

The arguments are width, height, walls per player, target player, target turns and claim. A win at 10 P2 turns and a denial at nine P2 turns prove that P2's exact guarantee is 20 plies. For P1 the equivalent ply count is twice the number of turns minus one. The script runs the solver and checker as separate processes and stores compressed branch certificates in `branches/`. Run again with `--check` to recheck existing files without solving. Every expected branch must pass before `ACCEPT_ALL` is printed.

When the side proving the claim acts first, the script defaults to advancing one square. If every legal reply passes, this choice is enough. Failure of that choice leaves the game open. For odd widths the centered start and the optional forward move are invariant under reflection, so the default script checks one representative of each mirrored pair. With 9×9 and positive stock this means 66 branches. Even widths use all replies. The script supports widths 3–9 and heights 4–9.

Use `--opening` to choose a legal first move when proving a P1 win or denying a P2 win. This mode checks every legal reply individually, including reflections. The example below covers 126 replies after the wall d8h and tests whether P1 can prevent a P2 win through ply 24. It repeats the verification using the saved files.

```sh
python3 split.py 9 9 10 2 12 deny --opening d8h --jobs 4 --narrow 6 --bits 15 --slots 16 --bulk 1 --bridge 7 --improve
python3 split.py 9 9 10 2 12 deny --opening d8h --jobs 4 --check
```

The optional `--improve` flag adds move ordering, route extensions and pruning. With `--save-hints`, each branch writes move suggestions to a separate file. A later run can read suggestions with `--hints FILE`. A suggestion can change search order but cannot satisfy a proof obligation.

## A larger experiment

```sh
python3 split.py 9 9 4 2 25 win --jobs 4 --bits 21 --slots 64 --limit 50000000
```

This attempts to prove a P2 win by 50 plies with **four** walls each. The 50-million-node limit applies to each branch individually. The command can take considerable time and disk space. It may return INCOMPLETE. To resume, rerun with a larger limit or omit the limit. Every saved certificate is checked again. For two computers, run the same query with `--part 1/2` and `--part 2/2` respectively. Combine the two sets of branch files and verify with `--check` and no `--part`. Only the combined check gives the full claim.

A direct standard-board query with a bounded amount of work is also available.

```sh
portable/vector 9 9 10 1 16 16 --bits 20 --slots 128 --trim --narrow 4 --limit 20000000
```

This asks if P1 can force a win by ply 31. The defensive search can prove a denial or return UNKNOWN. A denial applies only through the specified horizon. The ten-wall winner remains a separate question.

## Other checks

```sh
portable/exact 5 5 10 1
portable/stream 9 9 2 2 13 13 --bits 19 --slots 24 --order --positive --proof test.qb
portable/verify < test.qb
```

The first command performs exhaustive retrograde analysis and prints all openings with optimal distances. It is single-threaded in this portable build. The next two generate and verify a binary proof. The checker can also read uncompressed text proof files from the research tree. Compressed `.zst` files require an external Zstandard decoder, for example `zstd -dc file.qp.zst | portable/verify`. The branch script uses the standard Python gzip library.

The C++ search has independent memory per process. Each extra bit in `--bits` doubles the exact position table. Each additional group of eight `--slots` increases space for storing generalized proofs. Use modest settings on a shared laptop. `--limit` counts search nodes, so time and memory use may vary. See [METHODS.md](METHODS.md) for proof details.

## Checking longer searches

The portable build also includes the extended pawn-square search. The following exercise proves the first player's 31-ply denial in the ten-wall game and checks the result in one pipeline. It makes no claim about later turns.

```sh
portable/stream 9 9 10 1 16 16 --bits 19 --slots 128 --exclude --trim --sibling --bulk 1 --bridge 7 --narrow 6 --proof - | portable/verify
python3 test_verifier.py portable/verify
```

For positive claims, the executable `portable/streamwide` can use a proof covering a set of opposing pawn squares. The split driver accepts `--wide` for this option. `--bulk 1` tries earlier proofs against whole groups of possible wall placements. `--bridge 7` looks for short ways to certify that a chosen wall preserves legal paths. These optimizations are optional. The checker uses the same obligations in every case.

## A standard-board proof you can check locally

The included certificate rules out a forced P2 win in the first 40 plies with ten walls each. The independent checker uses no game engine. The file is uncompressed inside the extracted folder, so this check needs no separate compression software.

```sh
portable/verify < examples/deny40.qb
```

The expected result begins with `ACCEPT 9x9 stock=10 target=P2 plies=40 NO_WIN_WITHIN_BOUND`. The proof has 631,641 claims. The boundary is on how quickly P2 can force a win. The eventual winner is still open.

For a short exercise with the delayed wall method, use the following pipeline. Its target is P1 through ply 31.

```sh
portable/delay 9 9 10 1 16 --bits 19 --slots 128 | portable/verify
```

For reproducible stock and horizon pairs in the other square games, `python3 queries.py --list` lists the claims. For example, the following verifies both sides of the exact 36-ply result at three walls each.

```sh
python3 queries.py --folder portable 9-9-3-34 9-9-3-36
```

The longer searches with four or more walls can require hours and substantial RAM. The optional `--save` switch for `queries.py` needs the Zstandard command-line program. The bundled proof and the commands above do not use that switch.

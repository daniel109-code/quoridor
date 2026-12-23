# Smaller lookup tables on a 7×7 board

A proof that works in several wall layouts records which walls must be present
and which must be absent. A lookup checks both conditions. It also checks
the pawns, supplies and bound. The cache scans eight candidates at a time.
The 7×7 build can store both wall conditions in **18 bytes per candidate**.
The general build reserves 32 bytes.

The [implementation](zone.cpp) uses the geometry of this board. Each of the
two orientations has 6 × 6 possible starting points. For one condition, put
all 36 horizontal bits and the first 28 vertical bits in a 64-bit word. Keep
the eight remaining vertical bits in a byte. A vector operation first rejects
all candidates that fail on the 64-bit words. Each surviving candidate must
also pass both byte checks. This applies when looking up a single layout and
when matching a whole group of possible wall moves. The serial proof still
uses the original field sizes. The checker knows nothing about this cache.

| Build with proof output | Old bytes per eight | New bytes per eight | Reduction |
|---|---:|---:|---:|
| Tracking sets of rival pawn positions | 448 | 320 | 28.6% |
| Single rival pawn position | 384 | 256 | 33.3% |

At five walls per player and 48 slots per bucket, the first build allocates
345,744 groups. That table falls from 147.72 MiB to 105.51 MiB. The total
process also includes a separate table for exact positions, move hints,
proof data and other memory. A trial on twelve positions had comparable
CPU times with both representations. The reason for using this change is
the smaller memory footprint.

Run `make test-bank7` for the [randomized comparison](test_bank7.cpp). It
checks all 72 individual wall bits, 48,000 entries and 256,000 probes in
each of four configurations with and without explicit vector instructions
and with and without sets of rival squares. See the [counts](results/test-bank7.log)
and [regression checks](results/test-bank7-import.log).

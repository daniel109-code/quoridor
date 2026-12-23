# The race to solve Quoridor

Can you guarantee a win by moving forward, or should you spend your turn building a wall behind you? [The opening puzzle](DRAW7.md) has a surprising answer. One choice wins and the other lets the opponent force a draw.

[Illustrated report (PDF)](Quoridor-explained.pdf) · [Research notes](RESEARCH.md) · [Optimization experiments](OPTIMIZATION.md) · [Video project](film/BUILD.md) · [Evidence guide](START-HERE.txt)

![A 7 by 7 board. Orange can walk one step down or place a wall behind its pawn.](Quoridor-thumbnail.jpg)

## Results

The two exhaustive solvers agree on all **187 games** in [Grant Slatton’s table](https://grantslatton.com/solving-quoridor) and all **3,757 possible first moves**. They reproduce his 181 published entries. The first player wins all six missing entries.

| Board | Walls per player | Fastest first move | Turns with perfect play |
| --- | --- | --- | --- |
| 4×7 | 7, 8, 9 or 10 | c1 to c2 | 31 |
| 3×9 | 9 or 10 | b1 to b2 | 35 |

The [3×9 winners](https://github.com/napolocreed/quoridor_3x9) were also known independently. Across all board shapes, [226 equal-supply starts](outcomes.csv) are settled. The first player wins 109, the second wins 116, and one is a draw. A turn is one action by one player.

| Board | Walls each | What was established |
| --- | ---: | --- |
| 6×6 | 10 | Only four opening moves win for the first player. See [the full list](results/6-6-10.wdl). |
| 7×7 | 4 | The second player wins in exactly 42 turns. [Earlier work](https://github.com/jh85/smallgames/tree/main/quoridor) also found the winner. |
| 7×7 | 5 | The first player cannot guarantee a win by turn 49. The second cannot guarantee one by 52. |
| 7×7 | 10 | The corresponding limits are 33 and 36. |
| 9×9 | 4 | The second player wins in exactly 46 turns. |
| 9×9 | 10 | The corresponding limits are 41 and 44. |

**The 7×7 five-wall opening and standard 9×9 remain unresolved here.** These limits come from proved defenses. They do not predict the eventual winner. On 7×7 with five walls, the [direct count](writeup/direct-coverage.log) covers 48 of 75 opening moves for a second-player win by 60, including two reflections. The [unfinished proposal](draft/README.txt) reached 72 of 75 at a later deadline. Its combined verification did not finish.

## Explore the project

- Open [overview.html](overview.html) locally to explore the board sizes and starting moves. [The offline report](Quoridor-explained.html) and [chapter guide](Quoridor-viewing-guide.html) include diagrams, source credits, and explanations for beginners.
- Read [the methods](METHODS.md) for proof reuse, wall conditions, endgame rules and verification. The [optimization notes](OPTIMIZATION.md) include benchmarks and experiments that cost more than they saved.
- See [the detailed research record](RESEARCH.md) for individual positions, earlier experiments and reproduction commands. For the final status consult the [report](Quoridor-explained.pdf), [bounds](bounds.csv) and [direct opening coverage](writeup/direct-coverage.csv).
- The [9 minute 58 second explainer](film/BUILD.md) includes the original animation code, recorded narration clips, music synthesis, [English captions](Quoridor-en.srt) and [chapters and source links](Quoridor-YouTube.txt). You can build it locally without a speech model. Rendered movies are kept out of the Git history.

## Verify the four-wall result on 7×7

From the repository root on 64-bit Linux, use a C++20 compiler and the zstd command. This checks two saved proofs without searching for another strategy.

```sh
g++ -std=c++20 -O3 verify.cpp -o check
zstd -qdc proofs/7-7-4-40.live.qb.zst | ./check
zstd -qdc proofs/7-7-4-42.live.qb.zst | ./check
```

The first proof gives `NO_WIN_WITHIN_BOUND` for the second player through turn 40. The second gives `WIN` by turn 42. The second player moves only on even turns, so these two results pin down the exact time. [One complete game](lines/7-7-4.moves) illustrates the result.

The repository includes these two proofs, 33 pairs of small-game proofs and a selection of other records. For some larger searches the evidence went straight into the checker, leaving only receipts. Some research commands require files from the original calculation. See [the evidence guide](START-HERE.txt) for the limits of independent replay.

## Build the code

```sh
make -f Makefile.portable portable/verify portable/checkplan portable/exact
```

The [portable build notes](APPLE.md) cover Apple Silicon. The full [Makefile](Makefile) also uses OpenMP and the zstd development library. The source for the illustrated report is in [writeup](writeup), and the [video build instructions](film/BUILD.md) cover the separate Python and FFmpeg tools.

## Credits

The project begins with [Slatton’s article](https://grantslatton.com/solving-quoridor) and [solver](https://github.com/grantslatton/quoridor-solving). Other references include [smallgames](https://github.com/jh85/smallgames/tree/main/quoridor), [barricades](https://github.com/Not-Ethan/barricades), [quoridor_3x9](https://github.com/napolocreed/quoridor_3x9) and [1GeV’s research](https://github.com/1GeV/quoridor-research). Pages 5 and 36 of the report distinguish existing methods and results from the implementations, refinements and experiments developed in this investigation. The research and the film were produced with AI assistance.

# Checking groups of related positions

A player who needs to win must have an answer to every legal opposing move. Once several lines reach the same position, the number of ways to reach it no longer matters. A position here includes both pawns, both remaining wall counts, the wall locations, the side to play and the time budget. A left–right reflection also works.

The solver can go a step further. A proof may require some walls, forbid others, tolerate some changes of pawn position and still have time or walls to spare. A single such proof can settle several *different* boards. Finding applicable proofs quickly is the challenge.

## An example with five walls each on 7×7

I collected 2,239 distinct positions after eleven moves. P1 has placed three walls and P2 has spent no walls. Each question asks whether P2 can force a win with 25 more P2 moves, by ply 60. These are selected tests from an opening plan. They do not exhaust all legal third-wall positions.

| Pass | Unresolved on entry | Visit budget per question | P2 wins proved | Visits |
|---|---:|---:|---:|---:|
| First | 2,239 | 58,000 | 2,139 | 10,300,393 |
| Second | 100 | 1,250,000 | 92 | 25,478,723 |
| Third | 8 | 8,800,000 | 7 | 35,044,829 |

For the only remaining case I reversed the question and proved that P1 can prevent a P2 win through that deadline. The line was **d2 d6 d3 d5 c1h d4 d5 d3 d2v d2 a1h**. The [independent checker](results/verify-7-7-5-60.trapped.log) accepted 491,175 claims and covered [all 64 P2 choices](results/coverage-7-7-5-60.trapped.log).

This is useful because a solver trying to prove a P2 win by turn 60 could spend a long time in a branch where that goal is impossible. It can change one of P2's earlier decisions. The eventual winner in the exceptional position remains undetermined.

The [complete table](third-wall.csv) gives a sufficient bound and, where available, a certified move. Each positive row is an upper bound. An empty move field can occur when the certificate gives a route or a set of responses without a single certified opening action. A turn is one player's action.

## Sharing work and testing the cost

The ordinary search stores complete positions and proofs for groups of positions. Previously, splitting a long search into several unrelated prefixes meant starting over with a cold cache. The new `--positions` mode works through a whole list while retaining both caches, move suggestions and live proof references. It gives each question its own visit budget. The input file cannot supply an answer.

* With `--scatter`, every new proof is compared with the unanswered questions for the same winning pawn square and side to move. A match can spare a later search, even if it is found far down another branch.
* With `--prime N`, groups of N or more similar questions get a preliminary search using only their common walls and the actual remaining stocks. A stored proof is reused only when all its conditions hold on the real board. For unresolved questions the solver can introduce a frequently troublesome wall and split the group again.
* The verifier has its own `--lookup` mode. It replays every requested history, checks the legality of all the intermediate states, and checks every claim. Only then can that claim count toward the list. An independent list has no root and deliberately ends with exit status 3, even if every question is covered. This prevents a list of selected subgames from being mistaken for a proof about the start position.

The [small comparison](results/test-positions.log) took 43,868 visits in 48 separate runs and 10,828 in shared runs. The combined saving was 75.3%. Both targets were tested.

In the 2,239-question first pass, retaining the caches took 10,300,393 visits. Adding the live index skipped 1,094 initial searches but saved only 36,836 visits, about 0.36%. Grouping at N = 12 took 10,790,405 visits and proved one additional position. Many of the skipped searches were already cheap. These measurements do not estimate the cost of the full game.

## Reproducing the results

From the source directory on the original platform, run the following commands.

```sh
make build/seven/streamwide build/verify
make test-positions
python3 third_wall.py --rebuild --csv checked.csv
cmp checked.csv third-wall.csv
```

The last search command feeds each binary proof into a separate checker while hashing it. It compares all four digests, the checker verdicts, the sequence of matched questions and the opening coverage for the negative case. It uses a starting file of move suggestions, then adds suggestions discovered in each pass. All suggestions must still be proved. Without `--rebuild`, the script validates the saved receipts and replays the histories only.

The [implementation](questions.hpp) accepts the same QL1 text format as [the verifier](METHODS.md#short-counter-races-and-multiple-proof-requests). The [tests](test_positions.py) include malformed lists, truncated tapes, mixed depths and both signs. The basic ideas of caching, proof reuse and iterative budgets are established search methods. The common-wall probes, live matching of partial board proofs and the concrete results above are the implementation and measurements from this project.

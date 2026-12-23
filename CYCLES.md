# Shortening deadline proofs with repetitions

In a race to finish within a fixed number of moves, walking around a loop can only spend time. This is a familiar game search observation. Using it in a reusable proof takes extra care. An earlier position might still be waiting for its own answer. A program that immediately saves “cannot win” whenever it sees a repetition could later use its own guess as evidence.

The search had already used this shortcut while looking for wins. Its old format could only save the opposite result, a defense, when the shortcut was off. The new bounded checker lets the solver keep the shortcut during a defense. The [unlimited version](INDEFINITE.md) has a stronger conclusion and stricter rules.

## What the checker proves

A negative claim with label −d rules out a forced win in the next d turns of the named player. Write H = 2d − u, where u is one when that player moves next and zero otherwise. H counts individual moves by either player. A record with outstanding assumptions is conditional. For every integer h between zero and H, the conclusion holds through h moves provided the listed assumptions hold through h moves.

A repeated state introduces an assumption. Its layout, both pawns and turn must be exact, and its stock bounds must be explicit. The bounds permit the defender to have extra walls or the attacker to have fewer. A repetition itself contributes no move. Every ordinary proof step is checked, and the checker carries forward every assumption of every cited premise.

An ordinary move reduces the necessary horizon from h to h − 1. The check on the child's deadline gives at least that much time. When the current record covers one of its assumptions, the checker can discharge that assumption by induction.

1. With zero moves left, the attacker has no win from this nonterminal position.
2. Suppose the claim holds through h − 1 moves. Then the repeated state is already safe for h − 1 moves. Every other assumption made through h also holds through h − 1.
3. The checked game step therefore proves the conclusion through h moves.

A reflection consumes no turn and cannot discharge a dependency. A result can only answer a lookup, a coverage request or the main question once it has no outstanding assumptions. Merging duplicate assumptions uses implication in the direction that keeps the stronger requirement. The checker performs these checks independently of how the solver recognized a loop.

## Format and tests

QP13 uses the QP12 record layout, with the actual requested deadline in the header. The −120 label on a repeated state is conditional. Other finite labels are allowed. A successful result says `NO_WIN_WITHIN_BOUND`. It never implies a draw on its own.

```sh
make test-cycles
make build/streamwide build/verify
python3 cycle_benchmark.py
```

[Tests](results/test-cycles.log) compare 792 requests against nine complete small game graphs. They include requests one turn short of a forced win, at the exact win time, and beyond it. They also check that the verifier rejects circular assertions, altered horizons and truncations, and that partial lookups cannot report open assumptions.

## Measurement

For each of two [drawn positions](DRAW7.md), ask whether **each** player can force a win within their next 36 turns. Both programs use the same move suggestions, cache settings and checker. The [replay](results/cycle-benchmark.log) includes the checking time. CPU time varies by machine.

| Four searches combined | Ordinary | Repetition checks |
|---|---:|---:|
| Positions visited, counting repeats | 7,771,289 | 4,046,376 |
| Proof records | 3,150,462 | 1,490,025 |
| CPU seconds including checking | 16.35 | 9.05 |

That saves 47.93% of the visits and 52.70% of the records. Draws are particularly favorable to this optimization. The results above do not give a speed estimate for a complete opening search.

## Testing outside the drawn positions

The eleven left-right representatives of [P1 wins after the rush](RUSH.md) give a second comparison. The question this time was whether P1 can prevent a forced P2 win through turn 60. Each search had the same cap of 4,925,000 visits per position. Both methods proved nine defenses and ran out of budget on the same two positions. A separate affirmative proof of each P1 win is available even for those two.

| Eleven searches combined | Ordinary | Repetition checks |
|---|---:|---:|
| Positions visited, counting repeats | 37,089,133 | 32,891,114 |
| Proof records | 12,648,045 | 10,573,514 |

This is 11.32% fewer visits. Reproduce the [comparison](results/rush-cycles.log) in the main workspace with

```sh
make build/seven/cyclic build/seven/streamwide build/verify
python3 replay_set.py --verify build/verify recipes/rush-cycle recipes/rush-usual
```

# One position, several move orders

This is a way of organizing a search on **7×7 with five walls each**. It is still a partial search. The tables count replies covered by the proof checker and positions left to solve under a proposed P2 strategy. They do not establish the winner from the initial position.

## Why exchanging moves can help

Compare **a3v d6 a6h** and **a6h d6 a3v**. Both lines are legal. Even though the first move is different, they leave both pawns on the same squares and exactly the same two walls on the board. P1 has three walls left, P2 has five, and P2 has the same number of turns left to reach the goal. A verified winning continuation after either move order applies after the other. The same argument works if the whole position is reflected from left to right, with every later move reflected too.

This idea of merging transpositions is standard in game solving. The implementation here also matches the branches of different ongoing proof searches. A checked reply can settle part of a different opening before the solver has finished either search.

Swapping moves blindly is unsafe. For example, **a3v d6 c6h** is legal. The reverse order **c6h d6 a3v** is illegal because the wall at c6h blocks d6. Replacing a pawn with a different pawn at the same spot or leaving a different player to move would cause a similar problem. The comparison uses the full state, including each player's identity, remaining walls, and turn. The two histories must also have the same deadline, or a stronger guarantee must already be available.

## Initial position

Consider this particular P2 plan. In response to the first move, play **d6** if legal. Use **e7** against c6h and **c7** against d6h. Then give P1 every legal choice. P2 is free to adapt to what happened from then on.

At the [first count](results/initial-order.log), 38 of the 75 first moves had checked winning replies by ply 60. The two successive P1 turns gave 5,358 legal sequences under this plan. There were 1,428 distinct resulting positions after matching identical boards and their reflections. Of those, 1,068 already had a guarantee.

| P1 walls spent on the first two turns | Legal sequences | Already checked directly | Extra matches | Distinct remaining positions |
|---:|---:|---:|---:|---:|
| 0 | 10 | 0 | 0 | 4 |
| 1 | 428 | 114 | 108 | 54 |
| 2 | 4,920 | 2,600 | 1,204 | 302 |

The [first work list](first-order.csv) groups the outstanding positions by prefix. One entry can account for several histories. The four remaining positions with no walls played had P2 at d6 and P1 at **b1, c2, d1 or d3**, up to reflection. They can still be expensive because both players have their entire supply of walls.

## Four moves in

The same calculation applies with **d2 d6 d3 d5** fixed and a deadline of ply 54. Keep the P2 reply from each checked branch. Where an answer is still missing, provisionally try d4. On this part of the board the pawns can touch and jump. There were 5,504 legal sequences and 1,570 distinct positions. At that count, 376 still needed work. Failure of a proposed response could require choosing a different P2 move and recalculating the affected continuations.

## Rechecking

`seven_progress.py` reads each verifier transcript. `seven_order.py` applies the rules using coordinates and sets of cut edges. With `--audit` it compares every next action with the separate graph replay in `replay.py`. The two enumerations agreed at the first count. As the searches advance, the following commands recalculate the remaining work from the latest available transcripts.

```sh
python3 seven_progress.py --csv seven-progress.csv
python3 seven_order.py --audit --queue remaining.csv
```

A checked branch is usable on its own. An incomplete tape has no root proof. Even if a batch times out, each earlier claim reported by the checker was verified before it was printed. The queues and transcripts are useful for splitting and tracking work. Independent verification of a new overall result still requires a proof or a complete set of independently checked component proofs.

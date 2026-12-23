# A race with walls still in play

A useful way to prove a win is to remove the opposing pawn temporarily, solve a smaller problem with just the runner and the walls, then check whether the other pawn can interfere. This gives a sufficient test under ordinary Quoridor rules. It can certify positions where the opponent still has several walls to play. The runner needs no walls.

## A reachable example on 9×9

Each side starts with ten walls. Play the following moves in order.

~~~text
 1. a1h  f9
 2. h1h  e9
 3. e2   d9
 4. e3   d8
 5. e4   d7
 6. e5   d6
 7. e6   d5
 8. a2h  h2h
 9. a3h  h3h
10. a4h  h4h
11. a5h  h5h
12. a6h  h6h
13. b1v  g1v
14. b3v  g3v
15. b5v  g5v
~~~

P1 is at e6 with no stock. P2 is at d5 with two walls. P1 needs only three steps on the current board. With optimal opposition **P1 wins in exactly six more P1 turns**.

Here is a short winning strategy. Begin with e7. On each P1 turn take a step that minimizes the remaining distance to rank 9. On ties prefer the higher rank, then the lower file letter. [The Python replay](obstacles.py) checks this strategy against all 9,623 legal P2 replies across 491 distinct P2 decisions. No jumps occur. One longest line is e7 d7h f7 f7h g7 d4 h7 d3 h8 d2 h9.

The [six-turn winning strategy](certificates/9-9-10-41.obstacles.qb.zst) and the [defense against a five-turn win](certificates/9-9-10-39.obstacles.qb.zst) have a separate machine check with 51 and 16 proof claims. Both depend on that specific 30-ply history. The [line](results/9-9-10.obstacles.moves) illustrates the resulting play. The standard opening remains open.

## Removing the other pawn

Call the runner R and the opponent O. Let b be O's remaining stock. Let s be 1 if O moves first and 0 otherwise. In the initial open-edge graph for the position, ignoring occupancy, define

* o as O's distance to **O's** goal,
* e as O's distance to **R's** goal,
* a(z) as the distance from O's initial square to z,
* k(z) as z's distance to R's goal.

Distances can be infinite. A legal position has finite o. Later walls can only delete edges.

In the reduced game, R can take ordinary one-edge steps. O can wait or spend one wall that fits and preserves R's path to goal. O has no pawn, so it need not preserve its own route. Count the number of R steps minus the number of O walls spent. Call the minimum worst-case final count T. An endless walk costs infinity. R can force a finite cost by following a shortest path until a wall changes it, then choosing a new one. Between consecutive walls R takes at most the number of squares on the board.

**Simple test.** If o ≥ T + s and e > T + s, R wins in at most T + b of R's turns.

**Proof.** Have R use the reduced-game strategy, treating each O pawn move as a wait. Until the first interaction, these are legal choices for O in the reduced game. After j steps and w opposing wall placements at z,

    j − w + k(z) ≤ T.

Indeed O could just wait from there on. Even the shortest remaining walk on the original board needs k(z) steps. Consequently a(z) ≥ e − k(z) > j − w + s. Just before O acts after R's jth step, O has taken at most j − w + s − 1 pawn moves. This includes j = 0 if O starts. O cannot be on z or even adjacent. Thus R's next intended square cannot already have been occupied when R entered, and O cannot jump over R in reply. This rules out a first interaction by induction. At the final step O has taken at most T + s − 1 pawn moves and so could not have finished. The number of R turns is at most T + b.

## A stronger test with a deadline at each square

Instead of excluding every potential interaction by a single test at the start, charge for each square actually used on a route. At nonterminal z give the route the additional lower bound

    j − w + max(0, o + 1 − a(z)).

Include the initial square if it is O's turn. At a terminal z use

    j − w + max(0, o − a(z)).

Minimize the worst of all the charged values, including the final count. Let the resulting cost be C. Once a step reaches a goal, there is no O turn there.

**Deadline test.** If C + s ≤ o, R wins in at most C + b turns.

At a nonterminal R arrival the test implies a(z) ≥ j − w + s + 1. Just as before, O cannot already be there and cannot be adjacent for a jump. At a terminal arrival a(z) ≥ j − w + s, enough to exclude occupation. The remaining distance argument excluding an earlier O win is unchanged. This test includes the simple case because a(z) + k(z) ≥ e. In the example above o = e = 4 and T = C = 4. Only the deadline test applies.

## Solving the reduced game

Let U(x) denote the value when R must step at x. Let V(x) denote the value when O can block. Values below are measured relative to the steps and walls used to reach x. Use one pair of arrays for each layout and remaining O stock. The initial distances in the deadline test stay fixed. Write L(x) for the applicable nonnegative charge inside the maximum above. Set L to zero everywhere for the simple test.

On a goal use U(x) = V(x) = L(x). On a nonterminal square the recurrences are

    U(x) = 1 + min V(y) over open neighboring squares y
    V(x) = max(L(x), U(x), max over legal walls i of [Uᵢ(x) − 1]).

The subscript i denotes a board with i added and the remaining stock reduced by one. The maximum over walls is omitted when none are available. The subtraction is what accounts for O losing a pawn move whenever it plays a wall.

Work upward from zero remaining walls. With all child boards known, define the release value at x as the maximum of L(x) and the wall terms. For each integer cost in increasing order, add goals with that charge and allow a step to any already reached V square of cost at most one less. A reached U square also becomes a V square when the release value permits. Because a step requires a strictly smaller cost, this finds exactly the attainable costs even in a graph containing cycles.

The [implementation](obstacles.hpp) works on all possible R squares at once. The [audit](auditobstacles.cpp) compares this recurrence with a separate relaxation and checks both tests against complete play with two real pawns. Across 144 sample layouts on 6×6 through 9×9 there are 741,356 legal pawn pairs and turns. The simple test identifies 68,245 wins and the deadline test 115,506. All meet the claimed bound in full minimax. Dropping the contact conditions and using only o ≥ T + s gives **7,705 incorrect claims** about the winner or the time.

Run `make test-obstacles` to reproduce [the test and the example](results/test-obstacles.log). The samples include endgames with all legal nonterminal pawn pairs, including some positions that may never arise in actual play from the opening. The theorem and the example are independent of sampling.

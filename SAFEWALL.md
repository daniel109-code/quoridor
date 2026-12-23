# A spare wall can always be played

On **9×9**, with at most **20** walls already down, there is a new wall placement that preserves *all the connected components of the board*. Every pair of squares joined by a path before placement still has some path afterwards. Individual paths may be cut and distances may increase. This statement even covers layouts with isolated regions.

As a result, with p walls down, **at least 21 − p different wall placements** are available under the ordinary path rule. In fact one can choose 21 − p such walls together, preserving connectivity when all are added. Every subset works too. These are geometric options. Players still have to spend one of their own walls to use an option.

This makes it possible to spend a turn without moving a pawn. It also simplifies a particular delaying strategy at the end of this note. It does not determine the winner from the opening.

## A graph on the wall junctions

Draw the graph of the 81 squares with an edge between each neighboring pair. Its planar dual has 64 interior vertices arranged in an 8×8 grid, one for each possible wall center, and one outside vertex O. All points on the outside rim are treated as O. Two distinct edges can therefore join the same corner vertex to O.

Draw only the dual edges corresponding to the blocked edges of the board. Every placed wall draws two consecutive collinear edges with an interior vertex as their common center. Count isolated vertices as components too.

A new wall is safe whenever its center is unused **as a center** and the three vertices of its segment belong to three distinct components of this drawing. There is no overlap, since the endpoints of any existing edge already belong to the same component. There is no crossing at a center. Both new edges join previously distinct components, so they create no cycle. Equivalently, neither deletion disconnects two previously connected squares in the board graph. To see the last fact directly, if deleting edges separates a set of squares, trace its boundary in the dual. At every vertex the cut has even degree, so every edge of the cut lies on a cycle. A new disconnection would require such a cycle through at least one of the newly drawn edges.

## Counting isolated vertices

Suppose no such safe placement is available. Let h count isolated interior vertices, called holes below. Let c count the other components apart from the one containing O. There are 1 + h + c components in all. Since every wall adds two edges,

    h + c ≥ 64 − 2p.

Two holes cannot be neighbors. Otherwise put the center at one of them with the segment running to the other. The third vertex is in neither isolated component. In the same way, at any interior vertex that is already touched by a wall, there can be at most two neighboring holes. If there are three, two of them are opposite each other. A center already in use touches two non-holes along its existing segment. A center still available could connect the opposite holes safely.

There is also a planarity constraint. The four neighbors of each hole must all belong to **the same component**. The two opposite pairs are each connected, since either disconnected pair would give a safe placement centered at the hole. Join north to south by a simple path in the drawing and close it through the hole. The east and west neighbors lie on opposite sides, so their connecting path must meet this first path. The paths in the drawing cannot use the isolated hole. This argument uses the dual drawn on the sphere, with O a single vertex. If any two neighbors already coincide at O, the opposite-pair condition gives the same conclusion directly.

Count the four neighbor incidences from every hole. At most 16 of these go to O. Along each of the four sides at most four of its eight positions are holes. A corner is correctly counted on both its sides. Each of the 64 − h remaining vertices can receive at most two incidences.

Each of the c interior components costs **at least six** of those possible incidences. To prove this, let C be one such component. It contains at least one entire wall and so has at least three vertices. A hole touching C lies strictly inside the smallest axis-aligned rectangle around C, since all four of its neighbors belong to C. If C lies on a single line, no such hole exists, a loss of at least six incidences. Otherwise, each of its four extreme sides loses at least two.

* A vertex on an extreme side can only have a hole on its inward side. Thus each extreme vertex loses at least one incidence. A corner extremum loses both and can be counted on both sides.
* If just one vertex attains a given extreme, it must be connected inward to the rest of C. It has no adjacent hole and loses both incidences. It cannot also be an extremum on an adjoining side, since then it would have no neighbor in C.

This proves a loss of at least eight for any component that does not lie on a line. Summing gives

    4h ≤ 16 + 2(64 − h) − 6c,
    h + c ≤ 24.

Together the inequalities already rule out saturation at 19 or fewer walls.

## The equality case at 20 walls

For p = 20 every inequality must be exact. Each interior component counted by c consists of one straight wall of three vertices with no adjacent holes. Each interior vertex in the component of O has exactly two adjacent holes. Thus every non-hole has either zero or two neighboring holes. A vertex with zero belongs to a three-vertex component, so it must have a neighbor with zero as well.

Every side has exactly four holes. They must alternate with non-holes. Otherwise the only possibility is one double gap between successive holes. The two non-holes in that gap already touch one hole each on their side. To reach two each they would need two adjacent holes immediately inward, which is impossible.

Rotate the diagram so the top left vertex is a hole. Both the top and left edges alternate from there. Number the rows and columns starting at 1. The vertices at (2,1) and (1,2) already touch two holes each, so (2,2) is a non-hole. All four of its neighbors are non-holes, each touching a hole in the top row or left column. Thus (2,2) has zero neighboring holes and no neighbor with zero. This contradicts the preceding paragraph.

We can consequently add safe walls until the total is **at least 21**. No assertion about the sharpness of 21 is required. The placements can also be found constructively by checking at most 128 slots and merging connected components after each addition.

## Application to a pawn race

Suppose A has ordinary distance D to its goal, treating the other pawn as transparent. B is still on its home row, which is A's goal, and has at least one wall. **B can make A take at least D more A turns to win**, regardless of whose turn comes next.

The [general jump bound](METHODS.md#why-jumps-save-at-most-one-turn-against-a-delaying-reply) allows at most one turn of savings against a suitable defense. Thus if A spends a wall or takes any step that does not decrease distance by one, the lost turn already pays for that potential saving. An immediate jump over B cannot save a turn, since to jump over a pawn on the goal row A would already have an ordinary route of length one.

If A moves first, consider its first ordinary advancing step. In the case where that step has not finished, it is now B's turn. When the pawns have the same square color on B's turn, B places one safe wall and stays put. When their colors differ, B makes an ordinary step. If the remaining ordinary distance is at least two, A cannot then occupy a neighbor of B, and B has a step because it has a path to its own goal. With distance one there is nothing to prove. Either way, both pawns have the same color on A's turn.

Now B can use the [checkerboard defense](METHODS.md#a-checkerboard-bound-away-from-the-home-row) to keep A from saving a turn. In the case where B has just stepped, B still has the edge back to its home row. A cannot occupy the end on B's home row without finishing. In the case where B stayed there, A could only deprive B of all ordinary steps by moving next to that row. From there A has already used up its time for a finish faster than D. After that first B step the usual checkerboard argument applies. The wall used to set up the colors, when needed, can only increase A's ordinary distance.

The stock count matters in this application. In standard play B's spare implies at most 19 other walls on the board, so even the first part of the counting proof suffices.


## Using a spare during a defense

A [defensive proof](METHODS.md#postponing-the-location-of-an-attack-wall) can represent a layout as a visible set V together with at most h other, unspecified walls. The two players see the full board. Only the proof postpones deciding which of these other walls matter.

Suppose B plans to put a wall at i and has a proof covering the next turn with visible set V ∪ {i}, up to h other walls and one fewer B wall. A common exception is that the opponent has already put an unspecified wall at i. Placing two walls in the same slot is forbidden. Nevertheless the same continuation suffices.

* Expose the wall at i. This leaves at most h − 1 unspecified walls.
* B still has a wall to spend. In a game starting with at most ten each, at most 19 walls are on the board. Choose a safe spare by the counting argument above and place it.
* Treat the spare as unspecified in the proof. The physical board now has exactly the required visible set plus at most h unspecified walls. The player to move, both inventories and both pawn positions match the continuation.

The spare may obstruct some planned move later. This argument requires a continuation that already handles **every** legal set of up to h unspecified walls. It says nothing about a particular fixed path surviving the spare. It also leaves all crossings and partial overlaps with i to be resolved separately.

## Checking the geometric argument

The [test program](safewall.cpp) builds both graphs from scratch. For each non-overlapping candidate it compares the dual test with a direct connectivity test after deleting the two affected edges. The [test log](results/safewall.log) covers all 3,690,331 geometrically compatible layouts on six small boards and 10,000 sampled layouts on 9×9. The 9×9 test also adds walls up to 21, checking that the final component of every square is identical to its original component.

For a rectangle with u by v interior junctions, the count gives a useful check. Put B = 2⌈u/2⌉ + 2⌈v/2⌉ for the rim term. Then h + c ≤ (2uv + B)/6. Combining with h + c ≥ uv − 2p gives p ≥ (4uv − B)/12 at saturation. When both u and v are even and at least four, equality is excluded by the same corner argument.

There is a limit to the 9×9 extension. Here are 23 non-overlapping walls for which every further placement disconnects some pair of squares.

~~~text
a1h f1h c2h a3h e3h g3h c4h b6h d6h h6h c8h h8h
c1v f2v d3v h3v f4v c5v a6v e6v g6v c7v f8v
~~~

This layout is beyond the combined stock in the standard game. It gives an upper limit of 23 for the best uniform extension guarantee. Ordinary wall legality only tests the two routes to goal, a weaker condition than preserving all components.

~~~sh
make test-safewall
~~~

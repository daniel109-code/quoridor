#!/usr/bin/env python3
"""Check the finite counts in HORIZON.md. No search tables are needed."""
from functools import lru_cache
from itertools import product


def gates():
    """Enumerate all ways to cover pairs of files on a single goal seam."""
    placements = set()
    for mask in range(1 << 8):
        if mask & (mask << 1):
            continue
        free = 511 & ~(mask | (mask << 1))
        count = bin(mask).count('1')
        remaining = bin(free).count('1')
        assert 1 <= remaining <= 9 and remaining == 9-2*count
        # A horizontal seam wall spans exactly two adjacent files.
        if remaining == 3:
            if free & 1 and free & 256:
                # A corner whose only adjacent file has been covered.
                assert not free & 2 or not free & 128
            else:
                assert not free & 3 or not free & (3 << 7)
        if remaining == 1:
            assert free & 0b101010101
        placements.add((count, remaining))
    assert len(placements) == 5
    return sorted(placements)


def pairs(u, v):
    return (72-u)*(72-v) - (63-u-v)


def count_empty():
    # The first board is symmetric under reversal of the file coordinate.
    def flip(p):
        return 9*(p//9) + 8 - p%9
    plain = {(x,y) for x in range(63) for y in range(18,81) if x != y}
    folded = {min((x,y),(flip(x),flip(y))) for x,y in plain}
    assert len(plain) == pairs(9,9) == 3924
    assert len(folded) == 1984
    # Exchange the goals and pawns together. Doing it twice is the identity.
    def swap(x,y):
        return 9*(8-y//9)+y%9,9*(8-x//9)+x%9
    images={min((a,b),(flip(a),flip(b))) for a,b in (swap(x,y) for x,y in folded)}
    assert images==folded
    return len(folded)


def coarse():
    maximum = pairs(1,1)
    # When each player has just one open exit edge, the winner has
    # eight private home-row squares. Count all the other pairs.
    middle = maximum - 8*71
    assert (maximum, middle) == (4980, 4412)
    assert middle+2*8*2 <= 4840
    caps = []
    layouts = list(product(gates(), repeat=2))
    for phase in range(21):
        # Omit (1,1), which is bounded separately in the proof.
        cap = max(pairs(u,v) for (a,u),(b,v) in layouts
                  if a+b <= phase and (u,v) != (1,1))
        if phase >= 8:
            cap = max(cap, middle+32)
        caps.append(cap)
    caps[0] = count_empty()
    assert caps == [1984,4048,4176,4304,4436,4568,4704] + [4840]*14
    extra = maximum-caps[8]
    print('Phase capacities', caps)
    print('Single transition allowance', extra)
    worst = 0
    for a in range(11):
        # Pair the last, third-last, fifth-last, ... winning wall with
        # its next phase. Their 0-based phase indices are at least j.
        deduction = sum(caps[j]-1 for j in range(a-1,-1,-2))
        high = 0
        for b in range(11):
            n = a+b+1
            ceiling = 2*(sum(caps[:n])-deduction+extra) + 4*n
            high = max(high, ceiling)
            worst = max(worst, ceiling)
        print(f'{a:2d} winner walls   maximum {high:6d} plies')
    assert worst == 147134

    print(f'Preliminary ceiling {worst:,} plies.')


def group(first, last):
    """Bound one turn type, or the two disjoint turn types in a pair."""
    u, v = last
    x, y = 72-u, 72-v
    capacity = pairs(u,v)
    if first[0] == u == 1:
        near = 2*(y-8)
        m = 45-8
        k = 36-8
        assert y-1+2*m >= near and y-1+m+k >= near
        assert near-(y-8) <= 63
        assert near-(y-1+m) <= 19
        capacity -= near
    if first[1] == v == 1:
        capacity -= 8*(y-4)
    if first[1] == v == 3:
        assert 2*(y-4) >= x-3
        assert x-3 <= 68
        capacity -= x-3
    return capacity


def predecessors(u, v):
    yield u, v
    if u < 9:
        yield u+2, v
    if v < 9:
        yield u, v+2



def late_states(a,b,c,d,opposite):
    """Count how many of two assignments times two turns can be slow.

    a,b give distances to W's and L's goals on the first square,
    c,d on the second. First contact gives two necessary inequalities.
    """
    possible = 0
    for A,B,C,D in ((a,b,c,d),(c,d,a,b)):
        for t in (0,1): # 0 for W's move, 1 for L's
            if A+t <= D:
                r,o,e,s = A,D,C,t
            else:
                r,o,e,s = D,A,B,1-t
            improvement = int(opposite != s)
            possible += e <= r+s-improvement and o <= r+s+2-improvement
    return possible


def contact():
    # Comparisons of distance differences with constants from -3 to 3
    # suffice. Gaps larger than four can be replaced by four.
    seen = 0
    for a,b,c,d in product(range(1,14),repeat=4):
        for opposite in (0,1):
            n = late_states(a,b,c,d,opposite)
            assert n <= 4-opposite-max(abs(a-c)>=2,abs(b-d)>=2)
            seen += 1
    print('First-contact distance cases',seen)


def last():
    """Bound what remains of phase 20 after deleting the final 120 plies."""
    best = narrow = home = 0
    # X,Y count legal nonterminal squares with a route of length at
    # least five. If v=1 remove the eight exceptional home squares.
    for single in (0,1):
        for x in range(69-8*single):
            for y in range(67+2*single):
                t = max(0,x+y-81+8*single)
                # The two color classes each have size at most 32.
                opposite = 32*max(0,t-32)
                length = 2*(x*y-t) - opposite + 32*single
                best = max(best,length)
                if single:home = max(home,length)
                if min(x,y)<=64:
                    narrow = max(narrow,length)
                else:
                    assert not single and t>=49
    mid = 4*72 - 120
    assert (best,narrow) == (8198,7994)
    assert narrow+mid <= best
    assert home+mid==7514
    # If some distance exceeds 30, at least eight distinct distances
    # occur in both square domains on a path witnessing that distance.
    assert 31-4-(81-65) >= 8
    assert (49-8)*(8-3) >= mid
    print('Last phase regular cost at most',best,'including small-domain case',narrow+mid,'and v=1 cap',home+mid)
    return best


@lru_cache(None)
def options(p,q,u,v):
    """Pareto frontier of (full cost, cost omitting the final phase).

    For each possible history, the cost is the cheapest grouping into
    singletons and adjacent pairs across a winning wall. For a worst case
    we may discard points dominated in both coordinates.
    """
    if p+q == 0:
        assert (u,v)==(9,9)
        return ((1984,0),)
    rows = set()
    single = 2*group((u,v),(u,v))
    if p+q == 20:
        single = min(single,7514 if v==1 else 8198)
    for i,j in predecessors(u,v):
        if i+j < 18-2*(p+q-1):
            continue
        if p:
            double = 2*group((i,j),(u,v))+2
            for full,less in options(p-1,q,i,j):
                rows.add((min(full+single,less+double),full))
        if q:
            for full,_ in options(p,q-1,i,j):
                rows.add((full+single,full))
    assert rows
    frontier=[]
    for a,b in sorted(rows,reverse=True):
        if not frontier or b>frontier[-1][1]:
            frontier.append((a,b))
    return tuple(frontier)


def main():
    coarse()
    contact()
    assert last()==8198
    counts=[u for _,u in gates()]
    for u,v in product(counts,repeat=2):
        for i,j in predecessors(u,v):
            # An empty second regular phase can always be omitted.
            assert group((i,j),(i,j)) <= group((i,j),(u,v))
    worst = max((options(p,q,u,v)[0][0],p,q,u,v)
                for p,q in product(range(11),repeat=2)
                for u,v in product(counts,repeat=2)
                if u+v >= 18-2*(p+q))
    base, p, q, u, v = worst
    print(f'Maximum regular cost {base:,} with p={p}, q={q}, u={u}, v={v}.')
    allowance = 2*(63+19+68)
    discarded = 5*21+120
    ceiling = base+allowance+discarded
    assert (base,ceiling)==(139368,139893)
    print(f'Extra cost at most {allowance} for three changes and {discarded} for removed plies.')
    print(f'Every forced win from the standard opening takes at most {ceiling:,} plies.')


if __name__ == '__main__':
    main()

"""Small full-graph solver independent of C++ layout ordering and recurrence."""
import collections
import functools
import heapq
import itertools
from pathlib import Path
import subprocess
import sys

def solve(w, h, k1, k2, replies=0, lead_player=0, lead=0, forbid_first=0):
    """Enumerate the whole reachable game from the specified initial stocks."""
    squares = list(itertools.product(range(w), range(h)))
    ds = [(0, 1), (0, -1), (-1, 0), (1, 0)]
    def plus(p, delta):
        return p[0]+delta[0], p[1]+delta[1]
    def label(p):
        return chr(97+p[0])+str(p[1]+1)
    def edge(p, d):
        return frozenset([p, plus(p, d)])
    walls = {}
    for i, j in itertools.product(range(w-1), range(h-1)):
        p = i, j
        walls[label(p)+'h'] = {edge(p,(0,1)),edge((i+1,j),(0,1))}
        walls[label(p)+'v'] = {edge(p,(1,0)),edge((i,j+1),(1,0))}
    @functools.lru_cache(None)
    def layout(fences):
        removed = set().union(*(walls[name] for name in fences))
        available = [name for name, edges in walls.items()
                     if not (removed & edges) and name[:-1] not in {f[:-1] for f in fences}]
        grid = {p: {plus(p,d) for d in ds if plus(p,d) in squares and edge(p,d) not in removed}
                for p in squares}
        reaches = []
        for j in (h-1, 0):
            found = {(i,j) for i in range(w)}
            queue = list(found)
            while queue:
                nxt = grid[queue.pop()]-found
                queue.extend(nxt)
                found |= nxt
            reaches.append(found)
        return available, grid, reaches
    # For restricted games only, the second count is a pair of the
    # number of usable replies and whether one expires this turn.
    assert replies in (0,1,2)
    assert not lead_player or (k1==k2 and not replies and lead_player in (1,2) and 0<=lead<=k1)
    start = ((w//2, 0), (w//2, h-1), k1, (k2,False) if replies else k2, 0, frozenset())
    ids = {start: 0}
    queue = [start]
    edges = []
    pred = [[]]
    first = {}
    goal = []
    for index, state in enumerate(queue):
        a,b,u,v,t,placed = state
        children = {}
        if a[1] == h-1 or b[1] == 0:
            goal.append(index)
        else:
            av, grid, _ = layout(placed)
            p, q = (a,b) if t == 0 else (b,a)
            dest = grid[p]-{q}
            if q in grid[p]:
                z = (2*q[0]-p[0], 2*q[1]-p[1])
                dest |= {z} if z in grid[q] else grid[q]-{p}
            assert dest
            available=v[0] if replies else v
            if replies:
                expire=v[1]
                next_pawn=(available-expire,False)
                next_wall=(available-1,False) if t else (available+1,replies==2)
            else:
                next_pawn=v
                next_wall=v-t
            for z in dest:
                children[label(z)] = (z if not t else a, z if t else b, u,next_pawn,1-t,placed)
            can_play_wall = (available if t else u)>0
            if lead_player == t+1:
                spent = [k1-u, k2-v]
                can_play_wall &= spent[t]+1 <= spent[1-t]+lead
            if not placed and forbid_first==t+1:
                can_play_wall=False
            if can_play_wall:
                for wall in av:
                    new = placed|{wall}
                    r,s = layout(new)[2]
                    if a in r and b in s:
                        children[wall] = a,b,u-(1-t),next_wall,1-t,new
        edges.append(len(children))
        for move, child in children.items():
            if child not in ids:
                ids[child] = len(ids)
                queue.append(child)
                pred.append([])
            pred[ids[child]].append(index)
            if index == 0:
                first[move] = ids[child]
    # W/L from the position of the player to move. A heap ensures shortest wins.
    status = [0]*len(ids)
    dist = [-1]*len(ids)
    pq = []
    for i in goal:
        status[i] = -1
        dist[i] = 0
        heapq.heappush(pq, (0,i))
    while pq:
        depth, i = heapq.heappop(pq)
        for j in pred[i]:
            if status[j]:continue
            edges[j] -= 1
            if status[i] == -1 or edges[j] == 0:
                status[j] = -status[i]
                dist[j] = depth+1
                heapq.heappush(pq, (depth+1,j))
    return queue, edges, first, status, dist, layout

def run(w, h, k):
    queue, edges, first, status, dist, layout = solve(w,h,k,k)
    # Verify both distance arguments against the separately constructed
    # minimax distances, including every arbitrary reachable pawn position.
    @functools.lru_cache(None)
    def distance_map(fences, goals):
        _, grid, _ = layout(fences)
        result={p:0 for p in goals}
        q=collections.deque(goals)
        while q:
            p=q.popleft()
            for v in grid[p]:
                if v not in result:
                    result[v]=result[p]+1
                    q.append(v)
        return result
    basic=home=trapped=saved=0
    aligned=forced=quick=0
    clear=examined=0
    races=spares=0
    rows=[tuple((i,j) for i in range(w)) for j in (h-1,0)]
    for i,(p,q,u,v,t,placed) in enumerate(queue):
        if p[1]==h-1 or q[1]==0:continue
        if not u or not v:
            # RACE.md. Check both players, including draws and positions
            # in which the runner still has unused stock.
            depths=distance_map(placed,rows[0])[p],distance_map(placed,rows[1])[q]
            for runner in (0,1):
                if (u,v)[1-runner]:continue
                r=depths[runner]
                s=int(t!=runner)
                if depths[1-runner]>r+s+2:
                    races+=1
                    spares+=int((u,v)[runner]>0)
                    assert status[i]==1-2*s and 0<dist[i]<=4*r-1+s, ('race lead',queue[i],dist[i])
        if not status[i]:continue
        side=t if status[i]>0 else 1-t
        pawn,defender=(p,q) if not side else (q,p)
        D=distance_map(placed,rows[side])[pawn]
        turns=(dist[i]+1)//2
        assert turns>=D-1, ('jump lower bound',w,h,k,queue[i],turns,D)
        basic+=1
        # A forced early finish in the favorable coloring requires that
        # the very first B turn could leave it without an ordinary move.
        if ((sum(pawn)-sum(defender))%2==0)==(t==side):
            aligned+=1
            g=layout(placed)[1]
            near=g[defender]
            blocked=(len(near)==1 and (pawn in near if t!=side else bool(g[pawn]&near)))
            forced+=blocked
            if turns<D:
                assert blocked,('checkerboard exception',w,h,k,queue[i],turns,D)
                quick+=1
        # Check the alternative shuttle rule. Its cycle edge must
        # stay off all shortest routes before the runner's goal.
        if D>=2:
            examined+=1
            g=layout(placed)[1]
            toward=distance_map(placed,rows[side])
            from_pawn=distance_map(placed,(pawn,))
            def away(z):
                return z!=pawn and (z in rows[side] or
                        from_pawn.get(z,1000)+toward.get(z,1000)>D)
            if (t!=side or pawn not in g[defender] or away(defender)) and any(
                away(z) and any(map(away,g[z])) for z in g[defender]):
                clear+=1
                assert turns>=D,('shuttle',w,h,k,queue[i],turns,D)
        if defender not in rows[side]:continue
        home+=1
        lateral=any(x in rows[side] for x in layout(placed)[1][defender])
        trapped+=not lateral
        if turns<D:
            saved+=1
            assert not lateral and (D&1)==int(t==side) and distance_map(placed,(defender,)).get(pawn)==D, (
                'back-row jump',w,h,k,queue[i],turns,D)
    print(f'Distance bounds checked on {basic} wins, {home} on home row, {trapped} trapped, {saved} win one turn early.',flush=True)
    print(f'Shuttle bound applies to {clear} of {examined} wins with distance at least two.',flush=True)
    print(f'Color bound checked on {aligned} wins, {forced} possible forced jumps, {quick} win one turn early.',flush=True)
    print(f'Race threshold checked on {races} states including {spares} with spare walls.',flush=True)
    expect = {}
    for mv, i in dict(first,root=0).items():
        val = status[i] if mv == 'root' else -status[i]
        expect[mv] = ['D' if not val else 'P1' if val>0 else 'P2',
                      str(-1 if not val else dist[i]+(mv!='root'))]
    args = list(map(str, (w,h,k)))
    for exe in ['build/exact', 'build/threshold']:
        raw = subprocess.check_output([exe,*args,'1'],text=True,stderr=subprocess.DEVNULL)
        result = {mv: data for mv,*data in map(str.split,raw.splitlines()[1:])}
        want = expect if exe.endswith('exact') else {m:d[:1] for m,d in expect.items()}
        assert result==want, (exe,args,result,want)
    if '--deep' in sys.argv and len(queue)<=100000:
        def dump():
            for i,(p,q,u,v,t,placed) in enumerate(queue):
                if not edges[i] and (p[1]==h-1 or q[1]==0):continue
                code = sum(1 << ((ord(name[0])-97)+(int(name[1])-1)*(w-1) + 64*(name[2]=='v')) for name in placed)
                won = status[i] == 1-2*t
                yield f'{p[0]+w*p[1]} {q[0]+w*q[1]} {u} {v} {t} {code%(1<<64)} {code>>64} {((dist[i]+1)//2 if won else 0)}\n'
        data = ''.join(dump())
        for case in ('build/audit','build/auditvec','build/auditwide','build/auditend'):
            out = subprocess.check_output([case,*args],text=True,input=data)
            print(case, out.strip(), flush=True)
    if status[0]:
        target = 1 if status[0]>0 else 2
        steps=(dist[0]+1)//2
        for extra in [[],['--no-pass','--no-fast','--no-lower']]:
            raw = subprocess.check_output(['build/seek',*args,str(target),str(max(1,steps-1)),str(steps),
                                           '--bits','16',*extra],text=True)
            assert f'plies={dist[0]} PROVEN' in raw,(args,expect,raw)
    print(f'{w}x{h}/{k}: {len(queue)} reachable positions, all {len(first)} openings agree,', *expect['root'],flush=True)

def compare():
    for path in sorted(Path('results').glob('*.wdl')):
        txt = path.with_suffix('.txt')
        if txt.exists():
            a = [line.split()[:2] for line in txt.read_text().splitlines()]
            b = [line.split()[:2] for line in path.read_text().splitlines()]
            assert a==b and len(a)>1, (path, a, b)
            print(f'{path.stem}: all {len(a)-2} openings agree,',*a[1])
if __name__=='__main__':
    compare()
    if '--files' not in sys.argv:
        for w,h,n in [(2,3,2),(2,5,3),(3,3,4),(4,3,2),(3,4,2),(3,5,1),(4,4,1),(5,5,1)]:
            for k in range(n+1):run(w,h,k)

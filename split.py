"""Generate and independently verify proofs split at the first universal turn.

Supported starts have W ≥ 3 and H ≥ 4. If the proving side goes first,
use an explicit --opening or the default one-square forward move. Each job covers one reply or a
left/right mirror pair. Unsuccessful or missing jobs prevent acceptance.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

def after_choice(w,h,k,target,opening):
    """Enumerate all legal P2 replies after a specified first move."""
    center=w//2
    squares={(x,y) for y in range(h) for x in range(w)}
    goals=[{q for q in squares if q[1]==y} for y in (h-1,0)]
    initial=[(center,0),(center,h-1)]
    def step(p):
        x,y=p
        rank=h-1-y if target==2 else y
        return chr(97+x)+str(y+1),128+rank*w+x
    def barrier(x,y,o):
        rank=h-2-y if target==2 else y
        name=chr(97+x)+str(y+1)+'hv'[o]
        if o==0:
            blocked={frozenset(((i,y),(i,y+1))) for i in [x,x+1]}
        else:
            blocked={frozenset(((x,j),(x+1,j))) for j in [y,y+1]}
        return (name,64*o+rank*(w-1)+x),(x,y),blocked
    def adjacent(p,blocked):
        x,y=p
        return {q for q in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]
                if q in squares and frozenset((p,q)) not in blocked}
    def legal(p,goal,blocked):
        seen={p}
        todo=[p]
        while todo:
            u=todo.pop()
            if u in goal:return True
            for v in adjacent(u,blocked)-seen:
                todo.append(v)
                seen.add(v)
        return False
    walls=[barrier(x,y,o) for o in range(2) for y in range(h-1) for x in range(w-1)] if k else []
    head=None
    used=None
    closed=set()
    for entry,place,cuts in walls:
        if entry[0]==opening:
            head=entry
            used=place
            closed=cuts
    for p in adjacent(initial[0],set()):
        if step(p)[0]==opening:
            head=step(p)
            initial[0]=p
            break
    if head is None or any(not legal(p,goal,closed) for p,goal in zip(initial,goals)):
        raise ValueError('illegal opening')
    # The pawns are still separated by at least two ranks, so no jump.
    if abs(initial[0][1]-initial[1][1])<2:
        raise ValueError('unsupported contact')
    replies=[step(p) for p in sorted(adjacent(initial[1],closed))]
    for entry,place,cuts in walls:
        if place==used or (closed&cuts):continue
        if all(legal(p,goal,closed|cuts) for p,goal in zip(initial,goals)):
            replies.append(entry)
    return [[head,r] for r in replies]

def branches(w,h,k,target,win,opening=None):
    # For a positive proof P1 acts existentially iff the target is P1.
    # For a negative proof the other player makes the existential choices.
    first_chooses = (target == 1) == win
    if opening is not None:
        if not first_chooses:raise ValueError('the proof must cover all first moves')
        return after_choice(w,h,k,target,opening)
    center = w // 2
    normalize = target == 2
    def pawn(x,y):
        code = 128 + (h-1-y if normalize else y)*w + x
        return chr(97+x)+str(1+y), code
    head = [pawn(center,1)] if first_chooses else []
    home,step = (h-1,-1) if first_chooses else (0,1)
    replies = [pawn(center,home+step),pawn(center-1,home)]
    if not w%2:
        replies.append(pawn(center+1,home))
    # With no walls on the board, every placement is legal. The wall is
    # shorter than the board and both pawns retain paths to their targets.
    if k:
        for i,tag in enumerate(["h","v"]):
            for row in range(h-1):
                for col in range((w-1)//2 if w%2 else w-1):
                    code = i*64 + (h-2-row if normalize else row)*(w-1) + col
                    replies.append((chr(97+col)+str(1+row)+tag,code))
    return [head+[reply] for reply in replies]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("width",type=int)
    parser.add_argument("height",type=int)
    parser.add_argument("stock",type=int)
    parser.add_argument("target",type=int,choices=[1,2])
    parser.add_argument("turns",type=int,help="initial horizon in target turns")
    parser.add_argument("claim",choices=["win","deny"])
    parser.add_argument("--jobs",type=int,default=4)
    parser.add_argument("--bits",type=int,default=20,help="log2 exact table entries per worker")
    parser.add_argument("--slots",type=int,default=32)
    parser.add_argument("--bin",type=Path,default=Path("portable"))
    parser.add_argument("--dir",type=Path,default=Path("branches"))
    parser.add_argument("--part",default="1/1",help="subset i/n, with 1 ≤ i ≤ n")
    parser.add_argument("--check",action="store_true",help="verify saved proofs only")
    parser.add_argument("--limit",type=int,default=0,help="per-job node budget, 0 for no limit")
    parser.add_argument("--narrow",type=int,default=-1,help="restrict defensive choices for denial only")
    parser.add_argument("--wide",action="store_true",help="enable sets of opposing pawn squares")
    parser.add_argument("--bulk",type=int,default=0,help="group wall replies covering at least this many placements")
    parser.add_argument("--bridge",type=int,default=0,help="optimize wall legality witnesses, e.g. 7")
    parser.add_argument("--opening",help="choose this first move and cover all legal replies without symmetry")
    parser.add_argument("--hints",type=Path,help="read existing move suggestions")
    parser.add_argument("--save-hints",action="store_true",help="write suggestions separately for each branch")
    parser.add_argument("--improve",action="store_true",help="use route extensions, stronger pruning and move ordering")
    a=parser.parse_args()
    w,h,k,target,d,win=a.width,a.height,a.stock,a.target,a.turns,a.claim=="win"
    if not (3<=w<=9 and 4<=h<=9 and 0<=k<=15 and 2<=d<=120 and
            1<=a.jobs<=128 and 1<=a.bits<=28 and 0<=a.slots<=16384 and a.limit>=0
            and 0<=a.bulk<=128 and 0<=a.bridge<=15):
        parser.error("unsupported parameters")
    if win and a.narrow>=0:
        parser.error("--narrow applies only to denial queries")
    try:
        index,parts=map(int,a.part.split("/"))
    except ValueError:
        parser.error("malformed part")
    try:
        all_lines=branches(w,h,k,target,win,a.opening)
    except ValueError as exc:
        parser.error(str(exc))
    if not 1<=index<=parts<=len(all_lines):
        parser.error("invalid part index or too many parts")
    lines=all_lines[index-1::parts]
    plies=2*d-2+target
    dest=a.dir/f"{w}-{h}-{k}-P{target}-{plies}-{a.claim}"
    if a.opening:
        dest=dest/("first-"+a.opening)
    dest.mkdir(parents=True,exist_ok=True)
    print(f"{len(lines)} of {len(all_lines)} branches, {a.jobs} worker(s), {dest}",flush=True)
    time0=time.perf_counter()

    def check_file(filename,codes,left):
        with gzip.open(filename,"rb") as src:
            with subprocess.Popen([str(a.bin/"verify")],stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE) as verifier:
                try:
                    shutil.copyfileobj(src,verifier.stdin,length=262144)
                finally:
                    verifier.stdin.close()
                out=verifier.stdout.read().decode().strip()
                if verifier.wait()!=0:
                    raise RuntimeError("checker rejected branch")
        outcome="WIN" if win else "NO_WIN_WITHIN_BOUND"
        labels=",".join(str(code) for code in codes)
        expected=(f"ACCEPT_BRANCH {w}x{h} stock={k} target=P{target} "
                  f"turns_left={left} {outcome} records=")
        m=re.fullmatch(re.escape(expected)+r"(\d+) line="+re.escape(labels),out)
        if not m:
            raise RuntimeError("receipt did not match branch parameters")
        return int(m.group(1))

    def solve(line):
        names,codes=zip(*line)
        left=d-sum(i%2==target-1 for i in range(len(line)))
        tag="-".join(names)
        saved=dest/(tag+".qb.gz")
        if saved.exists() or a.check:
            return check_file(saved,codes,left)
        partial=dest/(tag+".qb.gz.part")
        cmd=[str(a.bin/("streamwide" if a.wide else "stream")),*map(str,[w,h,k,target,left,left]),
             "--bits",str(a.bits),"--slots",str(a.slots),
             "--trim","--shift","--local","--order","--limit",str(a.limit),
             "--sibling","--bulk",str(a.bulk),"--bridge",str(a.bridge),"--proof","-"]
        if win:
            cmd+=["--positive","--loop"]
        elif a.narrow>=0:
            cmd+=["--narrow",str(a.narrow)]
        if a.hints:
            cmd+=["--hints",str(a.hints)]
        if a.save_hints:
            cmd+=["--write-hints",str(dest/(tag+".hints")),"--hint-cost","2500"]
        if a.improve:
            cmd+=["--trim-routes","--bounce","3","--forward-hints","--exclude"]
            if a.wide:cmd+=["--trim-steps"]
            if win:cmd+=["--escape","25000"]
        cmd+=["--line",*names]
        with (dest/(tag+".log")).open("wb") as log:
            with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=log) as solver:
                with gzip.open(partial,"wb",compresslevel=1) as archive:
                    shutil.copyfileobj(solver.stdout,archive,length=262144)
                if solver.wait()!=0:
                    partial.unlink(missing_ok=True)
                    raise RuntimeError(f"unresolved, see {tag}.log")
        count=check_file(partial,codes,left)
        partial.replace(saved)
        return count
    done=records=0
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        tasks={pool.submit(solve,line):line for line in lines}
        for task in as_completed(tasks):
            line=" ".join(move for move,_ in tasks[task])
            try:
                value=task.result()
                records+=value
                done+=1
                print(f"{done}/{len(lines)} accepted {line} ({value:,} records)",flush=True)
            except Exception as e:
                print(f"UNRESOLVED {line} — {e}",file=sys.stderr,flush=True)
    if done<len(lines):
        print(f"INCOMPLETE {done}/{len(lines)} accepted",flush=True)
        return 3
    if parts!=1:
        print(f"PART {a.part} complete. All parts require a joint --check without --part.",flush=True)
        return 0
    outcome="WIN" if win else "NO_WIN_WITHIN_BOUND"
    print(f"ACCEPT_ALL {w}x{h} stock={k} target=P{target} plies={plies} {outcome} "
          f"branches={done} records={records} time={time.perf_counter()-time0:.3f}s")
    return 0
if __name__=="__main__":
    sys.exit(main())

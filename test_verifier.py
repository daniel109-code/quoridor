"""Small independent examples for the QP1–QP8 checkers and their rejection paths."""
import struct
import subprocess
import sys

checkers = sys.argv[1:] or ['build/verify']
accepts = rejects = 0


def test(description, data, error=None):
    global accepts, rejects
    for checker in checkers:
        result = subprocess.run([checker], input=data, capture_output=True)
        if error is None:
            ok = result.returncode == 0 and result.stdout.startswith(b'ACCEPT')
        else:
            ok = result.returncode == 1 and error.encode() in result.stderr
        if not ok:
            raise AssertionError((description, checker, result.returncode, result.stdout, result.stderr))
    if error is None:
        accepts += 1
    else:
        rejects += 1


def node(slot, x, y, turn, bound, wall_cap, off, action=-1, links=(), rivals=0,
         version=7, stock=0, on=0, route=()):
    out = struct.pack('<IBBBbBBh', slot, x, y, turn, bound, stock, wall_cap, action)
    out += on.to_bytes(16, 'little') + off.to_bytes(16, 'little')
    if version in (6, 7):
        out += rivals.to_bytes(11, 'little')
    out += bytes([len(links)])
    for m, ref in links:
        out += struct.pack('<BI', m, ref)
    return out + bytes([len(route), *route])


def finish(root, count):
    return struct.pack('<IIQ', 0, root, count)


def tests():
    # The target needs four steps from the initial square on a 5 by 5 board.
    # A horizontal shuttle on rank five uses the c5-d5 edge.
    shuttle = 1 << (64 + 14)
    for version in (1, 2, 3):
        prefix = f'QP{version} 5 5 0 1 3\n'.encode()
        record = b'2 22 1 -3 0 0 0 0 0 4000 -1 0 0\nend 1\n'
        test('text shuttle', prefix + record)
        test('missing edge', prefix + record.replace(b'4000', b'0'), 'unanswered')
        test('extra text', prefix + record + b'!', 'trailer')
        test('false count', prefix + record.replace(b'end 1', b'end 2'), 'trailer')
    for version in (4, 6):
        header = f'QP{version} 5 5 0 1 3\n'.encode()
        a = node(1, 2, 22, 1, -3, 0, shuttle, version=version)
        trail = finish(1, 1)
        good = header + a + trail
        test('binary shuttle', good)
        test('bad bound', good.replace(b'1 3\n', b'1 4\n'), 'root')
        test('wrong player', good.replace(b'1 3\n', b'2 3\n'), 'root')
        test('extra bytes', good + b'!', 'binary trailer')
        test('truncated', good[:-1], 'truncated')
        test('nonexistent slot', header + a + finish(2, 1), 'binary trailer')
        test('bad count', header + a + finish(1, 0), 'binary trailer')
        b = node(1, 2, 22, 1, -3, 0, shuttle, version=version, links=[(0, 1)])
        test('circular reference', header + b + trail, 'backreference')
        c = node(1, 2, 22, 1, -3, 0, shuttle, version=version, on=shuttle)
        test('inconsistent slot', header + c + trail, 'wall masks')
        d = node(1, 2, 22, 1, -2, 0, 0, version=version)
        test('one-jump bound', header.replace(b'1 3\n', b'1 2\n') + d + trail)
        if version == 6:
            for z, reason in [(22, 'overlapping'), (26, 'out-of-board'), (20, 'terminal opponent')]:
                bad = node(1, 2, 22, 1, -3, 0, shuttle, rivals=1 << z, version=version)
                test('false extra square', header + bad + trail, reason)

    # Same-color pawns at the start of A's turn. A defender
    # without two protected exits must be too far to become trapped.
    def parity(x=2,y=22,us=1,d=3,off=0):
        header=f'QP4 5 5 0 {2-us} {d}\n'.encode()
        return header+node(1,x,y,us,-d,0,off,-100,version=4)+finish(1,1)
    test('separated pawns',parity())
    test('wrong colors',parity(us=0),'color parity')
    test('cannot improve distance',parity(d=4),'color distance')
    test('unprotected close pawn',parity(y=12),'color first step')
    test('one protected exit',parity(y=12,off=0x60),'color first step')
    test('allowed close pawn but wrong root',parity(y=12,off=0x660),'root')
    test('allowed color after two steps',
         b'QP5 5 5 0 1 2 2 135 145\n'+
         node(1,7,17,1,-2,0,0x6600,-100,version=5)+finish(1,1))

    # P1 is on c4, P2 is on e5. P2 moves, then P1 can finish at c5
    # after either pawn reply. A wall across c4-c5 would stop the claim.
    opening = [135, 151, 140, 152, 145]
    for version in (5, 7):
        def branch(k=0, replies=(23,19), action=-1, off=0x6000, line=opening,
                   dst=22, route=(), src=17):
            head = (f'QP{version} 5 5 {k} 1 1 {len(line)} ' + ' '.join(map(str,line)) + '\n').encode()
            a = node(1, src, 23, 1, 1, k, off, 128+dst, version=version, route=route)
            b = node(2, src, 19, 1, 1, k, off, 128+dst, version=version, route=route)
            refs = [(128+z, 1 if z == 23 else 2) for z in replies]
            c = node(3, src, 24, 0, 1, k, off, action, refs, version=version)
            return head + a + b + c + finish(3,3)
        test('all pawn replies', branch())
        test('certified path', branch(route=(17,22)))
        test('missing pawn reply', branch(replies=(23,)), 'unanswered pawn')
        test('missing wall replies', branch(k=1), 'unanswered wall')
        test('invalid common reply', branch(k=1,action=-3-21), 'common step')
        test('invalid opening', branch(line=[134]+opening[1:]), 'opening pawn')
        test('wall without stock', branch(line=[0]+opening[1:]), 'opening wall stock')
        test('blocked chosen step', branch(off=0), 'unjustified pawn')
        test('unavailable diagonal', branch(dst=21), 'unjustified pawn')
        test('route has wrong start', branch(route=(18,22)), 'route endpoints')
        test('route exceeds bound', branch(route=(17,18,23)), 'route too long')
    # With a clear d4-e4 edge B can shuttle to the right of
    # every shortest route from c1 to the top of a 5 by 5 board.
    def refuge(x=2,y=18,d=3,off=(1<<75)|(1<<79),stock=0,sign=-1):
        prefix=b'QP5 5 5 0 1 3 4 129 151 130 146\n'
        return prefix+node(1,x,y,1,sign*d,stock,off,-101,version=5)+finish(1,1)
    test('shuttle outside shortest paths',refuge())
    test('only one possible wall ruled out',refuge(off=1<<75),'unprotected shuttle edge')
    test('shuttle crosses shortest route',refuge(y=17,off=(1<<74)|(1<<78)),'unprotected shuttle edge')
    test('immediate jump',refuge(x=12,y=17,d=1),'immediate jump')
    test('short shuttle distance',refuge(d=4),'shuttle distance')
    test('positive shuttle',refuge(sign=1),'shuttle action')

    # a4 is one step from victory and b4h prevents a4h. Reply to
    # every P2 pawn step with c1v. Only c1v, c1h and c2v need direct
    # responses since those placements would interfere with c1v.
    def common(skip=-1,action=-194,cap=1,incorrect=False):
        head=b'QP7 5 5 2 1 3 11 129 151 128 152 133 151 138 152 143 0 13\n'
        on=1|(1<<13)
        off=(65535|(65535<<64))^on
        protected=1<<12
        group=sum(1<<p for p in (14,18,19,22,23,24))
        body=node(1,15,24,1,1,1,protected,148,rivals=group)
        body+=node(2,15,23,0,1,1,protected,-1,[(255,1),(150,1)],
                   rivals=1<<19,on=1<<13)
        body+=node(3,15,23,1,2,1,off,66,[(66,2)],rivals=1<<19,stock=1,on=on)
        links=[(151,1 if incorrect else 3),(147,1 if incorrect else 3)]
        i=3
        for a in (2,66,70):
            if a==skip:continue
            i+=1
            body+=node(i,15,24,1,1,0,protected,148,on=1<<a)
            links.append((a,i))
        i+=1
        body+=node(i,15,24,0,3,cap,off,action,links,stock=1,on=on)
        return head+body+finish(i,i)
    test('same wall reply',common())
    test('common wall needs last opponent wall',common(cap=2),'common wall bounds')
    test('common wall must be free',common(action=-128),'unjustified common wall')
    test('common wall cannot cover itself',common(skip=66),'unanswered wall')
    test('common wall cannot cover crossing',common(skip=2),'unanswered wall')
    test('common wall cannot cover overlap',common(skip=70),'unanswered wall')
    test('different reply',common(incorrect=True),'missing common reply')
    test('common wall in range',common(action=-256),'common wall bounds')
    # QP8. The second single-byte position field counts extra unknown
    # walls. A single such wall cannot seal both home-row shuttle edges.
    edges = (1 << 77) | (1 << 78)
    h8 = b'QP8 5 5 1 1 3\n'
    def delay(h, off=edges, t=-3, on=0):
        return h8 + node(1, 2, h, 1, t, 1, off, version=8, on=on) + finish(1, 1)
    def backrow(t=1,d=3):
        prefix=f'QP8 5 5 1 {t} {d}\n'.encode()
        return prefix + node(1,2,1,2-t,-d,1,0,action=-4,version=8) + finish(1,1)
    test('back-row parity', backrow())
    test('compulsory surrender of parity', backrow(2), 'back-row jump')
    test('no additional delay', backrow(1,4), 'back-row jump')
    test('two shuttle edges', delay(1))
    test('one hidden blocker', delay(1, shuttle), 'attacker step')
    test('ordinary shuttle', delay(0, shuttle))
    test('too many hidden', delay(2), 'hidden count')
    test('positive delay query', delay(0, t=3), 'delay horizon')
    test('shuttle too short', delay(0, t=-4), 'attacker step')
    test('invented initial wall', delay(1, on=1), 'root')
    # B can block the straight route out of c1, answering a 4-turn
    # claim. The child has a rank-five shuttle and a five-edge lower bound.
    allwalls = 65535 * ((1 << 64) + 1)
    def defense(h=0, edges=edges, on=4, ref=255, stock=1, off=allwalls):
        pre = b'QP8 5 5 1 2 4\n'
        a = node(1, 2, h, 1, -4, 1, edges, version=8, on=on)
        b = node(2, 2, h, 0, -4, 1, off, action=2, links=[(ref, 1)],
                 version=8, stock=stock)
        return pre + a + b + finish(2, 2)
    test('single wall defense', defense())
    test('successor not linked', defense(ref=12), 'defensive successor')
    test('unanswered hidden conflict', defense(1), 'unanswered wall conflict')
    test('insufficient defense stock', defense(stock=0), 'defensive wall')
    test('illegal defensive action', defense(off=allwalls ^ 4), 'visible move legality')
    test('wrong child layout', defense(on=2), 'defensive successor')
    def spare(n=9, r=1, d=7, version=8):
        head = f'QP{version} {n} {n} 1 1 {d}\n'.encode()
        y = 1 if version==8 else n*n-n+n//2
        return head+node(1,n//2,y,1,-d,1,0,-102,version=version,stock=r)+finish(1,1)
    test('spare from starting rank', spare())
    test('no spare', spare(r=0), 'spare wall')
    test('spare needs distance', spare(d=8), 'spare wall')
    test('spare board dimensions', spare(n=7,d=5), 'spare wall')
    # Disclosure with one unknown. The base depends on one shuttle
    # edge, so a missing case for that one wall is fatal.
    def disclosure(h=1, ref=255):
        head = b'QP8 5 5 1 2 3\n'
        a = node(1, 2, 0, 0, -3, 1, shuttle, version=8)
        b = node(2, 2, h, 0, -3, 1, shuttle, action=-3, links=[(ref, 1)], version=8)
        return head + a + b + finish(2, 2)
    test('disclosure missed one wall', disclosure(), 'insufficient disclosure cases')
    test('missing disclosure source', disclosure(ref=12), 'disclosure base')
    print(f'{accepts} valid examples accepted and {rejects} invalid examples rejected by {len(checkers)} checker builds')


if __name__ == '__main__':
    tests()

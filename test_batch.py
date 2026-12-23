"""Cross-check branch coverage for full, partial and corrupted certificates."""
import argparse
import tempfile
from io import BytesIO
from promote import wrap
from pathlib import Path
import subprocess as sp
import re


def audit(folder, engine, player, turns, prefix, total, positive=False, budget=400000, partial=False, stock=10, flag=''):
    args = [str(folder / engine), '9', '9', str(stock), str(player), str(turns), str(turns),
            '--batch', '--bits', '18', '--slots', '128' if not positive else '16',
            '--trim', '--sibling', '--bulk', '1', '--exclude', '--bridge', '7',
            '--limit', str(budget), '--proof', '-']
    if positive:
        args += ['--positive','--shift','--loop','--local','--order']
    else:
        args += '--narrow 7 --miss 17 --ahead 7'.split()
    if flag:
        args += flag.split()
    if prefix:
        args += ['--line', *prefix.split()]
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/'first.qb'
        args[7:7]=['--first-out',str(path)]
        tape=sp.run(args, capture_output=True)
        first=path.read_bytes()
    opt = '--watch-win' if positive else '--watch-deny'
    def read(data, mode=()):
        return sp.run([str(folder / 'verify'), *mode], input=data, capture_output=True)
    root=read(tape.stdout)
    child=read(first)
    trial=re.search(rb'TRY (\S+) id=(\d+)',tape.stderr)
    assert trial
    choice=trial.group(2)
    if b' result=closed' in tape.stderr:
        assert child.returncode==0 and child.stdout.startswith(b'ACCEPT_BRANCH ')
        assert child.stdout.strip().endswith(choice)
        assert not read(first[:-1]).returncode==0
    else:
        assert child.returncode==1 and partial
    check=read(tape.stdout,[opt])
    msg=check.stderr.decode()
    match=re.search(r'COVERED (\d+)/(\d+) missing=(.*)',msg)
    if not match or int(match[2])!=total:
        raise AssertionError((args,tape.stderr[-1000:],msg[-1000:]))
    count=int(match[1])
    other=read(tape.stdout,['--watch-deny' if positive else '--watch-win'])
    assert other.returncode==1 and b'not a universal node' in other.stderr
    short=read(tape.stdout[:-1],[opt])
    assert short.returncode==1 and b'truncated' in short.stderr
    bad=read(tape.stdout+b'x',[opt])
    assert bad.returncode==1 and b'trailer' in bad.stderr
    if partial:
        assert tape.returncode==check.returncode==3 and root.returncode==1
        assert count==total-1 and match[3]=='141,' and check.stdout.startswith(b'INCOMPLETE')
    else:
        if tape.returncode or check.returncode:
            raise AssertionError((args,tape.stderr[-1000:],msg[-1000:]))
        assert not root.returncode and root.stdout==check.stdout and count==total and not match[3]
        assert check.stdout.startswith(b'ACCEPT_BRANCH ' if prefix else b'ACCEPT ')
        if len(prefix.split())==1:
            stream=BytesIO()
            wrap(BytesIO(tape.stdout),stream,prefix)
            result=read(stream.getvalue())
            assert not result.returncode and result.stdout.startswith(b'ACCEPT ')
            assert (b' WIN ' if positive else b' NO_WIN_WITHIN_BOUND ') in result.stdout
            assert ('plies='+str(2*turns+int(positive))+' ').encode() in result.stdout
            for src,opening in [(tape.stdout,'b1'), (tape.stdout[:-1],prefix)]:
                try:
                    output=BytesIO()
                    wrap(BytesIO(src),output,opening)
                except ValueError:
                    pass
                else:
                    assert read(output.getvalue()).returncode==1
    print(engine, 'player',player, 'turns',turns, prefix, opt, count,'of',total, 'OK')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    folder=parser.parse_args().bin
    audit(folder,'stream',2,11,'d8h',126,flag='--plan 1 --mix 40')
    audit(folder,'stream',1,12,'',131,flag='--quick 3 --plan 9 --select 8')
    audit(folder,'stream',1,13,'',131,flag='--prefer d2v')
    audit(folder,'stream',2,14,'d8h',126,flag='--postpone e7v')
    audit(folder,'stream',1,11,'',131,budget=24,partial=True,flag='--miss 0 --ahead 0')
    audit(folder,'streamwide',2,10,'',131,positive=True,stock=1)
    audit(folder,'streamwide',2,10,'e2 e8',132,positive=True,stock=1)
    audit(folder,'streamwide',1,12,'',131,stock=8)

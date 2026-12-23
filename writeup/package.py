"""Package the reporting snapshot. No search program or proof checker is run."""
import csv, hashlib, re, zipfile
from pathlib import Path
from collections import Counter

root=Path('.')
target=Path('Quoridor-evidence.zip')
def rows(name):
    with open(name,newline='') as f:return list(csv.DictReader(f))

guide="""The race to solve Quoridor
Research record, 22 December 2026

Start with Quoridor-explained.pdf or Quoridor-explained.html. Both versions
contain the same illustrated report. The HTML works offline. Page 2 is the
contents page and each footer links back to it. Open overview.html in a
browser to explore results for individual boards.

What is established
-------------------
The two full-table methods agree on 187 entries and 3,757 first moves.
All six blanks in Grant Slatton's table favor the first player. The two
3 by 9 results were known elsewhere. All told, outcomes.csv covers 226
settled starting positions with equal supplies, including 217 timed wins.
The unrestricted 7 by 7 and 9 by 9 games with 5 through 10 walls per player
are unresolved here. See page 30 for time limits proved for each side.

Reading the record
------------------
* outcomes.csv, openings.csv and slatton.txt relate the results to the article.
* bounds.csv lists checked deadlines from the initial position. Each receipt
  names a log under results/. A denial by a given turn is a proved defense up
  to that turn. It says nothing conclusive about the eventual outcome.
* supplies.csv and rectangles.csv cover unequal wall supplies. These overlap
  the equal-supply results. Do not add the two totals.
* writeup/direct-coverage.csv lists moves and receipts for three specific
  questions. See writeup/direct-coverage.log for counts. The copy named
  seven-progress.csv in this archive is the same updated snapshot.
* draft/ contains planning records. The estimate covering 72 out of 75
  initial moves was never validated as a combined strategy. See page 24.
* The .moves files give example games or lists of moves. The .lines and
  .manifest files include research inputs and proposals. They are not proofs.
* METHODS.md describes the proof rules. OPTIMIZATION.md compares tests.
  README.md and the other technical notes document different stages of
  the project. Earlier progress numbers there can be superseded. Consult
  the report, bounds.csv and writeup/direct-coverage.csv for the final state.
* The source and test files are research code. The scripts do not need to
  be run to read the report or examine the tables. The report's layout and
  diagram sources are under writeup/.

Check the 7 by 7 result for FOUR walls per player
------------------------------------------------
On 64-bit Linux, use a C++20 compiler and the zstd command. Run from the
extracted folder. The two files are self-contained proofs. No search, saved
move suggestions, network or custom CPU instructions are required.

g++ -std=c++20 -O3 verify.cpp -o check
zstd -qdc proofs/7-7-4-40.live.qb.zst | ./check
zstd -qdc proofs/7-7-4-42.live.qb.zst | ./check

The first verdict is NO_WIN_WITHIN_BOUND for P2 with 485,237 records.
The second is WIN for P2 with 2,565,879 records. P2 plays only on even turns,
so together these give an exact length of 42 turns against perfect defense.
Compare results/verify-7-7-4-40.live.log and results/verify-7-7-4-42.live.log.
The .live files are reduced proofs. Earlier runs of the same question can
have much larger record counts.

Check a small game from the 33 complete proof pairs
--------------------------------------------------
g++ -std=c++20 -O3 checkplan.cpp -o plancheck
zstd -qdc certificates/plan-5-5-10-lower.qpc.zst | ./plancheck
zstd -qdc certificates/plan-5-5-10-upper.qpc.zst | ./plancheck

See POLICY.md, policies.csv and results/policies.log. Every stock from zero to
ten per player is represented on 3 by 3, 4 by 4 and 5 by 5 with equal supplies.

Scope and file integrity
------------------------
This is a selected research archive. It includes the 68 proof files described
above, checker receipts, data tables, original code and methods. Many large
proof streams were checked while being produced. They are not in this archive.
Several historical instructions and links assume access to intermediate
tables, move hints, complete recipe collections or scratch files that are
omitted. Selected recipe folders document individual examples. An ACCEPT_BRANCH
verdict refers only to the position after the stated moves. An incomplete
coverage file can establish its named replies but cannot settle the full game.
Benchmark logs record experiments, including failed ones.

SHA256SUMS inventories the actual archive files except the manifest itself.
On Linux, run sha256sum -c SHA256SUMS in the extracted folder to check them.
By contrast, raw hashes in the research logs and policies.csv refer to the
uncompressed proof streams. A checksum establishes file integrity only.
"""
warning="""Draft search plans only

The four files here record intermediate hypotheses on 7 by 7 with five walls
each. They were used to decide what to test. No result in this directory
should be treated as a checked solution to the opening.

v1082.summary and v1082.log give the 72-of-75 estimate for a proposed P2 win
by turn 64. The proposal assumed earlier results for planning. Its combined
verification had not finished when the project was stopped. The missing
starts were d2, b2h and e2h.

junction7.csv and v1219.log document the later exploration of the gap after
d2 d6 d3 d5 b2h. The candidate c5h left c3, d4 and d2h unresolved in the draft.
These are different counts from the direct 48-of-75 tally by turn 60 in
writeup/direct-coverage.csv. For the distinctions see page 24 of the report.
"""
files={}
def add(p,name=None):
    p=Path(p)
    assert p.is_file() and not p.is_symlink() and not p.is_absolute() and '..' not in p.parts,p
    files[name or p.as_posix()]=p
for p in root.iterdir():
    if not p.is_file() or p.name.startswith('.') or p.name=='seven-progress.csv':continue
    if p.suffix in {'.cpp','.hpp','.py','.sh','.csv','.md','.lines','.manifest','.moves'} or p.name in {
       'Makefile','Makefile.portable','slatton.txt','overview.html','overview_template.html',
       'Quoridor-explained.pdf','Quoridor-explained.html'}:add(p)
for n in ('direct-coverage.log','direct-coverage.csv','layout.py','style.css',
          'report.py','print.py','package.py','quality.py'):
    if Path('writeup',n).exists():add(Path('writeup',n))
add('writeup/direct-coverage.csv','seven-progress.csv')
for folder in ('policy-lines','lead-lines','odds-lines','reply-lines','lines'):
    for p in Path(folder).glob('*.moves'):add(p)
for p in Path('proof-inputs').glob('*.lines'):add(p)
for n in ('v1082.summary','v1082.log','v1114/junction7.csv','v1219.log'):
    add(Path('scratch',n),'draft/'+Path(n).name)
for n in ('outside-c3h-60','outside-b3-62-lower','outside-b3-64-upper',
          'pivot-cross-54-lower','pivot-cross-start-54','pivot-cross-56',
          'c1v-replies','c1v-replies-2'):
    for name in ('recipe.json','games.lines','matches.log','open.needs','thin.hints.zst'):
        add(Path('recipes',n,name))
for p in Path('certificates').glob('plan-*.qpc.zst'):add(p)
for i in [40,42]:add(f'proofs/7-7-4-{i}.live.qb.zst')
streams={'stream-'+s+'.log' for s in ('7-7-4-40','7-7-4-42','9-9-10-41.batch','9-9-10-44.batch',
   '7-7-5-49.cyclic','7-7-5-52','7-7-10-33.quickrewind','7-7-10-36.chain','7-7-5-60.c1v-hold-d6h')}
for p in Path('results').rglob('*'):
    if not p.is_file() or not p.stat().st_size:continue
    if p.suffix in {'.wdl','.wlog','.txt','.moves','.dat','.pair','.op1','.op2'}:add(p)
    if p.suffix=='.sha256':
        if p.name.startswith('proof-') and p.name.endswith('.raw.sha256'):
            receipt=p.with_name('verify-'+p.name[6:-11]+'.log')
            if receipt.exists() and b'ACCEPT' in receipt.read_bytes():add(p)
        continue
    if p.suffix!='.log' or p.name in {'pivot-d4.log','opening56.log'}:continue
    if p.name.startswith('stream-') and p.name not in streams:continue
    if p.name.startswith('verify-') and b'ACCEPT' not in p.read_bytes():continue
    add(p)
notes={'START-HERE.txt':guide,'draft/README.txt':warning}
# Check all explicit citations to named results in the report and the tables.
for name in re.findall(r'results/[a-zA-Z0-9._/-]+\.(?:log|txt|dat|wdl)',Path('writeup/report.py').read_text()):
    assert name in files, name
for table,field in [('bounds.csv','receipt'),('writeup/direct-coverage.csv','checker_transcript'),('policies.csv','file')]:
    for row in rows(table):
        if row[field]:assert row[field] in files,row
assert {p for p in files if p.startswith('certificates/')}=={
    f'certificates/plan-{w}-{w}-{k}-{side}.qpc.zst'
    for w in range(3,6) for k in range(11) for side in ('upper','lower')}
for cutoff in (41,44):
    short=Path(f'results/proof-9-9-10-{cutoff}.raw.sha256')
    full=Path(f'results/proof-9-9-10-{cutoff}.batch.raw.sha256')
    assert full.as_posix() in files and short.read_bytes()==full.read_bytes()
    add(short)
    add(f'hints/9-9-10-{cutoff}.hints')
assert len(rows('outcomes.csv'))==226
assert Counter(r['status'] for r in rows('scratch/v1082.summary'))=={'covered':72,'missing':3}
hashes={}
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for name,data in notes.items():
        raw=data.encode()
        z.writestr(name,raw)
        hashes[name]=hashlib.sha256(raw).hexdigest()
    for name,src in sorted(files.items()):
        raw=src.read_bytes()
        hashes[name]=hashlib.sha256(raw).hexdigest()
        info=zipfile.ZipInfo.from_file(src,name)
        info.external_attr=(0o100755 if name.endswith('.sh') else 0o100644)<<16
        z.writestr(info,raw,compress_type=zipfile.ZIP_STORED if name.endswith('.zst') else zipfile.ZIP_DEFLATED,compresslevel=5)
    z.writestr('SHA256SUMS',''.join(f'{v}  {n}\n' for n,v in sorted(hashes.items())))
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    assert len(z.namelist())==1+len(hashes)
    for name,digest in hashes.items():
        assert hashlib.sha256(z.read(name)).hexdigest()==digest, name
    print(len(z.namelist()),'files,',target.stat().st_size,'bytes, archived files match originals.')

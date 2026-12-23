"""Generate a navigable reading companion and copy-ready YouTube description."""
from captions import tl,stamp,make_meta,make_cues
from timeline import CHAPTERS
from pathlib import Path
import base64,html,json,re
from html import escape as h
def takepics():
    from render import draw
    from design.art import sk,W,H
    surf=sk.Surface(W,H)
    for k,t in stills:
        if k=='cover':continue
        draw(tl[k],t,surf.getCanvas())
        img=surf.makeImageSnapshot().resize(736,414,sk.SamplingOptions(sk.FilterMode.kLinear))
        img.save(f'preview/frame-{k}.jpg',sk.kJPEG,88)
stills=[('cover',0),('proof',11.91),('scale',12.23),('flood',11.48),('boundary',7.46),('pack',8.63),('table',12.96),('bits',8.91),('distance',12.32),('fence',6.54),('check',13.84),('trim',15.84),('hard',13.8),('draft',10.64),('horizon',12.52)]
refs=[
 ('Grant Slatton, Solving Quoridor','https://grantslatton.com/solving-quoridor'),
 ('Grant Slatton’s solver','https://github.com/grantslatton/quoridor-solving'),
 ('jh85 / smallgames','https://github.com/jh85/smallgames/tree/main/quoridor'),
 ('Not-Ethan / barricades','https://github.com/Not-Ethan/barricades'),
 ('napolocreed / quoridor_3x9','https://github.com/napolocreed/quoridor_3x9'),
 ('1GeV / quoridor-research','https://github.com/1GeV/quoridor-research'),
 ('1GeV’s formal argument in Lean','https://github.com/1GeV/quoridor-research/blob/main/research/ongoing/PhaseHorizon.lean')]
chapters=[
 ('An opening puzzle','23',
  'Orange has a choice on a seven-by-seven board. Take one step toward the bottom or put a wall behind the pawn. Try to decide before you watch the solution at 7:37.',
  'The position comes from the five-wall investigation. Green is the first player. Count each person’s action as one turn. The board in the video has already seen five turns when the question begins.',
  'DRAW7.md · draw-entry.csv'),
 ('Established game rules and proof method','3–4',
  'A wall permanently cuts two neighboring connections. It must leave each pawn a route to its own goal row. If two pawns meet, a blocked straight jump can make a sideways jump legal. A wall can therefore add a move.',
  'To certify an Orange win, the proof can choose one Orange move and must answer every legal Green reply. The branching picture is a simplified illustration. Even a rarely used move has to be covered. A search visit is one look at a position, possibly a repeat.',
  'Report, rules and perfect play · verify.cpp'),
 ('Counting done here using established mathematics','8, 33',
  'At a billion layouts a second it would take roughly 43,600 years just to list the nonconflicting wall layouts through 20 walls on 9×9. That figure is a comparison of scale. It is not a forecast of the time needed to solve the game.',
  'A row-by-row count merged cases with identical information along the moving boundary. On 7×7 with ten walls each, checking whether an otherwise plausible position has a legal history eliminated just 1.15 per million. The count used a standard technique called dynamic programming.',
  'REACHABILITY.md · Report, counting the unvisited boards'),
 ('Slatton’s published techniques','5',
  'For each fixed layout, spread ink through open edges from a goal row. A single bit at each square records whether the ink reached it. Repeat from the opposite side. Now the two pawn locations can tell you quickly whether both still have a path.',
  'Slatton also used compact wall representations, saved positions, left–right symmetry, promising moves first and successively later deadlines. He used backward analysis to establish an 8×3 draw. Those ideas predate this project.',
  'Grant Slatton’s article and linked code'),
 ('Established method and two implementations here','9–10',
  'Working backward through positions with the same walls has precedents in smallgames and barricades. A finished wall layer answers what happens when someone places the next wall. Repeating the process reaches the empty board.',
  'I built a version that keeps the fastest guaranteed time, and another that saves two cutoffs for each division of a fixed wall supply. The interval between losing and winning holds draws. Giving an extra wall to both sides can flip the winner. The 5×5 example appears in Slatton’s table.',
  'Report, whole-board tables and wall supplies · jh85 · Not-Ethan'),
 ('Engineering adapted here','11–12, 28',
  'The 6×6 ten-wall calculation counted 45,352,818,127,764 states. Only the needed blocks had to be available together. Batches, recycling, parallel processing and compact runs made neighboring results cheaper to store. Where possible one processor instruction updated several answers.',
  'Restart tests matched 1,753 files. A separate check rebuilt the layout counts for 21 layers, the final 1,752 positions and all 53 first moves. It did not repeat every one of the 45 trillion evaluations. The timing comparison on screen is a sample.',
  'Report, disk storage and the four 6×6 starts'),
 ('Checked results with prior credit','6–7, 12',
  'Both programs matched the 181 published entries and agreed after every one of the 3,757 possible first moves across the full table. Green wins all six gaps. In the four 4×7 cases with seven through ten walls, the fastest start is c2 for 31 turns. On 3×9 with nine or ten, b2 guarantees 35 turns.',
  'The 3×9 winners had been reported by napolocreed. Across the wider set, I settled 226 equal-supply starts, including the original table. There were 109 Green wins, 116 Orange wins and one draw. On 6×6 with ten walls each, d2, a1h, e1h and d5h win. The fastest time there is open.',
  'slatton.txt · openings.csv · outcomes.csv · napolocreed'),
 ('Proof rules developed or adapted here','13–14, 28, 32',
  'Instead of requiring a perfect board match, keep two lists of walls. Some have to exist, for example to force a sideways jump. Others must stay out of the way. Check each opposing reply, then try removing conditions and verify again. Also track the player to move, pawn locations, time and supplies.',
  'I tested changes of pawn location, shared intact walking paths, allowed a spent wall to remain unnamed and split off the exceptions. With two detours and one unknown wall, only a placement that cuts both paths can spoil both. Reordering two actions works only if every intermediate move is legal. The 50 of 60 example is illustrative.',
  'METHODS.md · BANK7.md · POSITIONS.md · REPLAY.md'),
 ('Race arguments and tests in this project','15–16',
  'Just counting steps missed 20,799 answers. Checking where the pawns could meet, overshoot a bend or change jumps settled 1,184,706 of 1,210,326 sampled positions with empty supplies. Every answer it gave there agreed with full analysis. It could also leave a position unanswered.',
  'When the opponent has no walls, being three steps ahead suffices if you move next, four if they move next. The checkerboard demonstration shows how a defender limits a runner to one saved turn. A corridor can be protected by the path rule. Removing the rival pawn is useful only with an allowance for contact. A separate test gave 7,705 bad claims without it.',
  'RACE.md · RESERVE.md · SAFEWALL.md · CORRIDOR.md · OBSTACLES.md'),
 ('Established search tools and experiments here','17–19, 27–28',
  'I tried blocking an opponent’s future wall, preparing a second block, racing instead and saving the wall. Similar positions voted on what to try next. A difference on a shortest path got one quarter the weight of an otherwise comparable distant difference. On one test voting saved 25.6% of visits.',
  'Short trials, shared answers and reusable suggestions narrowed the field before full checks. Extending one barrier saved 96.7% of visits on one branch. Preferring previously successful walls roughly doubled visits in another comparison. Two versions of established proof-number search both cost more visits in five tests. A learned score could suggest a move but could never certify it.',
  'ORDER.md · FENCE.md · SPRINT.md · MARCH.md · SCOUT.md · CHAIN.md · OPTIMIZATION.md'),
 ('Established verification principle and a new implementation','20–21, 35',
  'A separate program rebuilt legal moves, paths, supplies and deadlines from the proposed proof. I encoded records in binary, reused storage after the last reference, and tried both a later cleanup pass and a waiting buffer that could discard unused claims before the checker saw them.',
  'For the opening puzzle, 4,945,235 records fell to 2,306,058 while the search still made 21,602,709 visits. The two programs together used 37.59 versus 34.49 CPU seconds. Some proofs were streamed directly into the checker, so a saved receipt alone may require a new run for independent verification.',
  'BUFFER.md · POLICY.md · verify.cpp · reduce.cpp'),
 ('Checked position from this project','21, 23',
  'The history is d2 d6 d3 d5 c1v. Orange can place d6h and force victory by turn 60 against all 69 legal replies. The proof does not give the fastest possible win from this position. If Orange walks to d4 instead, 72 of 73 Green moves lose. Jumping to d5 draws.',
  'After the jump, the video skips ten intervening moves and then shows a four-turn loop. To verify the draw I needed two unlimited defenses, one per player. Each relied on real moves returning to the same position, with the opponent’s possible exits covered. Repetition in a single line would have been insufficient.',
  'DRAW7.md · CYCLES.md · INDEFINITE.md'),
 ('Reproduced winner and new position checks','4, 22, 31',
  'The 7×7 four-wall winner was already reported by jh85. Here a win by 42 and a defense through 40 establish the exact time. Only Orange acts on even turns. Also with four walls each, Orange wins standard-size 9×9 in 46 turns.',
  'With five walls on 7×7, I let Green delay the first wall, then allowed it sooner. Repeats and reflections reduced 22,752 late-wall histories to 540 positions. In a separate position 60 of 61 responses lost by turn 60. The sidestep to b3 pushed the exact duration to 64. That result applies to this branch.',
  'LATE.md · THREE7.md · FOUR7.md · OUTSIDE64.md · lines/7-7-4.moves'),
 ('Verified limits and unfinished work','24–26, 30',
  'The direct count of 48 of 75 openings includes two reflected moves. The 72 of 75 proposal uses a later deadline and never completed its combined check. The three unresolved openings in that plan were d2, b2h and e2h. These fractions do not measure time remaining.',
  'A Green win by 49 and an Orange win by 52 were ruled out in the 7×7 five-wall opening. With ten walls on 7×7 the corresponding limits were 33 and 36. With ten on 9×9 they were 41 and 44. Neither winner nor a draw has been established here for any of those starts.',
  'writeup/direct-coverage.csv · bounds.csv · PIVOT7.md · draft/v1082.log'),
 ('Earlier formal result and my mathematical refinement','26, 36',
  'If a standard-board win can be forced, a player seeking the quickest guarantee against the longest resistance never returns to the identical position. There are at most 21 stretches between wall placements, counting the first and last. A winning wall with the same effect earlier would shorten the line.',
  '1GeV proved an upper limit of 215,082 turns in Lean. Counting impossible repetitions, goal approaches and shortcuts gave my ceiling of 139,893 turns for Green and 139,892 for Orange. I checked the arithmetic in Python. This new argument has not been formalized in Lean, and the bound identifies no winner.',
  'HORIZON.md · 1GeV / PhaseHorizon.lean')]
def youtube():
    title='Which Move Wins? The Race to Solve Quoridor'
    desc="""You’re Orange. Do you race forward, or build a wall behind you? One move gives away a win.

The investigation starts with six missing answers in Grant Slatton’s table. Follow the pawns to see how to work backward, reuse one proof on different boards and spot a jump that beats the shorter route. The ending shows exactly what was checked on 7×7 and why the five-wall opening remains unresolved here.

A turn means one action by one player. “My work” refers to the implementations, arguments and experiments developed or adapted for this investigation. Earlier results and methods are credited in the video and the sources below.

"""+make_meta()+"\n\nSources and earlier work\n\n"+'\n'.join(k+'\n'+u for k,u in refs)+"""

The investigation and video were produced with AI assistance. The animation uses original diagrams and a custom renderer. Narration was synthesized locally with Kokoro-82M. Music and sound effects were composed for this video.
"""
    Path('../Quoridor-YouTube.txt').write_text(title+'\n\n'+desc)
def guide():
    assert len(chapters)==len(stills)==len(CHAPTERS)
    def img(k):
        file=Path('preview/frame-'+k+'.jpg') if k!='cover' else Path('../Quoridor-thumbnail.jpg')
        return 'data:image/jpeg;base64,'+base64.b64encode(file.read_bytes()).decode()
    cues=make_cues()
    blocks=[];nav=[]
    for j,(k,title) in enumerate(CHAPTERS.items()):
        group,pages,p1,p2,note=chapters[j]
        frame,t=stills[j]
        start=tl[k].offset
        last=tl[list(CHAPTERS)[j+1]].offset if j+1<len(chapters) else 598
        caption=' '.join(q for a,b,q,_ in cues if start-.04<=a<last-.04 and not q.startswith('['))
        tm=stamp(start)
        nav.append(f'<a href="#{k}"><b>{tm}</b> {h(title)}</a>')
        blocks.append(f'''<article id="{k}"><header><em>{tm}</em><h2>{h(title)}</h2></header>
<div class="content"><section><img loading="lazy" decoding="async" width="736" height="414" src="{img(frame)}" alt="Animation still for {h(title)}"><small>Report pp. {h(pages)}</small><p class="refs">{h(note)}</p></section>
<section><strong>{h(group)}</strong><p>{h(p1)}</p><p>{h(p2)}</p>
<details><summary>Read the narration</summary><p>{h(caption)}</p></details></section></div></article>''')
    content='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>The race to solve Quoridor · Chapter guide</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#122c38;background:#f8f5eb;font:17px/1.53 system-ui,sans-serif}
main,.hero{max-width:1180px;margin:auto;padding:0 45px}section{min-width:0}aside{background:#102938;color:#fff8e6}aside p{max-width:780px;font-size:19px;color:#dcf4ea}
.hero{padding-block:62px}h1{font:italic 700 clamp(46px,6.6vw,82px)/1.01 Georgia,serif;letter-spacing:-.04em;margin:21px 0 30px}
.upper{font:600 16px/1.6 monospace;color:#63e4b7;letter-spacing:.08em;text-transform:uppercase}
a{color:#00644c;text-decoration-thickness:1px;text-underline-offset:4px}nav{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 28px;padding-block:42px}
nav a{text-decoration:none}nav a:hover{text-decoration:underline}nav b,em{font:600 17px/1.4 monospace;color:#a93a16;margin-right:10px}
article{border-top:1px solid #c7c8b7;padding:34px 0;scroll-margin-top:12px}header,.content{display:grid;align-items:start;gap:26px}
header{grid-template-columns:auto 1fr;align-items:center;margin-bottom:26px}em{font-size:23px}
h2{font-size:clamp(23px,3vw,34px);line-height:1.13;letter-spacing:-.035em;margin:0}
.content{grid-template-columns:42fr 58fr}img{border-radius:8px;display:block;width:100%;height:auto;margin:0 0 20px}
strong{font-size:20px;line-height:1.2;color:#006349}small{font:bold 14px/1.5 monospace;color:#6b391c;text-transform:uppercase}
.refs{font:14px/1.55 ui-monospace,monospace;color:#495f65;overflow-wrap:anywhere;margin-top:8px}
summary{cursor:pointer;color:#00664c;font-weight:650}details{background:#e8eee1;padding:13px 18px;border-radius:6px}details p{margin-bottom:4px}
footer{padding:42px 0 65px;border-top:2px solid #c4beae}footer p{max-width:750px}footer li{margin-block:5px}
@media(max-width:740px){main,.hero{padding-inline:22px}.hero{padding-block:37px}.content,nav{grid-template-columns:auto}body{font-size:16px}.content{gap:10px}header{gap:4px}}
@media print{body{font:11pt/1.35 sans-serif;color:#142c35}article{break-inside:avoid}.hero{padding:12px;color:#173040}.upper,aside p{color:#173040}details{display:none}nav{display:none}footer{break-inside:avoid}h2{font-size:18pt}}
</style>
<body id="top"><aside><div class="hero"><span class="upper">Video companion &nbsp; / &nbsp; 9 min 58 sec</span><h1>The race to solve Quoridor</h1>
<p>Pick a chapter for a still, a short explanation, the spoken transcript and the evidence behind it. The answer to the opening puzzle appears at 7:37.</p>
<p>The page numbers refer to the 36-page report. The file names refer to its evidence archive. “Developed here” describes this investigation without making a claim of worldwide priority.</p>
</div></aside><main><nav>''' + ''.join(nav)+'''<a href="#sources"><b>Links</b> Sources and credits</a></nav>'''+''.join(blocks)+'''<footer id="sources"><h2>Sources and credits</h2><ul>'''+''.join(f'<li><a href="{u}">{h(k)}</a></li>'for k,u in refs)+'''</ul><p>Original motion graphics, music and synthesized effects. English narration was made locally with Kokoro-82M. The animations follow the research report and its recorded moves. The standard game and the 7×7 five-wall opening are still unresolved in this work.</p><a href="#top">Back to the chapter list</a></footer></main></body></html>'''
    Path('../Quoridor-viewing-guide.html').write_text(content)
if __name__=='__main__':
    youtube()
    takepics()
    guide()

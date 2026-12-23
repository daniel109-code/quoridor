from layout import *
slat='https://grantslatton.com/solving-quoridor'
repo='https://github.com/grantslatton/quoridor-solving'
nap='https://github.com/napolocreed/quoridor_3x9'
jh='https://github.com/jh85/smallgames/tree/main/quoridor'
nt='https://github.com/Not-Ethan/barricades'
gev='https://github.com/1GeV/quoridor-research'
lean=gev+'/blob/main/research/ongoing/PhaseHorizon.lean'
def pair(*args):return '<div class="pair">'+''.join(fig(*a) for a in args)+'</div>'
def big(s):return '<div class="number">'+s+'</div>'
def mark(i,s):return go(i,f'{i:02} &nbsp; {s}')
def box(s):return '<div class="number">'+s+'</div>'
def lab(s):return '<span class="p1">'+s+'</span>'
S='d2 d6 d3 d5'
J=S+' b2h'
F=S+' c1v'
T='d6h d3h c6v c4v f1h d2v f4h f5h'
page('Research report &nbsp; / &nbsp; 22 December 2026','The race to solve <br>Quoridor',
'How I filled six gaps in a published table, found four winning openings on 6×6 and traced a proposed strategy on 7×7 to one unresolved position.',
col(board(history=F,height=306,hi=['d4'],ghost=['d6h'],desc='7 by 7 with the wall c1v. Player 2 must choose. The dashed wall d6h wins. Moving to the gold square d4 gives a draw.'),
    label('A choice that changes the result')+sub('A step or a wall?')+
    para('The orange pawn is racing down the board. Moving one square closer to the goal looks sensible. Against perfect play, it gives up a win.\n\nPlacing the dashed wall **behind the pawn** wins instead. Proving the difference means answering every move the other player can make.')+
    tip('A checked position with five walls each at the start. See '+go(23,'page 23')+'.'),1.03)+
    variants([('181','published results reproduced'),('6 of 6','missing entries filled'),('226','equal-wall starting positions settled in all')])+
    call('**Where the work stopped.** I solved 7×7 and 9×9 through four walls per player. With five through ten each, the winner on both boards remains open. That includes standard 9×9 Quoridor.','warm'),
    'Original analysis and diagrams. Starting point &nbsp;·&nbsp; Grant Slatton, <i>Solving Quoridor</i> (2026).','cover')

page('Overview','The answer in two minutes',
'The six question marks in the article all have the same winner. The player who moves first can force a win in every one of them.',
tab('Board|Walls each|Winner|Fastest start|Exact length',[
    '4×7|7, 8, 9 or 10|P1|c1 to c2|31 turns',
    '3×9|9 or 10|P1|b1 to b2|35 turns'])+
para('A turn here means a single action by one player. On 4×7 the first player needs at most 16 of their own actions. Even their best strategy can be made to take that long. The count of 31 includes the opponent’s 15 actions.')+
para('I also settled **7×5 and 6×6 with ten walls each**. Both favor the first player. On 6×6 just four of 53 legal starts win. I did not establish the shortest winning time for either of those games.')+
sub('How far did the larger boards get?')+
para('On standard **9×9 with ten walls each**, I proved that P1 cannot guarantee a win through turn **41**, and P2 cannot guarantee one through **44**. A later win by either player and a draw all remain possible. On **7×7 with five walls each**, the corresponding numbers improved to **49 and 52**.')+
sub('Choose a reading path')+
tab('Pages|Subject|What you’ll find',[
    [go(3,'03–07'),go(3,'The game and results'),'Rules, proof, prior work and the full square-board table.'],
    [go(8,'08–12'),go(8,'Solving by counting'),'Why the big board explodes and how 6×6 fit.'],
    [go(13,'13–21'),go(13,'The shortcuts'),'How one proof can cover many positions, with benchmarks.'],
    [go(22,'22–25'),go(22,'The 7×7 investigation'),'A forced jump, a drawing loop and the remaining gap.'],
    [go(26,'26–30'),go(26,'What the limits mean'),'Standard play, a finite ceiling and ideas that fell short.'],
    [go(31,'31–34'),go(31,'A closer look'),'One tough reply, sharing, counting and computing power.'],
    [go(35,'35–36'),go(35,'Evidence and sources'),'How to check a result and where the ideas came from.']],'toc sm')+
tip('For a short version, read pages 3–7, 13, 23–26 and 30. The page numbers below return here.'),
    'Results &nbsp;·&nbsp; outcomes.csv, bounds.csv, results/article.log. The longer tables are in the companion archive.')

page('01 &nbsp; / &nbsp; Rules','Two pawns, one awkward rule',
'The first pawn to reach any square on the opposite edge wins. On every turn you either move your pawn or spend one wall.',
pair((board(history=S,height=210,hi=['d4'],arrows=[('d3','d4',P1)]),'**1. Walk.** P1 moves up. P2 moves down.'),
     (board(history=S+' d4',height=210,hi=['d3'],arrows=[('d5','d3',P2,30)]),'**2. Jump.** P2 can jump over P1 to d3.'),
     (board(history=S+' d4 d5h',height=210,hi=['c5','e5']),'**3. Turn a corner.** A blocked jump can open sideways exits.'))+
para('On an ordinary move you step one square up, down, left or right. If the opponent is next to you with no wall between you, you may jump straight over them. If a wall or the board edge blocks the landing, you may instead step around the opponent to an open side. In the last picture, the wall blocks the jump to d6. P1 could go around P2 to **c5 or e5**.')+
sub('You can make a route longer. You must leave one open.')+
para('A wall blocks two neighboring crossings. Walls can touch, but they cannot overlap or cross at their centers. After a wall is placed, **both pawns must still have a path to their goal**. For this test alone, imagine the other pawn is invisible. A wall on the other side of the board can change which moves are legal here.')+
para('Standard two-player Quoridor uses a 9×9 board with ten walls each. I also studied smaller boards and different supplies. Placed walls stay put and affect both players. There is no move limit in this analysis. If neither player can force a win and each can keep playing forever, I count a draw.')+
sub('How to read the moves')+
para('Letters run left to right and numbers rise from the bottom. **d2** means move the pawn to d2. **d2h** lies between rows 2 and 3, across files d and e. **d2v** lies between files d and e, across rows 2 and 3. The little “h” and “v” mean horizontal and vertical.')+
tip('P1 starts at the bottom and moves first. For even widths I used the right of the two center files. I flipped the row numbering from Slatton’s code for this notation.'),
    'Rules &nbsp;·&nbsp; METHODS.md, replay.py, seven_order.py. The board drawings are new diagrams of legal positions.')

page('01 &nbsp; / &nbsp; Proof','What does “solved” mean?',
'Watching a player win once tells us that the other player made it possible. A solution has to survive a perfect opponent.',
sub('One good choice for me. Every possible choice for you.')+
para('Suppose I claim that orange can win. When orange moves, one working choice is enough. When green moves, I have to show an answer to **every legal option**, including a backward step or a wall that seems pointless. Repeat that alternating test until each branch reaches a win or a fact already proved.')+
variants([('One','Choose a move that works for the player making the claim.'),('All','Check every reply available to the opponent.'),('Repeat','Give a valid continuation for each reply, as far as necessary.')])+
sub('Why two checks establish the exact time')+
para('On **7×7 with four walls each**, I asked two questions about P2. In the logs a single turn is called a **ply**. P2 acts on even plies only.')+
tab('Question|Checked answer|What it means',[
    'Can P2 force a win by 42?|Yes|There is a strategy that always succeeds by P2’s 21st move.',
    'Can P2 force a win by 40?|No|P1 can resist through P2’s 20th move, whatever P2 tries.'])+
para('There is no P2 turn between those two deadlines. Together, the proofs give the exact answer **P2 in 42**. The winner tries to finish quickly and the defender tries to delay. Against a mistake, the game can end sooner.')+
call('**A time limit has two different meanings here.** A proved defense through 40 is a mathematical result about play. A program running out of time after an hour leaves its question unanswered. Neither establishes a draw. A draw needs proof that each player can avoid losing indefinitely.','warm'),
    'Checked records &nbsp;·&nbsp; results/verify-7-7-4-40.live.log and results/verify-7-7-4-42.live.log. Example play in lines/7-7-4.moves.')

page('01 &nbsp; / &nbsp; Attribution','What I started from',
'Grant Slatton’s May 2026 article provided the puzzle, the rules and several of the most important ideas. I wrote separate programs to reproduce the results and extend the search.',
sub('In Slatton’s article and linked project')+
para('His key observation was to group positions by their walls. For each arrangement, imagine ink spreading from each goal row along every open path. It reaches exactly the squares from which that goal is accessible. Then a legal wall test can become two fast lookups, one for each pawn.')+
para('He described packing walls into bits, remembering positions reached by different move orders, reflecting the board, ordering moves by distance, and asking whether each player could force a win at increasing depths. He also used a backward solver for the 8×3 draw. He discussed shortcuts for isolated walls and delayed legality checks, and proposed work on minimal barriers, paths and small tiles.')+
sub('From the wider literature and other projects')+
para('Working backward from wins, searching alternating choices, sharing stored results, and checking a proof separately all have long histories. The projects **jh85/smallgames** and **Not-Ethan/barricades** give precedents for solving by wall layers. **napolocreed/quoridor_3x9** already reported the 3×9 results. **1GeV/quoridor-research** supplied a useful comparison for formal game-length bounds.')+
sub('Developed or adapted during this investigation')+
para('I built two exhaustive solvers, a search that records the exact walls its conclusions need, ways to delay naming a wall, rules for exchanging moves, and independent checkers. I also derived race and connectivity arguments, measured alternative search orders and tested the resulting strategies on larger boards.')+
call('**How to read “I developed.”** It describes the work done here, relative to the article and sources I checked. I make no claim of worldwide priority. A familiar idea can still take a substantial new implementation or proof to work in this game.'),
    'Original article &nbsp;·&nbsp; '+citation(slat,'Solving Quoridor')+' &nbsp;·&nbsp; '+citation(repo,'Slatton’s code')+'. See page 36 for the other projects.')

page('01 &nbsp; / &nbsp; The six gaps','Filling the six question marks',
'The published table has 17 board shapes and 11 starting wall counts. That makes 187 questions. I checked every one with two different methods.',
col(pair((board(size=(4,7),height=199,hi=['c2'],arrows=[('c1','c2',P1)]),'**4×7** &nbsp; c2'),(board(size=(3,9),height=212,hi=['b2'],arrows=[('b1','b2',P1)]),'**3×9** &nbsp; b2')),
    para('Both methods agreed on all **181 published entries**. Both favored P1 for the remaining six. I compared their answers after each of the **3,757 legal first moves** across the table, too. They agreed throughout.\n\nOne method also found the shortest guaranteed time. In each missing case, going straight ahead is uniquely fastest.'),.91)+
tab('Board|Walls each|Best move|Exact plies|Other winning moves and plies',[
    '4×7|7|c2|31|b5h in 39, b6h in 39',
    '4×7|8|c2|31|b5h in 39, b6h in 35, a5v in 41',
    '4×7|9|c2|31|b5h in 39, b6h in 35, a5v in 41',
    '4×7|10|c2|31|b5h in 39, b6h in 35, a5v in 41',
    '3×9|9|b2|35|a7v or b7v in 43',
    '3×9|10|b2|35|a7v or b7v in 43'],'sm')+
sub('Why checking smaller variants mattered')+
para('The article’s strange cases are valuable tests. With three walls each, 8×3 is drawn. On 4×7, P1 wins with two, loses with three and wins again with four. A solver that assumes adding the same number of walls helps one particular player would silently get a known result wrong.')+
call('The four **4×7** entries extend the article’s table. The other two fill blanks there as well, but the **3×9** result had already been reported independently.'),
    'Evidence &nbsp;·&nbsp; slatton.txt, results/article.log, openings.csv and the six corresponding results/*.txt files.')

page('01 &nbsp; / &nbsp; Square boards','Which games did I solve?',
'Read across a row to give both players more walls. Each green or orange square shows the winner and, when known, the exact length in individual turns.',
heat()+
tip(pill(1)+' moves first. &nbsp; '+pill(2)+' moves second. &nbsp; ✓ means winner known, shortest time open. &nbsp; A dot means unresolved.')+
sub('The surprise is how much a single wall can matter')+
para('On 5×5, adding a fifth wall to both supplies flips the winner. P2 could force a win in 38 turns with four walls each. With five each, P1 wins in 25. This switch was already visible in Slatton’s work. On 7×7 and 9×9, P2 wins every equal-stock case I settled, through four walls each. The 5×5 switch shows why I cannot safely extrapolate.')+
sub('Why there are holes on 6×6')+
para('The ten-wall game was a direct target. Its calculation used a total budget of 20 walls. Games with seven, eight or nine walls per player start with different totals. The board can look identical while offering different future moves. The ten-wall result does not fill those gaps.')+
call('**Across all shapes**, 109 equal-wall cases favor P1 and 116 favor P2. One is drawn. That adds up to 226 decided starts, including 217 with exact winning times. These counts include the original table. They exclude unequal-stock experiments and positions reached partway through play.'),
    'Full data &nbsp;·&nbsp; outcomes.csv. The 21 open square-board configurations in this range have partial results on page 30.')

page('02 &nbsp; / &nbsp; Scale','Where 44,000 years came from',
'The first move on a standard board already offers 131 choices. Three move the pawn. The other 128 place a wall.',
col(board(size=9,height=222,hi=['d1','f1','e2'],ghost=['g4h','b5v'],desc='9 by 9. There are 64 wall centers. Each can hold either orientation on the first move.'),
    para('A two-square wall has **eight** possible starting files and **eight** possible starting ranks. That gives 64 centers with two possible orientations each. Later walls can rule each other out by crossing or overlapping.\n\nI counted compatible layouts for zero through 20 placed walls, counting each arrangement once regardless of order. The exact geometric count was'),.67)+
big('1,375,968,129,062,134,174,771')+
para('Imagine processing a **billion layouts per second**. Divide that number by a billion, then by the number of seconds in a year. You get roughly **43,600 years**. That is the cost of a hypothetical pass through the layouts alone. It leaves out players, turns and the work of deciding who wins.')+
sub('Could I just discard unreachable positions?')+
para('On 7×7 with ten walls each I counted legal-looking positions and then asked which ones could actually arise. The key was to work backward one move. For instance, if the last mover had never placed a wall, there had to be a legal incoming pawn move. A wall configuration could trap the pawn in a way that made that history impossible.')+
tab('7×7 with ten walls each|Nonterminal positions',[
    'Pass the static path and overlap tests|676,230,153,268,473,998',
    'Reachable through legal play|676,229,374,993,066,014',
    'Excluded by checking the history|778,275,407,984'],'sm')+
tip('That removes about 1.15 positions per million. It answers a counting question, but saves too little to make a complete sweep practical. A layout counts only walls. A position also counts pawns, supplies and the next player.'),
    'Evidence &nbsp;·&nbsp; REACHABILITY.md, reachable.csv, layout-counts.csv, results/reachable.log. Reflections counted separately.')

def layers():
    a=''
    for i,(tag,copy) in enumerate([('2 walls','Pawn moves only'),('1 wall','Can still add one'),('0 walls','Starting board')]):
        x=i*222+4
        a+=rect(x,10,188,109,'#e7f2ef',7)
        a+=text(x+94,36,tag,17,P1,700)
        a+=text(x+94,101,copy,13,ink,500)
        for j in range(3):a+=rect(x+41+40*j,51,26,26,'#fffefa',4,'#9badaf')
        if i!=2:
            a+=line(x+68,57,x+68,71,ink,3)
            if i==0:a+=line(x+86,77,x+101,77,ink,3)
        if i<2:
            a+=line(x+194,62,x+216,62,muted,2.4)+path(f'M{x+209} 56L{x+216} 62L{x+209} 68',muted,2.4)
    return svg(642,127,a,'With one wall each, solve positions with two walls down, then one, then the empty board.',129)
page('02 &nbsp; / &nbsp; Whole-board tables','Start with the walls already spent',
'Walking can take you back to an old square. Placing a wall changes the board permanently. That difference makes a huge search more manageable.',
fig(layers(),'A toy case with one wall per player. Read left to right for the order of the calculation.')+
sub('What backward analysis gives us')+
para('Suppose both players have used their wall. For every allowed pair of pawn locations, mark a player as winning if they can step onto the goal now. Then mark cases where every opponent move hands that player a win. Repeat those two tests until no new winning positions appear.')+
para('Some positions can lead back to themselves. If neither side can force departure from the unresolved set into a win, both can keep avoiding defeat. At the end of this **complete** calculation those positions are draws. Stopping a search early would leave many positions unresolved for an entirely different reason.')+
sub('Take away one wall and reuse the answers')+
para('With one wall still available, the players can continue walking or place it. Every placement takes the game into the completed two-wall table. I can look up that result immediately. I then settle the pawn moves on the one-wall boards and repeat for the empty board. With ten walls each there are 21 such layers.')+
sub('The first solver also keeps time')+
para('I stored a small number for each win, with a special value for unresolved positions. A winner takes the fastest route they can guarantee. The opponent chooses the slowest. As new routes appear, the guaranteed time can improve. Repeating until both outcomes and times stop changing gives the exact answer.')+
tip('Backward analysis is established. I implemented it separately from Slatton’s program and used it to check the second solver described next.'),
    'Implementation &nbsp;·&nbsp; exact.cpp and METHODS.md, “Complete wall layers.” Answers include the initial action.')

def stocks():
    a=''
    for i in range(11):
        x=6+58*i;c=P1 if i>=6 else P2
        a+=rect(x,25,51,45,c,5)+text(x+25.5,53,f'{i}',19,'white',700)
        a+=text(x+25.5,91,'P1' if i>=6 else 'P2',13,c,700)
    a+=text(7,15,'Walls available to P1',12.5,muted,600,'start')
    a+=line(350.5,17,350.5,97,ink,1.3,'stroke-dasharray="3 4"')
    return svg(648,101,a,'On 3 by 9 with P2 holding ten walls, P1 loses with zero to five and wins with six through ten.',104)
page('02 &nbsp; / &nbsp; Wall supplies','One number can replace a row',
'If a player can win with five walls left, giving that player a sixth wall cannot take the win away. They can simply ignore it.',
fig(stocks(),'Actual winners on 3×9 when P2 has ten walls. The first winning supply for P1 is six.')+
sub('Find the point where the result changes')+
para('My second solver used that observation in a different setting. Imagine six walls remaining in total. The split could be 0–6, 1–5, 2–4 and so on. If P1 wins at 4–2, P1 wins at 5–1 and 6–0 too. P1 can copy the strategy, and P2 has fewer options. I store just the first winning split. A second boundary for avoiding a loss preserves draws.')+
para('At a P1 turn the program takes the easiest winning requirement among the legal choices. At a P2 turn it takes the hardest one. It adjusts the counts whenever someone spends a wall. This replaces many separate games with one calculation using a few bits per boundary.')+
sub('What that bought in real games')+
para('On 6×6 I solved a total budget of 12. With at most ten walls per player, that single sweep covered all nine starting splits from 2–10 through 10–2. The 6–6 case gave the equal-stock answer. On 3×3, 4×4 and 5×5, I checked all **363 starting allocations** up to ten each, including 7,469 first moves.')+
para('I also checked all 121 allocations on each of 3×9 and 4×7. On both boards P1 needs exactly **six** to beat ten. On 3×9, every pairing in which both players start with six to ten has the same fastest result, **P1 in 35 via b2**. The extreme pairings pin down those in between.')+
call('The argument works when you strengthen one side and leave the other unchanged or weaker. Giving **both** players extra walls can change the winner either way.','warm'),
    'Evidence &nbsp;·&nbsp; threshold.cpp, attractor.hpp, supplies.csv, rectangles.csv, results/supplies.log, results/rectangles.log.')

page('02 &nbsp; / &nbsp; Engineering','How a large table fit on disk',
'The 6×6 ten-wall calculation counted 45.35 trillion positions. Saving one byte for every entry at once would require about 45 terabytes.',
sub('Keep the part that the next calculation needs')+
para('I split the possible wall slots into two groups. The walls in the first group identify a block of the table. The other group identifies entries within that block. Processing blocks in an order based on how many first-group slots were filled let me retire old data once no later calculation needed it.')+
para('The program reads small batches of child tables, updates running best and worst answers, then reuses the space. Several independent blocks can run at once. I saved checkpoints at block boundaries and tested interrupted runs against uninterrupted ones.')+
sub('Make neighboring data look alike')+
para('I reflected boards left to right, exchanged the players with a top-to-bottom reflection where valid, and kept exceptions when a reflected score could not be predicted exactly. I skipped impossible pawn squares. I also stored nearby squares and similar distances together, reversing direction on alternate rows so consecutive entries stayed close.')+
para('Repeated values became short runs. I tested different layouts and compression settings, including compressing independent chunks in parallel. In the fastest outcome solver, the processor updated many pawn-pair answers with one instruction. Sometimes the same instruction could update both a winning threshold and a nonlosing threshold.')+
label('One fixed sample of 607,100 layouts')+
bars([('Earlier disk method',16.86,16.86,'16.86 seconds'),('Parallel blocks + filter',7.89,16.86,'7.89 seconds')])+
tip('The faster combination used about 2% more output space in this test. Restart tests matched 1,753 files exactly. This is a measurement on a sample, not the speedup of an entire game.')+
call('Bit packing, vector arithmetic, compression and checkpointing are established techniques. The wall-block schedule, stock encoding, reflection exceptions and traversal experiments were engineering work for this solver.'),
    'Evidence &nbsp;·&nbsp; sweep.cpp, dual.hpp, results/teams-benchmark.log, results/test-teams.log, results/test-sequential.log.','tightpage')

page('02 &nbsp; / &nbsp; Results','Four winning starts on 6×6',
'With ten walls each, a step forward or any one of three walls wins. The other 49 first moves lose against perfect opposition.',
col(board(size=6,hi=['d2'],ghost=['a1h','e1h','d5h'],height=229,arrows=[('d1','d2',P1)],desc='6 by 6. The four winning openings with ten walls each are d2, a1h, e1h, and d5h.'),
    sub('How to read the picture')+para('Each dashed wall is a separate possible opening. Choose **one** of the walls or take the green step.\n\nFor the ten-wall result I counted almost eight billion wall layouts before folding reflections. The 45.35 trillion state count includes turns and divisions of stock. Some of those states need never occur in a real game.'),.66)+
tab('Walls each|P1 winning openings|Best time established',[
    '4|d2 only|Exactly 31 turns',
    '5|d2 only|By turn 41, possibly sooner',
    '6|d2, e1h, d5h|Shortest time open',
    '10|d2, a1h, e1h, d5h|Shortest time open'])+
sub('A second move you could actually play')+
para('With one through six walls each, or ten each, P1 can keep moving up the d file, jumping when needed, until P2 places the first wall. For each supply, 1,850 ways to reach that first wall led to just 850 different positions. I made a reply table for them.')+
para('With **five walls each**, start d2. Against almost every P2 reply, play d3 next. Against **c2h, d2h, c3h or b2v**, play e2 instead. The first two make d3 illegal. The other two leave it legal but losing. The same side step also illustrates why a solver needs more than a shortest-path rule.')+
sub('How I checked the large result')+
para('For ten walls each, a separate check reproduced the layout counts in all 21 layers. Using the saved one-wall data it recomputed 1,752 empty-board positions and all 53 first moves. That checks the final calculation and counts. I did not independently repeat all 45 trillion evaluations.')+
tip('I also settled Slatton’s suggested 7×5 test at ten walls each. P1 wins via d2, a1h, f1h, c4h, d4h, c3v or d3v. All 44 other starts lose.'),
    'Evidence &nbsp;·&nbsp; results/6-6-10.wdl, results/six10check.log, results/7-5-10.wdl, FIRSTWALL.md and firstwall.csv.')

G='d2 d6'
page('03 &nbsp; / &nbsp; Strategy search','Prove only what matters',
'The most useful change was to ask which parts of the board a strategy actually depends on. That let a single proof describe several positions at once.',
pair((board(history=G,height=181,hi=['d3'],arrows=[('d2','d3',P1)]),'**The proposed step**\n<br>d2 to d3'),
 (board(history=G+' a5h c6v',height=181,hi=['d3'],arrows=[('d2','d3',P1)]),'**Still possible**\n<br>These walls miss the edge.'),
 (board(history=G+' a5h c2h',height=181,hi=['d3']),'**Blocked**\n<br>c2h cuts the edge.'))+
para('To take that one step, the edge from d2 to d3 must stay open. Only **c2h and d2h** can cut it. Many details elsewhere are irrelevant to that step. A complete winning strategy is more demanding. A distant wall may spoil a move ten turns later.')+
sub('A list of promises the board has to keep')+
para('I gave each proof two lists. Some walls **must be present**. Others **must be absent**. The first list might include a wall that forces a sideways jump. The second protects the squares of a planned route, the landing of a jump or the space needed for a future wall.')+
para('At a chosen wall, I kept evidence that both pawns could still reach their goals. One option was two open paths. Another was a local detour reconnecting the endpoints of each newly cut edge. At an opponent turn I had to include every move that could become legal on any board allowed by the lists. Even adding a wall can create a new diagonal jump.')+
para('I combined the requirements of all those branches, then tried dropping unnecessary ones and checking the argument again. I also stored how many walls and turns the strategy needed and, where safe, a set of opposing pawn squares it could handle.')+
call('An ordinary memory table recognizes a board it has seen. This extension recognizes **a reason that still works on a changed board**. That is the difference between reusing an answer and merely trying an old move first.'),
    'Developed here &nbsp;·&nbsp; seek.cpp, zone.cpp, verify.cpp. See METHODS.md, “A proof can describe many positions.”','tightpage')

page('03 &nbsp; / &nbsp; Grouping replies','Pay for a wall before naming it',
'If the opponent can place 60 different walls, must the program start 60 different searches? Often it can start just one.',
sub('First, make an accounting entry')+
para('I charged the opponent a turn and one wall. Then I searched for a response without yet putting that wall anywhere. This is a private calculation inside the program. Quoridor itself still requires a real move.')+
variants([('Charge','Subtract the wall and the turn. Keep the current layout for the trial.'),('Compare','Which real placements preserve every condition in the trial proof?'),('Split','Investigate exceptions individually or in another group.')])+
para('Suppose 50 of the 60 legal placements leave every required edge and future action intact. The proof covers all 50. The other ten need answers. This is an illustration of the method. The split in a real position depends on the proof found.')+
sub('Keep the location uncertain for longer')+
para('I built a separate defensive solver that can carry several already-spent walls without naming all their locations. If a planned defense could conflict with one of them, the proof branches on the troublesome cases. Sometimes several alternative escape routes establish legality because any one obstruction still leaves a route. A different tool looks back at an earlier board before a wall was named and tests whether its proof still fits.')+
sub('Sometimes the order can change')+
para('Suppose the opponent has just one wall left. Against all their pawn moves I can answer with the same step. If the pawns stay suitably separated and the wall cannot cut my step, compare **wall → my step → their step** with **their step → my step → wall**. Both routes can reach the same situation in three turns. The wall-first player runs out of walls, which is why the next move must be a step.')+
call('I extended that argument to a common wall response too. Every use checks legality, jumps, time, remaining supplies and the next player. An illegal intermediate move breaks the shortcut.','warm'),
    'Developed here &nbsp;·&nbsp; METHODS.md, “Moving the last wall later,” “A common wall reply,” and “Postponing the location of an attack wall.”','tightpage')

page('03 &nbsp; / &nbsp; Pawn races','Who wins an empty-handed race?',
'Counting the steps left for each pawn is tempting. In one legal 9×9 position, the player six steps away beats the player five steps away by jumping into the other route.',
sub('A fast test has to know when to say “I don’t know”')+
para('I measured the shortest walk through open edges, imagining that the other pawn is invisible. Then I checked where the opponent could actually arrive in time to help, force a jump, change a bend in the path or occupy a finishing square. The program can work backward along all shortest routes together, reusing the calculation whenever routes meet.')+
label('A sample of 1,210,326 positions with both supplies empty')+
bars([('Short-race rule',695346,1210326,'695,346'),('Contact test',1184706,1210326,'1,184,706')])+
tip('The two tests overlap. The contact test settled 97.9% of this sample. Every verdict agreed with full backward analysis. Simply comparing distances gave 20,799 wrong answers, including 15 with disjoint shortest paths.')+
sub('Three results I derived and checked')+
lines(['**When the opponent has no walls**, a three-step lead is enough if you move next. If they move next, four steps suffice. There are legal standard-board examples where shaving one step off either margin fails.',
       '**When both supplies are empty on 9×9** and the shorter walk is at most four, favor the nearer pawn, breaking ties in favor of the player to move. There is one exception. If the shorter distance is four and the other player can jump immediately to distance three, that jump wins. A diagonal jump counts.',
       '**For a player trying to delay**, after the first jump it can be useful to shuttle back and forth along one edge. Under the general delaying strategy, the runner can save at most one turn over the ordinary distance.'])+
para('Imagine coloring the board like a chessboard. After a jump the defender steps onto the square the runner just left. Now the pawns are on the same color. After each pair of ordinary steps they still match, so the runner cannot jump again. Spending a turn on a wall or doubling back into the shuttle costs the time gained by jumping.')+
tip('These are sufficient rules with specific conditions. The larger search also checks individual fixed routes. I measured some stronger race tests as separate research rather than enabling every one in the production search.'),
    'Evidence &nbsp;·&nbsp; RACE.md, RESERVE.md, results/separation.log, results/halfrace.log and METHODS.md.','tightpage')

page('03 &nbsp; / &nbsp; Walls still available','When a wall cannot stop a runner',
'The rule that every player must have a path makes walls unusual weapons. Closing a tempting gap can be illegal precisely because it would work so well.',
sub('A corridor that cannot be cut')+
para('Take a proposed route. At each step, look at every wall that could close the next edge. If each such wall would disconnect the step’s starting square from the goal, the defender cannot close the edge while the runner still needs it. At a bend I also require that a straight jump is blocked, so the opponent cannot force the runner past the turn.')+
para('With those conditions, a simple route to the first goal square and a sufficient distance advantage, I can prove a win even if the other player has walls. If the runner moves first, the first edge needs no protection. I accounted separately for the possibility of the opponent occupying the finish.')+
sub('A smaller game inside the game')+
para('I tried taking the defending pawn out of the picture and leaving it the ability to delay or place a wall. The runner picks a route that survives the worst allowed obstruction. I then charge for possible pawn contact before accepting a win. A second version keeps the opponent’s distance and checkerboard color instead of every square it might occupy. These are conservative tests. They can decline to decide.')+
tip('The corridor rule applied to 23,024 of 679,906 reachable positions in eleven small games. All 23,024 results agreed with complete play. In a separate obstacle test, ignoring pawn contact would have led to 7,705 incorrect claims about the winner or time.')+
sub('There is always somewhere to spend a spare')+
para('For standard 9×9 I derived a geometric result. With **p walls down, up to 20**, at least **21 − p** further placements can be chosen together without separating any two squares that are currently connected. I analyzed the network made by the walls and the rim, counted isolated junctions and ruled out the tightest possible arrangement at the corners.')+
para('For example, with 18 walls down there are at least three places that are safe even in combination. Only two actual walls remain to be spent. One benefit is timing. A defender who wants both pawns on the same color can spend a wall to stay on the current square, provided it has a wall left. The placement can still change distances.')+
call('With at least two defender walls left, the runner can beat its walking distance against perfect defense only if it moves next and can jump immediately to cut the distance by two. With one defender wall, I found a counterexample. A pawn five steps away could finish in four turns even though it could not jump at the start.'),
    'Proofs and tests &nbsp;·&nbsp; CORRIDOR.md, OBSTACLES.md, DISTANCE-RACE.md, SAFEWALL.md and RESERVE.md.','tightpage')

page('03 &nbsp; / &nbsp; Search order','A good guess can save millions',
'If one move is enough to prove a win, finding it first can save the cost of disproving every bad move. A guess can guide a proof without becoming evidence.',
sub('What I reused')+
para('I recorded moves that worked in expensive searches. I tried them on replay, at a new time limit, with an extra wall per player or against a slightly different reply. A move that defeated one opposing wall often defeated a neighboring wall. If the old proof failed its conditions, only the move suggestion survived.')+
sub('How nearby positions voted')+
para('For a given pair of pawn squares and player to move, I kept up to 96 recent successful choices. Each wall difference counted for two points. If that difference lay on either current shortest path, it cost two more. A change of one wall in a player’s supply cost one. Each point halved the influence of that example.')+
para('For example, adding a distant wall and paying for it cost three points. Adding one across a shortest path cost five. The distant-wall example got **four times as much weight**. If an untried move won at least a quarter of the vote, the program could promote it. It still had to be legal and actually work.')+
label('7×7, four walls each · same stored suggestions and memory limits')+
bars([('Without voting',56207523,56207523,'56,207,523'),('With voting',41838901,56207523,'41,838,901')])+
tip('The bars count search visits. The reduction was 25.6%. CPU time went from about 89 to 65 seconds in this comparison. Both proofs passed the checker.')+
sub('Why replays look much faster')+
para('An earlier search for the 42-turn win visited 183.2 million positions, counting repeats. A later replay with recorded suggestions visited 40.9 million. Discovery still cost the first search, and some implementation details changed. The controlled voting test above is a cleaner comparison.'),
    'Evidence &nbsp;·&nbsp; OPTIMIZATION.md, results/similar-benchmark.log, results/stream-7-7-4-42.log and results/replay-7-7-4-42.log.')

fence='e1 d6 e2 d5 d2 d4 d2h d3 c3v e3 c5v'
page('03 &nbsp; / &nbsp; Defensive ideas','Sometimes block the next wall',
'Here orange can reach the goal in three steps. A single green wall could turn that into twelve. Orange can prevent the threat with a wall of its own.',
pair((board(history=fence,height=196,hi=['f3','f2','f1'],trail=[('f3 f2 f1',P2)]),'**The short route**<br>e3 → f3 → f2 → f1'),
     (board(history=fence,height=196,ghost=['f2h'],hi=['f3','f2','f1']),'**The threat**<br>f2h cuts both crossings.'),
     (board(history=fence+' f2v',height=196,hi=['f3','f2','f1']),'**The prevention**<br>f2v makes f2h illegal.'))+
para('The two walls would cross at their centers. Playing f2v now leaves the downward route open. I built a search rule that looks for large potential detours like this and tests walls that would make the most dangerous placement impossible.')+
sub('Four ways I widened the defense')+
lines(['**Prepare.** Instead of blocking the current shortest path immediately, I ranked walls by how well a second wall could slow the runner after their next likely step.',
       '**Learn from failure.** I remembered the opposing wall that broke an attempted defense. I went back a turn and tried crossing or overlapping that threat before the opponent could play it.',
       '**Race.** When blocking looked inadequate, I ran a small ordinary search for the defender to win first. I let it share earlier answers while keeping its own work limit.',
       '**Save the wall.** I tried a sideways move on the home row or a few forward steps. The other player may have to spend a wall to stop the counterattack.'])+
para('In six variations of the diagram, the old order settled none in 7.5 million visits. The automatic rule settled five in 1.87 million. On a different ten-wall test, learning which wall to prevent found a defense in 28,420 visits where the earlier search was still stuck after 5.95 million.')+
tip('The picture shows why the move is promising. I only accepted a strategy after checking all replies. My restricted searches could skip candidates on the side that needed one good move. If they found none, they reported an open question.'),
    'Developed here &nbsp;·&nbsp; FENCE.md, SPRINT.md, MARCH.md, results/test-preempt.log and results/test-steps.log.','tightpage')

page('03 &nbsp; / &nbsp; Experiments','Give more moves a small trial',
'A common failure was to give one attractive wall a huge amount of time while the successful wall waited further down the list.',
sub('First, simplify the race')+
para('I wrote a small routine that looked several walls ahead. It kept the defending pawn still and asked which obstacles could create the largest delay against a runner that can change routes. The simplified game ranks candidates. The original game decides whether they work. I used the ranking both to prepare a list before a search and to change course when the initial choices failed partway through one.')+
sub('Then test candidates in the real game')+
para('I gave many moves a short trial against a sample of replies. I kept the stronger choices, tried more replies, then gave a few finalists the whole list. In one setup I tested up to eight replies, then 17, then all replies for the finalists. I kept follow-up moves that had worked too. A small miss was a reason to try another route to a proof, never a reason to discard a legal opponent reply.')+
tab('Selected test|Earlier search|With the change',[
 'Look ahead, 7 tests|1 solved in 36.44M visits|6 solved in 15.73M visits',
 'Look ahead, 14 fresh tests|0 solved in 81.90M visits|13 solved in 10.63M visits',
 'Short trials, 2 hard tests|0 solved in 13.00M visits|2 solved in 4.53M visits',
 'Extend a barrier, 1 branch|89.98M visits|2.98M visits'],'sm')+
tip('M means million. The short-trial total includes ranking. Unfinished runs hit their limits. These small, deliberately difficult samples measure particular problems, so the factors cannot be multiplied together.')+
sub('Where the 30-fold improvement came from')+
para('On 7×7 with ten walls each, the sequence **d6h f1h b6h** leaves a barrier across four files near the top. I added suggestions to continue it with **f6h** where legal. With the same 293,413 original hints, the defense after d6h f1h went from 89,979,558 visits to 2,980,653. Both proved the same deadline. A simple geometric idea beat a great deal of searching on that branch.'),
    'Benchmarks &nbsp;·&nbsp; SCOUT.md, PILOT.md, CHAIN.md, results/test-survey.log, results/test-pilot.log and results/test-chain.log.')

page('03 &nbsp; / &nbsp; Verification','A second program checks the work',
'The searcher suggests a strategy. A separate checker reconstructs the obligations at every step. This let me change how the searcher guesses without weakening the standard of proof.',
sub('What is inside a certificate?')+
para('Imagine a numbered notebook. One line states the position or family of positions it covers, whose turn it is, the time and wall limits, and the reason it is true. The reason might be a legal winning move, a checked route, or a reference to earlier lines covering every possible response. The final claim has to cover the position asked about.')+
variants([('Generate','Write results as soon as the claims they require are ready.'),('Check','Rebuild moves, paths, stock changes and time limits.'),('Reduce','Keep only the claims used in the final argument. Check again.')])+
sub('Make the notebook fit')+
para('I switched from text to compact binary records. I recycled storage slots after their last use, and built a two-pass tool that marks the necessary earlier claims and copies only those. Later I added a waiting buffer. If an abandoned line was never used, it could disappear before the checker had to read it.')+
tab('Same five-wall search|Sent immediately|384 MiB buffer',[
 'Search visits|21,602,709|21,602,709',
 'Claims sent to the checker|4,945,235|2,306,058',
 'Bytes written|333,521,809|154,658,899',
 'CPU seconds including check|37.59|34.49'],'sm')+
tip('The buffer removed 53% of the records. The time saving was much smaller. MiB is a unit of computer memory, about a million bytes.')+
para('For the largest runs I sent the proof directly into the checker, keeping a receipt, settings, move hints and a digital fingerprint where available. A fingerprint identifies a particular file. Independent verification still requires the proof itself or a fresh replay.'),
    'Implementation &nbsp;·&nbsp; verify.cpp, tape.hpp, reduce.cpp, BUFFER.md, results/defer-benchmark.log and POLICY.md.','tightpage')

page('03 &nbsp; / &nbsp; Loops','Why repeating a board can be safe',
'Two pawns can step back and forth forever. Stopping at the first repetition and declaring a draw would overlook any winning exit from the loop.',
sub('What the checker is allowed to assume')+
para('I made the program record a temporary assumption when an exact position returned. The assumption says that the defender can keep surviving from here. Every place that used it has to carry that obligation forward. The checker releases it only when a real move connects back to a suitable earlier position and all the opponent’s exits have been covered.')+
para('The reason is easiest to see by counting turns. Surviving zero more turns is automatic. If a defended move leaves a position that can survive one fewer turn, the original position can survive this turn too. Following the loop consumes a turn, so repeating the argument proves survival for any finite number of turns. Simply copying the claim, or reflecting the board, consumes no time and cannot justify the assumption.')+
label('Four tests with a fixed deadline')+
bars([('Ordinary search',7771289,7771289,'7,771,289'),('Checked loop rule',4046376,7771289,'4,046,376')])+
tip('Visits fell 47.93%. Combined search and checking time fell from 16.35 to 9.05 CPU seconds. I tested the rule on nine small game graphs and rejected 1,317 damaged proof streams in the bounded tests.')+
para('I tested unlimited defenses separately against 268 questions in nine small games. The checker rejected 416 damaged or circular proofs. I also used the method to re-establish both defenses in Slatton’s 8×3 draw with three walls each.')+
sub('Two separate uses')+
para('For **a deadline**, the proof only has to keep the target from winning until that date in the game. With **no deadline**, every temporary assumption must be accounted for and the strategy must work forever. I wrote separate checks for those two statements. For a draw I need an unlimited defense for each player.')+
call('A line that loops is a useful illustration. The proof is the collection of answers to everything either player could do to leave the loop.'),
    'Evidence &nbsp;·&nbsp; CYCLES.md, INDEFINITE.md, results/cycle-benchmark.log, results/test-cycles.log, results/test-forever.log.','tightpage')

page('04 &nbsp; / &nbsp; 7×7 with five walls each','The openings I could rule out',
'On the empty board, P1 cannot force a win by turn 49 and P2 cannot force one by turn 52. If a win exists, the earliest possibilities are 51 for P1 and 54 for P2.',
sub('How far can P1 get by just running?')+
para('For the first question, P2 can answer all but two starts by walking to **d6**. If P1 blocks that step with c6h or d6h, P2 steps sideways to e7 or c7 respectively. The checker read 852,586,962 claims for this defense. A separate proof for P1’s defense through 52 used 322,531,324.')+
para('To look for an actual win, I gave P2 a concrete plan. If P1 walks twice, P2 advances to d6 and then d5. I started by testing long stretches of pawn moves. I then let P1 introduce a wall earlier and earlier, carrying forward the cases I had already settled.')+
tab('P1’s choices under this plan|What I established',[
 'Three pawn turns to begin|P2 wins by turn 60 even if P1 plays freely afterward.',
 'Two pawn turns to begin|P2 wins by 60 against nine of the ten sequences. Only d2 followed by d3 remains open.',
 'Straight ahead twice, then walls on both of P1’s next turns|P2 wins by 60 in all 4,920 legal histories. In 4,918 of them I proved a win by 54.'],'sm')+
sub('How I avoided proving the same thing twice')+
para('First I had P1 wait five of their turns before placing a wall. Of **22,752** ways to place a first wall on turn 11, only **540** positions were different after combining duplicates and reflections. P2 could finish immediately in 525. That left just 15 difficult cases. Letting P1 spend a wall on turn nine added 8,856 more histories. I reused the work for the later wall and checked the new possibilities.')+
para('After three P1 pawn turns there were 2,520 ways to put down the first wall on turn seven. Different walks often ended on the same square. Merging matching positions and their mirror images left **360**. In the last row of the table, 4,920 histories became **1,378** positions. Sometimes the boards only became identical one move later, after P2 moved to the same square in both games.')+
call('**A precise result inside the larger game.** Start with d2 d6 d3 d5. If P1 chooses c2h, P2 can play e5 and force a win on turn 54. P1 can prevent a faster loss. The hard part is that P1 has plenty of alternatives to c2h.'),
    'Evidence &nbsp;·&nbsp; LATE.md, FOUR7.md, THREE7.md, SIDE7.md, CENTER_PAIRS.md, results/verify-7-7-5-54.e5.log and results/verify-7-7-5-52.delay.log.','tightpage')

page('04 &nbsp; / &nbsp; 7×7 with five walls each','The wall behind the pawn',
'Here is the position from the cover. The first four moves bring the pawns toward the center. Then P1 puts a vertical wall near the bottom. It is P2’s turn.',
move(F)+
pair((board(history=F+' d6h',height=208),'**P2 places d6h and wins.**<br>The wall is behind P2, near P1’s goal.'),
     (board(history=F+' d4',height=208,hi=['d5'],arrows=[('d3','d5',P1,30)],desc='P2 moves to d4. P1 must jump from d3 to d5 to draw.'),'**P2 walks to d4 and gives up the win.**<br>P1 can now jump to d5.'))+
para('**With the wall**, P2 stays on d5. The wall closes two approaches to the top row. I checked a win by turn 60 against **all 69 legal replies**. This tells us d6h wins. Other moves could win too, and the fastest possible time here is unknown.')+
para('**After the step**, P1 has 73 choices. For 72 of them P2 can win by turn 60. In 61 of those cases P2 can begin by jumping to d2. The only saving move for P1 is the jump to **d5**. After that jump I checked two separate strategies, one for each player, that can avoid losing forever.')+
sub('One way the draw can play out')+
para('After the jump, start with P2 and play these ten moves. The final four moves shown in green can then repeat indefinitely.')+
move('c5h e5 e5h f5 f4v d3v d3 c2h c3 e5 &nbsp; → &nbsp; <span class="p1">d3 d5 c3 e5</span>')+
para('A tiny change can overturn this result. Replace the first wall c1v with **a3v** and the jump still draws. Replace it with **b2h** and the same jump gives **P1 a win by turn 59**. P2 needs to consider another reply to that wall.')+
tip('In a related test I fixed the next two pawn advances after the jump. Changing just the first wall among 66 legal choices gave 22 P1 wins and 44 P2 wins.'),
    'Evidence &nbsp;·&nbsp; DRAW7.md, draw-entry.csv, draw7.csv, results/draw-entry.log, results/draw-entry-a3v.log, RUSH.md and rush-winners.csv.','tightpage')

page('04 &nbsp; / &nbsp; 7×7 with five walls each','Where the search stopped',
'Three different first moves led to the same obstacle in the strategy I was testing. The board below shows that obstacle, with its mirror image understood.',
col(board(history=J,height=193,ghost=['c5h'],desc='P1 on d3 with four walls. P2 on d5 with five. The solid wall is b2h. The dashed wall c5h is a candidate P2 reply.'),
    para('All three lines reach the same position. P1 is on **d3** with four walls left. P2 is on **d5** with five and moves next.')+
    move('d2 &nbsp; d6 &nbsp; d3 &nbsp; d5 &nbsp; b2h<br>d2 &nbsp; d6 &nbsp; b2h &nbsp;d5 &nbsp; d3<br>b2h &nbsp;d6 &nbsp; d2 &nbsp; d5 &nbsp; d3')+
    tip('Reflect b2h to e2h for the other side. The dashed candidate reply is c5h.'),.56)+
sub('Two counts with very different meanings')+
tab('Opening moves|What the count measures',[
 '48 of 75 checked|A direct tally of P2 wins by turn 60, including two reflections. Other checked results cover narrower situations.',
 '72 of 75 in a draft|A proposed P2 strategy by turn 64. I combined earlier results across 59,025 distinct positions. The three starts still open in this plan were d2, b2h and e2h.'],'sm')+
para('The combined replay stopped at your request before it could validate the draft. Trying **c5h** at the position above left three of 68 replies unresolved in a further draft, **c3, d4 and d2h**. Either player might also do better earlier. The counts measure moves covered, and one missing move can be harder than all the others combined.')+
sub('How failed attacks produced real results')+
para('After **c5h e3**, I changed sides and attacked the proposed P2 plan. If P2 answers e5, P1 wins by 63 with d2h, checked against all 65 replies. If play continues **d4 e4 f4v**, P1 wins by 63 with f5h but loses by 64 after e5 e5h. After **d4 e4 e5h d2h**, P2 can instead win in exactly 45 more turns with c4.')+
call('**The five-wall opening remains unresolved.** A complete result would require both a solution to the remaining choices and a successful check of the combined strategy.','red'),
    'Checked &nbsp;·&nbsp; writeup/direct-coverage.csv, PIVOT7.md and results/pivot*.log. Planning only &nbsp;·&nbsp; draft/v1082.log, junction7.csv and v1219.log.','tightpage')

page('04 &nbsp; / &nbsp; 7×7 with ten walls each','One escape among forty choices',
'Doubling the supply creates a different game. I proved that P1 cannot force a win by turn 33 and P2 cannot force one by 36. That leaves turns 35 and 38 as the next tests.',
sub('What I finished at the next deadlines')+
para('Against the opening d2, P2 can respond **d2h** and keep P1 from winning through 35. I checked all 71 replies. For the other direction, P1 starts with **d6h**. That is enough to resist through 36. I then tried to extend it to 38.')+
col(mini_grid(70,55,10,124),
    para('**55 of the 70** possible P2 replies have checked defenses through turn 38. That includes all 33 horizontal walls, both pawn steps and 20 of the 35 vertical walls.')+
    tip('Each square represents one reply. The 15 tan squares are still open for this plan.'),.55)+
para('Deeper in two of those openings, exchanging the order of wall placements reduced 3,766 histories to 2,680 distinct positions. I verified every one of 1,936 replies across 35 smaller groups. Those results count toward their parent openings only when all the other required choices there are covered too.')+
sub('A position where I did finish the test')+
move(T)+
col(board(history=T,stock=10,height=203,ghost=['f2v'],desc='Each player has spent four walls. The dashed vertical wall f2v is P1’s only move keeping P2 from forcing a win by turn 38.'),
    para('Eight walls have gone down and neither pawn has moved. P1 has 40 choices. **Only the dashed wall f2v** prevents a forced P2 win by turn 38. I checked all 34 P2 replies to it, and P2 wins by 38 against each of the other 39 choices.\n\nIf P1 tries **e2h**, P2 must step sideways to **e7** for the fastest win, exactly 29 more turns. That is turn 38 of the game.'),.58)+
call('A move can be the only way to hold on through turn 38 and still lose later. The full ten-wall game remains open.','warm'),
    'Evidence &nbsp;·&nbsp; bounds.csv, results/verify-7-7-10-35.d2h-link.log, frontier38.csv, CROSS38.md, escape38.csv and breakthrough.csv.','tightpage')

page('05 &nbsp; / &nbsp; The standard game','What I proved on 9×9',
'Both players start with ten walls. Whoever wins against perfect defense, if anyone does, will have to work for it.',
col(board(size=9,walls=['d8h'],ghost=['e8v'],height=198,desc='P1 begins with d8h, which blocks P2 from stepping forward. The dashed wall e8v is P1’s most common second move in this defense.'),
    para('**To slow P1**, I covered all 131 openings. The checker accepted 679,779,994 claims ruling out a forced P1 win through turn 41. Against e2 specifically, P2 can reply d2h and hold through 43.\n\n**To slow P2**, P1 can start with d8h. I checked all 126 replies and 363,152,433 claims through turn 44. Against 105 replies the defense continues with e8v.'),.56)+
para('That leaves **43** as the first possible guaranteed finish for P1 and **46** for P2. The strategy after e2 rules that opening out for a P1 win in 43. It leaves 130 other starts to consider.')+
sub('What if P2 simply saves walls until P1 uses one?')+
para('I tried two versions of that idea. For each one I gave P2 every legal move consistent with the restriction and looked for a P1 strategy that could still win.')+
tab('Restriction on P2 throughout the game|What P1 can guarantee|With one fewer P1 wall',[
 'Never spend more walls in total than P1 has spent so far.|Win in 33 with just three walls.|P2 wins in 26.',
 'Place a wall immediately after a P1 pawn move at most once.|Win by 41 with just four walls.|P2 wins in 38.'],'sm')+
para('So any P2 strategy that avoids losing must sometimes get ahead in walls spent. It must also have a line where it answers pawn moves with walls at least twice. Those two requirements might arise in different games.')+
call('**An extra wall changes the question.** With five walls against four, P1 can force a win by 47. With six against five, P1 can win by 69. That second result means a standard P2 defense that lasts through 69 must sometimes use at least six walls.'),
    'Evidence &nbsp;·&nbsp; bounds.csv, opening44.csv, results/verify-9-9-10-43.e2.log, REPLY.md, reply-games.csv and ODDS.md.','tightpage')

page('05 &nbsp; / &nbsp; The longest forced game','Can the search ever end?',
'A friendly game can go on forever. If one side can force a win, how long could the other side make it take?',
label('Standard 9×9 &nbsp;·&nbsp; upper limits if a forced win exists')+
bars([('Earlier formal bound',215082,215082,'215,082 turns'),('This analysis',139893,215082,'139,893 turns')])+
tip('The earlier bound comes from 1GeV’s proof in Lean, a language that checks mathematical arguments. I wrote a mathematical argument and checked its arithmetic with Python. My refinement has not been formalized in Lean.')+
sub('Count the positions a perfect game could pass through')+
para('Imagine writing the shortest guaranteed time to victory on every winning position. Now follow a game where the winner finishes as fast as possible and the loser delays as long as possible. The number drops by exactly one each turn. The identical position can never reappear, since it would need two different numbers.')+
para('There are at most 21 stretches with the walls fixed. Inside each stretch, count possible pairs of pawn locations and the player to move. I tightened that count near the goals. For example, when a pawn has an open edge straight to its goal, either the stretch ends very soon or the game does. Even if the goal square is occupied and both side exits are blocked, a retreat can set up a winning jump.')+
sub('One shortcut connects two stretches')+
para('Suppose the winning player ends a stretch by placing a wall. Later, the pawns return to squares they occupied earlier, with just that wall added and the other player to move. If the winner could have placed that same wall on the earlier turn and reached the later position directly, the intervening moves would have been wasted. A fastest strategy rules out that duplication.')+
para('I combined those exclusions with symmetry at the start, the final pawn race, and a count of the ways the two players could spend their walls. The resulting ceiling is **139,893 for P1** or **139,892 for P2**, who moves only on even turns.')+
call('This bound says that a finite test exists. It gives no reason to expect the real answer to be near the ceiling. Even the much smaller tests on page 26 took billions of search visits.','warm'),
    'Earlier work &nbsp;·&nbsp; '+citation(lean,'1GeV, PhaseHorizon.lean')+'. Refinement &nbsp;·&nbsp; HORIZON.md, horizon.py and results/horizon.log.','tightpage')

page('05 &nbsp; / &nbsp; Negative results','When the clever idea was slower',
'I tested improvements against the same questions wherever possible. A change could make one part of the program look excellent and slow down the whole calculation.',
sub('A saved answer can be too specific')+
para('If I already have a winning wall in memory, why spend time looking for something else? Because the old proof may depend on 20 exact walls. A different move might depend on just two. The second proof can then answer many more of the opponent’s choices one level up.')+
label('Five three-wall tests &nbsp;·&nbsp; visits, including repeated positions')+
bars([('Ordinary order',2225146,4471440,'2,225,146'),('Saved pawn moves first',2050127,4471440,'2,050,127'),('Saved walls first',4471440,4471440,'4,471,440'),('Rank by reuse',2016675,4471440,'2,016,675')])+
para('I tried ranking stored answers by the replies they covered for each new condition they added. It reduced visits, but the ranking itself took time. The trial used **4.30 CPU seconds** against **3.42** for the simpler method. I kept the simpler version for full proofs.')+
sub('What else fell short?')+
lines(['**A very accurate special case.** The two-wall delaying rule applied in 97,113 of 97,714 sampled cases on 9×9. Existing tests already handled most of them. The best setting saved just **0.24%** of visits on five complete searches.',
       '**Trying to predict the cheapest proof.** I tried two versions of proof-number search, a standard technique that favors branches estimated to need fewer missing answers. Both visited more positions on each of five complete tests.',
       '**Learning from examples.** I tested models that ranked moves or scored positions, as well as simpler votes. Scores could steer the search. None could certify a result. I did not train an AlphaZero system.',
       '**Combining two useful shortcuts.** Grouping pawn locations while also leaving walls unnamed saved about 1.5% in one test through turn 31. The combination could cost extra work by turn 35.'])+
tip('Once distant walls affect a jump or a future defense, the conditions pile up. A strategy may eventually work on only one layout. That limits the gain from sharing.'),
    'Experiments &nbsp;·&nbsp; OPTIMIZATION.md, RESERVE.md, results/cache-test.log and results/proof-number-benchmark.log.','tightpage')

page('05 &nbsp; / &nbsp; Engineering','Where the other savings came from',
'Once the program was finding good strategies, I still had to make each check cheap, reduce the data it saved and share work between jobs.',
sub('Keep a route until a wall cuts it')+
para('Adding a wall can never shorten an ordinary walk. If the pawn has stayed put and my previous shortest path is still open, it must still be shortest. I reused those paths and tested many edges at once by storing yes-or-no answers as bits. In a separate replay test, faster legality checks gave the same decisions and error messages on 23,473 examples in 1.23 CPU seconds instead of 9.14.')+
sub('Share work between questions')+
para('I put related starting positions in one queue. Each could use the proofs and hints found for the others. I also tried comparing every new proof with waiting questions, and starting a group with only the walls they had in common. A partial match became a suggestion. Only a complete match could settle a question.')+
tab('Change tested|Question or sample|Search visits before → after',[
 'Share earlier wall answers|9×9, deny P1 by 35|4,801,272 → 1,568,144',
 'Look back past several walls|9×9, deny P2 by 40|10,822,804 → 6,152,099',
 'Reuse detours and spare walls|9×9, deny P1 by 35|2,394,952 → 2,027,856',
 'Share results in a batch|48 small questions|43,868 → 10,828'],'sm')+
tip('These were separate experiments with different starting settings. The first row took 19.78 CPU seconds before and 6.45 after, including checking. The rows cannot be added together.')+
sub('Pack data for the board in front of us')+
para('On 7×7 there are 72 candidate walls. I packed each list of conditions into 64 bits plus eight more, tested eight candidates at a time, then checked the final eight bits for every survivor. One table shrank from **147.72 to 105.51 MiB**, with similar speed.')+
para('I also saved only the move hints that a replay actually consulted. On 48 positions a 215 MB guide became 265 KB, then 45 KB after compression. It reproduced exactly the same proof stream, including the two questions still open.') ,
    'Evidence &nbsp;·&nbsp; BANK7.md, POSITIONS.md, REPLAY.md, results/replay-speed.log and results/test-{reuse,prior,delay,positions}.log.','tightpage')

def frontier_table():
    m={}
    for row in csv.DictReader(open('bounds.csv')):
        if row['claim']!='cannot force by':continue
        k=(int(row['width']),int(row['walls_each']),row['target'])
        m[k]=max(int(row['plies']),m.get(k,0))
    rows=[]
    for k in range(5,11):
        row=[k]
        for n in range(6,10):
            if n==6 and k in (5,6,10):row+=['<span class="p1">P1 wins</span>']
            else:row+=[str(m[n,k,'P1'])+' / '+str(m[n,k,'P2'])]
        rows.append(row)
    return tab('Walls each|6×6|7×7|8×8|9×9',rows)

page('05 &nbsp; / &nbsp; Limits','The remaining square boards',
'Each pair of numbers shows how long a forced win has been ruled out. The first is for P1, the second for P2. These are turns in the game, counted from the start.',
frontier_table()+
para('For example, **49 / 52** says that P1 has no strategy guaranteed to finish by 49, and P2 has none guaranteed to finish by 52. The two defenses can start with different moves. They need never meet in one actual game.')+
para('The larger numbers on some boards reflect where I invested more search effort and where I found better strategies. They do not establish that the actual games take longer. The 21 pairs in this table correspond to the 21 open cells on '+go(7,'page 7')+'.')+
sub('What I learned from unequal supplies')+
para('On every square board from 3×3 through 9×9, I also tracked each player’s supply separately, from zero to ten. That gives 7 × 11 × 11 = **847** combinations. I established **718** winners and **399** exact lengths. This includes many of the equal-wall games, so adding it to the count of 226 would count some games twice.')+
para('On both 7×7 and 9×9, when at least one player has four walls or fewer, **P1 wins exactly when P1 has more walls**. Equal supplies in this range favor P2. Every other case in this statement follows from the equal-stock and one-extra-wall proofs, since a player can leave extra walls unused.')+
call('On 5×5 there is a different rule. P1 wins if P1 has at least five walls or more walls than P2. Otherwise P2 wins. On 6×6 and 8×8 there are cases where an extra wall still leaves P2 losing.'),
    'Data &nbsp;·&nbsp; bounds.csv, supplies.csv, ODDS.md, outcomes.csv and results/supplies.log. The optional overview.html lets you select individual games.','tightpage')

U='d2 d6 c5v d5 d4h e5 d3 f5 f4h f6 c3 c3h'
page('06 &nbsp; / &nbsp; A closer look','The one reply that took four more turns',
'Here is a concrete reason why the last few openings were so difficult to interpret. On this 7×7 board with five walls each, the program found a win against 60 of 61 responses.',
move(U)+
col(board(history=U,height=227,hi=['b3'],arrows=[('c3','b3',P1)],desc='P1 on c3 can step left to b3. That is the only move preventing a P2 win by turn 60.'),
    para('The first 12 turns have already been played. P1 is on **c3**, with two walls left. P2 is on **f6** with four. It is P1’s turn.\n\nFor 60 choices, P2 wins by turn 60. The troublesome move is just a step to the left, **b3**. I first tried spending more work on this case under the same deadline. Then I changed the question.'),.66)+
sub('Could the deadline itself be wrong?')+
para('I searched for a longer winning strategy and then shortened it. I also switched sides and asked P1 to show that a quicker win was impossible. This produced a pair of checks after b3.')+
tab('Who supplies the proof?|What the checker accepted',[
 'P1, trying to survive|P2 cannot guarantee a win by 62, whatever P2 plays.',
 'P2, trying to win|The wall a3h forces a win by 64.'])+
para('Together they give an exact result for the pictured position. P1 can stretch the game to turn **64**. P2 can force it to end by then, which means **52 more turns** from the picture. The other 60 answers remained valid at the longer deadline.')+
call('No amount of computing time could have produced a correct P2 win by 60 in this position. The strategy had to change earlier, or the deadline had to change. This is why a count such as 60 out of 61 gives no reliable estimate of time left.','warm'),
    'Checked example &nbsp;·&nbsp; OUTSIDE64.md, outside-entry.csv and results/outside-entry.log. The combined check accepted 229,474 claims.')

page('06 &nbsp; / &nbsp; A closer look','Which differences can I ignore?',
'The safest way to save work is to show exactly why a difference cannot change a claim. I used several different tests, from comparing entire boards to counting possible obstructions.',
pair((board(history='a3v d6 a6h',height=172),'**a3v d6 a6h**'),
     (board(history='a6h d6 a3v',height=172),'**a6h d6 a3v**'))+
para('Here the first and third moves trade places. The pawn positions, next player, wall layout, supplies and time agree. The histories are interchangeable from now on. But **a3v d6 c6h** cannot be reversed this way. Playing c6h first blocks the step to d6. This is why the checker plays every proposed move in its new order.')+
sub('How to use an old proof without trusting it blindly')+
para('I imported completed arguments, replaced their internal references with new ones, and checked the whole result again. For a reflected 7×7 position, the required new search took one visit. The checker still had to inspect **6,160,770** claims. An ordinary hint, in contrast, supplied only the first move to try.')+
sub('What if I know a wall was spent, but not where?')+
para('Suppose I have two possible detours. If only one unnamed wall is present, it can spoil both only if its slot appears on both lists of obstructing walls. I could keep just the overlap as possible exceptions, plus any walls directly conflicting with my move. If the opponent had already placed the exact wall I wanted, some proofs let me spend a spare elsewhere and use that wall as part of my plan.')+
para('I also allowed a known wall to move back into the group of unnamed ones when the receiving proof had room for the extra uncertainty. No physical wall moved. These checks let the same proof work for more layouts, including layouts reached in another search.')+
tip('Another protection against false matches was to compare the full position after looking it up. Two boards can be sent to the same storage slot. They still have to pass the actual comparison.'),
    'Details &nbsp;·&nbsp; ORDER.md, METHODS.md on proof imports and unknown walls, results/test-import.log, results/test-import-order.log.','tightpage')

def scanfig():
    s=''
    for i,depth in enumerate((2,4,6)):
        x=51+220*i
        for row in range(7):
            for j in range(7):
                fill=('#d7ebe5' if row<depth else '#f3eddf')
                s+=rect(x+j*19,5+(6-row)*19,17.4,17.4,fill,1.3)
        for cx,cy,dc,dr in ((1,1,2,0),(4,0,0,2),(4,3,2,0),(1,3,0,2),(2,5,2,0)):
            if cy+dr>depth:continue
            u=x+cx*19-1;v=5+(7-cy)*19-1
            s+=line(u,v,u+dc*19,v-dr*19,ink,3.8)
        y=5+(7-depth)*19-1
        s+=line(x-8,y,x+138,y,P2,2.4,'stroke-dasharray="4 4"')
        s+=text(x+65,159,'After '+str(depth)+' rows',13.5,ink,600)
    return svg(664,167,s,'A simplified row scan in three stages. Green rows are processed. The dashed line marks the moving boundary.',155)

page('06 &nbsp; / &nbsp; A closer look','How I counted the unvisited boards',
'The count of 676 quadrillion reachable 7×7 positions on page 8 came from adding groups together. It did not require a separate calculation for every finished board.',
fig(scanfig(),'The green area has been counted. The dotted line shows which connections matter for what comes next. The real scan advances one square at a time.')+
sub('Keep a running total for each kind of boundary')+
para('As I moved up the board, I tried leaving each junction empty or adding either kind of wall where it fit. I remembered which squares along the boundary were connected through the area below, which could reach the bottom, how many walls I had used, and enough information about the pawns and nearby walls to finish the tests.')+
para('If two partly filled boards left exactly the same information for the rows above, every future completion counted for both. I added their counts and continued only once. This is a standard counting technique called **dynamic programming**. I designed the information it needed for this particular question.')+
sub('The extra check that turns a layout into a possible game')+
para('With no walls, I checked that both players can get to every allowed pair of squares with either player next. When both have spent the same positive number of walls, imagine walking to the right squares first and then alternating the placements. Every partial set of those walls preserves at least the paths that survive on the final board.')+
para('If the spending differs, one pawn can often step back and forth while the other player spends walls. I showed when to leave a wall until last so the shuttle edge stays open. The exceptional case is a last mover who has spent no walls while the other has spent some. That player must have a legal incoming pawn move.')+
call('**A separate check.** With both pawns still on their starting squares I counted layouts by tracking open routes, then again by tracking barriers. The totals agreed at every wall count, summing to 34,693,843,084,783 layouts through 20 walls.'),
    'Counting argument &nbsp;·&nbsp; REACHABILITY.md, count.py, reachable.cpp, reachability.py, auditreachable.cpp and results/reachable.dat.','tightpage')

page('06 &nbsp; / &nbsp; A closer look','Would more computing power help?',
'Yes, for parts of this work. The hard part was knowing whether a long search was building a useful strategy, repeating an old one or trying to prove something false.',
sub('What I actually ran')+
para('I used the existing Linux workspace with a CPU allowance equivalent to four cores, 16 GiB of memory and a 32 GiB disk. I rented no additional machines. I ran independent searches in parallel, split opening replies between workers, and used more than one CPU core for independent pieces of the backward tables.')+
para('Splitting a job has a cost. Separate workers can discover the same subproblem without knowing it. If 74 replies take a minute and the last takes a day, having 75 workers still leaves a day of waiting. I also ran related cases together to share answers, revisited the hard ones with larger limits and preserved partial results when the checker could confirm them individually.')+
sub('What a larger laptop could change')+
para('I prepared a portable C++ version, including a way to split work across machines. I tested it on Linux with the specialized search instructions disabled. A 32 GB M4 MacBook Pro would have more memory for independent jobs and saved answers. I did not benchmark a physical Mac. The largest table builder used special x86 processor instructions called AVX-512, so that part would need a different implementation on Apple Silicon.')+
label('A real bottleneck &nbsp;·&nbsp; 2,239 selected five-wall positions')+
tab('Pass|Starting questions|P2 wins by 60 proved|Visits',[
 '1|2,239|2,139|10,300,393',
 '2|100|92|25,478,723',
 '3|8|7|35,044,829'],'short')+
para('The eight hardest questions consumed over three times as many visits as the entire first pass. For the last one I reversed the test. P1 could actually survive through turn 60. That discovery ruled out the proposed plan for that deadline.')+
call('I stopped the remaining searches and verification runs at your request. There is no reliable completion date or percentage for the unfinished games.','warm'),
    'Details &nbsp;·&nbsp; APPLE.md, split.py, results/test-split.log, results/portable-benchmark.log, POSITIONS.md and third-wall.csv.','tightpage')

page('07 &nbsp; / &nbsp; Evidence','How to check the work',
'You can read the tables without running any code. The companion archive also includes complete examples of what the independent checkers read.',
sub('Three levels of evidence')+
lines(['**A line of play** shows one possible game. It helps you see the strategy, but the opponent had other choices.',
       '**A checker receipt** records the exact question, the verdict and the number of records processed. It documents what a completed run accepted. Rechecking it from scratch requires the underlying proof or regenerating the run.',
       '**A proof file** contains the evidence needed by the checker. For a timed win, look for a second file establishing that the same winner cannot guarantee an earlier finish.'])+
sub('An example included in the download')+
para('For 7×7 with four walls each, the checker accepts 485,237 records denying P2 a win by 40 and 2,565,879 proving a win by 42. The following optional commands use a 64-bit Linux system with a C++20 compiler and the zstd decompressor, from the extracted folder.')+
move('g++ -std=c++20 -O3 verify.cpp -o check<br>zstd -qdc proofs/7-7-4-40.live.qb.zst | ./check<br>zstd -qdc proofs/7-7-4-42.live.qb.zst | ./check')+
tip('The two verdicts should read NO_WIN_WITHIN_BOUND and WIN, respectively, both with P2 as the target. No search program or network connection is needed for these two files.')+
sub('How I checked the checkers')+
para('For small games I wrote another checker that rebuilds each decision from the moves. I checked all 33 equal-stock games on 3×3, 4×4 and 5×5, covering over 237 million explicit replies. A separate test compared 12 complete game graphs with 618,278 reachable positions, and rejected 334 invalid strategies and 14 damaged tables.')+
call('The archive includes the 33 small-game pairs, the 7×7 example above, records, programs and technical notes. Some large proofs went straight into the checker, so the archive cannot independently replay every reported result. The **draft** folder is planning material only.','warm'),
    'Start with START-HERE.txt. Verification &nbsp;·&nbsp; verify.cpp, checkplan.cpp, POLICY.md, policies.csv, results/test-policy.log and results/policies.log.','tightpage')

page('07 &nbsp; / &nbsp; Sources','Where the ideas came from',
'The work began with one article. The useful distinctions are which results were already public, which methods were established, and which details I developed or tested for this project.',
sub('The original article and related work')+
tab('Source|What I used it for',[
    [citation(slat,'Grant Slatton, <i>Solving Quoridor</i>')+' and '+citation(repo,'code'),'The reference table, conventions, wall reachability maps, compact board representation, symmetry, proof search, move ordering and the 8×3 draw.'],
    [citation(nap,'napolocreed / quoridor_3x9'),'Earlier 3×9 results. The two missing entries in Slatton’s table are an independent reproduction of known winners.'],
    [citation(jh,'jh85 / smallgames'),'Earlier work on small variants using wall layers, including the 7×7 four-wall result.'],
    [citation(nt,'Not-Ethan / barricades'),'A further precedent for solving by working backward through fixed wall layouts.'],
    [citation(gev,'1GeV / quoridor-research'),'Prior work on defense, proof checking and the '+citation(lean,'215,082-turn formal bound')+'.']],'sm smallfirst')+
sub('What I added in this project')+
para('I independently computed the table and the answers after every first move, filled the gaps, extended the board and supply comparisons, and built the two whole-board solvers and their storage system. I developed the particular rules for reusing a strategy under wall changes, postponing wall locations, exchanging turns, certifying races and checking loops. I also measured different ways to choose moves, compress the evidence and recover useful answers from unfinished searches.')+
para('The results I would single out are the four winning starts on 6×6 with ten walls, the precise 7×7 examples where the right move changes a loss into a draw or a draw into a win, and the checked limits on standard play. The technical files give assumptions and tests that the diagrams leave out. Independent work elsewhere may overlap these contributions.')+
call('**The bottom line.** Every question mark in the original table is filled. The most useful shortcut was learning how to check when one answer applies to many boards. On the hardest boards, the exceptions still decide the game. The unrestricted 7×7 five-wall opening and standard 9×9 remain open in this work.'),
    'Companion reading &nbsp;·&nbsp; METHODS.md for the proof rules, OPTIMIZATION.md for comparisons and README.md for the research record.','tightpage')

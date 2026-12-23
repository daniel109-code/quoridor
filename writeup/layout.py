from pathlib import Path
from html import escape
import re,csv,math
from seven_order import play
P1='#006e68';P2='#b8492c';ink='#182f3a';sand='#f3ebdc';muted='#54717d';gold='#bd8121'
pages=[]
def rich(s):
    s=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',s)
    s=re.sub(r'`([^`]+)`',r'<code>\1</code>',s)
    return s
def para(s):
    return ''.join('<p>'+rich(t.strip())+'</p>' for t in s.strip().split('\n\n') if t.strip())
def sub(s):return '<h3>'+rich(s)+'</h3>'
def call(s,kind=''):return f'<aside class="{kind}">'+rich(s)+'</aside>'
def tip(s):return '<p class="caption">'+rich(s)+'</p>'
def label(s):return '<div class="label">'+s+'</div>'
def pill(i):return f'<span class="p{i}">P{i}</span>'
def tab(head,rows,cls=''):
    def cells(r,tag='td'):
        if type(r)==str:r=r.split('|')
        return '<tr>'+''.join('<'+tag+'>'+rich(str(i))+'</'+tag+'>' for i in r)+'</tr>'
    return '<table class="'+cls+'"><thead>'+cells(head,'th')+'</thead><tbody>'+''.join(cells(r) for r in rows)+'</tbody></table>'
def col(a,b,r=1.0,extra=''):
    return f'<div class="columns {extra}" style="grid-template-columns:{r}fr 1fr"><div>{a}</div><div>{b}</div></div>'
def fig(svg,cap=''):return '<figure>'+svg+('<figcaption>'+rich(cap)+'</figcaption>' if cap else '')+'</figure>'
def bars(rows):
    a='<div class="bars">'
    for u,x,y,v in rows:
        a+=f'<div class="brow"><span>{u}</span><div class="track"><i style="width:{100*x/y:.3f}%"></i></div><b>{v}</b></div>'
    return a+'</div>'
def variants(labs):
    return '<div class="steps">'+''.join('<div><span>'+h+'</span>'+rich(t)+'</div>' for h,t in labs)+'</div>'
def move(s):return '<div class="moves">'+s+'</div>'
def lines(xs):
    return '<ul>'+''.join('<li>'+rich(s)+'</li>' for s in xs)+'</ul>'
def citation(url,txt):return f'<a href="{url}">{txt}</a>'
def go(i,s):return citation('#p%d'%i,s)
def svg(w,h,inner,caption='',height=190):
    return f'<svg role="img" aria-label="{escape(caption,quote=True)}" viewBox="0 0 {w} {h}" style="height:{height}px;max-width:100%;display:block;margin:auto" xmlns="http://www.w3.org/2000/svg"><title>{escape(caption)}</title>'+inner+'</svg>'
def text(x,y,s,size=13,c=ink,weight=600,anchor='middle',more=''):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{c}" font-size="{size}" font-weight="{weight}" {more}>{escape(s)}</text>'
def rect(x,y,w,h,fill,rx=3,stroke='none',sw=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def path(d,c,sw=2,extra=''):
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'
def line(x,y,x1,y1,c,sw=2,extra=''):return path(f'M{x} {y}L{x1} {y1}',c,sw,extra)
def board(size=7,history='',stock=5,pawns=None,walls=None,arrows=(),hi=(),ghost=(),labels=True,height=246,desc='',trail=()):
    if type(size)==int:w=h=size
    else:w,h=size
    if history:
        assert w==h==7
        q=play(history.split(),stock=stock)
        pawns,walls=q.pawns,q.walls
    if pawns is None:pawns=[chr(97+w//2)+'1',chr(97+w//2)+str(h)]
    if not walls:walls=[]
    cell=34;l=21 if labels else 2;top=6
    def point(s):
        return l+(ord(s[0])-97+.5)*cell,top+(h-int(s[1])+.5)*cell
    b=''
    b+=rect(l,top,w*cell,h*cell,'#dcd7ca',3)
    for i in range(w):
        s=chr(97+i)
        if labels:b+=text(l+(i+.5)*cell,top+h*cell+15,s,13,muted)
        for j in range(1,h+1):
            x,y=point(s+str(j))
            if labels and not i:b+=text(10,y+4.4,str(j),12.8,muted)
            fill='#fbf8f0'
            if j==h:fill='#d5ece6'
            if j==1:fill='#f8e1d6'
            if s+str(j) in hi:fill='#ffdb86'
            b+=rect(x-15.6,y-15.6,31.2,31.2,fill,2)
    for i,p in enumerate(pawns):
        if not p:continue
        x,y=point(p)
        b+=f'<circle cx="{x}" cy="{y}" r="12.4" fill="{[P1,P2][i]}" stroke="white" stroke-width="1.7"/>'
        b+=text(x,y+4.9,str(i+1),14,'white',750)
    for m in [*walls,*ghost]:
        x,y=point(m)
        c=ink if m not in ghost else gold
        e='' if m not in ghost else 'stroke-dasharray="7 5"'
        if m[-1]=='h':b+=line(x-13.5,y-17,x+47.5,y-17,c,5.6,e)
        else:b+=line(x+17,y+13.5,x+17,y-47.5,c,5.6,e)
    for seq,c in trail:
        b+=path('M'+' L'.join(f'{x} {y}' for x,y in map(point,seq.split())),c,3,'stroke-dasharray="3 5"')
    for s,t,c,*opts in arrows:
        x0,y0=point(s);x1,y1=point(t);u=(x1-x0);v=(y1-y0);d=math.hypot(u,v);u/=d;v/=d
        bend=opts[0] if opts else 0
        if bend:
            x=x0+(x1-x0)*.5-v*bend;y=y0+(y1-y0)*.5+u*bend
            b+=path(f'M{x0-v*11} {y0+u*11} Q{x} {y} {x1} {y1}',c,3.2)
            u=x1-x;v=y1-y;d=math.hypot(u,v);u/=d;v/=d
        else:b+=line(x0+u*13,y0+v*13,x1,y1,c,3.2)
        b+=path(f'M{x1-u*6+v*5} {y1-v*6-u*5} L{x1} {y1} L{x1-u*6-v*5} {y1-v*6+u*5}',c,3)
    if not desc:desc=f'{w} by {h}. Player 1 on {pawns[0]}, player 2 on {pawns[1]}. Walls '+(' '.join(walls) or 'absent')+'.'
    return svg(l+6+cell*w,top+(21 if labels else 6)+h*cell,b,desc,height)
def page(part,title,lead,body,evidence,theme=''):
    i=len(pages)+1
    pages.append((part,title,lead,body,evidence,theme))
    return i
def heat():
    data=list(csv.DictReader(open('outcomes.csv')))
    a={(int(i['width']),int(i['height']),int(i['walls_each'])):i for i in data}
    rows=[]
    for n in range(3,10):
        row=[f'{n}×{n}']
        for k in range(11):
            x=a.get((n,n,k))
            if x:
                pl=x['winner'][-1];dist=x['exact_plies']
                row.append(f'<span class="val p{pl}">P{pl}<small>{dist or "✓"}</small></span>')
            else:row.append('<span class="val op">·</span>')
        rows.append(row)
    return tab(['Each',*range(11)],rows,'heat')
def allocation(w,h):
    data=list(csv.DictReader(open('rectangles.csv')))
    return data[0]
def mini_grid(n,covered,cols=10,height=101):
    cell=18
    return svg(cols*cell,math.ceil(n/cols)*cell,''.join(rect(i%cols*cell+2,i//cols*cell+2,14,14,P1 if i<covered else '#e6d6bc',3) for i in range(n)),f'{covered} of {n}',height)
def render():
    css=Path('writeup/style.css').read_text()
    html='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>The race to solve Quoridor</title><style>'''+css+'</style></head><body>'
    for i,(part,title,lead,body,evidence,theme) in enumerate(pages,1):
        header=f'<header><a href="#p2">QUORIDOR &nbsp; / &nbsp; FIELD NOTES</a><span>{part}</span></header>'
        footer=f'<footer><div>{rich(evidence)}</div><a href="#p2">{i:02} / {len(pages)}</a></footer>'
        html+=f'<section id="p{i}" class="sheet {theme}">{header}<main><h1>{title}</h1><p class="lead">{rich(lead)}</p>{body}</main>{footer}</section>'
    html+='</body></html>'
    Path('Quoridor-explained.html').write_text(html)
    print(len(pages),'pages',len(html),'characters')

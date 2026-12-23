from report import *
from playwright.sync_api import sync_playwright
import sys
render()
with sync_playwright() as runtime:
    browser=runtime.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--disable-dev-shm-usage','--no-sandbox','--disable-background-networking'])
    doc=browser.new_page(viewport={'width':1050,'height':1410},offline=True)
    doc.set_content(Path('Quoridor-explained.html').read_text())
    doc.emulate_media(media='print')
    doc.evaluate('document.fonts.ready')
    vals=doc.evaluate('''() => [...document.querySelectorAll("section")].map(s=>{let b=s.getBoundingClientRect(),t=s.querySelector("main").lastElementChild.getBoundingClientRect(),f=s.querySelector("footer").getBoundingClientRect();return [Math.floor(Math.min(b.bottom-f.height-34,f.top)-t.bottom),Math.round(f.bottom-b.bottom+34),Math.round(s.scrollWidth-s.offsetWidth)]})''')
    print('Free pixels',[(i+1,vals[i][0]) for i in range(len(vals))])
    print('Overflow',[(i+1,t) for i,t in enumerate(vals) if t[1]>1 or t[2]>1])
    if '--pdf' in sys.argv:
        doc.pdf(path='Quoridor-explained.pdf',tagged=True,outline=True,prefer_css_page_size=True,print_background=True)
    if '--mobile' in sys.argv:
        doc.emulate_media(media='screen')
        for w in [360,410,760,1024]:
            doc.set_viewport_size({'width':w,'height':1000})
            print('screen',w,doc.evaluate('''() => [document.body.scrollWidth,[...document.querySelectorAll("section")].filter(s=>s.scrollWidth>s.offsetWidth+1).map(s=>s.id)]'''))
    browser.close()

# -*- coding: utf-8 -*-
import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8652; OUT='/workspace/downloads/am109'
VER = os.environ.get('AM_VER', '20270103am109')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
class Srv:
    def __init__(self,port):
        http.server.ThreadingHTTPServer.allow_reuse_address=True
        self.h=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Q,directory=ROOT))
        threading.Thread(target=self.h.serve_forever,daemon=True).start(); time.sleep(0.4)

async def boot(pg, port, ver, url='index.html', mobile=False, init_extra=''):
    errs=[]
    pg.on('pageerror', lambda e: errs.append('PE '+str(e)[:500]))
    pg.on('console', lambda m: errs.append('CE '+m.text[:300]) if m.type=='error' else None)
    async def route(rq, request):
        u=request.url; m=request.method
        if '/rest/v1/' not in u: await rq.continue_(); return
        await rq.fulfill(status=200 if m=='GET' else 201, body=(json.dumps(CFG) if 'kind=eq.config' in u else ('[]' if m=='GET' else '')), headers={'content-type':'application/json'})
    await pg.route('**/rest/v1/**', route); await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam109'); localStorage.setItem('wt_joined','1'); localStorage.setItem('wt_nick','승이(테스트)');" + init_extra)
    await pg.goto(f'http://127.0.0.1:{port}/{url}?v={ver}', wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2600)
    await pg.evaluate("() => { const g=document.getElementById('gift-notice'); if(g) g.classList.remove('on'); const m=document.getElementById('update-notice-modal'); if(m){m.classList.remove('open'); m.style.display='none';} const b=document.getElementById('browser-guide'); if(b){b.style.display='none';b.classList.remove('on');} }")
    for i in range(150):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    ready = await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { const W=window.__WT; if(!W.state.started||W.state.intro) try{window.__wcEnter();}catch(e){} W.state.intro=false; W.state.started=true; document.querySelectorAll('.modal.on,#update-notice-modal.open').forEach(e=>{e.classList.remove('on');e.classList.remove('open');}); }")
    await pg.wait_for_timeout(1200)
    return ready, errs

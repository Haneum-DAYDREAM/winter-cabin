import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8603
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
http.server.ThreadingHTTPServer.allow_reuse_address=True
h=http.server.ThreadingHTTPServer(('127.0.0.1',PORT), functools.partial(Q, directory=ROOT))
threading.Thread(target=h.serve_forever,daemon=True).start(); time.sleep(0.4)
async def main():
    async def rt(rq, r):
        u=r.url
        if '/rest/v1/' not in u: await rq.continue_(); return
        if r.method=='GET':
            if 'kind=eq.config' in u: await rq.fulfill(status=200, body=json.dumps(CFG), headers={'content-type':'application/json'}); return
            await rq.fulfill(status=200, body='[]', headers={'content-type':'application/json'}); return
        await rq.fulfill(status=201, body='', headers={'content-type':'application/json'})
    async with async_playwright() as p:
        br=await launch(p); ctx=await br.new_context(viewport={'width':1280,'height':800}, timezone_id='Asia/Seoul'); pg=await ctx.new_page()
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.route('**/rest/v1/**', rt); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam102tr1');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270102am102', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick','승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m&&m.classList.contains('open')){const b=document.getElementById('un-ok'); if(b)b.click(); m.classList.remove('open'); m.style.display='none';} }")
        for i in range(100):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => document.getElementById('concert-btn').click()")
        await pg.wait_for_timeout(1200)
        print('pos', await pg.evaluate("() => { const a=window.__WT.coverApi(); return [a.player.pos.x.toFixed(1), a.player.pos.y.toFixed(2), a.player.pos.z.toFixed(1)]; }"))
        print('start', await pg.evaluate("() => window.__WT.iceFish.start()"))
        for i in range(30):
            await pg.wait_for_timeout(400)
            st=await pg.evaluate("() => { const s=window.__WT.iceFish.state(); return [s.phase, s.t, s.msg, s.tapOn, s.barOn, s.bangOn]; }")
            print(i, st)
            if st[0]=='timing': break
        print('errs', errs[:5])
        await br.close()
asyncio.run(main())

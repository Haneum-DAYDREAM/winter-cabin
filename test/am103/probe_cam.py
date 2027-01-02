import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8611; OUT='/workspace/downloads/am103'
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
class Srv:
    def __init__(self,port):
        http.server.ThreadingHTTPServer.allow_reuse_address=True
        self.h=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Q,directory=ROOT))
        threading.Thread(target=self.h.serve_forever,daemon=True).start(); time.sleep(0.4)
async def main():
    Srv(PORT)
    async with async_playwright() as p:
        br=await launch(p); ctx=await br.new_context(viewport={'width':1280,'height':800}, timezone_id='Asia/Seoul')
        pg=await ctx.new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        async def route(rq, request):
            u=request.url; m=request.method
            if '/rest/v1/' not in u: await rq.continue_(); return
            await rq.fulfill(status=200 if m=='GET' else 201, body=(json.dumps(CFG) if 'kind=eq.config' in u else ('[]' if m=='GET' else '')), headers={'content-type':'application/json'})
        await pg.route('**/rest/v1/**', route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam103probe');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270102am103', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick','승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(1600)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m&&m.classList.contains('open')){const b=document.getElementById('un-ok'); if(b)b.click(); m.classList.remove('open'); m.style.display='none';} const g=document.getElementById('gift-notice'); if(g) g.classList.remove('on'); }")
        for i in range(100):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(2000)
        await pg.evaluate("() => { const W=window.__WT; W.player.pos.set(0,120.04,-4); W.player.baseY=120.04; W.player.yaw=Math.PI; W.deer.root.position.copy(W.player.pos); W.view.target.set(0,121.2,-4); }")
        for name, yaw in [('y0',0.0),('yp',1.5708),('ypi',3.14159),('yn',-1.5708)]:
            await pg.evaluate(f"() => {{ const W=window.__WT; W.view.yaw={yaw}; W.view.pitch=0.2; W.view.dist=10; }}")
            await pg.wait_for_timeout(900)
            info = await pg.evaluate("() => { const W=window.__WT; const c=W.camera.position; return [ +c.x.toFixed(1), +c.y.toFixed(1), +c.z.toFixed(1), +W.view.yaw.toFixed(2) ]; }")
            print(name, yaw, info)
            await pg.screenshot(path=f'{OUT}/probe_{name}.png')
        await br.close()
asyncio.run(main())

# -*- coding: utf-8 -*-
import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8606; OUT='/workspace/downloads/am103'
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
class Srv:
    def __init__(self,port):
        http.server.ThreadingHTTPServer.allow_reuse_address=True
        self.h=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Q,directory=ROOT))
        threading.Thread(target=self.h.serve_forever,daemon=True).start(); time.sleep(0.4)
async def main():
    Srv(PORT); errs=[]
    async with async_playwright() as p:
        br=await launch(p); ctx=await br.new_context(viewport={'width':1280,'height':800}, timezone_id='Asia/Seoul')
        pg=await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        async def route(rq, request):
            u=request.url; m=request.method
            if '/rest/v1/' not in u: await rq.continue_(); return
            await rq.fulfill(status=200 if m=='GET' else 201, body=(json.dumps(CFG) if 'kind=eq.config' in u else ('[]' if m=='GET' else '')), headers={'content-type':'application/json'})
        await pg.route('**/rest/v1/**', route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam103shot2');")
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
        print('state', await pg.evaluate("() => ({ cab: window.__WT.world.cabinJjimState ? 1 : 0, z: window.__WT.world.cabinJjim && window.__WT.world.cabinJjim.zone })"))
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(2200)
        # 정면 샷: 플레이어를 (13, 2) 부근에 두고 시선을 남쪽 벽으로
        await pg.evaluate("""() => { const W=window.__WT; W.player.pos.set(13.0,120.04,-1.0); W.player.baseY=120.04; W.player.yaw=0; W.deer.root.position.copy(W.player.pos); W.view.target.set(13.0,121.3,-1.0); W.view.yaw=Math.PI; W.view.pitch=0.14; W.view.dist=13.0; }""")
        await pg.wait_for_timeout(3500)
        print('cam1', await pg.evaluate("() => { const W=window.__WT; const c=W.camera.position; return [+c.x.toFixed(1),+c.y.toFixed(1),+c.z.toFixed(1),+W.view.yaw.toFixed(2), +W.view.target.z.toFixed(1)]; }"))
        await pg.screenshot(path=f'{OUT}/desktop_20_hall_to_arch.png')
        # 더 가까이
        await pg.evaluate("""() => { const W=window.__WT; W.player.pos.set(14.0,120.04,4.0); W.player.baseY=120.04; W.view.target.set(14.0,121.3,4.0); W.view.yaw=Math.PI; W.view.pitch=0.12; W.view.dist=11.0; }""")
        await pg.wait_for_timeout(2600)
        await pg.screenshot(path=f'{OUT}/desktop_21_hall_arch_close.png')
        # 별관 안(남쪽 벽 쪽 바라보기)
        await pg.evaluate("""() => { const W=window.__WT; W.player.pos.set(11.0,120.04,27.0); W.player.baseY=120.04; W.player.yaw=0; W.deer.root.position.copy(W.player.pos); W.view.target.set(11.0,121.4,27.0); W.view.yaw=Math.PI; W.view.pitch=0.20; W.view.dist=11.0; }""")
        await pg.wait_for_timeout(2600)
        print('cam2', await pg.evaluate("() => { const W=window.__WT; const c=W.camera.position; return [+c.x.toFixed(1),+c.y.toFixed(1),+c.z.toFixed(1)]; }"))
        await pg.screenshot(path=f'{OUT}/desktop_22_annex_inside.png')
        # 별관 안에서 아치(북쪽) 바라보기
        await pg.evaluate("""() => { const W=window.__WT; W.player.pos.set(16.0,120.04,30.0); W.player.baseY=120.04; W.player.yaw=Math.PI; W.deer.root.position.copy(W.player.pos); W.view.target.set(16.0,121.4,30.0); W.view.yaw=0; W.view.pitch=0.16; W.view.dist=10.0; }""")
        await pg.wait_for_timeout(2600)
        await pg.screenshot(path=f'{OUT}/desktop_23_annex_to_arch.png')
        await br.close()
    print(json.dumps({'errs':errs}, ensure_ascii=False))
asyncio.run(main())

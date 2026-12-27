import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8461
URL=f'http://127.0.0.1:{PORT}/?v=20261227am40'
WS_BLOCK="(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
ARGS=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required','--disable-gpu-watchdog','--disable-gpu-process-crash-limit']
CFG_ROWS=[{'id':'config_edit_public_2026','nickname':'edit_public_2026','species':'on','created_at':'2026-12-22T12:31:00Z'}]
def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address=True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1',PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass
async def boot(br, nick):
    ctx=await br.new_context(viewport={'width':1280,'height':800}); pg=await ctx.new_page()
    async def _route(route, request):
        u=request.url; mt=request.method
        if '/rest/v1/' in u and mt in ('POST','PATCH','DELETE'): await route.fulfill(status=201, body='', headers={'content-type':'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG_ROWS), headers={'content-type':'application/json'})
        elif '/rest/v1/' in u: await route.fulfill(status=200, body='[]', headers={'content-type':'application/json'})
        else: await route.continue_()
    await pg.route('**/rest/v1/**', _route); await pg.add_init_script(WS_BLOCK)
    await pg.goto(URL, wait_until='load', timeout=180000); await pg.wait_for_timeout(2400)
    if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', nick); await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2400)
    for _ in range(50):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m&&m.classList.contains('open')){document.getElementById('un-ok').click();m.classList.remove('open');m.style.display='none';} }")
    return ctx, pg
async def main():
    threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as p:
        br=await p.chromium.launch(headless=True, args=ARGS)
        ctxA, pgA = await boot(br, '승이(테스트)')
        await pgA.evaluate("() => window.__enterCabinForGame()"); await pgA.wait_for_timeout(1200)
        # A: 1층 오두막 — 정면(북쪽)에 원격 아바타 '쩝이' 배치 (원격 pos 수신을 relayInject 로 재현)
        st = await pgA.evaluate("""() => { const W = window.__WT; const px = W.player.pos.x, py = W.player.pos.y, pz = W.player.pos.z;
          W.relayInject('pos', { id: 'other-2', nick: '쩝이(테스트)', x: px + 1.2, y: py, z: pz - 2.6, yaw: Math.PI, style: {} });
          return { px, py, pz }; }""")
        print('A pos', st, flush=True)
        await pgA.wait_for_timeout(1200)
        vis = await pgA.evaluate("() => window.__WT.othersAttic()")
        print('visible', json.dumps(vis, ensure_ascii=False), flush=True)
        await pgA.screenshot(path='/workspace/downloads/am40_2tab_visibility.png')
        # B 탭(쩝이) 도 같은 오두막에 — 별도 브라우저로 동일 상태 재현 스크린샷
        br2=await p.chromium.launch(headless=True, args=ARGS)
        ctxB, pgB = await boot(br2, '쩝이(테스트)')
        await pgB.evaluate("() => window.__enterCabinForGame()"); await pgB.wait_for_timeout(1200)
        await pgB.evaluate("""() => { const W = window.__WT; const px = W.player.pos.x, py = W.player.pos.y, pz = W.player.pos.z;
          W.relayInject('pos', { id: 'other-1', nick: '승이(테스트)', x: px - 1.2, y: py, z: pz - 2.6, yaw: Math.PI, style: {} }); return true; }""")
        await pgB.wait_for_timeout(1200)
        await pgB.screenshot(path='/workspace/work/tmp_mv/tabB_1f.png')
        print('B vis', json.dumps(await pgB.evaluate("() => window.__WT.othersAttic()"), ensure_ascii=False), flush=True)
        await ctxA.close(); await ctxB.close(); await br.close(); await br2.close()
asyncio.run(main())

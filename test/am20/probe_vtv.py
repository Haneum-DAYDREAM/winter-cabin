import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8384
URL=f'http://127.0.0.1:{PORT}/?v=20261225am20'
CFG=[{"nickname":"concert_2026","species":"on"},{"nickname":"birthday_2026","species":"on"},{"nickname":"edit_public_2026","species":"on"},{"nickname":"popcorn_2026","species":"off"},{"nickname":"group_dance_2026","species":"off"},{"nickname":"anon_ball_2026","species":"off"}]
WS="(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address=True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1',PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass
SAMPLE = """() => { const r = window.__WT.world.roomTV; const v = r && r.video; const n = window.__WT.verticalTvNow();
  return { idx: n.idx, on: n.prewarmOn, pre: n.prewarmed, rs: v ? v.readyState : null, ns: v ? v.networkState : null, paused: v ? v.paused : null, muted: v ? v.muted : null,
    ct: v ? +v.currentTime.toFixed(2) : null, dur: v ? (isFinite(v.duration) ? +v.duration.toFixed(1) : String(v.duration)) : null, err: v && v.error ? v.error.code : null,
    buf: v && v.buffered ? v.buffered.length : 0, src: v ? (v.currentSrc || v.src || '').split('/').pop() : null, videoInDom: v ? document.body.contains(v) : null }; }"""
async def main():
    threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required'])
        ctx = await br.new_context(viewport={'width':430,'height':932}); pg = await ctx.new_page()
        pg.on('pageerror', lambda e: print('PAGEERR', str(e)[:200]))
        pg.on('console', lambda m: print('CONSOLE', m.type, m.text[:200]) if m.type in ('error','warning') else None)
        reqs = []
        pg.on('request', lambda r: reqs.append(r.url[-60:]) if 'tv_vertical' in r.url else None)
        async def _route(route, request):
            u=request.url; mt=request.method
            if '/rest/v1/' in u and mt in ('POST','PATCH','DELETE'): await route.fulfill(status=201, body='', headers={'content-type':'application/json'})
            elif 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type':'application/json'})
            elif '/rest/v1/' in u or '/realtime/' in u: await route.fulfill(status=200, body='[]', headers={'content-type':'application/json'})
            else: await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS)
        await pg.goto(URL, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick','QA점검용V'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => document.getElementById('un-ok').click()")
        for _ in range(60):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(500)
        door = await pg.evaluate("() => { const d = window.__WT.world.cabinDoorPos; return {x:d.x,z:d.z}; }")
        print('door', door)
        await pg.evaluate("(d) => window.__WT.teleport(d.x + 1.5, d.z + 2.5)", door)
        for i in range(14):
            await pg.wait_for_timeout(600)
            print('t+%.1fs' % ((i+1)*0.6), json.dumps(await pg.evaluate(SAMPLE), ensure_ascii=False))
        print('REQS', reqs)
        await pg.evaluate("() => window.__enterCabinForGame()")
        for i in range(12):
            await pg.wait_for_timeout(600)
            print('in+%.1fs' % ((i+1)*0.6), json.dumps(await pg.evaluate(SAMPLE), ensure_ascii=False))
        print('REQS2', reqs)
        await br.close()
asyncio.run(main())

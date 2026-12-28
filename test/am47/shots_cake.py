import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8499; VER = '20261228am47'
DL = '/workspace/downloads/'
CFG = [
    {"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"},
    {"nickname": "birthday_2026", "species": "on", "created_at": "2026-12-19T03:20:32Z"},
    {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"},
    {"nickname": "popcorn_2026", "species": "off", "created_at": "2026-12-22T12:30:38Z"},
    {"nickname": "group_dance_2026", "species": "off", "created_at": "2026-12-22T12:30:59Z"},
    {"nickname": "anon_ball_2026", "species": "off@2026-12-21", "created_at": "2026-12-21T11:32:06Z"},
]
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
DATE_NIGHT = """
(() => { const REAL = Date; const k = new REAL(REAL.now() + 9 * 3600 * 1000);
  const target = Date.UTC(k.getUTCFullYear(), k.getUTCMonth(), k.getUTCDate(), 13, 10, 0);
  const OFF = target - REAL.now();
  function FDate(...args) { if (!(this instanceof FDate)) return new REAL(REAL.now() + OFF).toString(); if (args.length === 0) return new REAL(REAL.now() + OFF); return new REAL(...args); }
  FDate.prototype = REAL.prototype; FDate.now = () => REAL.now() + OFF; FDate.parse = REAL.parse; FDate.UTC = REAL.UTC; window.Date = FDate; })();
"""
def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as hd:
            hd.serve_forever()
    except OSError: pass

async def main():
    threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        errs, cerr = [], []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerr.append(m.text[:200]) if m.type == 'error' else None)
        async def _route(route, request):
            u = request.url
            if request.method in ('POST', 'DELETE', 'PATCH'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u or '/realtime/' in u: await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else: await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK); await pg.add_init_script(DATE_NIGHT)
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={VER}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => document.getElementById('un-ok').click()")
        for _ in range(45):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.world.birthdayCakeOn)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { try { window.__party.setCakeCandles(0); } catch (e) {} }")
        await pg.evaluate("() => { const WT = window.__WT; WT.teleport(59.2, -20.8); const v = WT.view; v.yaw = 0.0; v.pitch = 0.17; v.dist = 24; WT.snapCamera(); }")
        await pg.wait_for_timeout(2200)
        for _i in range(4):
            try:
                await pg.screenshot(path=DL + 'am47_newyear_cake_front.png', timeout=60000); break
            except Exception as ex:
                print('retry', str(ex)[:60]); await pg.wait_for_timeout(1200)
        print('done errs', len(errs), errs[:3], len(cerr), cerr[:3])
        await br.close()
asyncio.run(main())

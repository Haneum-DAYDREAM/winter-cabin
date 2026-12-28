import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8496
CFG = [
    {"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"},
    {"nickname": "birthday_2026", "species": "on", "created_at": "2026-12-19T03:20:32Z"},
    {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"},
    {"nickname": "popcorn_2026", "species": "off", "created_at": "2026-12-22T12:30:38Z"},
    {"nickname": "group_dance_2026", "species": "off", "created_at": "2026-12-22T12:30:59Z"},
    {"nickname": "anon_ball_2026", "species": "off@2026-12-21", "created_at": "2026-12-21T11:32:06Z"},
]
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
def date_script(y, m, d, hh=12):
    # KST (y,m,d hh:00) → UTC ms
    return """
(() => { const REAL = Date; const target = Date.UTC(%d, %d, %d, %d, 0, 0); const OFF = target - REAL.now();
  function FDate(...args) { if (!(this instanceof FDate)) return new REAL(REAL.now() + OFF).toString(); if (args.length === 0) return new REAL(REAL.now() + OFF); return new REAL(...args); }
  FDate.prototype = REAL.prototype; FDate.now = () => REAL.now() + OFF; FDate.parse = REAL.parse; FDate.UTC = REAL.UTC; window.Date = FDate; })();
""" % (y, m - 1, d, hh - 9)
def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as hd: hd.serve_forever()
    except OSError: pass

async def probe(br, date_js, tag):
    ctx = await br.new_context(viewport={'width': 900, 'height': 600})
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    async def _route(route, request):
        u = request.url
        if request.method in ('POST', 'DELETE', 'PATCH'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u: await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else: await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK); await pg.add_init_script(date_js)
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20261228am47', wait_until='load', timeout=120000)
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', 'QA'); await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => document.getElementById('un-ok').click()")
    for _ in range(40):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.world.birthdayCakeOn)"): break
        await pg.wait_for_timeout(800)
    await pg.wait_for_timeout(1500)
    st = await pg.evaluate("""() => { const W = window.__WT.world; const c = W.birthdayCake; const g = c.getObjectByName('cakeXmasGift'); const w = c.getObjectByName('cakeWhiteBody');
      return { xmasOn: !!W.cakeXmasOn, gift: g.visible, white: w.visible, xmasGroup: !!(W.xmasOn), clock: new Date().toISOString() }; }""")
    print(tag, json.dumps(st), 'errs', errs[:2], flush=True)
    await ctx.close()

async def main():
    threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        await probe(br, date_script(2027, 1, 2, 12), 'JAN2_2027')
        await probe(br, date_script(2027, 1, 10, 12), 'JAN10_2027')
        await br.close()
asyncio.run(main())

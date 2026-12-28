import os, sys, json, asyncio, threading, http.server, functools, time
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'
PORT = 8497
VER = '20261228am47'
OUT = '/workspace/tmp_am47/'
os.makedirs(OUT, exist_ok=True)
CFG = [
    {"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"},
    {"nickname": "birthday_2026", "species": "on", "created_at": "2026-12-19T03:20:32Z"},
    {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"},
    {"nickname": "popcorn_2026", "species": "off", "created_at": "2026-12-22T12:30:38Z"},
    {"nickname": "group_dance_2026", "species": "off", "created_at": "2026-12-22T12:30:59Z"},
    {"nickname": "anon_ball_2026", "species": "off@2026-12-21", "created_at": "2026-12-21T11:32:06Z"},
]
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
# KST 22:10 밤으로 시계 고정 (mockup 과 같은 밤하늘·촛불 톤)
DATE_NIGHT = """
(() => { const REAL = Date; const k = new REAL(REAL.now() + 9 * 3600 * 1000);
  const target = Date.UTC(k.getUTCFullYear(), k.getUTCMonth(), k.getUTCDate(), 13, 10, 0);
  const OFF = target - REAL.now();
  function FDate(...args) { if (!(this instanceof FDate)) return new REAL(REAL.now() + OFF).toString(); if (args.length === 0) return new REAL(REAL.now() + OFF); return new REAL(...args); }
  FDate.prototype = REAL.prototype; FDate.now = () => REAL.now() + OFF; FDate.parse = REAL.parse; FDate.UTC = REAL.UTC; window.Date = FDate; })();
"""

def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h) as httpd:
            httpd.serve_forever()
    except OSError:
        pass

async def main():
    threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        errs, cerr, bad = [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerr.append(m.text[:300]) if m.type == 'error' else None)
        pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)

        async def _route(route, request):
            u = request.url
            if request.method in ('POST', 'DELETE', 'PATCH'):
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u or '/realtime/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script(DATE_NIGHT)
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={VER}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => { const b = document.getElementById('gift-notice-x'); if (b) b.click(); }")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#update-notice-modal.open'):
            await pg.evaluate("() => document.getElementById('un-ok').click()")
        for _ in range(45):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.world.birthdayCakeOn)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(1500)
        st = await pg.evaluate("""() => { const W = window.__WT.world; const cake = W.birthdayCake;
          const g = cake.getObjectByName('cakeXmasGift'); const w = cake.getObjectByName('cakeWhiteBody');
          return { clock: new Date().toString(), cakeOn: W.birthdayCakeOn, cakeVisible: cake.visible, gift: g ? g.visible : null, white: w ? w.visible : null,
                   xmasOn: !!W.cakeXmasOn, giftKids: g ? g.children.length : 0, candleCount: W.cakeCandlesCount,
                   pos: [cake.position.x, +cake.position.y.toFixed(2), cake.position.z], scale: cake.scale.x }; }""")
        print('STATE', json.dumps(st, ensure_ascii=False), flush=True)

        # mockup 과 비교할 밤 촛불 0 상태로 (촛불이 꺼진 기본 상태)
        await pg.evaluate("() => { try { window.__WT.setCakeCandles(0); } catch (e) {} }")
        await pg.wait_for_timeout(500)
        views = [('front_raw', 64, -22, 0.0, 0.16, 24), ('close_raw', 66, -19, 0.25, 0.16, 15), ('angle_raw', 72, -12, 0.42, 0.42, 32)]
        for nm, x, z, yaw, pitch, dist in views:
            await pg.evaluate("([x,z,yaw,pitch,dist]) => { const WT = window.__WT; WT.teleport(x, z); const v = WT.view; v.yaw = yaw; v.pitch = pitch; v.dist = dist; WT.snapCamera(); }", [x, z, yaw, pitch, dist])
            await pg.wait_for_timeout(1500)
            await pg.screenshot(path=OUT + nm + '.png')
            print('shot', nm, flush=True)
        print('ERRS', len(errs), errs[:5])
        print('CERR', len(cerr), cerr[:5])
        print('BAD', bad[:5])
        await br.close()

asyncio.run(main())

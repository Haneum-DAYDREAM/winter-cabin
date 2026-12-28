import os, sys, json, asyncio, threading, http.server, functools, time
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
from PIL import Image
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am46')
from shot_util import canvas_shot

ROOT = '/workspace/work/haneum-winter-cabin-git'
PORT = 8498
VER = '20261228am47'
TMP = '/workspace/tmp_am47/'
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
    h = functools.partial(Q, directory=ROOT)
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
        errs, cerr = [], []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerr.append(m.text[:200]) if m.type == 'error' else None)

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
        await pg.evaluate("() => { try { window.__party.setCakeCandles(0); } catch (e) {} }")
        async def shot(path):
            for _i in range(5):
                try:
                    await pg.screenshot(path=path, timeout=60000); return True
                except Exception as ex:
                    print('shot retry', _i, str(ex)[:80], flush=True)
                    await pg.wait_for_timeout(1200)
            return False

        # ---- 1) 케이크 정면 ----
        await pg.evaluate("() => { const WT = window.__WT; WT.teleport(62.0, -21.6); const v = WT.view; v.yaw = 0.0; v.pitch = 0.16; v.dist = 24; WT.snapCamera(); }")
        await pg.wait_for_timeout(1800)
        await shot(DL + 'am47_newyear_cake_front.png'); print('shot cake_front', flush=True)
        # ---- 2) 케이크 광장 원경 ----
        await pg.evaluate("() => { const WT = window.__WT; WT.teleport(52.0, -16.0); const v = WT.view; v.yaw = -0.42; v.pitch = 0.30; v.dist = 30; WT.snapCamera(); }")
        await pg.wait_for_timeout(1800)
        await shot(DL + 'am47_newyear_cake_plaza.png'); print('shot cake_plaza', flush=True)

        # ---- 3) 폴라로이드 (Happy New Year) ----
        await pg.evaluate("() => { try { window.__party.setCakeCandles(0); } catch (e) {} const b = document.getElementById('btn-photo'); if (b) b.click(); }")
        await pg.wait_for_timeout(2200)
        pstate = await pg.evaluate("() => ({ open: document.getElementById('photo').classList.contains('open'), img: (document.getElementById('photo-img').src || '').slice(0, 30) })")
        print('photo', pstate, flush=True)
        await pg.locator('#photo-img').screenshot(path=DL + 'am47_polaroid_newyear.png')
        print('shot polaroid', flush=True)
        await pg.evaluate("() => { const b = document.getElementById('photo-close'); if (b) b.click(); }")
        await pg.wait_for_timeout(600)

        # ---- 4) 2층 사무실·쉼터 ----
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        await pg.evaluate("() => window.__WT.atticSeed(0, 6.0, 0)")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { const v = window.__WT.view; v.yaw = 2.6; v.pitch = 0.24; v.dist = 11.0; window.__WT.snapCamera(); }")
        await pg.wait_for_timeout(2200)
        await shot(TMP + 'final_office.png'); print('shot office', flush=True)
        await pg.evaluate("() => window.__WT.atticSeed(0, -9.5, 0)")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { const v = window.__WT.view; v.yaw = Math.PI; v.pitch = 0.28; v.dist = 13.5; window.__WT.snapCamera(); }")
        await pg.wait_for_timeout(2200)
        await shot(TMP + 'final_shelter.png'); print('shot shelter', flush=True)

        # ---- 5) ESN 안내판 클로즈업 (canvas) ----
        await canvas_shot(pg, DL + 'am47_esn_notice.png', {'tx': -10.0, 'ty': 5.6, 'tz': 19.9, 'yaw': 3.14159, 'pitch': 0.0, 'dist': 5.4, 'hideDeer': True}, fov=52)
        # ---- 6) 해먹 ↔ 액자 정렬 (동·서 벽) ----
        await canvas_shot(pg, TMP + 'align_east.png', {'tx': 25.9, 'ty': 4.6, 'tz': -11.2, 'yaw': -1.5708, 'pitch': 0.03, 'dist': 18.5, 'hideDeer': True}, fov=62)
        await canvas_shot(pg, TMP + 'align_west.png', {'tx': -25.9, 'ty': 4.6, 'tz': -10.6, 'yaw': 1.5708, 'pitch': 0.03, 'dist': 17.0, 'hideDeer': True}, fov=62)

        # ---- 7) 아이스크림 먹기 (정면·측면) ----
        ic = await pg.evaluate("() => window.__WT.world.atticIceCream ? window.__WT.world.atticIceCream.pos : null")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.2, p.z + 1.0, 1.9)", ic)
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => window.__WT.iceSteal()")
        captured = False
        for _ in range(140):
            await pg.wait_for_timeout(250)
            st = await pg.evaluate("() => window.__WT.iceStealState()")
            t = st.get('animT') or 0
            if 0.95 <= t <= 1.30 and st.get('animOn'):
                pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z, window.__WT.player.yaw]")
                await canvas_shot(pg, TMP + 'ice_front.png', {'tx': pp[0], 'ty': pp[1] + 1.15, 'tz': pp[2], 'yaw': pp[3] + 0.0, 'pitch': 0.04, 'dist': 2.6, 'hideDeer': False}, fov=46)
                await canvas_shot(pg, TMP + 'ice_side.png', {'tx': pp[0], 'ty': pp[1] + 1.15, 'tz': pp[2], 'yaw': pp[3] + 1.35, 'pitch': 0.04, 'dist': 2.6, 'hideDeer': False}, fov=46)
                captured = True
                print('ice captured t=', t, flush=True)
                break
        print('ice captured?', captured, flush=True)
        print('ERRS', len(errs), errs[:5], 'CERR', len(cerr), cerr[:3])
        await br.close()

    # ---- 합성 ----
    def hcat(paths, out, pad=16, bg=(18, 20, 30)):
        ims = [Image.open(p).convert('RGB') for p in paths]
        h = max(i.height for i in ims); w = sum(i.width for i in ims) + pad * (len(ims) + 1)
        canvas = Image.new('RGB', (w, h + pad * 2), bg)
        x = pad
        for i in ims:
            canvas.paste(i, (x, pad)); x += i.width + pad
        canvas.save(out); print('composed', out)
    def vcat(paths, out, pad=14, bg=(18, 20, 30)):
        ims = [Image.open(p).convert('RGB') for p in paths]
        w = max(i.width for i in ims); h = sum(i.height for i in ims) + pad * (len(ims) + 1)
        canvas = Image.new('RGB', (w + pad * 2, h), bg)
        y = pad
        for i in ims:
            canvas.paste(i, (pad, y)); y += i.height + pad
        canvas.save(out); print('composed', out)

    if os.path.exists(TMP + 'final_office.png') and os.path.exists(TMP + 'final_shelter.png'):
        hcat([TMP + 'final_office.png', TMP + 'final_shelter.png'], DL + 'am47_office_bright_vs_shelter.png')
        Image.open(TMP + 'final_office.png').save(DL + 'am47_office_bright.png')
        Image.open(TMP + 'final_shelter.png').save(DL + 'am47_shelter_night.png')
    if os.path.exists(TMP + 'align_east.png') and os.path.exists(TMP + 'align_west.png'):
        vcat([TMP + 'align_east.png', TMP + 'align_west.png'], DL + 'am47_hammock_frame_align.png')
    if os.path.exists(TMP + 'ice_front.png') and os.path.exists(TMP + 'ice_side.png'):
        hcat([TMP + 'ice_front.png', TMP + 'ice_side.png'], DL + 'am47_icecream_eat_fix.png')

asyncio.run(main())

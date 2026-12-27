"""am40 스크린샷 — 요청분. usage: python3 test/am40/shots_am40.py [outdir] [local|live] [ver] [only]
  am40_attic_cozy_on.png (따뜻한 기본 조도) · am40_attic_cozy_dark.png (불 끄기=완전 밤) · am40_attic_fireplace_cocoa.png
  am40_attic_office_front.png · am40_windows_cabin.png · am40_windows_attic.png · am40_msgbook_wide.png
"""
import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8458; VER = '20261227am40'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/workspace/downloads'
NET = sys.argv[2] if len(sys.argv) > 2 else 'local'
if len(sys.argv) > 3: VER = sys.argv[3]
ONLY = sys.argv[4].split(',') if len(sys.argv) > 4 else None
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if NET == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
CFG_ROWS = [
    {'id': 'config_edit_public_2026', 'nickname': 'edit_public_2026', 'species': 'on', 'created_at': '2026-12-22T12:31:00Z'},
    {'id': 'cfg_concert_2026', 'nickname': 'concert_2026', 'species': 'on', 'created_at': '2026-12-21T16:52:26Z'},
    {'id': 'config_birthday_2026', 'nickname': 'birthday_2026', 'species': 'on', 'created_at': '2026-12-19T03:20:32Z'},
]
def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass

async def open_attic(br, vp, mobile=True, attic=True, cabin=False):
    kw = dict(viewport=vp)
    if mobile: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw); pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG_ROWS), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2400)
    if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2400)
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(900)
    if attic:
        await pg.evaluate("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(900)
    return ctx, pg, errs

async def snap(pg, name, cam, wait=2000, prep=None):
    """cam: {tx,tz (플레이어=시점 대상), yaw, pitch, dist, ty(기본1.2)} — 플레이어를 그 자리에 옮겨 view.target 이 그곳에 고정되게."""
    if prep: await pg.evaluate(prep)
    await pg.evaluate("""(a) => { const W = window.__WT;
      if (a.oy === 'cabin') { const y = (W.world.roomOriginY || 120) + 0.04; W.player.pos.set(a.tx, y, a.tz); W.player.baseY = y; W.deer.root.position.copy(W.player.pos); if (a.pyaw != null) { W.player.yaw = a.pyaw; W.player.targetYaw = a.pyaw; } }
      else { W.atticSeed(a.tx, a.tz, a.pyaw == null ? Math.PI : a.pyaw); }
      W.view.yaw = a.yaw; W.view.pitch = a.pitch; W.view.dist = a.dist; return true; }""", cam)
    await pg.wait_for_timeout(wait)
    await pg.evaluate("""(a) => { const W = window.__WT; W.view.yaw = a.yaw; W.view.pitch = a.pitch; W.view.dist = a.dist; try { W.snapCamera(); } catch (e) {} return true; }""", cam)
    try:
        await pg.evaluate("() => new Promise(r => { let n = 0; const f = () => { if (++n >= 4) r(true); else requestAnimationFrame(f); }; requestAnimationFrame(f); setTimeout(() => r(false), 4000); })")
    except Exception: pass
    await pg.wait_for_timeout(350)
    path = f'{OUT}/{name}.png'
    await pg.screenshot(path=path)
    print('shot', path, flush=True)

async def main():
    threading.Thread(target=serve, daemon=True).start()
    os.makedirs(OUT, exist_ok=True)
    def want(n): return (ONLY is None) or (n in ONLY)
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        # 한 세션에서 전부 촬영 (부팅 1회 — 시간 절약)
        ctx, pg, errs = await open_attic(br, {'width': 1920, 'height': 800}, False, attic=False, cabin=True)
        await pg.evaluate("() => { const W = window.__WT; try { W.atticSeed; } catch (e) {} }")
        if want('am40_windows_cabin'):
            await snap(pg, 'am40_windows_cabin', {'oy': 'cabin', 'tx': 0.0, 'tz': -13.0, 'yaw': 0.0, 'pitch': 0.14, 'dist': 7.5, 'pyaw': 0.0})
        await pg.evaluate("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { const W = window.__WT; try { W.taeyangPutAt(1.2, -17.4); W.taeyangFace(0.5); } catch (e) {} W.setAtticLights(true); }")
        await pg.wait_for_timeout(900)
        if want('am40_attic_cozy_on'):
            await snap(pg, 'am40_attic_cozy_on', {'tx': 2.2, 'tz': -15.8, 'yaw': 0.0, 'pitch': 0.15, 'dist': 15.2, 'pyaw': 0.0})
        if want('am40_attic_office_front'):
            await snap(pg, 'am40_attic_office_front', {'tx': -17.5, 'tz': 2.4, 'yaw': 1.5708, 'pitch': 0.05, 'dist': 9.5, 'pyaw': -1.5708})
        if want('am40_msgbook_wide'):
            await snap(pg, 'am40_msgbook_wide', {'tx': 0.0, 'tz': -12.5, 'yaw': 0.0, 'pitch': 0.27, 'dist': 21.5, 'pyaw': 0.0}, wait=2900)
        await pg.evaluate("() => { const W = window.__WT; try { W.taeyangPutAt(1.2, -17.4); W.taeyangFace(0.5); } catch (e) {} W.setAtticLights(false); }")
        await pg.wait_for_timeout(900)
        if want('am40_attic_cozy_dark'):
            await snap(pg, 'am40_attic_cozy_dark', {'tx': 2.2, 'tz': -15.8, 'yaw': 0.0, 'pitch': 0.15, 'dist': 15.2, 'pyaw': 0.0})
        if want('am40_attic_fireplace_cocoa'):
            await snap(pg, 'am40_attic_fireplace_cocoa', {'tx': 10.3, 'tz': -21.0, 'yaw': -0.73, 'pitch': 0.02, 'dist': 6.2, 'pyaw': 0.0})
        if want('am40_windows_attic'):
            await snap(pg, 'am40_windows_attic', {'tx': -10.2, 'tz': -21.5, 'yaw': 0.0, 'pitch': 0.20, 'dist': 6.5, 'pyaw': 0.0})
        print('errs', errs[:3], flush=True)
        await ctx.close()
        await br.close()

asyncio.run(main())

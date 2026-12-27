"""am39 최종 스크린샷 — 요청 5장. usage: python3 test/am39/shots_am39.py [outdir] [local|live] [ver] [only,names]"""
import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8446; VER = '20261227am39'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/workspace/downloads'
NET = sys.argv[2] if len(sys.argv) > 2 else 'local'
if len(sys.argv) > 3: VER = sys.argv[3]
ONLY = sys.argv[4].split(',') if len(sys.argv) > 4 else None
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if NET == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass

async def open_attic(br, vp, mobile=True):
    kw = dict(viewport=vp)
    if mobile: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw); pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    async def _route(route, request):
        if '/rest/v1/' in request.url and request.method in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in request.url:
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
    if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => { document.getElementById('un-ok').click(); }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(600)
    return ctx, pg, errs

CAM = """(a) => { const W = window.__WT; const OY = W.world.atticOriginY;
  W.view.yaw = a.yaw; W.view.pitch = a.pitch; W.view.dist = a.dist;
  W.view.target.set(a.tx, OY + a.ty, a.tz);
  try { W.snapCamera(); } catch (e) {}
  return true; }"""

async def shot(br, name, vp, mobile, prep_js, cam_args=None, wait=900, extra_after=None):
    ctx, pg, errs = await open_attic(br, vp, mobile)
    if prep_js: await pg.evaluate(prep_js)
    if cam_args is not None:
        await pg.evaluate(CAM, cam_args)
    if extra_after: await pg.evaluate(extra_after)
    await pg.wait_for_timeout(wait)
    for _ in range(50):
        ok = await pg.evaluate("() => { const W = window.__WT; const dx = W.view.target.x - W.player.pos.x, dz = W.view.target.z - W.player.pos.z; const cp = Math.cos(W.view.pitch); const ex = W.view.target.x + Math.sin(W.view.yaw) * cp * W.view.dist, ez = W.view.target.z + Math.cos(W.view.yaw) * cp * W.view.dist; const cx = W.camera.position.x - ex, cz = W.camera.position.z - ez; return Math.hypot(dx, dz) < 0.2 && Math.hypot(cx, cz) < 0.3; }")
        if ok: break
        await pg.wait_for_timeout(500)
    print('  converge', await pg.evaluate("() => { const W = window.__WT; return { d: +Math.hypot(W.view.target.x - W.player.pos.x, W.view.target.z - W.player.pos.z).toFixed(2), cam: W.camera.position.toArray().map(v => +v.toFixed(2)), tgt: W.view.target.toArray().map(v => +v.toFixed(2)), p: W.player.pos.toArray().map(v => +v.toFixed(2)), dist: W.view.dist, pitch: +W.view.pitch.toFixed(2), yaw: +W.view.yaw.toFixed(2) }; }"), flush=True)
    if cam_args is not None:
        await pg.evaluate(CAM, cam_args)      # 강제 카메라 고정 (프레임 lerp 방지)
    try:
        await pg.evaluate("() => new Promise(r => { let n = 0; const f = () => { if (++n >= 3) r(true); else requestAnimationFrame(f); }; requestAnimationFrame(f); setTimeout(() => r(false), 4000); })")
    except Exception as _e:
        pass
    await pg.wait_for_timeout(400)
    path = f'{OUT}/{name}.png'
    await pg.screenshot(path=path)
    print('shot', path, 'errs', len(errs), errs[:2], flush=True)
    await ctx.close()

async def main():
    threading.Thread(target=serve, daemon=True).start()
    os.makedirs(OUT, exist_ok=True)
    def want(n): return (ONLY is None) or (n in ONLY)
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        SEED = "(x,z,yaw) => { const W = window.__WT; W.atticSeed(x, null, z, yaw); return true; }"
        if want('am39_attic_separated'):
            await shot(br, 'am39_attic_separated', {'width': 1920, 'height': 800}, False,
                       "() => { const W = window.__WT; W.atticSeed(-4.0, 3.0, Math.PI); W.view.yaw = 0.0; W.view.pitch = 0.015; W.view.dist = 16.5; }",
                       None, wait=1400)
        if want('am39_attic_hammocks_beds'):
            await shot(br, 'am39_attic_hammocks_beds', {'width': 1920, 'height': 800}, False,
                       "() => { const W = window.__WT; W.atticSeed(5.0, -3.2, Math.PI); W.view.yaw = 0.0; W.view.pitch = 0.36; W.view.dist = 20.5; }",
                       None, wait=1400)
        if want('am39_hammock_pov'):
            await shot(br, 'am39_hammock_pov', {'width': 390, 'height': 844}, True,
                       "() => { window.__WT.atticPoseToggle('hammock', 0); }", None, wait=1800)
        if want('am39_taeyang_curl_nap'):
            await shot(br, 'am39_taeyang_curl_nap', {'width': 390, 'height': 844}, True,
                       "() => { const W = window.__WT; W.atticSeed(-20.0, -13.9, -0.96); W.deer.root.visible = false; W.taeyangSetIdleAct('sleep'); W.taeyangPutAt(-20.55, -14.3); W.taeyangFace(0.885); W.view.yaw = 0.96; W.view.pitch = 0.10; W.view.dist = 2.3; }",
                       None, wait=9000)
        if want('am39_taeyang_frames'):
            await shot(br, 'am39_taeyang_frames', {'width': 390, 'height': 844}, True,
                       "() => { const W = window.__WT; W.atticSeed(-6.5, -12.2, Math.PI); W.view.yaw = 0.0; W.view.pitch = 0.03; W.view.dist = 5.2; }",
                       None, wait=1800)
        await br.close()

asyncio.run(main())

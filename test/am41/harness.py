"""am41 공용 QA 하네스 — 로컬 정적 서버 + Playwright 부팅 + 스냅샷 도우미 (DB 쓰기 차단)."""
import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'
VER = '20261227am41'
PORT = 8461
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
CFG_ROWS = [
    {'id': 'config_edit_public_2026', 'nickname': 'edit_public_2026', 'species': 'on', 'created_at': '2026-12-22T12:31:00Z'},
    {'id': 'config_group_dance_2026', 'nickname': 'group_dance_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:59Z'},
    {'id': 'config_popcorn_2026', 'nickname': 'popcorn_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:38Z'},
    {'id': 'cfg_concert_2026', 'nickname': 'concert_2026', 'species': 'on', 'created_at': '2026-12-21T16:52:26Z'},
    {'id': 'config_birthday_2026', 'nickname': 'birthday_2026', 'species': 'on', 'created_at': '2026-12-19T03:20:32Z'},
]
PLAYWRIGHT = {}


def serve(port=PORT):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=ROOT)) as h:
            h.serve_forever()
    except OSError:
        pass


def start_server(port=PORT):
    threading.Thread(target=serve, args=(port,), daemon=True).start()


async def launch(p, headless=True):
    return await p.chromium.launch(headless=headless, args=ARGS)


def url(net='local', ver=VER, port=PORT):
    if net == 'local':
        return f'http://127.0.0.1:{port}/?v={ver}'
    return f'https://haneum-daydream.github.io/winter-cabin/?v={ver}'


async def open_page(br, vp, mobile=False, nick='승이(테스트)', net='local', ver=VER, port=PORT, block_rt=True, wait_ready=True):
    kw = dict(viewport=vp)
    if mobile:
        kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    errs, cerrs, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)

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
    if block_rt:
        await pg.add_init_script(WS_BLOCK)
    await pg.goto(url(net, ver, port), wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2400)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', nick)
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2400)
    if wait_ready:
        for _ in range(60):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
                break
            await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    return ctx, pg, errs, cerrs, bad


async def to_cabin(pg, wait=900):
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(wait)


async def to_attic(pg, wait=900):
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(wait)


async def snap(pg, path, cam, wait=3200):
    """cam: {oy:'cabin'|'attic'|'keep', tx,tz, pyaw, yaw, pitch, dist, ty(기본 1.2)}"""
    cam = dict(cam)
    cam.setdefault('oy', 'attic')
    oy = cam.get('oy', 'attic')
    await pg.evaluate("""(a) => { const W = window.__WT;
      if (a.oy === 'cabin') { const y = (W.world.roomOriginY || 120) + 0.04; W.player.pos.set(a.tx, y, a.tz); W.player.baseY = y; W.deer.root.position.copy(W.player.pos); if (a.pyaw != null) { W.player.yaw = a.pyaw; W.player.targetYaw = a.pyaw; } }
      else if (a.oy === 'attic') { W.atticSeed(a.tx, a.tz, a.pyaw == null ? Math.PI : a.pyaw); }
      try { W.view.target.set(a.tx, W.player.pos.y + 1.15, a.tz); if (W.deer && W.deer.root) { const dx = a.yaw; } try { W.snapCamera && W.snapCamera(); } catch (e) {} } catch (e) {}
      if (a.yaw != null) W.view.yaw = a.yaw; if (a.pitch != null) W.view.pitch = a.pitch; if (a.dist != null) W.view.dist = a.dist;
      return true; }""", cam)
    await pg.wait_for_timeout(wait)
    if cam.get('yaw') is not None or cam.get('pitch') is not None or cam.get('dist') is not None:
        await pg.evaluate("""(a) => { const W = window.__WT;
          if (a.yaw != null) W.view.yaw = a.yaw; if (a.pitch != null) W.view.pitch = a.pitch; if (a.dist != null) W.view.dist = a.dist;
          try { W.snapCamera(); } catch (e) {} return true; }""", cam)
    try:
        await pg.evaluate("() => new Promise(r => { let n = 0; const f = () => { if (++n >= 4) r(true); else requestAnimationFrame(f); }; requestAnimationFrame(f); setTimeout(() => r(false), 4000); })")
    except Exception:
        pass
    try:
        _ci = await pg.evaluate("() => { const W = window.__WT; return { p: [W.player.pos.x, W.player.pos.z].map(v => +v.toFixed(1)), c: [W.camera.position.x, W.camera.position.y, W.camera.position.z].map(v => +v.toFixed(2)), t: [W.view.target.x, W.view.target.y, W.view.target.z].map(v => +v.toFixed(2)), v: [+W.view.yaw.toFixed(2), +W.view.pitch.toFixed(2), +W.view.dist.toFixed(2)] }; }")
        print('  cam', _ci, flush=True)
    except Exception: pass
    await pg.wait_for_timeout(600)
    try:
        await pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))")
    except Exception: pass
    await pg.wait_for_timeout(500)
    for _try in range(6):
        try:
            await pg.screenshot(path=path, timeout=60000); break
        except Exception as e:
            print('shot retry', _try, str(e)[:80], flush=True)
            await pg.wait_for_timeout(1500)
    # 한 번 더 찍어 최신 프레임으로 덮어쓴다 (소프트웨어 렌더러에서 이전 프레임이 남는 경우 대비)
    await pg.wait_for_timeout(700)
    try:
        await pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))")
        await pg.screenshot(path=path, timeout=60000)
    except Exception: pass
    print('shot', path, flush=True)

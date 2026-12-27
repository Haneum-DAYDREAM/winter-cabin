"""am40 — 오두막 창문 풍경용 '실제 게임 광장 각도별 야경 캡처 4종' 생성 (UI/닉네임 없음 · 3D 씬만)
usage: python3 test/am40/capture_windows.py
"""
import os, sys, json, asyncio, threading, http.server, functools, base64, datetime
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8454
VER = '20261227am40'
URL = f'http://127.0.0.1:{PORT}/?v={VER}'
OUT = os.path.join(ROOT, 'assets/cabin_windows')
RAW = os.path.join(ROOT, 'test/am40/win_raw')
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']

# 밤 시간(21:30 KST)으로 Date 를 옮겨 하늘을 겨울밤으로 만든다 (캡처 전용)
TARGET_EPOCH_MS = int(datetime.datetime(2026, 12, 27, 21, 30, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=9))).timestamp() * 1000)
DATE_SHIM = "(() => { const OFFSET = %d - Date.now(); const _D = Date; const _now = _D.now.bind(_D); class D extends _D { constructor(...a) { if (a.length === 0) super(_now() + OFFSET); else super(...a); } static now() { return _now() + OFFSET; } } window.Date = D; })();" % TARGET_EPOCH_MS

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass

# 4컷: [파일명, 카메라 위치, 바라볼 곳, fov]
SHOTS = [
    ('view_tree',      [14.0, 7.0, 14.0],   [-1.0, 5.5, -4.0], 52),   # ① 메인 트리 방면
    ('view_skate',     [-22.0, 8.5, 26.0],  [-6.0, 0.5, 18.0], 55),   # ② 스케이트장 방면
    ('view_concert',   [58.0, 10.0, 50.0],  [67.8, 6.5, 30.5], 55),   # ③ 콘서트장 무대 방면
    ('view_snowfield', [26.0, 4.5, 6.0],    [36.0, 1.5, -8.0], 52),   # ④ 눈밭·가로등 방면
]

async def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(RAW, exist_ok=True)
    threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        ctx = await br.new_context(viewport={'width': 800, 'height': 800}, device_scale_factor=1, timezone_id='Asia/Seoul')
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        async def _route(route, request):
            if '/rest/v1/' in request.url and request.method in ('POST', 'PATCH', 'DELETE'):
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif '/rest/v1/' in request.url:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script(DATE_SHIM)
        await pg.goto(URL, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2500)
        for _ in range(60):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        info = await pg.evaluate("""() => { const W = window.__WT; return { keys: Object.keys(W).slice(0, 60), hasScene: !!W.scene, hasCam: !!W.camera, hasR: !!W.renderer,
          tree: W.world.tree ? W.world.tree.pos.toArray() : null, tree2: W.world.tree2 ? W.world.tree2.pos.toArray() : null,
          tb: W.world.tiktokBoard ? (W.world.tiktokBoard.pos ? W.world.tiktokBoard.pos.toArray ? W.world.tiktokBoard.pos.toArray() : W.world.tiktokBoard.pos : 'nopos') : null,
          conc: W.world.concertScreen ? { meshPos: W.world.concertScreen.mesh ? W.world.concertScreen.mesh.getWorldPosition(new (W.camera.position.constructor)()).toArray() : null, meshRot: W.world.concertScreen.mesh ? W.world.concertScreen.mesh.rotation.y : null, keys: Object.keys(W.world.concertScreen).slice(0,30) } : null,
          bigScreen: W.world.bigScreen ? 1 : 0,
          skate: W.world.skateGrp ? (W.world.skateGrp.position ? W.world.skateGrp.position.toArray() : null) : null,
          snow: W.world.giantSnowman ? W.world.giantSnowman.pos.toArray() : null,
          hour: new Date().getHours(), night: W.world.nightLevel ? W.world.nightLevel() : null }; }""")
        print('INFO', json.dumps(info, ensure_ascii=False)[:1200], flush=True)
        # 콘서트장(무대 LED) 표시 — 캡처용
        await pg.evaluate("() => { try { window.__party.CONC.on = true; window.__party.refreshParty(); } catch (e) {} }")
        await pg.wait_for_timeout(1200)
        # 플레이어를 화면 밖 먼 곳으로 (캡처에 아바타가 크게 잡히지 않게) — 대신 씬만 보이게
        await pg.evaluate("() => { try { const W = window.__WT; W.player.pos.set(320, 0, 320); } catch (e) {} }")
        await pg.wait_for_timeout(600)
        for name, cpos, ctgt, fov in SHOTS:
            res = await pg.evaluate("""([cpos, ctgt, fov]) => { const W = window.__WT; const Cam = W.camera.constructor; const V = W.camera.position.constructor;
              const cam = new Cam(fov, 1, 0.5, 3000); cam.position.set(cpos[0], cpos[1], cpos[2]); cam.lookAt(new V(ctgt[0], ctgt[1], ctgt[2]));
              W.scene.fog && (W.scene.fog.density = Math.min(W.scene.fog.density, 0.0016));
              W.renderer.render(W.scene, cam);
              return W.renderer.domElement.toDataURL('image/jpeg', 0.92); }""", [cpos, ctgt, fov])
            b64 = res.split(',', 1)[1]
            open(os.path.join(RAW, name + '.jpg'), 'wb').write(base64.b64decode(b64))
            print('saved', name, len(b64), flush=True)
        print('ERRS', errs[:4], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

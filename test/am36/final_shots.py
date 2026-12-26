"""am36 최종 스크린샷 5장(+보너스 2장) 생성 — 컨텍스트 손실 회피를 위해 스크린샷마다 새 페이지를 연다."""
import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8443
VER = '20261227am36'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
WRITES = []

def serve(port=None):
    port = port or PORT
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass

async def _open_page(br, URL, vp):
    ctx = await br.new_context(viewport=vp); pg = await ctx.new_page()
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            WRITES.append(mt + ' ' + u.split('/rest/v1/')[-1][:50])
            await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2200)
    if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2200)
    if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => { document.getElementById('un-ok').click(); }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); } }")
    return ctx, pg

async def _shot(pg, path, tries=4):
    for _ in range(tries):
        try:
            await pg.screenshot(path=path, timeout=60000)
            return True
        except Exception as e:
            print('shot retry', str(e)[:50], flush=True)
            await pg.wait_for_timeout(900)
    return False

# (파일명, 다락방?, setup JS)
SHOTS = [
 ('am36_taeyang_off.png', False, """() => { const W = window.__WT, OY = W.world.roomOriginY;
    W.player.pos.set(2.0, OY + 0.04, 11.0); W.player.baseY = OY + 0.04; W.player.yaw = Math.PI; W.player.targetYaw = Math.PI;
    W.view.yaw = -0.42; W.view.pitch = 0.13; W.view.dist = 4.2; W.debugStep(8, 1/60); W.snapCamera(); }"""),
 ('am36_taeyang_smooth.png', False, """() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
    W.taeyangPut(2.0, 11.0, -0.42); T.mode='idle'; T.idleAct='stand'; T.pauseT=99; T.targetYaw=-0.42; T.yaw=-0.42;
    W.player.pos.set(2.0, OY+0.04, 11.0); W.player.baseY = OY+0.04; W.deer.root.visible=false;
    document.getElementById('ctx-cabin').style.visibility='hidden';
    W.view.yaw=-0.42; W.view.pitch=0.13; W.view.dist=3.05; W.debugStep(8, 1/60); W.snapCamera(); }"""),
 ('am36_cabin_window_bowl.png', False, """() => { const W = window.__WT, OY = W.world.roomOriginY;
    W.taeyangPut(17.5, -13.0, -0.6); W.taeyang.pauseT = 99; W.taeyang.idleAct='stand'; W.taeyang.yaw=-0.6; W.taeyang.targetYaw=-0.6;
    W.player.pos.set(16.0, OY+0.04, -11.2); W.player.baseY=OY+0.04; W.player.yaw=0.75; W.player.targetYaw=0.75;
    W.view.yaw=-2.5; W.view.pitch=0.30; W.view.dist=7.4; W.debugStep(14,1/60); W.snapCamera(); }"""),
 ('am36_window_close.png', False, """() => { const W = window.__WT, OY = W.world.roomOriginY;
    W.player.pos.set(-4.3, OY+0.04, -14.0); W.player.baseY=OY+0.04; W.player.yaw=Math.PI; W.player.targetYaw=Math.PI;
    W.view.yaw=0.0; W.view.pitch=-0.12; W.view.dist=7.2; W.debugStep(14,1/60); W.snapCamera(); }"""),
 ('am36_bed_quilt.png', False, """() => { const W = window.__WT, OY = W.world.roomOriginY, B = W.world.roomBedPos;
    W.view.yaw=Math.PI/2; W.view.pitch=0.30; W.view.dist=7.0;
    W.state.roomPose='bed'; W.state._prePosePos={x:-20.6,z:-1.0}; W.state._poseSatAt=performance.now();
    W.player.pos.set(B.x, OY+1.02, B.z-0.22); W.player.baseY=OY+1.02; W.player.yaw=0; W.player.targetYaw=0;
    W.deer.root.position.copy(W.player.pos); W.deer.root.rotation.set(-Math.PI/2+0.34,0,0);
    W.debugStep(12,1/60); W.snapCamera(); }"""),
 ('am36_attic_office.png', True, """() => { const W = window.__WT, OY = W.world.atticOriginY;
    W.player.pos.set(-1.4, OY+0.04, 7.4); W.player.baseY=OY+0.04; W.player.yaw=-2.0; W.player.targetYaw=-2.0;
    W.hongGreet(); for (let k=0;k<17;k++) W.debugStep(10, 1/60);
    W.view.yaw=1.15; W.view.pitch=-0.16; W.view.dist=9.8; W.debugStep(2,1/60); W.snapCamera(); }"""),
 ('am36_attic_fridge.png', True, """() => { const W = window.__WT, OY = W.world.atticOriginY;
    W.atticFridgeToggle(true); W.debugStep(30,1/60);
    W.player.pos.set(10.4, OY+0.04, 2.2); W.player.baseY=OY+0.04; W.player.yaw=Math.PI/2; W.player.targetYaw=Math.PI/2;
    W.view.yaw=-1.05; W.view.pitch=0.14; W.view.dist=5.6; W.debugStep(4,1/60); W.snapCamera(); }"""),
 ('am36_attic_shelter.png', True, """() => { const W = window.__WT, OY = W.world.atticOriginY;
    W.player.pos.set(-2.0, OY+0.04, -6.2); W.player.baseY=OY+0.04; W.player.yaw=2.2; W.player.targetYaw=2.2;
    W.taeyangPut(-3.4,-7.6,0.5); W.taeyang.pauseT = 99; W.taeyang.idleAct='sit';
    W.view.yaw=0.95; W.view.pitch=0.30; W.view.dist=8.4; W.debugStep(16,1/60); W.snapCamera(); }"""),
]

async def capture_all(br, URL, OUT, vp=None, only=None):
    os.makedirs(OUT, exist_ok=True)
    done = []
    for name, attic, js in SHOTS:
        if only and name not in only: continue
        off_shot = (name == 'am36_taeyang_off.png')
        ok = False
        for attempt in range(3):
            ctx, pg = await _open_page(br, URL, vp or {'width': 1280, 'height': 800})
            try:
                await pg.evaluate("() => window.__enterCabinForGame()")
                await pg.wait_for_timeout(2200)
                if off_shot:
                    await pg.evaluate("() => { const W = window.__WT; W.setTaeyangEnabled(false); window.__party.applyLightstick(false); }")
                else:
                    await pg.evaluate("() => window.__WT.setTaeyangEnabled(true)")
                if attic:
                    await pg.evaluate("() => { const W = window.__WT; for (let i=0;i<5;i++) W.atticBedTap(); W.admSubmit('승이짱'); }")
                    await pg.wait_for_timeout(600)
                    await pg.evaluate("() => window.__WT.debugStep(40, 1/60)")
                await pg.evaluate(js)
                await pg.wait_for_timeout(1300)
                await pg.wait_for_timeout(2400)   # 토스트가 사라진 뒤에 찍는다
                st = await pg.evaluate("() => window.__WT.glState()")
                if st.get('lost'): raise RuntimeError('gl lost')
                ok = await _shot(pg, f'{OUT}/{name}')
                await pg.wait_for_timeout(500)
                st2 = await pg.evaluate("() => window.__WT.glState()")
                if ok and st2.get('lost'):
                    print('gl lost after shot', name, flush=True)
                    ok = False
            except Exception as e:
                print('shot attempt fail', name, str(e)[:80], flush=True)
            finally:
                await ctx.close()
            if ok: break
        print('SHOT', name, ok, flush=True)
        if ok: done.append(name)
    return done

async def main():
    OUT = sys.argv[1] if len(sys.argv) > 1 else '/workspace/downloads'
    MODE = sys.argv[2] if len(sys.argv) > 2 else 'local'
    ver = sys.argv[3] if len(sys.argv) > 3 else VER
    URL = f'http://127.0.0.1:{PORT}/?v={ver}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={ver}'
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit'])
        only = sys.argv[4].split(',') if len(sys.argv) > 4 else None
        done = await capture_all(br, URL, OUT, only=only)
        await br.close()
    print('FINAL_SHOTS_DONE', done, flush=True)

if __name__ == '__main__':
    asyncio.run(main())

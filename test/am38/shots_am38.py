"""am38 최종 스크린샷 — 요청 5장 (+보너스). 스크린샷마다 새 페이지를 연다.
usage: python3 test/am38/shots_am38.py [outdir] [local|live] [ver] [only,names]
"""
import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8445; VER = '20261227am38'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"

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
            await pg.screenshot(path=path, timeout=60000); return True
        except Exception as e:
            print('shot retry', str(e)[:50], flush=True); await pg.wait_for_timeout(900)
    return False

HIDE_UI = "const setUI=(hide)=>{document.querySelectorAll('#hud .ctx, #ctx-cabin, #ctx-pose, #topbar, #who-list').forEach(e=>e.style.visibility=hide?'hidden':'');};"

# (파일명, 다락방?, viewport, setup JS)
SHOTS = [
 ('am38_cabin_taeyang_corner.png', False, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.roomOriginY, T = W.taeyang;
    window.__WT.setTaeyangEnabled(true);
    W.taeyangPut(14.35, -6.55, 0.35); T.mode='idle'; T.idleAct='sit'; T.pauseT=999; T.yaw=0.32; T.targetYaw=0.32; T.root.rotation.y=0.32;
    T.label.visible = true;
    W.player.pos.set(14.3, OY+0.04, -4.4); W.player.baseY=OY+0.04; W.player.yaw=Math.PI; W.player.targetYaw=Math.PI;
    W.deer.root.visible = false;
    const setUI=(hide)=>{document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball').forEach(e=>e.style.visibility=hide?'hidden':'');}; setUI(true);
    W.view.yaw=0.02; W.view.pitch=0.34; W.view.dist=10.6; W.debugStep(20,1/60); W.snapCamera();
  }"""),
 ('am38_cabin_window_1.png', False, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.roomOriginY;
    W.player.pos.set(-4.35, OY+0.04, -12.0); W.player.baseY=OY+0.04; W.player.yaw=Math.PI; W.player.targetYaw=Math.PI;
    W.deer.root.visible=false;
    document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball').forEach(e=>e.style.visibility='hidden');
    W.view.yaw=0.0; W.view.pitch=-0.06; W.view.dist=6.0; W.debugStep(16,1/60); W.snapCamera();
  }"""),
 ('am38_cabin_window_2.png', False, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.roomOriginY;
    W.player.pos.set(4.35, OY+0.04, -12.0); W.player.baseY=OY+0.04; W.player.yaw=Math.PI; W.player.targetYaw=Math.PI;
    W.deer.root.visible=false;
    document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball').forEach(e=>e.style.visibility='hidden');
    W.view.yaw=0.0; W.view.pitch=-0.06; W.view.dist=6.0; W.debugStep(16,1/60); W.snapCamera();
  }"""),
 ('am38_cabin_window_3.png', False, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.roomOriginY;
    W.player.pos.set(-19.6, OY+0.04, -1.0); W.player.baseY=OY+0.04; W.player.yaw=Math.PI/2; W.player.targetYaw=Math.PI/2;
    W.deer.root.visible=false;
    document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball').forEach(e=>e.style.visibility='hidden');
    W.view.yaw=Math.PI/2; W.view.pitch=-0.05; W.view.dist=6.6; W.debugStep(16,1/60); W.snapCamera();
  }"""),
 ('am38_cabin_window_4.png', False, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.roomOriginY;
    W.player.pos.set(19.6, OY+0.04, 0.6); W.player.baseY=OY+0.04; W.player.yaw=-Math.PI/2; W.player.targetYaw=-Math.PI/2;
    W.deer.root.visible=false;
    document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball').forEach(e=>e.style.visibility='hidden');
    W.view.yaw=-Math.PI/2; W.view.pitch=-0.05; W.view.dist=6.6; W.debugStep(16,1/60); W.snapCamera();
  }"""),
 ('am38_bed_quilt_long.png', False, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.roomOriginY, B = W.world.roomBedPos;
    W.view.yaw=Math.PI/2; W.view.pitch=0.30; W.view.dist=7.4;
    W.state.roomPose='bed'; W.state._prePosePos={x:-20.6,z:-1.0}; W.state._poseSatAt=performance.now();
    W.player.pos.set(B.x, OY+1.02, B.z-0.22); W.player.baseY=OY+1.02; W.player.yaw=0; W.player.targetYaw=0;
    W.deer.root.position.copy(W.player.pos); W.deer.root.rotation.set(-Math.PI/2+0.34,0,0);
    document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball').forEach(e=>e.style.visibility='hidden');
    W.debugStep(12,1/60); W.snapCamera();
  }"""),
 ('am38_attic_wide.png', True, (1920, 800), """() => {
    const W = window.__WT, OY = W.world.atticOriginY;
    W.player.pos.set(0.0, OY+0.04, -1.0); W.player.baseY=OY+0.04; W.player.yaw=Math.PI; W.player.targetYaw=Math.PI;
    W.deer.root.visible=false;
    document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball,#ctx-hong').forEach(e=>e.style.visibility='hidden');
    W.taeyangPut(1.6, -5.8, 0.6); W.taeyang.pauseT=99; W.taeyang.idleAct='sit';
    W.view.yaw=0.0; W.view.pitch=0.33; W.view.dist=19.5; W.debugStep(24,1/60); W.snapCamera();
  }"""),
 ('am38_wall_clamp.png', True, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.atticOriginY;
    W.player.pos.set(18.0, OY+0.04, 15.0); W.player.baseY=OY+0.04; W.player.yaw=-2.2; W.player.targetYaw=-2.2;
    W.deer.root.visible=false;
    document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball,#ctx-hong').forEach(e=>e.style.visibility='hidden');
    W.view.yaw=0.785; W.view.pitch=0.30; W.view.dist=13.0; W.view.target.set(18.0, OY+1.15, 15.0); W.debugStep(16,1/60); W.snapCamera();
  }"""),
 ('am38_attic_detail_south.png', True, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.atticOriginY;
    W.player.pos.set(-1.0, OY+0.04, -1.5); W.player.baseY=OY+0.04; W.player.yaw=0; W.player.targetYaw=0;
    W.deer.root.visible=false;
    document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball,#ctx-hong').forEach(e=>e.style.visibility='hidden');
    W.view.yaw=Math.PI; W.view.pitch=0.30; W.view.dist=13.5; W.debugStep(24,1/60); W.snapCamera();
  }"""),
 ('am38_attic_tv_hammock.png', True, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.atticOriginY;
    W.player.pos.set(10.0, OY+0.04, -9.0); W.player.baseY=OY+0.04; W.player.yaw=Math.PI; W.player.targetYaw=Math.PI;
    W.deer.root.visible=false;
    document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball,#ctx-hong').forEach(e=>e.style.visibility='hidden');
    W.view.yaw=-0.10; W.view.pitch=0.20; W.view.dist=8.2; W.debugStep(20,1/60); W.snapCamera();
  }"""),
 ('am38_attic_hammock_lie.png', True, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.atticOriginY;
    W.atticPoseToggle('hammock', 0); W.debugStep(20,1/60); W.snapCamera();
  }"""),
 ('am38_taeyang_sleep.png', False, (1280, 800), """() => {
    const W = window.__WT, OY = W.world.roomOriginY;
    W.player.pos.set(13.0, OY+0.04, -6.0); W.player.baseY=OY+0.04; W.player.yaw=Math.PI; W.player.targetYaw=Math.PI;
    W.deer.root.visible=false;
    document.querySelectorAll('#ctx-cabin,#ctx-pose,#ctx-ball').forEach(e=>e.style.visibility='hidden');
    W.taeyangPut(15.2, -9.15, 0.4); W.taeyangStartSleepWalk(true);
    W.view.yaw=0.0; W.view.pitch=0.22; W.view.dist=7.2; W.debugStep(70,1/60); W.snapCamera();
  }"""),
]

async def capture_all(br, URL, OUT, only=None):
    os.makedirs(OUT, exist_ok=True)
    done = []
    for name, attic, vp, js in SHOTS:
        if only and name not in only: continue
        ok = False
        for attempt in range(3):
            ctx, pg = await _open_page(br, URL, {'width': vp[0], 'height': vp[1]})
            try:
                await pg.evaluate("() => window.__enterCabinForGame()")
                await pg.wait_for_timeout(2200)
                await pg.evaluate("() => window.__WT.setTaeyangEnabled(true)")
                if attic:
                    await pg.evaluate("() => { const W = window.__WT; for (let i=0;i<5;i++) W.atticBedTap(); W.admSubmit('승이짱'); }")
                    await pg.wait_for_timeout(600)
                    await pg.evaluate("() => window.__WT.debugStep(30, 1/60)")
                await pg.evaluate(js)
                await pg.wait_for_timeout(1400)
                await pg.wait_for_timeout(2400)
                if name == 'am38_wall_clamp.png':
                    await pg.evaluate("""() => { const W=window.__WT; const c=W.camera.position; const d=document.createElement('div');
                      d.style.cssText='position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:999;padding:9px 14px;border-radius:12px;background:rgba(12,16,28,.86);color:#eaf3ff;font:700 14px/1.35 system-ui,sans-serif;border:1px solid rgba(140,200,255,.55);white-space:nowrap;pointer-events:none';
                      d.textContent='카메라 x=' + c.x.toFixed(2) + ' · z=' + c.z.toFixed(2) + ' — 벽(±26.0 / ±20.0)에서 0.9m 안쪽으로 고정 (다락방)';
                      document.body.appendChild(d); }""")
                    await pg.wait_for_timeout(200)
                st = await pg.evaluate("() => window.__WT.glState()")
                if st.get('lost'): raise RuntimeError('gl lost')
                ok = await _shot(pg, f'{OUT}/{name}')
                await pg.wait_for_timeout(400)
                st2 = await pg.evaluate("() => window.__WT.glState()")
                if ok and st2.get('lost'): ok = False
            except Exception as e:
                print('shot attempt fail', name, str(e)[:100], flush=True)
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
        br = await pw.chromium.launch(args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required','--disable-gpu-watchdog','--disable-gpu-process-crash-limit'])
        only = sys.argv[4].split(',') if len(sys.argv) > 4 else None
        done = await capture_all(br, URL, OUT, only=only)
        await br.close()
    print('FINAL_SHOTS_DONE', done, flush=True)

if __name__ == '__main__':
    asyncio.run(main())

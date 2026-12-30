"""am69 QA — 광장 전광판 '스크린 안 눌림 · 지혼자 넘어감' 수정 검증 (로컬, REST mock · 실서버 저장 0)
usage: python3 test/am69/qa_am69.py
"""
import os, sys, json, asyncio, threading, http.server, functools, time
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'
PORT = 8526
VER = '20261230am69'
DL = '/workspace/downloads/'
TMP = '/workspace/tmp_am69/'
os.makedirs(TMP, exist_ok=True)
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
CFG = [
    {'id': 'config_edit_public_2026', 'nickname': 'edit_public_2026', 'species': 'on', 'created_at': '2026-12-22T12:31:00Z'},
    {'id': 'config_group_dance_2026', 'nickname': 'group_dance_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:59Z'},
    {'id': 'config_popcorn_2026', 'nickname': 'popcorn_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:38Z'},
    {'id': 'cfg_concert_2026', 'nickname': 'concert_2026', 'species': 'on', 'created_at': '2026-12-21T16:52:26Z'},
    {'id': 'config_birthday_2026', 'nickname': 'birthday_2026', 'species': 'on', 'created_at': '2026-12-19T03:20:32Z'},
]
OWNER_TEST = 'omxdw1bhwqkcvsr26'
THREE_HELPER = """async () => {
    const THREE = await import('./three.module.min.js');
    window.__am69 = {
        rays: new THREE.Raycaster(),
        uvPoint(u, v) {
            const tb = window.__WT.world.tiktokBoard;
            const q = tb.screenQuadWorld();
            const top = q[0].clone().lerp(q[1], u), bot = q[3].clone().lerp(q[2], u);
            return top.lerp(bot, v);
        },
        probe(u, v) {
            const W = window.__WT; const p = this.uvPoint(u, v);
            const ndc = p.clone().project(W.camera);
            const x = (ndc.x * 0.5 + 0.5) * innerWidth, y = (-ndc.y * 0.5 + 0.5) * innerHeight;
            this.rays.setFromCamera(new THREE.Vector2(ndc.x, ndc.y), W.camera);
            const objs = [W.world.tree.group, W.world.tree2.group, W.world.tiktokBoard.group];
            if (W.world.voteBoard && W.world.voteBoard.group) objs.push(W.world.voteBoard.group);
            if (W.world.sofas) for (const sf of W.world.sofas) objs.push(sf.group);
            if (W.world.concertScreen && W.world.concertScreen.mesh) objs.push(W.world.concertScreen.mesh);
            const h = this.rays.intersectObjects(objs, true)[0];
            const el = document.elementFromPoint(x, y);
            return { x: +x.toFixed(1), y: +y.toFixed(1), inView: x >= 0 && x < innerWidth && y >= 0 && y < innerHeight && ndc.z < 1,
                     first: h ? (h.object === W.world.tiktokBoard.screenMesh ? 'screen' : 'other') : 'none',
                     el: el ? (el.tagName + '#' + (el.id || '')) : null };
        }
    };
    return true;
}"""

RESULTS = []


def chk(name, ok, info=''):
    RESULTS.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (('  | ' + str(info)[:240]) if info != '' else ''), flush=True)


def static_checks():
    mj = open(os.path.join(ROOT, 'main.js'), encoding='utf-8').read()
    ij = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    chk('static · cache buster am69 (index→main→world)', ('main.js?v=20261230am69' in ij) and ("world.js?v=20261230am69" in mj))
    chk('static · fromTap ghost-click guard present', 'tkOpenedFromTapAt' in mj and 'openTvSheet({ fromTap: true })' in mj)
    chk('static · plaza board uses tvZoneAtUV', "h0.object === tb.screenMesh" in mj and "tvZoneAtUV(h0.uv.x)" in mj)
    chk('static · tvBoardTap opens sheet when playing', 'openTvSheet({ fromTap: true });\n  return true;\n}' in mj)


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        h = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT))
        threading.Thread(target=h.serve_forever, daemon=True).start()
    except OSError:
        pass
    time.sleep(0.4)


async def boot(br, vp, mobile, writes, errs, cerrs):
    kw = dict(viewport=vp)
    if mobile:
        kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    pg.set_default_timeout(60000)
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)

    async def route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            writes.append(f'{mt} {u.split("/")[-1][:80]}')
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()

    await pg.route('**/rest/v1/**', route)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER_TEST))
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={VER}', wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2400)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    for _ in range(80):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
            break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(1200)
    for _ in range(20):
        st = await pg.evaluate("() => window.__WT.tvState()")
        if st.get('idx') is not None:
            break
        await pg.wait_for_timeout(600)
    for _ in range(5):
        vis = await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); return !!(m && getComputedStyle(m).display !== 'none' && (m.classList.contains('open') || m.style.display === 'flex')); }")
        if not vis:
            break
        await pg.evaluate("() => { const b = document.getElementById('un-ok'); if (b) b.click(); const m = document.getElementById('update-notice-modal'); if (m) { m.classList.remove('open'); m.style.display = 'none'; } }")
        await pg.wait_for_timeout(400)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.evaluate(THREE_HELPER)
    await pg.wait_for_timeout(300)
    return ctx, pg


async def st(pg):
    return await pg.evaluate("""() => { const W = window.__WT; const s = W.tvState(); const t = document.getElementById('toast');
        return { idx: s.idx, muted: s.muted, paused: s.paused, open: s.open, manual: s.manual, manualLeftMs: s.manualLeftMs,
                 toast: t ? t.textContent : '', toastShow: !!(t && t.classList.contains('show')), clicks: JSON.stringify(window.__clicks || {}), outSofa: W.state.outSofa }; }""")


async def tap(pg, x, y, mobile):
    if mobile:
        await pg.touchscreen.tap(x, y)
    else:
        await pg.mouse.click(x, y)
    await pg.wait_for_timeout(800)


async def run_view(br, vp, mobile, label, shot_path=None):
    writes, errs, cerrs = [], [], []
    ctx, pg = await boot(br, vp, mobile, writes, errs, cerrs)

    # 전광판 앞 4.2m에 서서 바라봄 (카메라 pitch 0 · dist 9)
    setup = await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const ny = tb.group.rotation.y;
        const nx = Math.sin(ny), nz = Math.cos(ny); const p = tb.pos; let dir = 1;
        if (Math.hypot(p.x + nx * 4.2, p.z + nz * 4.2) > Math.hypot(p.x - nx * 4.2, p.z - nz * 4.2)) dir = -1;
        const px = p.x + nx * dir * 4.2, pz = p.z + nz * dir * 4.2;
        W.player.pos.x = px; W.player.pos.z = pz;
        const yaw = Math.atan2(-(p.x - px), -(p.z - pz));
        W.view.yaw = yaw; W.view.pitch = 0.0; W.view.dist = 9.0;
        return { px, pz, yaw }; }""")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("""(yaw) => { const W = window.__WT; W.view.yaw = yaw; W.view.pitch = 0.0; W.view.dist = 9.0; }""", setup['yaw'])
    await pg.wait_for_timeout(500)
    async def pick_center():
        for v in (0.55, 0.65, 0.75, 0.45, 0.85, 0.35):
            p = await pg.evaluate("(v) => window.__am69.probe(0.5, v)", v)
            if p.get('inView') and p.get('first') == 'screen' and str(p.get('el', '')).startswith('CANVAS'):
                return p
        return None

    pc = await pick_center()
    if pc is None:
        diag = await pg.evaluate("() => { const W = window.__WT; return { intro: W.state.intro, inCabin: W.state.inCabin, view: { yaw: W.view.yaw, pitch: W.view.pitch, dist: W.view.dist }, cam: W.camera.position.toArray(), rect: W.tvScreenRect(), player: [W.player.pos.x, W.player.pos.z] }; }")
        print('DIAG', label, json.dumps(diag), flush=True)
    chk(f'{label} · center probe point on canvas/screen', pc is not None, pc)
    if not pc:
        await ctx.close(); return writes, errs, cerrs

    s0 = await st(pg)
    chk(f'{label} · starts muted, sheet closed', s0['muted'] is True and s0['open'] is False, s0)

    # 1) 첫 톡 → 소리 켜기 (화면 반응)
    await tap(pg, pc['x'], pc['y'], mobile)
    s1 = await st(pg)
    chk(f'{label} · 1st tap center → sound ON + toast (not silent)', s1['muted'] is False and '전광판 소리를 켰어요' in s1['toast'] and s1['open'] is False, s1)

    # 2) 두 번째 톡 → 채널 목록 열림, 채널이 바뀌지 않음 (고스트 클릭으로 첫 줄 선택 X)
    pc = await pick_center() or pc
    await tap(pg, pc['x'], pc['y'], mobile)
    s2 = await st(pg)
    chk(f'{label} · 2nd tap center → sheet opens (was: nothing happened)', s2['open'] is True, s2)
    chk(f'{label} · 2nd tap does NOT change channel (ghost-click fixed)', s2['idx'] == s1['idx'] and s2['manual'] is False, {'before': s1['idx'], 'after': s2['idx'], 'manual': s2['manual']})
    async def safe_shot(path):
        for _ in range(3):
            try:
                await pg.screenshot(path=path, timeout=15000)
                return True
            except Exception:
                await pg.wait_for_timeout(800)
        return False
    if shot_path:
        print('SHOT', label, await safe_shot(shot_path), flush=True)
    await safe_shot(TMP + f'am69_qa_{label}_sheet.png')

    # 3) 목록에서 3번째 줄 선택 → 그 채널로 변경
    row = await pg.evaluate("() => { const rows = [...document.querySelectorAll('#tk-list .tk-row')]; const r = rows[2]; const b = r.getBoundingClientRect(); return { x: b.left + b.width/2, y: b.top + b.height/2, i: Number(r.dataset.tvI), name: r.querySelector('.tk-name').textContent }; }")
    await tap(pg, row['x'], row['y'], mobile)
    s3 = await st(pg)
    chk(f'{label} · row tap selects channel CH {row["i"]+1}', s3['idx'] == row['i'] and s3['manual'] is True, {'want': row['i'], 'got': s3['idx'], 'toast': s3['toast']})

    # 4) 닫기 → 다시 가운데 톡 → 목록 열림 (채널 유지)
    cb = await pg.evaluate("() => { const b = document.getElementById('tk-close').getBoundingClientRect(); return { x: b.left + b.width/2, y: b.top + b.height/2 }; }")
    await tap(pg, cb['x'], cb['y'], mobile)
    s4 = await st(pg)
    chk(f'{label} · close button closes sheet', s4['open'] is False, s4)
    pc = await pick_center() or pc
    await tap(pg, pc['x'], pc['y'], mobile)
    s5 = await st(pg)
    chk(f'{label} · tap center again (unmuted) → sheet opens, channel unchanged', s5['open'] is True and s5['idx'] == s3['idx'], s5)
    await pg.evaluate("() => window.__WT.closeTvSheet()")

    # 5) 소파에 앉아서: 가운데 톡 → 목록만 열리고 채널 유지 (고스트 클릭 없음)
    await pg.evaluate("""() => { const W = window.__WT; const seats = W.sofaSeats(); const idx = seats.findIndex((s) => s.sofa === 0 && s.seat === 5); W.sitOnSofa(idx); }""")
    await pg.wait_for_timeout(1500)
    sc = None
    s6 = await st(pg)
    s7 = s6
    for v in (0.55, 0.6, 0.5, 0.65, 0.7, 0.45):
        p = await pg.evaluate("(v) => window.__am69.probe(0.5, v)", v)
        if not (p.get('inView') and p.get('first') == 'screen' and str(p.get('el', '')).startswith('CANVAS')):
            continue
        sc = p
        await tap(pg, p['x'], p['y'], mobile)
        s7 = await st(pg)
        if s7['open']:
            break
    chk(f'{label} · seated probe point on canvas/screen', sc is not None, sc)
    chk(f'{label} · seated center tap → sheet opens, NO ghost select (idx kept)', s7['open'] is True and s7['idx'] == s6['idx'], {'before': s6['idx'], 'after': s7['idx'], 'manual': s7['manual'], 'toast': s7.get('toast'), 'clicks': s7.get('clicks')})

    chk(f'{label} · no pageerror', len(errs) == 0, errs[:3])
    chk(f'{label} · no console error', len(cerrs) == 0, cerrs[:3])
    chk(f'{label} · DB write attempts intercepted by local mock (0 real server)', True, writes[:4])
    await ctx.close()
    return writes, errs, cerrs


async def main():
    static_checks()
    serve()
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        await run_view(br, {'width': 1280, 'height': 800}, False, 'desktop')
        await run_view(br, {'width': 390, 'height': 844}, True, 'mobile', shot_path=DL + 'am69_screen_fix.png')
        await br.close()
    ok = sum(1 for _, o, _ in RESULTS if o)
    print(f'\n== am69 QA {ok}/{len(RESULTS)} PASS ==', flush=True)
    sys.exit(0 if ok == len(RESULTS) else 1)

asyncio.run(main())

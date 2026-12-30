"""am72 QA — 광장 전광판 탭 구역 되돌림 + iOS 자동재생 차단 소리 복구 (로컬, REST mock · 실서버 저장 0)
usage: python3 test/am72/qa_am72.py
"""
import os, sys, json, asyncio, threading, http.server, functools, time
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'
PORT = 8532
VER = '20261230am72'
TMP = '/workspace/tmp_am72/'
DL = '/workspace/downloads/'
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
CFG = [
    {'id': 'config_edit_public_2026', 'nickname': 'edit_public_2026', 'species': 'on', 'created_at': '2026-12-22T12:31:00Z'},
    {'id': 'config_group_dance_2026', 'nickname': 'group_dance_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:59Z'},
    {'id': 'config_popcorn_2026', 'nickname': 'popcorn_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:38Z'},
    {'id': 'cfg_concert_2026', 'nickname': 'concert_2026', 'species': 'on', 'created_at': '2026-12-21T16:52:26Z'},
    {'id': 'config_birthday_2026', 'nickname': 'birthday_2026', 'species': 'on', 'created_at': '2026-12-19T03:20:32Z'},
]
OWNER_A = 'omxdw1bhwqkcvsr26'
OWNER_B = 'omxdw1bhwqkcvsr27'
THREE_HELPER = """async () => {
    const THREE = await import('./three.module.min.js');
    window.__p = {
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
            if (W.world.sofas) for (const sf of W.world.sofas) objs.push(sf.group);
            if (W.world.concertScreen && W.world.concertScreen.mesh) objs.push(W.world.concertScreen.mesh);
            const h = this.rays.intersectObjects(objs, true)[0];
            const el = document.elementFromPoint(x, y);
            return { x: +x.toFixed(1), y: +y.toFixed(1), inView: x >= 0 && x < innerWidth && y >= 0 && y < innerHeight && ndc.z < 1,
                     first: h ? (h.object === W.world.tiktokBoard.screenMesh ? 'screen' : 'other') : 'none',
                     uv: h && h.uv ? +h.uv.x.toFixed(3) : null,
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
    chk('static · cache buster am72 (index→main→world)', ('main.js?v=20261230am72' in ij) and ("world.js?v=20261230am72" in mj))
    i0 = mj.index('if (isTiktok) {')
    seg = mj[i0:mj.index('if (world.concertScreen && world.concertScreen.mesh', i0)]
    chk('static · 광장 전광판 탭 구역(tvStep) 제거', 'tvStep(' not in seg and 'tvZoneAtUV(h0.uv.x)' not in seg)
    chk('static · 탭은 tvBoardTap/목록만 (am69 고스트 클릭 가드 유지)', 'tvBoardTap();' in seg and 'openTvSheet({ fromTap: true })' in seg and 'tkOpenedFromTapAt' in mj)
    chk('static · iOS 자동재생 차단 소리 복구(③-b) 존재', 'tv.autoplayBlocked && tv.muted && !tv.soundByUser' in mj and 'tvSetSound(true); AUDIO_HEALTH.tvFixes++' in mj)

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

async def boot(br, vp, mobile, owner, nick, writes, errs, cerrs):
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
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={VER}', wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2400)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', nick)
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

STATE_JS = """() => { const W = window.__WT; const s = W.tvState(); const t = document.getElementById('toast');
  return { idx: s.idx, muted: s.muted, paused: s.paused, open: s.open, manual: s.manual, blocked: s.autoplayBlocked,
           toast: t ? t.textContent : '', bc: (W._bcLog||[]).filter(x=>x.ev==='tv_sync').length }; }"""

async def go_near(pg):
    await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const ny = tb.group.rotation.y;
        const nx = Math.sin(ny), nz = Math.cos(ny); const p = tb.pos; let dir = 1;
        if (Math.hypot(p.x + nx * 4.2, p.z + nz * 4.2) > Math.hypot(p.x - nx * 4.2, p.z - nz * 4.2)) dir = -1;
        const px = p.x + nx * dir * 4.2, pz = p.z + nz * dir * 4.2;
        W.player.pos.x = px; W.player.pos.z = pz;
        const yaw = Math.atan2(-(p.x - px), -(p.z - pz));
        W.view.yaw = yaw; W.view.pitch = 0.0; W.view.dist = 9.0;
        return { px, pz, yaw }; }""")
    await pg.wait_for_timeout(1200)

async def probe_at(pg, u):
    for attempt in range(3):
        for v in (0.55, 0.65, 0.75, 0.45, 0.85, 0.35):
            p = await pg.evaluate("(a) => window.__p.probe(a[0], a[1])", [u, v])
            if p.get('inView') and p.get('first') == 'screen' and str(p.get('el', '')).startswith('CANVAS'):
                return p
        await pg.wait_for_timeout(700)
    return None

async def probe_edge(pg, us=(0.06, 0.10, 0.14, 0.18, 0.24, 0.30)):
    for u in us:
        p = await probe_at(pg, u)
        if p:
            p['probe_u'] = u
            return p
    for u in (0.94, 0.90, 0.86, 0.82, 0.76, 0.70):
        p = await probe_at(pg, u)
        if p:
            p['probe_u'] = u
            return p
    return None

async def tap(pg, x, y, mobile):
    if mobile:
        await pg.touchscreen.tap(x, y)
    else:
        await pg.mouse.click(x, y)
    await pg.wait_for_timeout(900)

async def run_view(br, vp, mobile, label, shot=None):
    writes, errs, cerrs = [], [], []
    ctx, pg = await boot(br, vp, mobile, OWNER_A, '승이(테스트)', writes, errs, cerrs)
    await go_near(pg)
    s0 = await pg.evaluate(STATE_JS)
    chk(f'{label} · starts muted, sheet closed', s0['muted'] is True and s0['open'] is False, s0)
    pc = await probe_at(pg, 0.5)
    chk(f'{label} · center probe on canvas', pc is not None, pc)
    if not pc:
        await ctx.close(); return
    await tap(pg, pc['x'], pc['y'], mobile)
    s1 = await pg.evaluate(STATE_JS)
    chk(f'{label} · 1st tap center → sound ON, no tv_sync broadcast', s1['muted'] is False and s1['bc'] == 0 and s1['open'] is False, s1)

    # 왼쪽 가장자리 탭(uv 0.06): 예전 am69면 채널이 바뀌고 tv_sync 가 나갔다 — 이제는 목록만 열려야 한다
    idx_before = s1['idx']
    pe = await probe_edge(pg)
    if pe is None:
        chk(f'{label} · edge probe on canvas', False, 'probe none'); await ctx.close(); return
    s2 = None
    for _try in range(3):
        pe = await probe_edge(pg) or pe
        await tap(pg, pe['x'], pe['y'], mobile)
        s2 = await pg.evaluate(STATE_JS)
        if s2['open'] or s2['idx'] != idx_before or s2['manual']:
            break
        await pg.wait_for_timeout(500)
    print(f'   [{label}] edge probe used u={pe.get("probe_u")} xy=({pe["x"]},{pe["y"]})', flush=True)
    chk(f'{label} · left-edge tap (uv .06) → channel NOT changed, no tv_sync', s2['idx'] == idx_before and s2['bc'] == 0 and s2['manual'] is False, {'before': idx_before, 'after': s2['idx'], 'manual': s2['manual'], 'bc': s2['bc']})
    if not mobile:
        chk(f'{label} · left-edge tap → channel list opens (sound stays ON)', s2['open'] is True and s2['muted'] is False, s2)
    else:
        chk(f'{label} · left-edge tap → sheet opens OR (배경 톡으로 빗나가도) 채널·소리 변화 없음', s2['muted'] is False, s2)
    if shot:
        try: await pg.screenshot(path=shot)
        except Exception: pass
    await pg.evaluate("() => window.__WT.closeTvSheet()")
    await pg.wait_for_timeout(400)
    # 오른쪽 가장자리(uv 0.94): 소리를 끄고 시도 정리 — 채널은 그대로
    idx_before = s2['idx']
    pe2 = await probe_edge(pg, us=(0.94, 0.90, 0.86, 0.82, 0.76, 0.70, 0.06, 0.10, 0.14, 0.18))
    if pe2:
        await tap(pg, pe2['x'], pe2['y'], mobile)
        s3 = await pg.evaluate(STATE_JS)
        chk(f'{label} · right-edge tap (uv .94) → channel NOT changed, no tv_sync', s3['idx'] == idx_before and s3['bc'] == 0 and s3['manual'] is False, {'before': idx_before, 'after': s3['idx'], 'manual': s3['manual'], 'bc': s3['bc']})
        await pg.evaluate("() => window.__WT.closeTvSheet()")

    # iOS 자동재생 차단 시뮬레이션: 다음 play()가 NotAllowedError 로 거절 → tv.muted=true & autoplayBlocked=true → 아무 터치 → 복구
    await pg.evaluate("""() => { const W = window.__WT; if (W.tvState().muted) W.tvSetSound ? W.tvSetSound(true) : W.tvSelect(W.tvState().idx); }""")
    sim = await pg.evaluate("""async () => {
      const W = window.__WT;
      const orig = HTMLMediaElement.prototype.play;
      let once = true;
      HTMLMediaElement.prototype.play = function() { if (once && this.id && this.id.startsWith('tv-src-')) { once = false; return Promise.reject(new DOMException('blocked', 'NotAllowedError')); } return orig.apply(this, arguments); };
      try { W.tvJoin(W.tvState().idx, Date.now(), { paused: false }); } catch (e) {}
      await new Promise(r => setTimeout(r, 300));
      HTMLMediaElement.prototype.play = orig;
      const s = W.tvState();
      return { muted: s.muted, blocked: s.autoplayBlocked };
    }""")
    chk(f'{label} · play blocked → tv muted + autoplayBlocked (fallback)', sim['muted'] is True and sim['blocked'] is True, sim)
    await pg.wait_for_timeout(300)
    # 아무 곳이나 한 번 터치(제스처) → 광장 전광판 소리 자동 복구
    if mobile:
        await pg.touchscreen.tap(vp['width'] // 2, 40)
    else:
        await pg.mouse.click(vp['width'] // 2, 40)
    await pg.wait_for_timeout(700)
    s4 = await pg.evaluate(STATE_JS)
    chk(f'{label} · next gesture → sound restored automatically (muted=false, blocked=false)', s4['muted'] is False and s4['blocked'] is False, s4)
    chk(f'{label} · no pageerror', len(errs) == 0, errs[:3])
    chk(f'{label} · no console error', len(cerrs) == 0, cerrs[:3])
    await ctx.close()

async def two_client(br):
    """A(소리 ON)가 tv_sync 받으면 채널만 따라가고 소리 설정은 유지되는지 + 목록 선택은 여전히 전원 동기화되는지"""
    wA, eA, cA, wB, eB, cB = [], [], [], [], [], []
    ctxA, A = await boot(br, {'width': 1280, 'height': 800}, False, OWNER_A, '승이(테스트)A', wA, eA, cA)
    ctxB, B = await boot(br, {'width': 390, 'height': 844}, True, OWNER_B, '승이(테스트)B', wB, eB, cB)
    await A.evaluate("() => { for (const id of ['un-ok']) { const b = document.getElementById(id); if (b) b.click(); } const m = document.getElementById('update-notice-modal'); if (m) { m.classList.remove('open'); m.style.display = 'none'; } }")
    await go_near(A); await go_near(B)
    await A.wait_for_timeout(1200)
    pc = await probe_at(A, 0.5)
    if pc is None:
        print('   [2인] A probe diag', await A.evaluate("() => ({ p: window.__p.probe(0.5, 0.55), intro: window.__WT.state.intro, view: window.__WT.view, cam: window.__WT.camera.position.toArray(), modal: (() => { const m = document.getElementById('update-notice-modal'); return m ? getComputedStyle(m).display : null; })() })"), flush=True)
        await A.screenshot(path=TMP + 'twoA_diag.png')
    chk('2인 · A center probe', pc is not None, pc)
    if pc is None:
        await ctxA.close(); await ctxB.close(); return
    await A.mouse.click(pc['x'], pc['y']); await A.wait_for_timeout(900)
    sa = await A.evaluate(STATE_JS)
    chk('2인 · A sound ON', sa['muted'] is False, sa)
    # B: 목록에서 다른 채널 선택
    await B.evaluate("() => { const W = window.__WT; W.tvSelect((W.tvState().idx + 1) % 47); }")
    await B.wait_for_timeout(1500)
    sb = await B.evaluate(STATE_JS); sa2 = await A.evaluate(STATE_JS)
    chk('2인 · B 목록 선택 → A 도 같은 채널로 동기화 (수신측은 manualUntil 로 따라감)', sa2['idx'] == sb['idx'] and sb['manual'] is True and sa2['manual'] is False, {'A': sa2['idx'], 'B': sb['idx'], 'B_manual': sb['manual']})
    chk('2인 · A 소리 설정 유지(수신 후 muted=false 그대로)', sa2['muted'] is False, sa2)
    chk('2인 · no pageerror', len(eA) == 0 and len(eB) == 0, [eA[:2], eB[:2]])
    await ctxA.close(); await ctxB.close()

async def main():
    os.makedirs(TMP, exist_ok=True)
    static_checks()
    serve()
    only = sys.argv[1] if len(sys.argv) > 1 else ''
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        if only != 'two':
            await run_view(br, {'width': 1280, 'height': 800}, False, 'desktop')
            await run_view(br, {'width': 390, 'height': 844}, True, 'mobile390', shot=DL + 'am72_mobile_sheet.png')
        await two_client(br)
        await br.close()
    ok = sum(1 for _, o, _ in RESULTS if o)
    print(f'\n== am72 QA {ok}/{len(RESULTS)} PASS ==', flush=True)
    with open(TMP + ('qa_am72_two_result.json' if only == 'two' else 'qa_am72_result.json'), 'w', encoding='utf-8') as f:
        json.dump([{'name': n, 'ok': o, 'info': str(i)} for n, o, i in RESULTS], f, ensure_ascii=False, indent=1)
    sys.exit(0 if ok == len(RESULTS) else 1)

asyncio.run(main())

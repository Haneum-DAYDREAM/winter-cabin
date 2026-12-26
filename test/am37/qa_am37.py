"""am37 QA — 🐶 태양이 ON 기본값 · 관리자 코드 입력창 키보드(포커스) · [태양이 표시] 토글 터치 (v=20261227am37)
usage: python3 test/am37/qa_am37.py [local|live] [ver]
- 모바일 390×844 · has_touch · 진짜 touchscreen.tap 으로만 입력칸·버튼을 누른다 (JS .click() 대행 금지)
- Supabase 쓰기는 스텁(201), 실시간 WebSocket 차단
"""
import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8437
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261227am37'
OUT = f'{ROOT}/test/am37/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
FAILS = []
LAUNCH_ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass


def chk(d, name):
    ok = all(bool(v) for v in d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False), flush=True)
    FAILS.append((name, ok))
    return ok


def static_checks():
    idx = open(f'{ROOT}/index.html', encoding='utf-8').read()
    mj = open(f'{ROOT}/main.js', encoding='utf-8').read()
    chk({
        'index main.js?v=am37': f'main.js?v={VER}' in idx,
        'main.js world.js?v=am37': f"world.js?v={VER}" in mj,
        'default ON via v2 key (only "0" is OFF)': "localStorage.getItem('wc_taeyang_on_v2') !== '0'" in mj,
        'setTaeyangEnabled writes v2 key': "localStorage.setItem('wc_taeyang_on_v2'" in mj and 'wc_taeyang_on_v1' not in mj,
        'CSS pointer-events auto + user-select text + touch-action manipulation on modal/input': all(x in idx for x in ['#admin-mode-modal { position:fixed; inset:0; z-index:97;', 'pointer-events:auto !important', '-webkit-user-select:text !important', 'touch-action:manipulation !important', '#admin-mode-modal input { width:100%']),
        'admin panel/button pointer-events auto': '#admin-panel { position:fixed; top:104px; left:10px; right:auto;' in idx and '#admin-panel.on { display:flex; }' in idx,
        'global handlers exempt admin UI': "const inAdminUI = (t) =>" in mj and "t.closest('#admin-mode-modal, #admin-panel')) return;" in mj,
        'openAdminModal sync focus': "try { inp.focus({ preventScroll: true }); } catch (e) { try { inp.focus(); } catch (_) {} }" in mj,
        'wireAdminPanel touchend+click dedupe': "el.addEventListener('touchend', fire, { passive: false });" in mj and 'if (now - lastFire < 350) return;' in mj,
        'modal plain (no spoiler words, no emoji)': all(x in idx for x in ['<h2>관리자 모드</h2>', 'id="admin-pw-input"', 'placeholder="코드 입력"', 'id="admin-pw-ok">확인</button>', 'id="admin-pw-cancel">취소</button>']) and '🔐' not in idx,
        'modal has no spoiler words': not any(w in idx.split('id="admin-mode-modal"')[1].split('</div>\n</div>')[0] for w in ['다락방', '2층', '비밀', '히든', '쉼터', 'ESN']),
        'toggle html default text ON': 'id="admin-taeyang-toggle">태양이 표시: ON</button>' in idx,
    }, 'S 정적 — am37 핫픽스 코드 검증')


async def boot(br, init_ls=None, vp=None):
    kw = dict(viewport=vp or {'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw); pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    if init_ls:
        await pg.add_init_script("try { %s } catch (e) {}" % '; '.join(f"localStorage.setItem({json.dumps(k)},{json.dumps(v)})" for k, v in init_ls.items()))
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#gift-notice.on'):
        await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2500)
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); } }")
    await pg.wait_for_timeout(200)
    return ctx, pg, errs


async def poll(pg, js, timeout_ms=5000, step=150):
    waited = 0
    while waited <= timeout_ms:
        try:
            if await pg.evaluate(js): return True
        except Exception: pass
        await pg.wait_for_timeout(step); waited += step
    return False


async def center(pg, sel):
    r = await pg.evaluate("(s) => { const e = document.querySelector(s); const r = e.getBoundingClientRect(); return { x: r.left + r.width/2, y: r.top + r.height/2, w: r.width, h: r.height }; }", sel)
    return r


async def main():
    threading.Thread(target=serve, daemon=True).start()
    static_checks()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=LAUNCH_ARGS)

        # ---------- 1. 첫 진입 기본 ON (localStorage 비어 있음) ----------
        ctx, pg, errs = await boot(br)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(600)
        await poll(pg, "() => { const T = window.__WT && window.__WT.taeyang; return !!(T && T.root && T.root.visible && T.label && T.label.visible); }", 6000)
        t0 = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang;
          const pc = W.world.petCorners || {}; const pb = W.world.petBall || {};
          const ctxT = document.getElementById('ctx-taeyang');
          return { lsV1: localStorage.getItem('wc_taeyang_on_v1'), lsV2: localStorage.getItem('wc_taeyang_on_v2'),
            en: W.taeyangEnabled(), rootVis: !!T.root.visible, labelVis: !!(T.label && T.label.visible), parentCabin: T.root.parent === W.world.cabinRoom,
            cabinCorner: !!(pc.cabin && pc.cabin.group && pc.cabin.group.visible), cabinBall: !!(pb.cabin && pb.cabin.mesh && pb.cabin.mesh.visible),
            ctxTaeyangExists: !!ctxT, inCabin: W.state.inCabin }; }""")
        chk({'default ON without any key': t0['en'] is True and t0['lsV2'] is None,
             'taeyang visible in cabin (root+label+bowls+ball)': t0['rootVis'] is True and t0['labelVis'] is True and t0['cabinCorner'] is True and t0['cabinBall'] is True and t0['parentCabin'] is True},
            '진입 직후 태양이 기본 ON — 본체·이름표·밥/물그릇·공 표시')

        # 심플 UI — 모달·패널에 스포일러 단어 0건 (실제 DOM)
        ui = await pg.evaluate("""() => { const m = document.getElementById('admin-mode-modal'); return { h2: m.querySelector('h2').textContent, txt: m.innerText.replace(/\\n/g,' | '), hidden: getComputedStyle(m).display }; }""")
        chk({'modal hidden before 5 taps': ui['hidden'] == 'none', 'modal plain': ui['h2'] == '관리자 모드' and not any(w in ui['txt'] for w in ['다락방', '2층', '비밀', '히든', '쉼터', 'ESN'])},
            '관리자 모드 모달 — 심플 UI 유지 (스포일러 0)')

        # ---------- 2. 침대 5탭 → 모달 → 입력칸 실제 터치 포커스 ----------
        await pg.evaluate("() => { const W = window.__WT; for (let i = 0; i < 5; i++) W.atticBedTap(); }")
        await pg.wait_for_timeout(350)
        m0 = await pg.evaluate("""() => { const m = document.getElementById('admin-mode-modal'); const inp = document.getElementById('admin-pw-input'); const cs = getComputedStyle(inp);
          return { open: m.classList.contains('open'), active: document.activeElement && document.activeElement.id, pe: cs.pointerEvents, us: cs.userSelect, wus: cs.webkitUserSelect, ta: cs.touchAction, fs: cs.fontSize, rd: inp.readOnly, dis: inp.disabled }; }""")
        chk({'5 taps → modal open': m0['open'] is True, 'input pointer-events auto & selectable': m0['pe'] == 'auto' and m0['us'] != 'none' and m0['wus'] != 'none' and m0['ta'] == 'manipulation', 'not readonly/disabled': m0['rd'] is False and m0['dis'] is False},
            '침대 5탭 → 관리자 모드 모달 + 입력칸 pointer-events:auto / user-select:text / touch-action:manipulation')

        # iOS 자동포커스 실패 상황 재현 — 입력칸 포커스를 먼저 풀어 두고 실제 터치 탭
        await pg.evaluate("""() => { const inp = document.getElementById('admin-pw-input'); inp.blur();
          window.__qaEv = { ts: [], te: [], pd: [], md: [] };
          window.addEventListener('touchstart', (e) => { if (e.target && e.target.id === 'admin-pw-input') window.__qaEv.ts.push(e.defaultPrevented); }, true);
          window.addEventListener('touchend', (e) => { if (e.target && e.target.id === 'admin-pw-input') window.__qaEv.te.push(e.defaultPrevented); }, true);
          window.addEventListener('pointerdown', (e) => { if (e.target && e.target.id === 'admin-pw-input') window.__qaEv.pd.push(e.defaultPrevented); }, true);
          window.addEventListener('mousedown', (e) => { if (e.target && e.target.id === 'admin-pw-input') window.__qaEv.md.push(e.defaultPrevented); }, true);
        }""")
        c = await center(pg, '#admin-pw-input')
        hit = await pg.evaluate("(c) => { const e = document.elementFromPoint(c.x, c.y); return e && (e.id || e.tagName); }", c)
        await pg.touchscreen.tap(c['x'], c['y'])
        await pg.wait_for_timeout(400)
        t1 = await pg.evaluate("""() => ({ active: document.activeElement && document.activeElement.id, ev: window.__qaEv })""")
        chk({'hit-test lands on input (not canvas)': hit == 'admin-pw-input', 'real touch tap focuses input': t1['active'] == 'admin-pw-input',
             'global handlers never preventDefault on input touch': len(t1['ev']['ts']) >= 1 and not any(t1['ev']['ts']) and not any(t1['ev']['te']) and not any(t1['ev']['pd']) and not any(t1['ev']['md'])},
            '입력칸 실제 터치 탭 → document.activeElement===#admin-pw-input · 글로벌 핸들러 defaultPrevented 없음')

        # 코드 입력 → 확인 버튼 실제 터치 탭
        await pg.keyboard.type('승이짱', delay=30)
        await pg.wait_for_timeout(120)
        typed = await pg.evaluate("() => document.getElementById('admin-pw-input').value")
        cok = await center(pg, '#admin-pw-ok')
        await pg.touchscreen.tap(cok['x'], cok['y'])
        await pg.wait_for_timeout(700)
        t2 = await pg.evaluate("""() => { const m = document.getElementById('admin-mode-modal'); const p = document.getElementById('admin-panel'); const b = document.getElementById('admin-taeyang-toggle');
          const r = p.getBoundingClientRect(); const cs = getComputedStyle(p);
          return { typed: document.getElementById('admin-pw-input').value, modalOpen: m.classList.contains('open'), unlocked: window.__WT.adminUnlocked(), panelOn: p.classList.contains('on'), btn: b.textContent,
            panel: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), pe: cs.pointerEvents, ta: cs.touchAction, d: cs.display, bg: cs.backgroundImage, pad: cs.padding }, inAttic: window.__WT.state.inAttic }; }""")
        chk({'typed 승이짱': t2['typed'] == '승이짱', '확인 tap → unlocked + modal closed': t2['unlocked'] is True and t2['modalOpen'] is False, 'admin panel visible with toggle ON': t2['panelOn'] is True and t2['btn'] == '태양이 표시: ON', 'panel compact reset (no old wide card CSS)': t2['panel']['w'] < 260 and t2['panel']['pe'] == 'auto' and t2['panel']['ta'] == 'manipulation' and t2['panel']['bg'] == 'none' and t2['panel']['pad'] == '0px'},
            '승이짱 입력 → 확인 터치 → 관리자 패널 표시 [태양이 표시: ON]')

        # ---------- 3. 토글 실제 터치: ON → OFF → ON ----------
        cb = await center(pg, '#admin-taeyang-toggle')
        hitb = await pg.evaluate("(c) => { const e = document.elementFromPoint(c.x, c.y); return e && (e.id || e.tagName); }", cb)
        await pg.touchscreen.tap(cb['x'], cb['y'])
        await pg.wait_for_timeout(450)
        o1 = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang; const pc = W.world.petCorners || {}; const pb = W.world.petBall || {};
          return { btn: document.getElementById('admin-taeyang-toggle').textContent, en: W.taeyangEnabled(), ls: localStorage.getItem('wc_taeyang_on_v2'), rootVis: !!T.root.visible,
            corner: !!(pc.cabin && pc.cabin.group && pc.cabin.group.visible), ball: !!(pb.cabin && pb.cabin.mesh && pb.cabin.mesh.visible) }; }""")
        chk({'tap ON→OFF': hitb == 'admin-taeyang-toggle' and o1['btn'] == '태양이 표시: OFF' and o1['en'] is False and o1['ls'] == '0', 'taeyang immediately hidden': o1['rootVis'] is False and o1['corner'] is False and o1['ball'] is False},
            '토글 터치 ON→OFF — 텍스트 변경 · 태양이·밥그릇·공 즉시 숨김 · localStorage v2=0')

        await pg.touchscreen.tap(cb['x'], cb['y'])
        await pg.wait_for_timeout(500)
        await poll(pg, "() => !!(window.__WT && window.__WT.taeyang.root && window.__WT.taeyang.root.visible)", 6000)
        o2 = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang; const pc = W.world.petCorners || {}; const pb = W.world.petBall || {};
          return { btn: document.getElementById('admin-taeyang-toggle').textContent, en: W.taeyangEnabled(), ls: localStorage.getItem('wc_taeyang_on_v2'), rootVis: !!T.root.visible,
            corner: !!(pc.cabin && pc.cabin.group && pc.cabin.group.visible), ball: !!(pb.cabin && pb.cabin.mesh && pb.cabin.mesh.visible) }; }""")
        chk({'tap OFF→ON': o2['btn'] == '태양이 표시: ON' and o2['en'] is True and o2['ls'] == '1', 'taeyang immediately re-shown': o2['rootVis'] is True and o2['corner'] is True and o2['ball'] is True, 'o2': o2},
            '토글 터치 OFF→ON — 텍스트 변경 · 태양이·밥그릇·공 즉시 재표시')

        # 닫기 버튼 터치
        cc = await center(pg, '#admin-panel-close')
        await pg.touchscreen.tap(cc['x'], cc['y']); await pg.wait_for_timeout(350)
        closed = await pg.evaluate("() => document.getElementById('admin-panel').classList.contains('on')")
        chk({'close tap hides panel': closed is False}, '관리자 패널 × 버튼 터치 → 닫힘')
        await ctx.close()

        # ---------- 4. 폰에 옛 v1='0' 이 남아 있어도 v2 키 없으면 ON ----------
        ctx, pg, errs2 = await boot(br, init_ls={'wc_taeyang_on_v1': '0'})
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(600)
        await poll(pg, "() => !!(window.__WT && window.__WT.taeyang.root && window.__WT.taeyang.root.visible)", 6000)
        v1 = await pg.evaluate("() => ({ en: window.__WT.taeyangEnabled(), vis: !!window.__WT.taeyang.root.visible, v1: localStorage.getItem('wc_taeyang_on_v1'), v2: localStorage.getItem('wc_taeyang_on_v2'), btn: document.getElementById('admin-taeyang-toggle').textContent })")
        chk({'old v1="0" ignored → new default ON': v1['en'] is True and v1['vis'] is True and v1['v1'] == '0' and v1['v2'] is None and v1['btn'] == '태양이 표시: ON', 'v1raw': v1},
            '옛 wc_taeyang_on_v1="0" 이 있어도 새 키 v2 가 없으면 기본 ON (모든 방문자 즉시 ON)')

        # v2='0' 저장된 재방문 → OFF 유지
        await pg.evaluate("() => localStorage.setItem('wc_taeyang_on_v2', '0')")
        await pg.reload(wait_until='load'); await pg.wait_for_timeout(3000)
        for _ in range(60):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m) m.classList.remove('open'); }")
        await pg.wait_for_timeout(300)
        v2 = await pg.evaluate("() => ({ en: window.__WT.taeyangEnabled(), vis: !!window.__WT.taeyang.root.visible })")
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1500)
        v2b = await pg.evaluate("() => ({ en: window.__WT.taeyangEnabled(), vis: !!window.__WT.taeyang.root.visible, corner: !!(window.__WT.world.petCorners.cabin.group.visible) })")
        chk({'v2="0" persisted OFF across reload': v2['en'] is False and v2b['en'] is False and v2b['vis'] is False and v2b['corner'] is False},
            '관리자 패널에서 OFF 로 저장(v2=0) → 새로고침·입장 후에도 OFF 유지')
        await ctx.close(); await br.close()

    bad = [n for n, ok in FAILS if not ok]
    print(f'\n==== am37 {MODE} {VER}: {len(FAILS) - len(bad)}/{len(FAILS)} PASS ====', flush=True)
    if bad: print('FAILED:', bad, flush=True)
    sys.exit(1 if bad else 0)

asyncio.run(main())

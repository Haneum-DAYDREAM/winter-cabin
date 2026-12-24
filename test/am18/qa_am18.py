"""am18 QA — 눈밭 4가지 (1호·2호 공용 엔진)
① 눈밭 화면 확대 — 두 손가락 핀치 줌(6~32) + 팬(클램프) + 마우스 휠 줌 + 퇴장 시 카메라 복귀
② 저장 INSERT → 이전 행 DELETE (PATCH 0건)
③ ↩ 되돌리기 (획·도장 1단계씩 복원)
④ 2호 공유 눈밭(kind=snow_canvas_2) — 배치(케이크·얼음길·울타리·미니트리 안 겹침) · 버튼 · 입장 · 격리 저장
usage: python3 test/am18/qa_am18.py [local|live] [ver]
"""
import os, sys, json, asyncio, threading, http.server, functools, math
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8342
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261225am18'
OUT = f'{ROOT}/test/am18/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
CFG = [{"nickname":"concert_2026","species":"on"},{"nickname":"birthday_2026","species":"on"},{"nickname":"edit_public_2026","species":"on"},{"nickname":"popcorn_2026","species":"off"},{"nickname":"group_dance_2026","species":"off"},{"nickname":"anon_ball_2026","species":"off"}]
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
STATE = {
  'rows': {
    'snow_canvas': [{'id': 'snow_canvas_seedold', 'nickname': '뉴미', 'species': '', 'created_at': '2026-12-24T00:00:00Z'}],
    'snow_canvas_2': [{'id': 'snow_canvas_2_seedold', 'nickname': '봄비', 'species': '', 'created_at': '2026-12-24T00:00:00Z'}],
  },
  'writes': [], 'gets': [], 'deletes': [],
}

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Q, directory=ROOT)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h) as httpd: httpd.serve_forever()
    except OSError: pass

async def shot(pg, path):
    for _ in range(3):
        try: await pg.screenshot(path=path, timeout=45000); return True
        except Exception as e: print('shot retry', str(e)[:60]); await pg.wait_for_timeout(600)
    return False

def chk(d, name):
    ok = all(d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False))
    return ok

PTR_JS = """(a) => { const cv = document.getElementById('scene');
  const t = a[0], id = a[1], x = a[2], y = a[3];
  const r = cv.getBoundingClientRect();
  const ev = new PointerEvent(t, { pointerId: id, pointerType: 'touch', isPrimary: id === 11, clientX: r.left + x, clientY: r.top + y, bubbles: true, cancelable: true, button: 0, buttons: t === 'pointerup' ? 0 : 1 });
  cv.dispatchEvent(ev); }"""

async def main():
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    res = {}; fails = []
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required'])
        ctx = await br.new_context(viewport={'width':430,'height':932}, accept_downloads=True); pg = await ctx.new_page()
        errs, cerr, http_bad = [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: cerr.append(m.text) if m.type == 'error' else None)
        pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:120]}') if r.status >= 400 else None)

        async def _route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/winter_snow_creations' in u:
                if mt == 'POST':
                    try: bd = json.loads(request.post_data or '{}')
                    except Exception: bd = {}
                    k = bd.get('kind', 'snow_canvas')
                    STATE['writes'].append({'method': 'POST', 'kind': k, 'id': bd.get('id'), 'nick': bd.get('nickname'), 'size': len(bd.get('species', ''))})
                    STATE['rows'][k] = [{'id': bd.get('id'), 'nickname': bd.get('nickname'), 'species': bd.get('species', ''), 'created_at': bd.get('created_at')}]
                    await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
                elif mt == 'DELETE':
                    STATE['writes'].append({'method': 'DELETE', 'url': u.split('/rest/v1/')[-1][:140]})
                    STATE['deletes'].append(u.split('id=eq.')[-1][:80])
                    await route.fulfill(status=204, body='', headers={'content-type': 'application/json'})
                elif mt == 'PATCH':
                    STATE['writes'].append({'method': 'PATCH', 'url': u[:120]})
                    await route.fulfill(status=401, body='{"message":"permission denied"}', headers={'content-type': 'application/json'})
                else:
                    STATE['gets'].append(u.split('/rest/v1/')[-1][:120])
                    kind = 'snow_canvas_2' if 'kind=eq.snow_canvas_2' in u else ('snow_canvas' if 'kind=eq.snow_canvas' in u else '')
                    rows = STATE['rows'].get(kind, []) if kind else []
                    await route.fulfill(status=200, body=json.dumps(rows, ensure_ascii=False), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
                STATE['writes'].append({'method': mt, 'url': u.split('/rest/v1/')[-1][:100]})
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u or '/realtime/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.goto(URL, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', 'QA점검용'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => document.getElementById('un-ok').click()")
        for _ in range(50):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.ready && window.__WT.snowDrawState && window.__WT.snowDrawSlots().length === 2)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800)
        if await pg.is_visible('#xmas-hour-banner'): await pg.evaluate("() => window.__wcXmas.end('timer')"); await pg.wait_for_timeout(400)

        # ---------- ④ 배치 확인 (1호·2호) ----------
        res['placement'] = await pg.evaluate("""() => {
          const W = window.__WT, slots = W.snowDrawSlots(); const out = [];
          for (const p of slots) {
            let bad = 0, badWhy = [], hmin = 9, hmax = -9, ice = 0, cake = 0, stair = 0, col = 0;
            const cols = W.world.colliders || [];
            for (let i = 0; i <= 20; i++) for (let j = 0; j <= 20; j++) {
              const x = p.x0 + (p.w * i) / 20, z = p.z0 + (p.d * j) / 20;
              if (W.skateIceAt(x, z)) { ice++; bad++; }
              const cy = W.world.cakeHeightAt ? W.world.cakeHeightAt(x, z) : 0; if (cy > 0.001) { cake++; bad++; }
              const inz = W.world.inCakeStairZone ? W.world.inCakeStairZone(x, z) : false; if (inz) { stair++; bad++; }
              for (const c of cols) {
                if (c.type === 'circle') { if (Math.hypot(x - c.x, z - c.z) < c.r) { col++; bad++; break; } }
                else if (c.type === 'box') { const cr = Math.cos(c.rot), sr = Math.sin(c.rot); const dx = x - c.x, dz = z - c.z; const lx = dx * cr - dz * sr, lz = dx * sr + dz * cr; if (Math.abs(lx) < c.hw && Math.abs(lz) < c.hd) { col++; bad++; break; } }
              }
              if (i % 4 === 0 && j % 4 === 0) { W.teleport(x, z); const gy = W.player.pos.y; if (gy < hmin) hmin = gy; if (gy > hmax) hmax = gy; }
            }
            out.push({ idx: p.idx, kind: p.kind, cx: p.cx, cz: p.cz, x0: p.x0, x1: p.x1, z0: p.z0, z1: p.z1, bad, ice, cake, stair, col, hmin: +hmin.toFixed(2), hmax: +hmax.toFixed(2), built: p.built });
          }
          const [a, b] = slots;
          const overlap = !(a.x1 <= b.x0 || b.x1 <= a.x0 || a.z1 <= b.z0 || b.z1 <= a.z0);
          const dCake = +Math.hypot(b.cx - W.world.birthdayCakePos.x, b.cz - W.world.birthdayCakePos.z).toFixed(1);
          return { out, overlap, dCake2: dCake, firCount: (W.world.skateDeco && W.world.skateDeco.treePts || []).length };
        }""")
        print('PLACEMENT', json.dumps(res['placement'], ensure_ascii=False))
        pl = res['placement']['out']
        fails.append(chk({'s1free': pl[0]['bad'] == 0 and pl[0]['built'], 's2free': pl[1]['bad'] == 0 and pl[1]['built'], 'noOverlap': not res['placement']['overlap'],
                          's2_kind': pl[1]['kind'] == 'snow_canvas_2', 's1_kind': pl[0]['kind'] == 'snow_canvas'}, 'placement (both patches free & separate)'))

        # ---------- 버튼 표시(가까운 눈밭) ----------
        res['near'] = {}
        for name, (tx, tz) in {'slot2': (46, -50.5), 'slot1': (64, -12.2), 'far': (0, 0)}.items():
            await pg.evaluate(f"() => window.__WT.teleport({tx},{tz})")
            await pg.wait_for_timeout(900)
            res['near'][name] = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { btnShown: s.btnShown, btnSlot: s.btnSlot, btnVis: !!document.getElementById('snow-draw-btn').offsetParent, text: document.getElementById('snow-draw-btn').textContent }; }")
        print('NEAR', json.dumps(res['near'], ensure_ascii=False))
        fails.append(chk({'slot2': res['near']['slot2']['btnShown'] and res['near']['slot2']['btnSlot'] == 1, 'slot1': res['near']['slot1']['btnShown'] and res['near']['slot1']['btnSlot'] == 0, 'far': not res['near']['far']['btnShown']}, 'near button (slot 1 / slot 2)'))

        # ---------- 2호 입장 + 확대/팬/휠 ----------
        await pg.evaluate("() => window.__WT.teleport(46,-50.5)")
        await pg.wait_for_timeout(800)
        pre = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { cam: s.cam, player: s.player }; }")
        await pg.evaluate("() => document.getElementById('snow-draw-btn').click()")
        await pg.wait_for_timeout(900)
        res['enter2'] = await pg.evaluate("""() => { const s = window.__WT.snowDrawState(); return { active: s.active, cur: s.cur, kind: s.kind, patch: s.patch, uiOn: s.uiOn, bodyOn: s.bodyOn,
            cam: s.cam, player: s.player, status: s.status, undos: s.undos, undoText: s.undos.btnText, sub: document.querySelector('.sd-sub').textContent,
            distClampOk: s.cam.dist >= 6 && s.cam.dist <= 32 }; }""")
        print('ENTER2', json.dumps(res['enter2'], ensure_ascii=False))
        fails.append(chk({'active': res['enter2']['active'], 'cur1': res['enter2']['cur'] == 1, 'kind': res['enter2']['kind'] == 'snow_canvas_2',
                          'ui': res['enter2']['uiOn'] and res['enter2']['bodyOn'], 'undoBtn': res['enter2']['undos']['btnExists'] and res['enter2']['undos']['btnDisabled'] and '되돌리기' in res['enter2']['undos']['btnText'],
                          'dist': res['enter2']['distClampOk'], 'sub': '확대' in res['enter2']['sub']}, 'slot2 enter (ui · undo btn · zoom hint)'))
        await shot(pg, f'{OUT}/slot2_enter.png')

        # 두 손가락 핀치 시작 시 남긴 점 제거 + 핀치 확대 + 팬 클램프
        c2 = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.5, 0.5, 1)")
        await pg.evaluate(PTR_JS, ['pointerdown', 11, c2['x'], c2['y']])
        await pg.wait_for_timeout(60)
        mid = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { carved: s.heightStats.carved, depth: s.undos.depth }; }")
        await pg.evaluate(PTR_JS, ['pointerdown', 12, c2['x'] + 100, c2['y']])
        await pg.wait_for_timeout(120)
        res['pinchStart'] = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { pinchActive: s.pinchActive, carved: s.heightStats.carved, depth: s.undos.depth, dist: s.cam.dist }; }")
        res['pinchStart']['midCarved'] = mid['carved']
        print('PINCH_START', json.dumps(res['pinchStart'], ensure_ascii=False))
        fails.append(chk({'pinchOn': res['pinchStart']['pinchActive'], 'dotRemoved': res['pinchStart']['carved'] == 0 and res['pinchStart']['depth'] == 0}, 'pinch start — accidental first-finger dot rolled back'))

        # 벌리기 → 확대
        await pg.evaluate(PTR_JS, ['pointermove', 11, c2['x'] - 50, c2['y']])
        await pg.evaluate(PTR_JS, ['pointermove', 12, c2['x'] + 150, c2['y']])
        await pg.wait_for_timeout(120)
        z1 = await pg.evaluate("() => window.__WT.snowDrawState().cam.dist")
        # 더 벌리기 (화면 밖까지) → 최소 6 클램프
        await pg.evaluate(PTR_JS, ['pointermove', 11, -300, c2['y']])
        await pg.evaluate(PTR_JS, ['pointermove', 12, 800, c2['y']])
        await pg.wait_for_timeout(120)
        z2 = await pg.evaluate("() => window.__WT.snowDrawState().cam.dist")
        # 다시 오므리기 → 최대 32 클램프
        await pg.evaluate(PTR_JS, ['pointermove', 11, c2['x'] - 5, c2['y']])
        await pg.evaluate(PTR_JS, ['pointermove', 12, c2['x'] + 5, c2['y']])
        await pg.wait_for_timeout(120)
        z3 = await pg.evaluate("() => window.__WT.snowDrawState().cam.dist")
        res['pinchZoom'] = {'start': res['enter2']['cam']['dist'], 'spread': z1, 'maxClamp': z2, 'minClamp': z3}
        print('PINCH_ZOOM', json.dumps(res['pinchZoom']))
        fails.append(chk({'zoomIn': z1 < res['enter2']['cam']['dist'] - 1, 'clampMin': abs(z2 - 6) < 0.05, 'clampMax': abs(z3 - 32) < 0.05}, 'pinch zoom (6~32 clamp)'))

        # 팬 — 두 손가락 함께 +40px 오른쪽 → panX 음수(서쪽) 이동 · 경계 클램프
        await pg.evaluate(PTR_JS, ['pointermove', 11, 165, 400])
        await pg.evaluate(PTR_JS, ['pointermove', 12, 265, 400])
        await pg.wait_for_timeout(80)
        p0 = await pg.evaluate("() => window.__WT.snowDrawState().pan")
        await pg.evaluate(PTR_JS, ['pointermove', 11, 205, 400])
        await pg.evaluate(PTR_JS, ['pointermove', 12, 305, 400])
        await pg.wait_for_timeout(600)
        st = await pg.evaluate("() => window.__WT.snowDrawState()")
        pan1 = st['pan']
        # 크게 밀기 → 클램프 (±6, ±4.8)
        await pg.evaluate(PTR_JS, ['pointermove', 11, 900, 2000])
        await pg.evaluate(PTR_JS, ['pointermove', 12, 1000, 2000])
        await pg.wait_for_timeout(600)
        st2 = await pg.evaluate("() => window.__WT.snowDrawState()")
        pan2 = st2['pan']
        res['pan'] = {'before': p0, 'after': pan1, 'clamped': pan2, 'camTxAfter': st['cam']['tx'], 'camTzAfter': st['cam']['tz'], 'expectTx': round(46 + pan1['x'], 2), 'expectTz': round(-54.4 + pan1['z'], 2)}
        print('PAN', json.dumps(res['pan']))
        fails.append(chk({'moved': abs(pan1['x']) > 0.2 or abs(pan1['z']) > 0.2, 'clampX': abs(pan2['x']) <= 6.01, 'clampZ': abs(pan2['z']) <= 4.81,
                          'camFollowsPan': abs(st['cam']['tx'] - (46 + pan1['x'])) < 0.8 and abs(st['cam']['tz'] - (-54.4 + pan1['z'])) < 0.8}, 'two-finger pan (clamped, camera target follows)'))
        await pg.evaluate(PTR_JS, ['pointerup', 12, 305, 400])
        await pg.evaluate(PTR_JS, ['pointerup', 11, 205, 400])
        await pg.wait_for_timeout(100)
        res['pinchEnd'] = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { pinchActive: s.pinchActive, ptrs: s.ptrs, carved: s.heightStats.carved }; }")
        fails.append(chk({'pinchOff': not res['pinchEnd']['pinchActive'], 'noDraw': res['pinchEnd']['carved'] == 0}, 'pinch end — no stray drawing'))

        # 휠 줌
        w0 = await pg.evaluate("() => window.__WT.snowDrawState().cam.dist")
        await pg.evaluate("() => { const cv = document.getElementById('scene'); const r = cv.getBoundingClientRect(); cv.dispatchEvent(new WheelEvent('wheel', { deltaY: -300, clientX: r.left + 215, clientY: r.top + 400, bubbles: true, cancelable: true })); }")
        await pg.wait_for_timeout(150)
        w1 = await pg.evaluate("() => window.__WT.snowDrawState().cam.dist")
        await pg.evaluate("() => { const cv = document.getElementById('scene'); const r = cv.getBoundingClientRect(); cv.dispatchEvent(new WheelEvent('wheel', { deltaY: 4000, clientX: r.left + 215, clientY: r.top + 400, bubbles: true, cancelable: true })); }")
        await pg.wait_for_timeout(150)
        w2 = await pg.evaluate("() => window.__WT.snowDrawState().cam.dist")
        res['wheel'] = {'before': w0, 'in': w1, 'max': w2}
        print('WHEEL', json.dumps(res['wheel']))
        fails.append(chk({'wheelIn': w1 < w0, 'wheelClamp': abs(w2 - 32) < 0.05}, 'mouse wheel zoom (clamped at 32)'))

        # ---------- ③ 되돌리기 (획 · 도장) ----------
        # 팬/줌 되돌리기: 퇴장 후 재입장해서 초기 화면으로
        await pg.evaluate("() => document.getElementById('sd-done').click()")
        await pg.wait_for_timeout(700)
        res['exit2'] = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { active: s.active, uiOn: s.uiOn, bodyOn: s.bodyOn, cam: s.cam, player: s.player }; }")
        print('EXIT2', json.dumps(res['exit2'], ensure_ascii=False))
        fails.append(chk({'activeOff': res['exit2']['active'] is False and not res['exit2']['uiOn'] and not res['exit2']['bodyOn'],
                          'camRestored': abs(res['exit2']['cam']['dist'] - pre['cam']['dist']) < 0.05 and abs(res['exit2']['cam']['yaw'] - pre['cam']['yaw']) < 0.01 and abs(res['exit2']['cam']['pitch'] - pre['cam']['pitch']) < 0.01,
                          'playerAtFieldEdge': abs(res['exit2']['player']['x'] - res['enter2']['patch']['cx']) < 0.05 and abs(res['exit2']['player']['z'] - (res['enter2']['patch']['z1'] - 0.55)) < 0.05}, 'exit — saved camera restored (player stays at field edge)'))

        await pg.evaluate("() => document.getElementById('snow-draw-btn').click()")
        await pg.wait_for_timeout(900)
        u0 = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { carved: s.heightStats.carved, depth: s.undos.depth, hash: s.texHash, disabled: s.undos.btnDisabled }; }")
        # 획 긋기
        a = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.25, 0.45, 1)")
        b = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.45, 0.55, 1)")
        await pg.evaluate(PTR_JS, ['pointerdown', 11, a['x'], a['y']])
        for k in range(1, 9):
            await pg.evaluate(PTR_JS, ['pointermove', 11, a['x'] + (b['x'] - a['x']) * k / 8, a['y'] + (b['y'] - a['y']) * k / 8])
        await pg.evaluate(PTR_JS, ['pointerup', 11, b['x'], b['y']])
        await pg.wait_for_timeout(200)
        u1 = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { carved: s.heightStats.carved, depth: s.undos.depth, hash: s.texHash, disabled: s.undos.btnDisabled, strokeCount: s.strokeCount, avg: s.heightStats.avg }; }")
        # 도장 1개
        await pg.evaluate("() => document.querySelector('.sd-stamp[data-stamp=\"heart\"]').click()")
        await pg.wait_for_timeout(80)
        c = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.68, 0.55, 1)")
        await pg.evaluate(PTR_JS, ['pointerdown', 11, c['x'], c['y']])
        await pg.wait_for_timeout(50)
        await pg.evaluate(PTR_JS, ['pointerup', 11, c['x'], c['y']])
        await pg.wait_for_timeout(200)
        u2 = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { carved: s.heightStats.carved, depth: s.undos.depth, hash: s.texHash, stampCount: s.stampCount }; }")
        # 되돌리기 1 → 도장 취소
        await pg.evaluate("() => document.getElementById('sd-undo').click()")
        await pg.wait_for_timeout(200)
        u3 = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { carved: s.heightStats.carved, depth: s.undos.depth, hash: s.texHash, disabled: s.undos.btnDisabled, avg: s.heightStats.avg }; }")
        # 되돌리기 2 → 획 취소 (처음 상태)
        await pg.evaluate("() => document.getElementById('sd-undo').click()")
        await pg.wait_for_timeout(200)
        u4 = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { carved: s.heightStats.carved, depth: s.undos.depth, hash: s.texHash, disabled: s.undos.btnDisabled }; }")
        res['undo'] = {'init': u0, 'afterStroke': u1, 'afterStamp': u2, 'undoStamp': u3, 'undoStroke': u4}
        print('UNDO', json.dumps(res['undo']))
        fails.append(chk({'btnOff': u0['disabled'] and u0['depth'] == 0,
                          'stroke': u1['carved'] > 0 and u1['depth'] == 1 and not u1['disabled'],
                          'stamp': u2['stampCount'] == 1 and u2['depth'] == 2 and u2['carved'] > u1['carved'],
                          'undo1': u3['carved'] == u1['carved'] and abs(u3['avg'] - u1['avg']) < 0.0003 and u3['depth'] == 1,
                          'undo2': u4['carved'] == u0['carved'] and u4['hash'] == u0['hash'] and u4['depth'] == 0 and u4['disabled']}, 'undo (stroke & stamp, one step at a time)'))

        # ---------- ② 저장: INSERT → 이전 행 DELETE (PATCH 0건) ----------
        # 획 하나 다시 긋고 저장
        await pg.evaluate("() => window.__WT.snowDrawSetTool('twig')")
        a = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.3, 0.5, 1)")
        b = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.5, 0.5, 1)")
        await pg.evaluate(PTR_JS, ['pointerdown', 11, a['x'], a['y']])
        for k in range(1, 6):
            await pg.evaluate(PTR_JS, ['pointermove', 11, a['x'] + (b['x'] - a['x']) * k / 5, a['y']])
        await pg.evaluate(PTR_JS, ['pointerup', 11, b['x'], b['y']])
        await pg.wait_for_timeout(150)
        sw0 = len(STATE['writes'])
        await pg.evaluate("() => window.__WT.snowDrawSaveNow(1)")
        await pg.wait_for_timeout(1500)
        res['save2'] = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { savedOk: s.savedOk, remote: s.remote, lastSaveMode: s.lastSaveMode, lastSaveErr: s.lastSaveErr, lastDeleteErr: s.lastDeleteErr, lastSize: s.lastSize, status: s.status, saveCount: s.saveCount }; }")
        res['save2']['writes'] = STATE['writes'][sw0:]
        print('SAVE2', json.dumps(res['save2'], ensure_ascii=False))
        w = res['save2']['writes']
        post = [x for x in w if x['method'] == 'POST']
        dele = [x for x in w if x['method'] == 'DELETE']
        res['patchCalls'] = [x for x in STATE['writes'] if x['method'] == 'PATCH']
        fails.append(chk({'ok': res['save2']['savedOk'], 'post2': len(post) == 1 and post[0]['kind'] == 'snow_canvas_2' and str(post[0]['id']).startswith('snow_canvas_2_'),
                          'deleteOld': len(dele) == 1 and 'snow_canvas_2_seedold' in dele[0]['url'], 'noPatch': len(res['patchCalls']) == 0,
                          'remoteUpdated': bool(res['save2']['remote'] and str(res['save2']['remote']['id']).startswith('snow_canvas_2_')), 'status': '저장됨' in res['save2']['status']}, 'slot2 save = INSERT + DELETE old (no PATCH)'))

        # ---------- 1호 격리 저장 ----------
        await pg.evaluate("() => document.getElementById('sd-done').click()")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__WT.teleport(64,-12.2)")
        await pg.wait_for_timeout(900)
        await pg.evaluate("() => document.getElementById('snow-draw-btn').click()")
        await pg.wait_for_timeout(800)
        res['enter1'] = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { active: s.active, cur: s.cur, kind: s.kind, carved: s.heightStats.carved, cam: s.cam }; }")
        a = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.3, 0.5, 0)")
        b = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.5, 0.5, 0)")
        await pg.evaluate(PTR_JS, ['pointerdown', 11, a['x'], a['y']])
        for k in range(1, 6):
            await pg.evaluate(PTR_JS, ['pointermove', 11, a['x'] + (b['x'] - a['x']) * k / 5, a['y']])
        await pg.evaluate(PTR_JS, ['pointerup', 11, b['x'], b['y']])
        await pg.wait_for_timeout(150)
        sw1 = len(STATE['writes'])
        await pg.evaluate("() => window.__WT.snowDrawSaveNow(0)")
        await pg.wait_for_timeout(1500)
        res['save1'] = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { savedOk: s.savedOk, remote: s.remote, lastSaveMode: s.lastSaveMode, lastSaveErr: s.lastSaveErr, status: s.status }; }")
        res['save1']['writes'] = STATE['writes'][sw1:]
        print('SAVE1', json.dumps(res['save1'], ensure_ascii=False))
        w1 = res['save1']['writes']
        post1 = [x for x in w1 if x['method'] == 'POST']; dele1 = [x for x in w1 if x['method'] == 'DELETE']
        res['patchCalls'] = [x for x in STATE['writes'] if x['method'] == 'PATCH']
        fails.append(chk({'enter1': res['enter1']['active'] and res['enter1']['cur'] == 0 and res['enter1']['kind'] == 'snow_canvas',
                          'ok': res['save1']['savedOk'], 'post1': len(post1) == 1 and post1[0]['kind'] == 'snow_canvas' and str(post1[0]['id']).startswith('snow_canvas_'),
                          'deleteOld': len(dele1) == 1 and 'snow_canvas_seedold' in dele1[0]['url'], 'noPatchTotal': len(res['patchCalls']) == 0,
                          'remote1': bool(res['save1']['remote'] and str(res['save1']['remote']['id']).startswith('snow_canvas_'))}, 'slot1 enter + save = INSERT + DELETE old (no PATCH)'))
        await shot(pg, f'{OUT}/slot1_enter.png')
        await pg.evaluate("() => document.getElementById('sd-done').click()")
        await pg.wait_for_timeout(600)

        # ---------- 위치 확인 스크린샷 (2호 눈밭 + 주변) ----------
        await pg.evaluate("""() => { const W = window.__WT; W.teleport(50, -51.5); const c = W.world.birthdayCakePos; W.view.yaw = Math.atan2(W.player.pos.x - c.x, W.player.pos.z - c.z); W.view.pitch = 0.42; W.view.dist = 22; W.snapCamera(); }""")
        await pg.wait_for_timeout(800)
        await shot(pg, f'{OUT}/slot2_place.png')
        await pg.evaluate("""() => { const W = window.__WT; W.teleport(46, -49.0); W.view.yaw = 0; W.view.pitch = 1.0; W.view.dist = 30; W.snapCamera(); }""")
        await pg.wait_for_timeout(800)
        await shot(pg, f'{OUT}/slot2_top.png')

        # 오류 집계
        res['errors'] = {'pageerror': errs[:5], 'console': cerr[:5], 'http4xx': http_bad[:8]}
        fails.append(chk({'pageerror': len(errs) == 0, 'console': len(cerr) == 0, 'http4xx': len(http_bad) == 0}, 'no pageerror / console error / 4xx'))
        res['pass'] = all(fails)
        open(f'{OUT}/result.json', 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1))
        print('RESULT', MODE, 'PASS' if res['pass'] else 'FAIL', f'({sum(fails)}/{len(fails)})')
        await br.close()
    if res.get('pass'):
        import shutil
        pre = 'am18_' if MODE == 'local' else 'am18_live_'
        for src, dst in [(f'{OUT}/slot2_enter.png', f'{DL}/{pre}slot2_enter.png'), (f'{OUT}/slot2_place.png', f'{DL}/{pre}slot2_place.png'), (f'{OUT}/slot2_top.png', f'{DL}/{pre}slot2_top.png'), (f'{OUT}/slot1_enter.png', f'{DL}/{pre}slot1_enter.png')]:
            try: shutil.copyfile(src, dst)
            except Exception as e: print('copy fail', e)
    return 0 if res.get('pass') else 1

sys.exit(asyncio.run(main()))

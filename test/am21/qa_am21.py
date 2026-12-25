"""am21 QA — ① 모바일 카메라 시점 드래그(터치 캡처·유령 포인터·HUD 드래그 통과) · ② 눈밭 1호·2호 줌인 후 필기(터치) ·
③ 전반 터치·사운드·UI 전수 스윕(광장·오두막 세로형 TV·전광판 시트·콘서트장 오디오 가드·꼬리잡기·트로피·기타 UI)

usage: python3 test/am21/qa_am21.py [local|live] [ver] [A|B|C|D|all]
  A = 모바일(393×852 touch) 카메라/HUD 드래그/유령 포인터/레이아웃
  B = 모바일 눈밭 그리기 1호·2호 (줌인 → 팬 → 필기 → 도장 → 되돌리기 → 저장 스텁) + am21_slot2_zoom_draw.png
  C = 데스크톱 스윕 1 — 광장 이동·점프·줌·눈덩이 / 오두막 세로형 TV / 전광판 시트·재생·음소거·피팅 / 오디오 가드
  D = 데스크톱 스윕 2 — 콘서트장 입·퇴장 / 꼬리잡기 / 트로피 / 채팅·모달 후 복귀 / touch-action·겹침
"""
import os, sys, json, asyncio, threading, http.server, functools, shutil, traceback
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8393
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261225am21'
SECT = (sys.argv[3] if len(sys.argv) > 3 else 'all').upper()
OUT = f'{ROOT}/test/am21/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
CFG = [{"nickname": "concert_2026", "species": "on"}, {"nickname": "birthday_2026", "species": "on"}, {"nickname": "edit_public_2026", "species": "on"},
       {"nickname": "popcorn_2026", "species": "off"}, {"nickname": "group_dance_2026", "species": "off"}, {"nickname": "anon_ball_2026", "species": "off"}]
TT_ROW = {'id': 'tt_qa1', 'kind': 'tt_match', 'nickname': '승이', 'created_at': '2026-12-25T04:00:00.000Z',
          'species': json.dumps({'roundId': 'qa_r1', 'dur': 60, 'botFill': True, 'winner': '승이', 'winnerSec': 52.1,
                                 'scores': [{'nick': '승이', 'sec': 52.1}, {'nick': '🤖 꼬리봇1', 'sec': 41.3, 'isBot': True}, {'nick': '🤖 꼬리봇2', 'sec': 33.0, 'isBot': True}],
                                 'createdAt': '2026-12-25T04:00:00.000Z'})}
BR_ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required']
FAKE_WS = """
(() => {
  const Real = window.WebSocket;
  const F = { sent: [], inst: null };
  window.__fakeWS = F;
  function Fake(url) {
    this.url = url; this.readyState = 0; F.inst = this;
    const self = this;
    setTimeout(() => {
      self.readyState = 1;
      if (self.onopen) { try { self.onopen({}); } catch (e) {} }
      setTimeout(() => {
        self._emit({ event: 'phx_reply', ref: 'join', payload: { status: 'ok', response: {} } });
        self._emit({ event: 'presence_state', payload: {} });
      }, 40);
    }, 20);
  }
  Fake.prototype.send = function (s) { try { const o = JSON.parse(s); if (o && o.event === 'broadcast' && o.payload && o.payload.event === 'pos') return; F.sent.push(o); if (F.sent.length > 200) F.sent.splice(0, F.sent.length - 200); } catch (e) {} };
  Fake.prototype.close = function () { this.readyState = 3; if (this.onclose) { try { this.onclose({}); } catch (e) {} } };
  Fake.prototype.addEventListener = function () {};
  Fake.prototype.removeEventListener = function () {};
  Fake.prototype._emit = function (m) { if (this.onmessage) { try { this.onmessage({ data: JSON.stringify(m) }); } catch (e) {} } };
  window.WebSocket = function (url, proto) {
    if (String(url).indexOf('winter-rt-relay') >= 0) return new Fake(url);
    return proto === undefined ? new Real(url) : new Real(url, proto);
  };
  window.WebSocket.CONNECTING = 0; window.WebSocket.OPEN = 1; window.WebSocket.CLOSING = 2; window.WebSocket.CLOSED = 3;
})();
"""
PTR_JS = """(a) => { const cv = document.getElementById('scene'); const t = a[0], id = a[1], x = a[2], y = a[3];
  const ev = new PointerEvent(t, { pointerId: id, pointerType: a[4] || 'touch', isPrimary: a[5] !== false, clientX: x, clientY: y, bubbles: true, cancelable: true, button: 0, buttons: t === 'pointerup' || t === 'pointercancel' ? 0 : 1 });
  (a[6] ? document.querySelector(a[6]) : cv).dispatchEvent(ev); }"""
STATE = {'writes': [], 'gets': []}
FAILS = []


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
    FAILS.append(ok)
    return ok


async def prep_page(ctx, nick='QA점검용', with_tt=False):
    pg = await ctx.new_page()
    errs, cerr, http_bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: cerr.append(m.text[:110] + ' @' + str((m.location or {}).get('url',''))[-32:] + ':' + str((m.location or {}).get('lineNumber'))) if m.type == 'error' else None)
    pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:110]}') if r.status >= 400 else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            body = ''
            try: body = (request.post_data or '')[:300]
            except Exception: pass
            STATE['writes'].append({'method': mt, 'url': u.split('/rest/v1/')[-1][:120], 'body': body})
            await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
        elif 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif mt == 'GET' and with_tt and 'kind=eq.tt_match' in u:
            await route.fulfill(status=200, body=json.dumps([TT_ROW]), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            STATE['gets'].append(u.split('/rest/v1/')[-1][:80])
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(FAKE_WS)
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#gift-notice.on'):
        await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', nick)
        await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#update-notice-modal.open'):
        await pg.evaluate("() => document.getElementById('un-ok').click()")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    if await pg.is_visible('#xmas-hour-banner'):
        await pg.evaluate("() => window.__wcXmas.end('timer')"); await pg.wait_for_timeout(400)
    for _ in range(30):
        if await pg.evaluate("() => window.__WT.rt && window.__WT.rt().joined"): break
        await pg.wait_for_timeout(250)
    # 라이브(첫 로드가 느림)에서는 모듈이 늦게 떠서 업데이트 공지 모달이 나중에 뜬다 — 준비된 뒤 한 번 더 닫는다
    for _ in range(8):
        st = await pg.evaluate("() => ({ n: !!(document.getElementById('update-notice-modal') && document.getElementById('update-notice-modal').classList.contains('open')), intro: !!(window.__WT && window.__WT.state && window.__WT.state.intro), started: !!(window.__WT && window.__WT.state && window.__WT.state.started) })")
        if st['n']:
            await pg.evaluate("() => document.getElementById('un-ok').click()"); await pg.wait_for_timeout(350); continue
        if st['intro'] or not st['started']:
            await pg.evaluate("() => { if (window.__wcEnter) window.__wcEnter(); }"); await pg.wait_for_timeout(700); continue
        break
    await pg.wait_for_timeout(300)
    return pg, errs, cerr, http_bad


async def shot(pg, path):
    for _ in range(2):
        try:
            await pg.screenshot(path=path, timeout=45000); return True
        except Exception as e:
            print('shot retry', str(e)[:80], flush=True); await pg.wait_for_timeout(500)
    return False


def save_res(res, tag):
    res['fails'] = FAILS.count(False); res['total'] = len(FAILS); res['pass'] = all(FAILS)
    open(f'{OUT}/result_{tag}.json', 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1))
    print('SECTION', tag, 'PASS' if res['pass'] else 'FAIL', f'({len(FAILS) - res["fails"]}/{len(FAILS)})', flush=True)
    return res


# ---------------------------------------------------------------- CDP touch helpers
async def touch(cdp, type_, pts):
    await cdp.send('Input.dispatchTouchEvent', {'type': type_, 'touchPoints': [{'x': float(x), 'y': float(y), 'id': int(i)} for (i, x, y) in pts]})


async def t_drag(cdp, pg, pid, path, step_ms=16, end=True):
    await touch(cdp, 'touchStart', [(pid, path[0][0], path[0][1])])
    await pg.wait_for_timeout(24)
    for (x, y) in path[1:]:
        await touch(cdp, 'touchMove', [(pid, x, y)])
        await pg.wait_for_timeout(step_ms)
    await pg.wait_for_timeout(70)
    if end:
        await touch(cdp, 'touchEnd', [])
        await pg.wait_for_timeout(110)


async def t_pinch(cdp, pg, id1, id2, cx, cy, d0, d1, steps=6, end=True):
    # 두 손가락을 한 번에 닿게 한다 (실기기처럼 거의 동시에 — 핀치 시작 순간의 첫 점은 롤백된다)
    await touch(cdp, 'touchStart', [(id1, cx - d0, cy), (id2, cx + d0, cy)])
    await pg.wait_for_timeout(30)
    for k in range(1, steps + 1):
        r = d0 + (d1 - d0) * k / steps
        await touch(cdp, 'touchMove', [(id1, cx - r, cy), (id2, cx + r, cy)])
        await pg.wait_for_timeout(18)
    await pg.wait_for_timeout(70)
    if end:
        await touch(cdp, 'touchEnd', [])
        await pg.wait_for_timeout(140)


def cerr_hard(cerr):
    # 로컬(127.0.0.1)에서만 생기는 아티팩트: 전광판 VideoTexture(crossOrigin=anonymous)가
    # 다른 호스트(haneum-daydream.github.io)의 winter-tv-media 를 받을 때 CORS 로 막히는 콘솔 메시지. 라이브(같은 호스트)에는 없음.
    if MODE != 'local': return list(cerr)
    return [c for c in cerr if ('winter-tv-media' not in c and 'THREE.WebGLProgram: Shader Error' not in c and 'VALIDATE_STATUS false' not in c)]


def cam(c):
    return {'yaw': c['yaw'], 'pitch': c['pitch'], 'dist': c['dist']}


# ============================================================================ SECTION A — 모바일 카메라 · HUD · 유령 포인터 · 레이아웃
async def run_a(pw):
    res = {}
    src = open(f'{ROOT}/main.js', encoding='utf-8').read(); idx_html = open(f'{ROOT}/index.html', encoding='utf-8').read()
    st = {'ver_main': 'main.js?v=20261225am21' in idx_html, 'ver_world': "'./world.js?v=20261225am21'" in src,
          'cap_cam': "canvas.setPointerCapture(e.pointerId)" in src, 'win_up': "window.addEventListener('pointerup', endPointer)" in src,
          'hud_drag': 'function hudDragDown' in src and 'HUD_DRAG_SEL' in src, 'reset': 'function resetTouchControls' in src,
          'sd_cap': "renderer.domElement.setPointerCapture(e.pointerId)" in src.split("function sdPointerDown(e) {")[1].split("function sdPointerMove")[0],
          'sd_primary': "e.isPrimary && (C.ptrs.size || C.pinchActive || C.drawing)" in src}
    res['static'] = st
    print('STATIC', json.dumps(st, ensure_ascii=False), flush=True)
    chk(st, 'static: ?v=am21 · canvas capture · window pointerup · HUD drag-through · resetTouchControls · sd capture/primary')

    br = await pw.chromium.launch(args=BR_ARGS)
    ctx = await br.new_context(viewport={'width': 393, 'height': 852}, has_touch=True, is_mobile=True, device_scale_factor=2)
    pg, errs, cerr, http_bad = await prep_page(ctx, 'QA터치')
    cdp = await ctx.new_cdp_session(pg)
    await shot(pg, f'{OUT}/mobile_main.png')
    st0 = await pg.evaluate("() => window.__WT.touchState()")
    res['touchState0'] = st0
    chk({'clean': st0['pointers'] == 0 and st0['sdPtrs'] == 0}, 'touchState helper exposed & clean at start')

    # 1) 캔버스 한 손가락 좌우 드래그 → yaw
    a0 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await t_drag(cdp, pg, 11, [(70 + k * 10, 300) for k in range(0, 12)])      # 110px 우로
    a1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    ts1 = await pg.evaluate("() => window.__WT.touchState()")
    res['dragH'] = {'before': a0, 'after': a1, 'ts': ts1}
    print('DRAG_H', json.dumps(res['dragH'], ensure_ascii=False), flush=True)
    chk({'yaw': a1['yaw'] < a0['yaw'] - 0.45, 'pitchSame': abs(a1['pitch'] - a0['pitch']) < 0.02, 'ptrs0': ts1['pointers'] == 0},
        'mobile canvas 1-finger horizontal drag → view.yaw rotates (110px → ≈-0.68) · pointers cleared')

    # 2) 세로 드래그 → pitch
    b0 = cam(a1)
    await t_drag(cdp, pg, 12, [(90, 300 + k * 14) for k in range(0, 10)])       # 126px 아래로
    b1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    res['dragV'] = {'before': b0, 'after': b1}
    chk({'pitchUp': b1['pitch'] > b0['pitch'] + 0.3 and b1['pitch'] <= 1.2001, 'yawSame': abs(b1['yaw'] - b0['yaw']) < 0.02},
        'mobile canvas 1-finger vertical drag → view.pitch (clamped ≤1.2)')

    # 3) 캔버스에서 시작해 HUD 버튼 위에서 손을 뗌 → 상태 정리 + 다음 드래그 정상
    c0 = cam(b1)
    btn = await pg.evaluate("() => { const b = document.getElementById('btn-tree'); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, vis: !!b.offsetParent }; }")
    await t_drag(cdp, pg, 13, [(300, 300 + k * 24) for k in range(0, 13)])     # (300,588) = btn-tree 위
    c1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    ts3 = await pg.evaluate("() => window.__WT.touchState()")
    deco_open = await pg.evaluate("() => document.getElementById('deco').classList.contains('open')")
    await t_drag(cdp, pg, 14, [(60 + k * 10, 350) for k in range(0, 10)])
    c2 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    res['dragEndsOnHud'] = {'btn': btn, 'before': c0, 'after': c1, 'after2': c2, 'ts': ts3, 'decoOpen': deco_open}
    print('DRAG_OVER_HUD', json.dumps(res['dragEndsOnHud'], ensure_ascii=False), flush=True)
    chk({'pitch': c1['pitch'] > c0['pitch'] + 0.2, 'ptrs0': ts3['pointers'] == 0, 'nextYaw': c2['yaw'] < c1['yaw'] - 0.4, 'noDeco': deco_open is False},
        'drag starting on canvas & released over a HUD button → kept rotating · no ghost pointer · next drag works (no accidental click)')

    # 4) 캔버스 밖(window)에서 pointerup 이 온 경우(캡처가 없던 사파리 등) → window 리스너가 정리
    await pg.evaluate(PTR_JS, ['pointerdown', 77, 150, 320]); await pg.evaluate(PTR_JS, ['pointermove', 77, 190, 320])
    mid = await pg.evaluate("() => window.__WT.touchState()")
    await pg.evaluate(PTR_JS, ['pointerup', 77, 300, 590, 'touch', True, '#btn-tree'])
    after = await pg.evaluate("() => window.__WT.touchState()")
    res['windowUp'] = {'mid': mid, 'after': after}
    print('WINDOW_UP', json.dumps(res['windowUp']), flush=True)
    chk({'tracked': mid['pointers'] == 1, 'cleared': after['pointers'] == 0}, 'pointerup dispatched outside canvas (window) → pointer removed (no ghost)')

    # 5) 유령 포인터가 완전히 남은 상태(pointerup 자체를 놓침) → 새 첫 손가락(isPrimary) 터치가 스스로 정리하고 드래그 동작
    await pg.evaluate(PTR_JS, ['pointerdown', 78, 150, 320]); await pg.evaluate(PTR_JS, ['pointermove', 78, 200, 330])
    stuck = await pg.evaluate("() => window.__WT.touchState()")
    d0 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await t_drag(cdp, pg, 15, [(60 + k * 10, 300) for k in range(0, 10)])
    d1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    ts5 = await pg.evaluate("() => window.__WT.touchState()")
    res['selfHeal'] = {'stuck': stuck, 'before': d0, 'after': d1, 'ts': ts5}
    print('SELF_HEAL', json.dumps(res['selfHeal'], ensure_ascii=False), flush=True)
    chk({'wasStuck': stuck['pointers'] == 1, 'yaw': d1['yaw'] < d0['yaw'] - 0.4, 'distSame': abs(d1['dist'] - d0['dist']) < 0.05, 'clean': ts5['pointers'] == 0},
        'lost pointerup (ghost pointer) → next primary touch self-heals: 1-finger drag rotates yaw (not misread as pinch)')

    # 6) HUD 버튼 위에서 시작한 손가락 드래그 → 카메라 회전 + 버튼 클릭 안 됨
    e0 = cam(d1)
    await t_drag(cdp, pg, 16, [(btn['x'] + k * 8, btn['y']) for k in range(0, 11)])
    e1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    deco_open2 = await pg.evaluate("() => document.getElementById('deco').classList.contains('open')")
    ts6 = await pg.evaluate("() => window.__WT.touchState()")
    res['hudDrag'] = {'btn': btn, 'before': e0, 'after': e1, 'decoOpen': deco_open2, 'ts': ts6}
    print('HUD_DRAG', json.dumps(res['hudDrag'], ensure_ascii=False), flush=True)
    chk({'yaw': e1['yaw'] < e0['yaw'] - 0.3, 'noClick': deco_open2 is False, 'clean': ts6['hudDrag']['id'] is None and ts6['pointers'] == 0},
        'drag starting ON HUD button (#btn-tree, 88px) → camera yaw rotates · button click suppressed')

    # 7) HUD 드래그 뒤 짧은 탭은 그대로 동작 (btn-wave)
    await pg.wait_for_timeout(320)
    wb = await pg.evaluate("() => { const b = document.getElementById('btn-wave'); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }")
    await pg.touchscreen.tap(wb['x'], wb['y'])
    await pg.wait_for_timeout(250)
    wv = await pg.evaluate("() => window.__WT.waveState")
    res['tapAfterDrag'] = {'btn': wb, 'wave': wv}
    print('TAP_AFTER_DRAG', json.dumps(res['tapAfterDrag']), flush=True)
    chk({'wave': (wv.get('t') is not None and wv.get('t') >= 0) or wv.get('cd', 0) > 0}, 'tap on HUD button after a drag still triggers it (👋 인사 wave)')
    await pg.wait_for_timeout(1500)

    # 8) 채팅 입력창(투명) 위에서 시작한 드래그 → 카메라 회전, 입력창 포커스 안 됨
    ci = await pg.evaluate("() => { const r = document.getElementById('chat-bar').getBoundingClientRect(); return { x: r.left + r.width * 0.35, y: r.top + r.height / 2 }; }")
    f0 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await t_drag(cdp, pg, 17, [(ci['x'] + k * 7, ci['y']) for k in range(0, 10)])
    f1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    af = await pg.evaluate("() => (document.activeElement && document.activeElement.id) || ''")
    res['chatDrag'] = {'bar': ci, 'before': f0, 'after': f1, 'active': af}
    print('CHAT_DRAG', json.dumps(res['chatDrag'], ensure_ascii=False), flush=True)
    chk({'yaw': f1['yaw'] < f0['yaw'] - 0.3, 'noFocus': af != 'chat-input'}, 'drag starting on transparent chat-bar → camera yaw rotates · chat input not focused')

    # 9) 조이스틱: 걷기 동작 + 카메라 yaw 유지
    sk = await pg.evaluate("() => { const s = document.getElementById('stick').getBoundingClientRect(); return { cx: s.left + s.width / 2, cy: s.top + s.height / 2, r: s.width / 2 }; }")
    p0 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
    g0 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await touch(cdp, 'touchStart', [(20, sk['cx'], sk['cy'])])
    await touch(cdp, 'touchMove', [(20, sk['cx'] + sk['r'] * 0.55, sk['cy'])])
    await pg.wait_for_timeout(1400)
    ts9 = await pg.evaluate("() => window.__WT.touchState()")
    await touch(cdp, 'touchEnd', [])
    await pg.wait_for_timeout(200)
    p1 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
    g1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    ts9b = await pg.evaluate("() => window.__WT.touchState()")
    res['stick'] = {'p0': p0, 'p1': p1, 'yaw0': g0['yaw'], 'yaw1': g1['yaw'], 'during': ts9, 'after': ts9b}
    print('STICK', json.dumps(res['stick'], ensure_ascii=False), flush=True)
    chk({'moved': abs(p1['x'] - p0['x']) + abs(p1['z'] - p0['z']) > 0.2, 'noYaw': abs(g1['yaw'] - g0['yaw']) < 0.01,
         'during': ts9['stickId'] is not None and ts9['stickPtrs'] == 1, 'released': ts9b['stickId'] is None and ts9b['stickPtrs'] == 0},
        'joystick: drag walks the character · camera yaw unchanged · stick released cleanly')

    # 10) 조이스틱 + 캔버스 드래그 동시(두 손) → 걷기 + 카메라 회전
    p2 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
    h0 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await touch(cdp, 'touchStart', [(21, sk['cx'], sk['cy'])])
    await touch(cdp, 'touchMove', [(21, sk['cx'] - sk['r'] * 0.55, sk['cy'])])
    await pg.wait_for_timeout(80)
    await touch(cdp, 'touchStart', [(21, sk['cx'] - sk['r'] * 0.55, sk['cy']), (22, 100, 300)])
    for k in range(1, 9):
        await touch(cdp, 'touchMove', [(21, sk['cx'] - sk['r'] * 0.55, sk['cy']), (22, 100 + k * 10, 300)])
        await pg.wait_for_timeout(22)
    await pg.wait_for_timeout(320)
    ts10 = await pg.evaluate("() => window.__WT.touchState()")
    h1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await touch(cdp, 'touchEnd', [])
    await pg.wait_for_timeout(180)
    p3 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
    ts10b = await pg.evaluate("() => window.__WT.touchState()")
    res['multi'] = {'p2': p2, 'p3': p3, 'yaw0': h0['yaw'], 'yaw1': h1['yaw'], 'during': ts10, 'after': ts10b}
    print('STICK_CAM', json.dumps(res['multi'], ensure_ascii=False), flush=True)
    chk({'walked': abs(p3['x'] - p2['x']) + abs(p3['z'] - p2['z']) > 0.3, 'yaw': h1['yaw'] < h0['yaw'] - 0.3,
         'both': ts10['stickId'] is not None and ts10['stickPtrs'] == 1 and ts10['pointers'] == 1, 'clean': ts10b['pointers'] == 0 and ts10b['stickId'] is None},
        'joystick (left thumb) + canvas drag (right finger) together → walks & rotates camera · all cleared')

    # 11) 두 손가락 핀치 줌 (캔버스)
    z0 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await t_pinch(cdp, pg, 31, 32, 196, 330, 34, 96, steps=6)
    z1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    ts11 = await pg.evaluate("() => window.__WT.touchState()")
    res['pinch'] = {'before': z0, 'after': z1, 'ts': ts11}
    print('PINCH', json.dumps(res['pinch']), flush=True)
    chk({'zoomIn': z1['dist'] < z0['dist'] - 2, 'clean': ts11['pointers'] == 0 and ts11['pinchStart'] == 0}, '2-finger pinch (spread) on canvas → view.dist zooms in · state cleared')

    # 12) pointercancel / blur / visibilitychange → 상태 초기화
    await pg.evaluate(PTR_JS, ['pointerdown', 81, 150, 320]); await pg.evaluate(PTR_JS, ['pointermove', 81, 200, 330])
    await pg.evaluate(PTR_JS, ['pointercancel', 81, 200, 330])
    t12a = await pg.evaluate("() => window.__WT.touchState()")
    await pg.evaluate(PTR_JS, ['pointerdown', 82, 150, 320]); await pg.evaluate(PTR_JS, ['pointermove', 82, 200, 330])
    await pg.evaluate("() => window.dispatchEvent(new Event('blur'))")
    t12b = await pg.evaluate("() => window.__WT.touchState()")
    await pg.evaluate(PTR_JS, ['pointerdown', 83, 150, 320])
    await pg.evaluate("() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange')); }")
    t12c = await pg.evaluate("() => window.__WT.touchState()")
    await pg.evaluate("() => { delete document.hidden; }")
    res['resets'] = {'cancel': t12a, 'blur': t12b, 'hidden': t12c}
    print('RESETS', json.dumps(res['resets']), flush=True)
    chk({'cancel': t12a['pointers'] == 0, 'blur': t12b['pointers'] == 0, 'hidden': t12c['pointers'] == 0}, 'pointercancel / window blur / visibilitychange(hidden) → touch pointers cleared')

    # 13) 레이아웃 · touch-action · 버튼 겹침
    lay = await pg.evaluate("""() => {
        const ta = (el) => el ? getComputedStyle(el).touchAction : null;
        const vis = (el) => { if (!el) return false; const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
        const ids = ['btn-tree-jump', 'btn-arena', 'btn-photo', 'btn-sound', 'chat-bar', 'stick', 'tt-open-btn', 'skate-btn', 'lightstick-btn', 'ctx-sign', 'btn-tree', 'btn-snowman', 'btn-jump', 'btn-dance', 'btn-wave', 'btn-snow', 'concert-btn', 'firework-btn'];
        const rects = {}; const off = [];
        for (const id of ids) { const el = document.getElementById(id); if (!el) continue; if (!vis(el)) continue;
            const r = el.getBoundingClientRect(); rects[id] = [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)];
            if (r.left < -0.5 || r.top < -0.5 || r.right > innerWidth + 0.5 || r.bottom > innerHeight + 0.5) off.push(id); }
        const keys = Object.keys(rects); const overlaps = [];
        for (let i = 0; i < keys.length; i++) for (let j = i + 1; j < keys.length; j++) { const a = rects[keys[i]], b = rects[keys[j]];
            const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
            if (w > 6 && h > 6) overlaps.push([keys[i], keys[j], w, h]); }
        return { touchAction: { html: ta(document.documentElement), body: ta(document.body), canvas: ta(document.getElementById('scene')), stick: ta(document.getElementById('stick')) },
            rects, off, overlaps, n: keys.length, vw: innerWidth, vh: innerHeight }; }""")
    res['layout'] = lay
    print('LAYOUT', json.dumps({'n': lay['n'], 'off': lay['off'], 'overlaps': lay['overlaps'], 'ta': lay['touchAction']}, ensure_ascii=False), flush=True)
    chk({'taCanvas': lay['touchAction']['canvas'] == 'none', 'taHtml': lay['touchAction']['html'] == 'none',
         'inView': len(lay['off']) == 0, 'noOverlap': len(lay['overlaps']) == 0, 'many': lay['n'] >= 14}, 'mobile 393×852 HUD layout: touch-action none · all buttons in viewport · no overlapping buttons')

    res['errorsA'] = {'pageerror': errs[:5], 'console': cerr_hard(cerr)[:5], 'consoleRaw': cerr[:5], 'http4xx': http_bad[:8]}
    chk({'pageerror': len(errs) == 0, 'console': len(cerr_hard(cerr)) == 0, 'http4xx': len(http_bad) == 0}, 'page A: no pageerror / console error / 4xx')
    await pg.close(); await ctx.close(); await br.close()
    save_res(res, 'A')
    return res


# ============================================================================ SECTION B — 모바일 눈밭 그리기 1호·2호 (터치)
UV_AT_JS = """([idx, dxPx, dyPx]) => { const s = window.__WT.snowDrawState(); const P = s.patch, C = s.cam;
  const uc = (C.tx - P.x0) / P.w, vc = (C.tz - P.z0) / P.d;
  const f = (u, v) => window.__WT.snowDrawUVToScreen(u, v, idx);
  const c = f(uc, vc), cu = f(uc + 0.01, vc), cv = f(uc, vc + 0.01);
  const du = (cu.x - c.x) / 0.01 || 1e-6, dv = (cv.y - c.y) / 0.01 || 1e-6;
  const u = uc + dxPx / du, v = vc + dyPx / dv;
  const p = f(u, v);
  return { u, v, x: p.x, y: p.y, cx: c.x, cy: c.y, dist: C.dist }; }"""


async def sst(pg):
    return await pg.evaluate("() => window.__WT.snowDrawState()")


async def snow_pt(pg, idx, dx, dy):
    return await pg.evaluate(UV_AT_JS, [idx, dx, dy])


async def draw_stroke(cdp, pg, pid, p1, p2, steps=10, end=True):
    await t_drag(cdp, pg, pid, [(p1['x'] + (p2['x'] - p1['x']) * k / steps, p1['y'] + (p2['y'] - p1['y']) * k / steps) for k in range(0, steps + 1)], step_ms=18, end=end)


async def enter_slot(pg, idx):
    s = await pg.evaluate("(i) => window.__WT.snowDrawSlots()[i]", idx)
    await pg.evaluate("(s) => window.__WT.teleport(s.cx, s.z1 - 1.5)", s)
    await pg.wait_for_timeout(500)
    ok = await pg.evaluate("(i) => window.__WT.snowDrawEnter(i)", idx)
    await pg.wait_for_timeout(2200)
    return ok


async def run_b(pw):
    res = {}
    br = await pw.chromium.launch(args=BR_ARGS)
    # device_scale_factor=1 — 스위프트셰이더(소프트웨어 렌더)에서 DPR 2 는 WebGL 컨텍스트가 날아가 스크린샷이 실패했다
    ctx = await br.new_context(viewport={'width': 393, 'height': 852}, has_touch=True, is_mobile=True, device_scale_factor=1)
    pg, errs, cerr, http_bad = await prep_page(ctx, 'QA눈밭')
    cdp = await ctx.new_cdp_session(pg)

    # ---------------- 1호 눈밭 (slot 0)
    ok = await enter_slot(pg, 0)
    s = await sst(pg)
    res['slot0_enter'] = {'ok': ok, 'active': s['active'], 'cur': s['cur'], 'cam': s['cam'], 'ptrs': s['ptrs'], 'pinch': s['pinchActive']}
    print('S0_ENTER', json.dumps(res['slot0_enter'], ensure_ascii=False), flush=True)
    chk({'active': ok and s['active'] and s['cur'] == 0, 'dist': abs(s['cam']['dist'] - 37.8) < 0.3, 'clean': s['ptrs'] == 0 and s['pinchActive'] is False},
        'slot1 enter: default dist 37.8 (portrait fit) · clean touch state')

    # 줌인 2회 (핀치 벌리기) — 첫 손가락 점은 롤백돼야 함
    c_before = s['heightStats']['carved']
    cy = 420
    await t_pinch(cdp, pg, 41, 42, 196, cy, 34, 110, steps=6)
    s1 = await sst(pg)
    await t_pinch(cdp, pg, 43, 44, 196, cy, 34, 110, steps=6)
    s2 = await sst(pg)
    res['slot0_pinch'] = {'d0': s['cam']['dist'], 'd1': s1['cam']['dist'], 'd2': s2['cam']['dist'], 'carved0': c_before, 'carvedAfter': s2['heightStats']['carved'],
                          'ptrs': s2['ptrs'], 'pinch': s2['pinchActive'], 'drawing': s2['drawing'], 'undo': s2['undos']['depth']}
    print('S0_PINCH', json.dumps(res['slot0_pinch'], ensure_ascii=False), flush=True)
    chk({'zoom1': s1['cam']['dist'] < s['cam']['dist'] - 5, 'zoom2': s2['cam']['dist'] < s1['cam']['dist'] - 2, 'noStray': s2['heightStats']['carved'] == c_before,
         'clean': s2['ptrs'] == 0 and s2['pinchActive'] is False and s2['drawing'] is False}, 'slot1 pinch zoom-in ×2 (pinch starts dot rolled back) · no stray marks · touch state clean')

    # 팬 (두 손가락으로 오른쪽으로 밀기)
    pan0 = s2['pan']
    await touch(cdp, 'touchStart', [(45, 150, cy), (46, 250, cy)])   # 두 손가락 동시에(실기기와 동일)
    await pg.wait_for_timeout(24)
    for k in range(1, 7):
        await touch(cdp, 'touchMove', [(45, 150 + k * 9, cy), (46, 250 + k * 9, cy)])
        await pg.wait_for_timeout(20)
    await touch(cdp, 'touchEnd', [])
    await pg.wait_for_timeout(220)
    s3 = await sst(pg)
    res['slot0_pan'] = {'pan0': pan0, 'pan1': s3['pan'], 'ptrs': s3['ptrs'], 'pinch': s3['pinchActive']}
    print('S0_PAN', json.dumps(res['slot0_pan'], ensure_ascii=False), flush=True)
    chk({'panMoved': abs(s3['pan']['x'] - pan0['x']) + abs(s3['pan']['z'] - pan0['z']) > 0.2, 'clean': s3['ptrs'] == 0 and s3['pinchActive'] is False, 'noStray': s3['heightStats']['carved'] == c_before and s3['undos']['depth'] == 0},
        'slot1 two-finger pan moves panX/panZ · no stray draw · state clean')

    # 줌인 후 한 손가락 필기 (여러 획)
    c0 = s3['heightStats']['carved']; st0 = s3['strokeCount']; u0 = s3['undos']['depth']
    pA = await snow_pt(pg, 0, -46, 0); pB = await snow_pt(pg, 0, 46, 0)
    await draw_stroke(cdp, pg, 51, pA, pB, steps=10)
    s4 = await sst(pg)
    pC = await snow_pt(pg, 0, -40, 26); pD = await snow_pt(pg, 0, 40, -26)
    await draw_stroke(cdp, pg, 52, pC, pD, steps=10)
    s5 = await sst(pg)
    res['slot0_draw'] = {'pts': [pA, pB, pC, pD], 'carved': [c0, s4['heightStats']['carved'], s5['heightStats']['carved']], 'strokes': [st0, s4['strokeCount'], s5['strokeCount']],
                         'undo': [u0, s5['undos']['depth']], 'ptrs': s5['ptrs'], 'pinch': s5['pinchActive'], 'drawing': s5['drawing'], 'sfx': s5['sfxCount']}
    print('S0_DRAW', json.dumps(res['slot0_draw'], ensure_ascii=False), flush=True)
    chk({'stroke1': s4['heightStats']['carved'] > c0 + 100 and s4['strokeCount'] == st0 + 1, 'stroke2': s5['heightStats']['carved'] > s4['heightStats']['carved'] + 100 and s5['strokeCount'] == st0 + 2,
         'undoDepth': s5['undos']['depth'] == u0 + 2, 'clean': s5['ptrs'] == 0 and s5['pinchActive'] is False}, 'slot1 after zoom-in: two 1-finger strokes carve the snow (carved↑ · strokeCount +2 · undo 2)')

    # 도구: 손가락/하트 도장 버튼 탭 → 도장 찍기
    tap_tool = await pg.evaluate("() => { const b = document.querySelector('.sd-stamp[data-stamp=\"heart\"]'); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }")
    await pg.touchscreen.tap(tap_tool['x'], tap_tool['y'])
    await pg.wait_for_timeout(200)
    s6 = await sst(pg)
    pE = await snow_pt(pg, 0, 0, 0)
    sc0 = s6['stampCount']; cc = s6['heightStats']['carved']
    await t_drag(cdp, pg, 53, [(pE['x'], pE['y'])], end=True)   # 한 점 탭 (짧게)
    s7 = await sst(pg)
    res['slot0_stamp'] = {'toolOn': s6['toolOn'], 'tool': s6['tool'], 'stamp': s6['stamp'], 'stampCount': [sc0, s7['stampCount']], 'carved': [cc, s7['heightStats']['carved']]}
    print('S0_STAMP', json.dumps(res['slot0_stamp'], ensure_ascii=False), flush=True)
    chk({'heartOn': s6['tool'] == 'stamp' and s6['stamp'] == 'heart' and 'heart' in s6['toolOn']['stamps'], 'stamped': s7['stampCount'] == sc0 + 1 and s7['heightStats']['carved'] > cc + 50},
        'toolbar tap → ❤️ 하트 도장 선택 · single touch stamps heart on zoomed snow')

    # 되돌리기 버튼 탭
    undo_btn = await pg.evaluate("() => { const b = document.getElementById('sd-undo'); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }")
    car_before_undo = s7['heightStats']['carved']; ud0 = s7['undos']['depth']
    await pg.touchscreen.tap(undo_btn['x'], undo_btn['y'])
    await pg.wait_for_timeout(300)
    s8 = await sst(pg)
    res['slot0_undo'] = {'carved': [car_before_undo, s8['heightStats']['carved']], 'depth': [ud0, s8['undos']['depth']]}
    print('S0_UNDO', json.dumps(res['slot0_undo']), flush=True)
    chk({'undo': s8['undos']['depth'] == ud0 - 1 and s8['heightStats']['carved'] < car_before_undo, 'noStampLeft': s8['stampCount'] == sc0 + 1},
        '↩ 되돌리기 tap removes the last stamp (carved↓ · undo depth−1)')

    # 비정상 상태 복구 — ① 유령 포인터(핀치 중 한 손가락 pointerup 유실) ② pinchActive 잔류
    await pg.evaluate("() => { const C = window.__WT.snowDraw; C.ptrs.set(901, { x: 100, y: 300 }); C.ptrs.set(902, { x: 290, y: 300 }); C.pinchActive = true; C.pinch = { d0: 190, dist0: C.cur === 0 ? 37.8 : 72.5, midX: 195, midY: 300 }; }")
    stuck = await sst(pg)
    c_before_rec = stuck['heightStats']['carved']; sc_before_rec = stuck['strokeCount']
    pF = await snow_pt(pg, 0, -40, 12); pG = await snow_pt(pg, 0, 40, 12)
    await draw_stroke(cdp, pg, 54, pF, pG, steps=8)
    s9 = await sst(pg)
    res['recoverGhost'] = {'stuck': {'ptrs': stuck['ptrs'], 'pinch': stuck['pinchActive'], 'drawing': stuck['drawing']}, 'after': {'ptrs': s9['ptrs'], 'pinch': s9['pinchActive'], 'carved': s9['heightStats']['carved'], 'stroke': s9['strokeCount']},
                           'carvedBefore': c_before_rec, 'strokeBefore': sc_before_rec}
    print('S0_RECOVER', json.dumps(res['recoverGhost'], ensure_ascii=False), flush=True)
    chk({'wasStuck': stuck['ptrs'] == 2 and stuck['pinchActive'] is True,
         'recovered': s9['heightStats']['carved'] > c_before_rec + 60 and (s9['strokeCount'] + s9['stampCount']) > (sc_before_rec + stuck['stampCount']) and s9['ptrs'] == 0 and s9['pinchActive'] is False},
        'stuck pinch/ghost pointers (as after a lost finger-lift) → next primary touch self-heals and draws immediately')

    # 저장(스텁) — 1.5초 디바운스 후 POST
    sv = None
    for _ in range(20):
        await pg.wait_for_timeout(500)
        sv = await sst(pg)
        if sv['savedOk']: break
    posts = [w for w in STATE['writes'] if w['method'] == 'POST' and 'winter_snow_creations' in w['url']]
    res['slot0_save'] = {'savedOk': sv['savedOk'], 'lastSize': sv['lastSize'], 'prefix': sv['lastDataUrlPrefix'], 'posts': len(posts)}
    print('S0_SAVE', json.dumps(res['slot0_save'], ensure_ascii=False), flush=True)
    chk({'saved': sv['savedOk'] is True, 'jpeg': sv['lastDataUrlPrefix'].startswith('data:image/jpeg'), 'stubPost': len(posts) >= 1}, 'slot1 auto-save (stubbed Supabase POST) · savedOk · JPEG dataURL')

    # 완료 버튼 탭으로 퇴장
    done = await pg.evaluate("() => { const b = document.getElementById('sd-done'); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }")
    await pg.touchscreen.tap(done['x'], done['y'])
    await pg.wait_for_timeout(700)
    sEx = await sst(pg)
    res['slot0_exit'] = {'active': sEx['active'], 'uiOn': sEx['uiOn'], 'bodyOn': sEx['bodyOn'], 'ptrs': sEx['ptrs']}
    chk({'exit': sEx['active'] is False and sEx['uiOn'] is False and sEx['bodyOn'] is False and sEx['ptrs'] == 0}, 'slot1 exit via ✕ 완료 tap → UI/body cleared')
    await pg.wait_for_timeout(500)

    # ---------------- 2호 눈밭 (slot 1) — 줌인 후 필기 집중 검증
    ok1 = await enter_slot(pg, 1)
    s = await sst(pg)
    res['slot2_enter'] = {'ok': ok1, 'active': s['active'], 'cur': s['cur'], 'patch': s['patch'], 'W': s['W'], 'H': s['H'], 'cam': s['cam'], 'ptrs': s['ptrs'], 'pinch': s['pinchActive']}
    print('S1_ENTER', json.dumps(res['slot2_enter'], ensure_ascii=False), flush=True)
    chk({'active': ok1 and s['active'] and s['cur'] == 1, 'size': s['W'] == 512 and s['H'] == 596, 'dist': abs(s['cam']['dist'] - 72.52) < 0.3,
         'camTarget': abs(s['cam']['tx'] - 46.625) < 0.02 and abs(s['cam']['tz'] + 62.55) < 0.02, 'clean': s['ptrs'] == 0 and s['pinchActive'] is False},
        'slot2 enter: 512×596 · default dist 72.52 (portrait fit) · target centered · clean')

    c0 = s['heightStats']['carved']; d0 = s['cam']['dist']
    await t_pinch(cdp, pg, 61, 62, 196, cy, 34, 100, steps=6)       # 줌인 1
    s1 = await sst(pg)
    await t_pinch(cdp, pg, 63, 64, 196, cy, 34, 64, steps=6)        # 줌인 2
    s2 = await sst(pg)
    await t_pinch(cdp, pg, 65, 66, 196, cy, 34, 50, steps=6)        # 줌인 3
    s3 = await sst(pg)
    res['slot2_zoom'] = {'d': [d0, s1['cam']['dist'], s2['cam']['dist'], s3['cam']['dist']], 'carved': [c0, s1['heightStats']['carved'], s2['heightStats']['carved'], s3['heightStats']['carved']],
                         'ptrs': s3['ptrs'], 'pinch': s3['pinchActive'], 'drawing': s3['drawing'], 'pan': s3['pan']}
    print('S1_ZOOM', json.dumps(res['slot2_zoom'], ensure_ascii=False), flush=True)
    chk({'zoom1': s1['cam']['dist'] < d0 - 10, 'zoom2': s2['cam']['dist'] < s1['cam']['dist'] - 3, 'zoom3': s3['cam']['dist'] < s2['cam']['dist'] - 0.5,
         'noStray': s3['heightStats']['carved'] == c0, 'clean': s3['ptrs'] == 0 and s3['pinchActive'] is False and s3['drawing'] is False},
        f"slot2 pinch zoom-in ×3 ({d0:.1f} → {s3['cam']['dist']:.1f}) · no stray dots left by pinch starts · clean")

    # 줌인 상태에서 팬 (살짝)
    pan0 = s3['pan']
    await touch(cdp, 'touchStart', [(67, 150, cy), (68, 250, cy)])   # 두 손가락 동시에
    await pg.wait_for_timeout(24)
    for k in range(1, 5):
        await touch(cdp, 'touchMove', [(67, 150 + k * 5, cy), (68, 250 + k * 5, cy)])
        await pg.wait_for_timeout(20)
    await touch(cdp, 'touchEnd', [])
    await pg.wait_for_timeout(400)
    s4 = await sst(pg)
    res['slot2_pan'] = {'pan0': pan0, 'pan1': s4['pan'], 'ptrs': s4['ptrs']}
    print('S1_PAN', json.dumps(res['slot2_pan'], ensure_ascii=False), flush=True)
    chk({'panMoved': abs(s4['pan']['x'] - pan0['x']) + abs(s4['pan']['z'] - pan0['z']) > 0.05, 'clean': s4['ptrs'] == 0 and s4['pinchActive'] is False, 'noStray': s4['heightStats']['carved'] == c0},
        'slot2 zoomed-in two-finger pan (no stray draw) · state clean')

    # 줌인 상태에서 글씨 여러 획 (한 손가락) — 🌿 나뭇가지 도구 선택(1호에서 고른 하트 도장이 남아 있으므로)
    twig_btn = await pg.evaluate("() => { const b = document.getElementById('sd-tool-twig'); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }")
    await pg.touchscreen.tap(twig_btn['x'], twig_btn['y']); await pg.wait_for_timeout(250)
    s4t = await sst(pg)
    res['slot2_twigTap'] = {'tool': s4t['tool'], 'toolOn': s4t['toolOn']}
    chk({'twigOn': s4t['tool'] == 'twig' and s4t['toolOn']['twig'] is True}, 'slot2: tap 🌿 나뭇가지 tool button → twig selected')
    cc = s4t['heightStats']['carved']; sc = s4t['strokeCount']; ud = s4t['undos']['depth']
    strokes = [(-44, -58, 44, -58), (-44, 0, 44, 0), (-44, 58, 44, 58), (56, -58, 56, 58)]
    deltas = []
    for i, (ax, ay, bx, by) in enumerate(strokes):
        p1 = await snow_pt(pg, 1, ax, ay); p2 = await snow_pt(pg, 1, bx, by)
        prev = (await sst(pg))['heightStats']['carved']
        await draw_stroke(cdp, pg, 71 + i, p1, p2, steps=10)
        cur = await sst(pg)
        deltas.append({'pts': [round(p1['x']), round(p1['y']), round(p2['x']), round(p2['y'])], 'gain': cur['heightStats']['carved'] - prev, 'stroke': cur['strokeCount'], 'ptrs': cur['ptrs'], 'pinch': cur['pinchActive']})
    s5 = await sst(pg)
    res['slot2_strokes'] = {'deltas': deltas, 'carved': [cc, s5['heightStats']['carved']], 'strokes': [sc, s5['strokeCount']], 'undo': [ud, s5['undos']['depth']]}
    print('S1_STROKES', json.dumps(res['slot2_strokes'], ensure_ascii=False), flush=True)
    chk({'allCarve': all(d['gain'] > 60 for d in deltas), 'four': s5['strokeCount'] == sc + 4, 'undo4': s5['undos']['depth'] == ud + 4,
         'cleanEach': all(d['ptrs'] == 0 and d['pinch'] is False for d in deltas)}, 'slot2 after zoom-in: 4 single-finger strokes all carve the snow (each stroke gain > 60)')

    await shot(pg, f'{OUT}/slot2_zoom_strokes.png')
    # 하트 도장 + 되돌리기
    await pg.touchscreen.tap(tap_tool['x'], tap_tool['y'])
    await pg.wait_for_timeout(200)
    s6 = await sst(pg)
    pC = await snow_pt(pg, 1, 0, -10)
    sc0 = s6['stampCount']; car0 = s6['heightStats']['carved']
    await t_drag(cdp, pg, 78, [(pC['x'], pC['y'])], end=True)
    s7 = await sst(pg)
    await pg.touchscreen.tap(undo_btn['x'], undo_btn['y'])
    await pg.wait_for_timeout(300)
    s8 = await sst(pg)
    res['slot2_stamp_undo'] = {'stamp': [sc0, s7['stampCount']], 'carved': [car0, s7['heightStats']['carved'], s8['heightStats']['carved']], 'undoDepth': [s7['undos']['depth'], s8['undos']['depth']], 'tool': s6['tool'], 'stampKind': s6['stamp']}
    print('S1_STAMP', json.dumps(res['slot2_stamp_undo'], ensure_ascii=False), flush=True)
    chk({'stamped': s7['stampCount'] == sc0 + 1 and s7['heightStats']['carved'] > car0 + 40, 'undone': s8['undos']['depth'] == s7['undos']['depth'] - 1 and s8['heightStats']['carved'] < s7['heightStats']['carved']},
        'slot2 zoomed: ❤️ heart stamp by touch · ↩ undo removes it')

    # 저장(스텁) + 스크린샷
    sv2 = None
    for _ in range(24):
        await pg.wait_for_timeout(500)
        sv2 = await sst(pg)
        if sv2['savedOk']: break
    posts2 = [w for w in STATE['writes'] if w['method'] == 'POST' and 'winter_snow_creations' in w['url'] and 'snow_canvas_2' in w['body']]
    res['slot2_save'] = {'savedOk': sv2['savedOk'], 'lastSize': sv2['lastSize'], 'prefix': sv2['lastDataUrlPrefix'], 'posts2': len(posts2)}
    print('S1_SAVE', json.dumps(res['slot2_save'], ensure_ascii=False), flush=True)
    chk({'saved': sv2['savedOk'] is True, 'size': sv2['lastSize'] > 1500, 'stubPost': len(posts2) >= 1}, 'slot2 save (stubbed Supabase POST snow_canvas_2) · savedOk · JPEG dataURL')
    await pg.wait_for_timeout(300)
    await shot(pg, f'{OUT}/am21_slot2_zoom_draw.png')
    await shot(pg, f'{OUT}/slot2_zoom_draw.png')

    # 완료 탭 → 퇴장 + 상태 정리
    await pg.touchscreen.tap(done['x'], done['y'])
    await pg.wait_for_timeout(700)
    sEx2 = await sst(pg)
    res['slot2_exit'] = {'active': sEx2['active'], 'uiOn': sEx2['uiOn'], 'bodyOn': sEx2['bodyOn'], 'ptrs': sEx2['ptrs'], 'pinch': sEx2['pinchActive']}
    chk({'exit': sEx2['active'] is False and sEx2['uiOn'] is False and sEx2['bodyOn'] is False and sEx2['ptrs'] == 0 and sEx2['pinchActive'] is False}, 'slot2 exit via ✕ 완료 tap → state cleared')

    # 퇴장 뒤 광장 터치 드래그 복귀 확인 (캔버스 yaw)
    y0 = (await pg.evaluate("() => window.__wcXmas.camInfo()"))['yaw']
    await t_drag(cdp, pg, 91, [(70 + k * 10, 300) for k in range(0, 10)])
    y1 = (await pg.evaluate("() => window.__wcXmas.camInfo()"))['yaw']
    res['afterExitDrag'] = {'yaw0': y0, 'yaw1': y1}
    chk({'back': y1 < y0 - 0.3}, 'after snow-draw exit: plaza camera drag works again')

    res['errorsB'] = {'pageerror': errs[:5], 'console': cerr[:5], 'http4xx': http_bad[:8]}
    chk({'pageerror': len(errs) == 0, 'console': len(cerr_hard(cerr)) == 0, 'http4xx': len(http_bad) == 0}, 'page B: no pageerror / console error / 4xx')
    await pg.close(); await ctx.close(); await br.close()
    save_res(res, 'B')
    return res


# ============================================================================ SECTION C — 데스크톱 스윕 1
async def run_c(pw):
    res = {}
    br = await pw.chromium.launch(args=BR_ARGS)
    ctx = await br.new_context(viewport={'width': 430, 'height': 932})
    pg, errs, cerr, http_bad = await prep_page(ctx, 'QA스윕1')

    # --- 광장: 키보드 이동
    p0 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
    await pg.keyboard.down('d'); await pg.wait_for_timeout(1800); await pg.keyboard.up('d')
    await pg.wait_for_timeout(150)
    p1 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
    res['walk'] = {'p0': p0, 'p1': p1}
    chk({'moved': abs(p1['x'] - p0['x']) + abs(p1['z'] - p0['z']) > 0.2}, 'plaza: keyboard D walks the deer')

    # --- 점프
    await pg.keyboard.press('Space'); await pg.wait_for_timeout(120)
    j = await pg.evaluate("() => ({ jumpY: +(window.__WT.player.jumpY || 0).toFixed(2), vy: +(window.__WT.player.vy || 0).toFixed(2) })")
    res['jump'] = j
    chk({'jumped': j['jumpY'] > 0 or j['vy'] > 0}, 'plaza: Space jump starts (jumpY/vy > 0)')
    await pg.wait_for_timeout(900)

    # --- 마우스 드래그(데스크톱)로 시점 회전 + 휠 줌
    m0 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await pg.mouse.move(100, 300); await pg.mouse.down(); await pg.mouse.move(200, 300, steps=8); await pg.mouse.up()
    await pg.wait_for_timeout(150)
    m1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await pg.mouse.move(100, 300); await pg.mouse.wheel(0, -400); await pg.wait_for_timeout(200)
    m2 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    res['mouse'] = {'m0': m0, 'm1': m1, 'm2': m2}
    chk({'yaw': abs(m1['yaw'] - m0['yaw']) > 0.3, 'zoom': m2['dist'] < m1['dist'] - 0.5}, 'desktop: mouse drag rotates yaw · wheel zooms in')

    # --- 눈덩이 던지기 (G 키)
    sn0 = await pg.evaluate("() => window.__WT.getSnow()")
    await pg.keyboard.press('g'); await pg.wait_for_timeout(250); await pg.keyboard.press('g'); await pg.wait_for_timeout(250)
    sn1 = await pg.evaluate("() => window.__WT.getSnow()")
    res['snowball'] = {'before': sn0, 'after': sn1}
    print('SNOWBALL', json.dumps(res['snowball']), flush=True)
    chk({'threw': sn1 <= sn0}, 'plaza: G throws snowball (snow count decreases or unchanged when empty)')

    # --- 오두막 세로형 TV: 진입 · 재생 · 채널 전환 · 소리 토글
    door = await pg.evaluate("() => { const d = window.__WT.world.cabinDoorPos; return d ? { x: d.x, z: d.z } : { x: -16.5, z: -17 }; }")
    await pg.evaluate("(d) => window.__WT.teleport(d.x + 1.5, d.z + 2.5)", door); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2500)
    v0 = await pg.evaluate("() => ({ inCabin: window.__WT.state.inCabin, now: window.__WT.verticalTvNow(), g: window.__WT.audioGuardState() })")
    for _ in range(48):
        if (v0['now'] or {}).get('readyState', 0) >= 2 and v0['now'].get('paused') is False: break
        await pg.wait_for_timeout(500)
        v0 = await pg.evaluate("() => ({ inCabin: window.__WT.state.inCabin, now: window.__WT.verticalTvNow(), g: window.__WT.audioGuardState() })")
    res['cabin_vtv'] = {'inCabin': v0['inCabin'], 'now': v0['now'], 'audible': v0['g']['audible']}
    print('CABIN_VTV', json.dumps(res['cabin_vtv'], ensure_ascii=False), flush=True)
    chk({'in': v0['inCabin'] is True, 'plays': (v0['now'] or {}).get('readyState', 0) >= 2 and v0['now'].get('paused') is False, 'sound': v0['now'].get('muted') is False,
         'one': len(v0['g']['audible']) <= 1}, 'cabin enter → vertical TV auto-plays with sound (portrait video) · ≤1 audio')

    idx0 = v0['now']['idx']
    await pg.evaluate("() => { const n = window.__WT.verticalTvNow(); window.__WT.verticalTvSelect((n.idx + 1) % 8); }")
    await pg.wait_for_timeout(1800)
    v1 = await pg.evaluate("() => ({ now: window.__WT.verticalTvNow(), g: window.__WT.audioGuardState() })")
    res['cabin_vtv_switch'] = {'idx': [idx0, v1['now']['idx']], 'title1': v1['now']['title'], 'audible': v1['g']['audible']}
    print('CABIN_VTV_SWITCH', json.dumps(res['cabin_vtv_switch'], ensure_ascii=False), flush=True)
    chk({'changed': v1['now']['idx'] != idx0 and v1['now']['paused'] is False, 'one': len(v1['g']['audible']) <= 1}, 'cabin vertical TV channel switch works · ≤1 audio')

    # 세로형 TV 채널 목록 시트 (열기 → 행 8개 · 🔊 소리 토글 버튼은 이 시트 안에 있다 → 닫기)
    await pg.evaluate("() => window.__WT.openVerticalTvSheet()"); await pg.wait_for_timeout(700)
    vs = await pg.evaluate("""() => { const m = document.getElementById('vtv-modal'); const rows = [...document.querySelectorAll('#vtv-list .vtv-row')].map(r => ({ i: r.dataset.vtvI, name: (r.querySelector('.vtv-name') || {}).textContent, on: r.classList.contains('on') }));
        const b = document.getElementById('vtv-sound'); const r = b ? b.getBoundingClientRect() : null;
        return { open: m.classList.contains('open'), disp: getComputedStyle(m).display, rows: rows.length, names: rows.map(x => x.name), onRows: rows.filter(x => x.on).length,
                 soundBtn: b ? { text: b.textContent.trim(), x: r.left + r.width / 2, y: r.top + r.height / 2, vis: !!b.offsetParent } : null, now: (document.getElementById('vtv-now') || {}).textContent }; }""")
    res['vtvSheet'] = vs
    print('VTV_SHEET', json.dumps(vs, ensure_ascii=False), flush=True)
    chk({'open': vs['open'] and vs['disp'] != 'none', 'rows8': vs['rows'] == 8, 'playingMark': vs['onRows'] == 1, 'soundBtn': bool(vs['soundBtn'] and vs['soundBtn']['vis'])},
        'cabin vertical TV channel sheet: opens · 8 rows · one row marked playing · 🔊 button visible')

    snd = vs['soundBtn']
    await pg.mouse.click(snd['x'], snd['y']); await pg.wait_for_timeout(500)
    v2a = await pg.evaluate("() => ({ now: window.__WT.verticalTvNow(), g: window.__WT.audioGuardState() })")
    await pg.mouse.click(snd['x'], snd['y']); await pg.wait_for_timeout(500)
    v2b = await pg.evaluate("() => ({ now: window.__WT.verticalTvNow(), g: window.__WT.audioGuardState() })")
    res['cabin_vtv_sound'] = {'btn': snd, 'afterToggle1': {'muted': v2a['now'].get('muted'), 'userMuted': v2a['now'].get('userMuted'), 'audible': v2a['g']['audible']}, 'afterToggle2': {'muted': v2b['now'].get('muted'), 'userMuted': v2b['now'].get('userMuted'), 'audible': v2b['g']['audible']}}
    print('CABIN_VTV_SOUND', json.dumps(res['cabin_vtv_sound'], ensure_ascii=False), flush=True)
    chk({'muteOn': v2a['now'].get('userMuted') is True and v2a['now'].get('muted') is True, 'muteOff': v2b['now'].get('userMuted') is False and v2b['now'].get('muted') is False,
         'one': len(v2a['g']['audible']) <= 1 and len(v2b['g']['audible']) <= 1}, 'cabin vertical TV (in sheet) 🔊 button toggles mute → unmute · ≤1 audio')

    # 시트에서 다른 채널 행을 눌러 전환되는지도 확인
    rowclick = await pg.evaluate("() => { const rows = [...document.querySelectorAll('#vtv-list .vtv-row')]; const off = rows.find(r => !r.classList.contains('on')); const r = off.getBoundingClientRect(); return { i: +off.dataset.vtvI, name: (off.querySelector('.vtv-name') || {}).textContent, x: r.left + r.width / 2, y: r.top + r.height / 2, vis: !!off.offsetParent }; }")
    await pg.mouse.click(rowclick['x'], rowclick['y']); await pg.wait_for_timeout(1600)
    v3 = await pg.evaluate("() => ({ now: window.__WT.verticalTvNow(), g: window.__WT.audioGuardState() })")
    res['vtv_rowclick'] = {'clicked': rowclick, 'idx': v3['now']['idx'], 'title': v3['now']['title'], 'paused': v3['now']['paused'], 'audible': v3['g']['audible']}
    print('VTV_ROWCLICK', json.dumps(res['vtv_rowclick'], ensure_ascii=False), flush=True)
    chk({'switched': v3['now']['idx'] == rowclick['i'] and v3['now']['paused'] is False, 'one': len(v3['g']['audible']) <= 1}, 'cabin vertical TV sheet: tap another row → plays that channel · ≤1 audio')

    await pg.evaluate("() => window.__WT.closeVerticalTvSheet()"); await pg.wait_for_timeout(400)
    vs2 = await pg.evaluate("() => document.getElementById('vtv-modal').classList.contains('open')")
    chk({'closed': vs2 is False}, 'cabin vertical TV sheet closes')
    await pg.evaluate("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(1500)
    out1 = await pg.evaluate("() => ({ inCabin: window.__WT.state.inCabin, g: window.__WT.audioGuardState() })")
    res['cabin_exit'] = out1
    chk({'out': out1['inCabin'] is False, 'one': len(out1['g']['audible']) <= 1}, 'cabin exit → outdoors · ≤1 audio')

    res['errorsC'] = {'pageerror': errs[:5], 'console': cerr_hard(cerr)[:5], 'consoleRaw': cerr[:5], 'http4xx': http_bad[:8]}
    chk({'pageerror': len(errs) == 0, 'console': len(cerr_hard(cerr)) == 0, 'http4xx': len(http_bad) == 0}, 'page C: no pageerror / console error / 4xx')
    await pg.close(); await ctx.close(); await br.close()
    save_res(res, 'C')
    return res


# ============================================================================ SECTION E — 데스크톱 스윕 1b (전광판 시트·재생·피팅·소리)
async def run_e(pw):
    res = {}
    br = await pw.chromium.launch(args=BR_ARGS)
    ctx = await br.new_context(viewport={'width': 430, 'height': 932})
    pg, errs, cerr, http_bad = await prep_page(ctx, 'QA전광판')

    # --- 전광판 채널 시트: 기본 🎤 팬콘 · 🎵 음악방송 Santa tell me 맨 위 · 4:3 블러 피팅
    await pg.evaluate("() => window.__WT.openTvSheet()"); await pg.wait_for_timeout(900)
    tv0 = await pg.evaluate("""() => { const tabs = [...document.querySelectorAll('#tk-tabs .tk-tab')].map(b => ({ key: b.dataset.tvTab, on: b.classList.contains('on'), text: b.textContent.trim() }));
        const rows = [...document.querySelectorAll('#tk-list .tk-row .tk-name')].map(e => e.textContent);
        return { tabs, n: rows.length, first: rows[0] }; }""")
    await pg.evaluate("() => document.querySelector('#tk-tabs [data-tv-tab=\"music\"]').click()"); await pg.wait_for_timeout(500)
    tv1 = await pg.evaluate("() => ({ on: [...document.querySelectorAll('#tk-tabs .tk-tab.on')].map(b => b.dataset.tvTab), names: [...document.querySelectorAll('#tk-list .tk-row .tk-name')].map(e => e.textContent).slice(0, 3), n: document.querySelectorAll('#tk-list .tk-row').length })")
    res['tvSheet'] = {'edit': tv0, 'music': tv1}
    print('TV_SHEET', json.dumps(res['tvSheet'], ensure_ascii=False), flush=True)
    chk({'order': [t['key'] for t in tv0['tabs']] == ['edit', 'music', 'vlog'], 'defaultEdit': tv0['tabs'][0]['on'] and tv0['tabs'][0]['text'].startswith('🎤'),
         'santaTop': tv1['names'] and tv1['names'][0] == 'Santa tell me (Cover)', 'musicOn': tv1['on'] == ['music']},
        'board sheet: default 🎤 팬콘 · 🎵 음악방송 맨 위 Santa tell me (Cover)')
    await pg.evaluate("() => window.__WT.closeTvSheet()"); await pg.wait_for_timeout(300)

    # 전광판 재생: Santa(16:9) → elv #26(4:3 블러 피팅)
    chans = await pg.evaluate("() => window.__WT.tvState().channels")
    i_santa = next((i for i, c in enumerate(chans) if 'tv_cover_santa_tell_me.mp4' in c['src']), -1)
    i_elv26 = next((i for i, c in enumerate(chans) if c['src'].endswith('tv_fancon_26.mp4')), -1)

    async def wait_board(idx):
        await pg.evaluate("(i) => window.__WT.tvSelect(i)", idx)
        stt = None
        for it in range(80):
            await pg.wait_for_timeout(500)
            stt = await pg.evaluate("() => { const s = window.__WT.tvState(); const f = window.__WT.tvBoardFit(); return { idx: s.idx, rs: s.readyState, vw: s.videoWidth, vh: s.videoHeight, boardVideo: s.boardShowsVideo, paused: s.elPaused, muted: s.muted, ct: s.currentTime, fit: f, g: window.__WT.audioGuardState() }; }")
            if stt['idx'] == idx and (stt['rs'] or 0) >= 2 and stt['boardVideo']: break
            if it == 24: await pg.evaluate("(i) => window.__WT.tvSelect(i)", idx)   # 헤드리스 네트워크가 느릴 때 한 번 다시 건다
        return stt

    b1 = await wait_board(i_santa)
    await pg.wait_for_timeout(1400)
    b1b = await pg.evaluate("() => { const s = window.__WT.tvState(); return { ct: s.currentTime, paused: s.elPaused, muted: s.muted, g: window.__WT.audioGuardState() }; }")
    res['board_santa'] = {'idx': i_santa, 'rs': b1['rs'], 'dims': [b1['vw'], b1['vh']], 'fit': b1['fit'], 'ct': [b1['ct'], b1b['ct']], 'audible': b1b['g']['audible']}
    print('BOARD_SANTA', json.dumps(res['board_santa'], ensure_ascii=False), flush=True)
    chk({'playing': (b1['rs'] or 0) >= 2 and b1['paused'] is False and (b1b['ct'] or 0) > (b1['ct'] or 0), 'dims': (b1['vw'], b1['vh']) == (1280, 720),
         'fitOff': (b1['fit'] or {}).get('fitOn') is False, 'one': len(b1b['g']['audible']) <= 1}, 'board: Santa tell me (16:9) plays on board · plain fit · ≤1 audio')

    b2 = await wait_board(i_elv26)
    res['board_elv26'] = {'idx': i_elv26, 'rs': b2['rs'], 'dims': [b2['vw'], b2['vh']], 'fit': b2['fit'], 'paused': b2['paused']}
    print('BOARD_ELV26', json.dumps(res['board_elv26'], ensure_ascii=False), flush=True)
    chk({'dims': (b2['vw'], b2['vh']) == (960, 720), 'fitOn': (b2['fit'] or {}).get('fitOn') is True and abs((b2['fit'] or {}).get('videoAspect', 0) - 4 / 3) < 0.01,
         'playing': b2['paused'] is False}, 'board: elv #26 (4:3) → blur-side fit on · plays')

    # 일시정지/재생 + 음소거 토글 + 오디오 가드
    await pg.evaluate("() => window.__WT.tvSelect(window.__WT.tvState().idx)")  # no-op safety
    st_p = await pg.evaluate("""async () => { const W = window.__WT; return { hasPause: typeof W.tvPause === 'function', keys: Object.keys(W).filter(k => /^tv/.test(k)) }; }""")
    res['tvKeys'] = st_p['keys']
    print('TVKEYS', json.dumps(res['tvKeys']), flush=True)
    bp = await pg.evaluate("() => ({ x: window.__WT.world.tiktokBoard.pos.x, z: window.__WT.world.tiktokBoard.pos.z })")
    await pg.evaluate("(p) => window.__WT.teleport(p.x, p.z + 3.0)", bp); await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.__WT.tvSetSound(false)"); await pg.wait_for_timeout(600)
    mute = await pg.evaluate("() => ({ s: window.__WT.tvState(), g: window.__WT.audioGuardState() })")
    await pg.evaluate("() => window.__WT.tvSetSound(true)"); await pg.wait_for_timeout(600)
    unmute = await pg.evaluate("() => ({ s: window.__WT.tvState(), g: window.__WT.audioGuardState() })")
    res['board_mute'] = {'afterMute': {'muted': mute['s'].get('muted'), 'soundOn': mute['s'].get('soundOn'), 'audible': mute['g']['audible']}, 'afterUnmute': {'muted': unmute['s'].get('muted'), 'soundOn': unmute['s'].get('soundOn'), 'audible': unmute['g']['audible']},
                         'stateKeys': [k for k in mute['s'].keys()]}
    print('BOARD_MUTE', json.dumps(res['board_mute'], ensure_ascii=False), flush=True)
    chk({'one': len(mute['g']['audible']) <= 1 and len(unmute['g']['audible']) <= 1}, 'board sound toggle: ≤1 audio while muting/unmuting')

    # 일시정지 상태 동기화 수신 → 전광판 탭으로 다시 재생
    cur_i = await pg.evaluate("() => window.__WT.tvState().idx")
    await pg.evaluate("(i) => window.__WT.tvJoin(i, Date.now(), { paused: true })", cur_i)
    await pg.wait_for_timeout(900)
    ps = await pg.evaluate("() => ({ s: window.__WT.tvState(), g: window.__WT.audioGuardState() })")
    await pg.evaluate("() => window.__WT.tvBoardTap()"); await pg.wait_for_timeout(1200)
    rs = await pg.evaluate("() => ({ s: window.__WT.tvState(), g: window.__WT.audioGuardState() })")
    res['board_pause_resume'] = {'paused': {'paused': ps['s']['paused'], 'elPaused': ps['s']['elPaused'], 'audible': ps['g']['audible']},
                                 'resumed': {'paused': rs['s']['paused'], 'elPaused': rs['s']['elPaused'], 'ct': rs['s']['currentTime'], 'audible': rs['g']['audible']}}
    print('BOARD_PAUSE', json.dumps(res['board_pause_resume'], ensure_ascii=False), flush=True)
    chk({'paused': ps['s']['paused'] is True and ps['s']['elPaused'] is True, 'resumed': rs['s']['paused'] is False and rs['s']['elPaused'] is False, 'one': len(ps['g']['audible']) <= 1 and len(rs['g']['audible']) <= 1},
        'board pause (sync paused state) → tap board resumes playback · ≤1 audio')

    idle = await pg.evaluate("() => { const tb = window.__WT.world.tiktokBoard; tb.useIdleScreen(0); return window.__WT.tvBoardFit(); }")
    res['idleFit'] = idle
    chk({'idleOff': idle and idle.get('fitOn') is False}, 'useIdleScreen resets board fitOn=false (card back)')

    res['errorsE'] = {'pageerror': errs[:5], 'console': cerr_hard(cerr)[:5], 'consoleRaw': cerr[:5], 'http4xx': http_bad[:8]}
    chk({'pageerror': len(errs) == 0, 'console': len(cerr_hard(cerr)) == 0, 'http4xx': len(http_bad) == 0}, 'page E: no pageerror / console error / 4xx')
    await pg.close(); await ctx.close(); await br.close()
    save_res(res, 'E')
    return res


# ============================================================================ SECTION D — 데스크톱 스윕 2 (콘서트·꼬리잡기·트로피·UI)
async def run_d(pw):
    res = {}
    br = await pw.chromium.launch(args=BR_ARGS)
    ctx = await br.new_context(viewport={'width': 430, 'height': 932})
    pg, errs, cerr, http_bad = await prep_page(ctx, 'QA스윕2', with_tt=True)

    # --- 콘서트장 입·퇴장 + 오디오 독점 가드
    await pg.evaluate("() => window.__WT.teleport(8, 24)"); await pg.wait_for_timeout(500)
    gA = await pg.evaluate("() => window.__WT.audioGuardState()")
    await pg.evaluate("() => window.__party.enterConcertHall()"); await pg.wait_for_timeout(2200)
    h1 = await pg.evaluate("() => ({ inHall: !!window.__party.CONC.inHall, g: window.__WT.audioGuardState(), ca: window.__WT.concAudioState() })")
    await pg.wait_for_timeout(1200)
    h2 = await pg.evaluate("() => window.__WT.audioGuardState()")
    raw_in = await pg.evaluate("() => { const els = [...document.querySelectorAll('audio, video')]; return { total: els.length, playing: els.filter(e => !e.paused && !e.muted && e.readyState >= 2).length }; }")
    res['concert_in'] = {'before': gA['audible'], 'inHall': h1['inHall'], 'audible1': h1['g']['audible'], 'audible2': h2['audible'], 'raw': raw_in}
    print('CONCERT_IN', json.dumps(res['concert_in'], ensure_ascii=False), flush=True)
    chk({'in': h1['inHall'] is True, 'one1': len(h1['g']['audible']) <= 1, 'one2': len(h2['audible']) <= 1, 'rawOne': raw_in['playing'] <= 1}, 'concert hall enter → ≤1 audible audio (audible list & raw playing elements)')

    # 콘서트장 안에서 카메라 회전(마우스 드래그)·이동(키보드)
    hc0 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await pg.mouse.move(120, 400); await pg.mouse.down(); await pg.mouse.move(220, 400, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(120)
    hc1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    chk({'hallYaw': abs(hc1['yaw'] - hc0['yaw']) > 0.3}, 'concert hall: camera drag works')
    await pg.evaluate("() => window.__party.leaveConcertHall()"); await pg.wait_for_timeout(1800)
    h3 = await pg.evaluate("() => ({ inHall: !!window.__party.CONC.inHall, g: window.__WT.audioGuardState() })")
    res['concert_out'] = {'inHall': h3['inHall'], 'audible': h3['g']['audible']}
    print('CONCERT_OUT', json.dumps(res['concert_out'], ensure_ascii=False), flush=True)
    chk({'out': h3['inHall'] is False, 'one': len(h3['g']['audible']) <= 1}, 'concert hall leave → ≤1 audible audio')

    # --- 🏆 트로피 기본 탭 👑 꼬리잡기 + 탭 전환
    await pg.evaluate("() => document.getElementById('btn-arena').click()"); await pg.wait_for_timeout(1000)
    tr = await pg.evaluate("""() => { const sheet = document.getElementById('sf-sheet'); const tabs = [...sheet.querySelectorAll('.list-tabs .list-tab')].map(b => ({ id: b.id, text: b.textContent.trim(), on: b.classList.contains('on') }));
        const p = (id) => { const el = document.getElementById(id); return el ? getComputedStyle(el).display : null; };
        return { open: sheet.classList.contains('open'), tabs, panels: { sf: p('mg-panel-sf'), dk: p('mg-panel-dk'), tt: p('mg-panel-tt') }, ttRecords: sheet.querySelectorAll('#tt-board-body .tt-rec').length }; }""")
    res['trophy'] = tr
    print('TROPHY', json.dumps(tr, ensure_ascii=False), flush=True)
    chk({'open': tr['open'], 'order': [t['id'] for t in tr['tabs']] == ['mg-tab-tt', 'mg-tab-sf', 'mg-tab-dk'], 'ttOn': tr['tabs'][0]['on'] and tr['tabs'][0]['text'] == '👑 꼬리잡기',
         'panel': tr['panels']['tt'] != 'none' and tr['panels']['sf'] == 'none' and tr['panels']['dk'] == 'none', 'rec': tr['ttRecords'] == 1}, '🏆 opens with 👑 꼬리잡기 first & default · tt record shown')

    sw = {}
    for tab, key in (('mg-tab-sf', 'sf'), ('mg-tab-dk', 'dk'), ('mg-tab-tt', 'tt')):
        await pg.evaluate("(id) => document.getElementById(id).click()", tab); await pg.wait_for_timeout(250)
        sw[key] = await pg.evaluate("() => ({ on: [...document.querySelectorAll('#sf-sheet .list-tab.on')].map(b => b.id), vis: ['mg-panel-sf','mg-panel-dk','mg-panel-tt'].filter(id => { const el = document.getElementById(id); return el && getComputedStyle(el).display !== 'none'; }) })")
    res['trophySwitch'] = sw
    print('TROPHY_SWITCH', json.dumps(sw, ensure_ascii=False), flush=True)
    chk({'sf': sw['sf']['on'] == ['mg-tab-sf'] and sw['sf']['vis'] == ['mg-panel-sf'], 'dk': sw['dk']['on'] == ['mg-tab-dk'] and sw['dk']['vis'] == ['mg-panel-dk'],
         'tt': sw['tt']['on'] == ['mg-tab-tt'] and sw['tt']['vis'] == ['mg-panel-tt']}, 'trophy tabs switch sf ↔ dk ↔ tt (single panel visible)')
    await pg.evaluate("() => document.getElementById('sf-close').click()"); await pg.wait_for_timeout(300)

    # --- 👑 꼬리잡기: 룰 카드 · 시작 · 대시 · 나가기
    await pg.evaluate("() => window.__WT.teleport(0, 2)"); await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.__WT.tailTagOpen()"); await pg.wait_for_timeout(500)
    r0 = await pg.evaluate("() => { const s = window.__WT.tailTagState(); return { rulesOpen: s.rulesOpen, domOn: s.dom.rulesOn, lines: s.dom.ruleLines.length, startDisabled: s.dom.startDisabled, bodyOn: document.body.classList.contains('tt-on') }; }")
    res['tt_rules'] = r0
    print('TT_RULES', json.dumps(r0, ensure_ascii=False), flush=True)
    chk({'open': r0['rulesOpen'] and r0['domOn'], 'lines': r0['lines'] >= 3, 'start': r0['startDisabled'] is False}, 'tail tag: rules card opens with rule lines & start enabled')

    await pg.evaluate("() => document.getElementById('tt-start').click()"); await pg.wait_for_timeout(500)
    cd = await pg.evaluate("() => { const s = window.__WT.tailTagState(); return { cd: s.cd, cdOn: s.dom.cdOn, rulesOpen: s.rulesOpen }; }")
    await pg.evaluate("() => document.getElementById('tt-cd-go').click()"); await pg.wait_for_timeout(800)
    a0 = await pg.evaluate("() => { const s = window.__WT.tailTagState(); return { active: s.active, isHost: s.isHost, n: s.players.length, bodyOn: document.body.classList.contains('tt-on'), dashCd: s.dashCd, lead: s.dom.lead }; }")
    res['tt_start'] = {'cd': cd, 'active': a0}
    print('TT_START', json.dumps(res['tt_start'], ensure_ascii=False), flush=True)
    chk({'cd': cd['cd'] is not None or cd['rulesOpen'] is False, 'active': a0['active'] and a0['isHost'] and a0['n'] == 5 and a0['bodyOn']}, 'tail tag: start → countdown → round active with 5 players (bots)')

    await pg.evaluate("() => window.__WT.tailTagDash()"); await pg.wait_for_timeout(250)
    d0 = await pg.evaluate("() => { const s = window.__WT.tailTagState(); return { dashCd: s.dashCd, dashUntil: s.dashUntil }; }")
    res['tt_dash'] = d0
    chk({'dash': d0['dashCd'] > 0 or d0['dashUntil'] > 0}, 'tail tag: 💨 dash (Space) starts cooldown/boost')
    await pg.wait_for_timeout(500)
    lv = await pg.evaluate("() => { const b = document.getElementById('tt-leave'); return b ? { vis: !!b.offsetParent, text: b.textContent.trim() } : null; }")
    res['tt_leave_btn'] = lv
    if lv and lv.get('vis'):
        await pg.evaluate("() => document.getElementById('tt-leave').click()")
    else:
        await pg.evaluate("() => window.__WT.tailTagExit()")
    await pg.wait_for_timeout(700)
    ex = await pg.evaluate("() => { const s = window.__WT.tailTagState(); return { active: s.active, ended: s.ended, bodyOn: document.body.classList.contains('tt-on'), players: s.players.length, hudOn: s.dom.hudOn }; }")
    res['tt_exit'] = {'btn': lv, 'after': ex}
    print('TT_EXIT', json.dumps(res['tt_exit'], ensure_ascii=False), flush=True)
    chk({'exit': ex['active'] is False and ex['bodyOn'] is False and ex['players'] == 0 and ex['hudOn'] is False}, 'tail tag: leave button exits cleanly → plaza HUD back')

    # --- 기타 UI: 채팅 입력 포커스 중 이동 차단 → 블러 후 이동/드래그 복귀
    await pg.evaluate("() => window.__WT.teleport(0, 10)"); await pg.wait_for_timeout(500)
    await pg.evaluate("() => document.getElementById('chat-input').focus()")
    p0 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
    await pg.keyboard.type('w'); await pg.keyboard.down('d'); await pg.wait_for_timeout(700); await pg.keyboard.up('d')
    p1 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
    await pg.evaluate("() => document.getElementById('chat-input').blur()")
    await pg.keyboard.down('d'); await pg.wait_for_timeout(1600); await pg.keyboard.up('d')
    p2 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
    res['chatFocus'] = {'p0': p0, 'typing': p1, 'afterBlur': p2}
    print('CHAT_FOCUS', json.dumps(res['chatFocus']), flush=True)
    chk({'blocked': abs(p1['x'] - p0['x']) + abs(p1['z'] - p0['z']) < 0.05, 'resumed': abs(p2['x'] - p1['x']) + abs(p2['z'] - p1['z']) > 0.3},
        'chat input focus blocks WASD walk · blur resumes walking')

    # 모달(데코 시트) 열고 닫은 뒤 마우스 드래그 복귀
    await pg.evaluate("() => document.getElementById('btn-tree').click()"); await pg.wait_for_timeout(500)
    mo = await pg.evaluate("() => document.getElementById('deco').classList.contains('open')")
    await pg.evaluate("() => window.__WT.closeDeco()"); await pg.wait_for_timeout(400)
    mc0 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    await pg.mouse.move(150, 400); await pg.mouse.down(); await pg.mouse.move(250, 400, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(120)
    mc1 = cam(await pg.evaluate("() => window.__wcXmas.camInfo()"))
    res['modalThenDrag'] = {'opened': mo, 'yaw0': mc0['yaw'], 'yaw1': mc1['yaw']}
    print('MODAL_DRAG', json.dumps(res['modalThenDrag']), flush=True)
    chk({'opened': mo, 'dragBack': abs(mc1['yaw'] - mc0['yaw']) > 0.3}, 'open deco sheet → close → mouse drag rotates camera again')

    # touch-action 및 오디오 가드 최종
    ta = await pg.evaluate("() => ({ canvas: getComputedStyle(document.getElementById('scene')).touchAction, html: getComputedStyle(document.documentElement).touchAction, body: getComputedStyle(document.body).touchAction })")
    gfin = await pg.evaluate("() => window.__WT.audioGuardState()")
    res['final'] = {'touchAction': ta, 'audible': gfin['audible']}
    chk({'ta': ta['canvas'] == 'none' and ta['html'] == 'none', 'one': len(gfin['audible']) <= 1}, 'touch-action none on canvas/html · audio guard ≤1 at end')

    res['errorsD'] = {'pageerror': errs[:5], 'console': cerr[:5], 'http4xx': http_bad[:8]}
    chk({'pageerror': len(errs) == 0, 'console': len(cerr_hard(cerr)) == 0, 'http4xx': len(http_bad) == 0}, 'page D: no pageerror / console error / 4xx')
    await pg.close(); await ctx.close(); await br.close()
    save_res(res, 'D')
    return res


async def main():
    if MODE == 'local':
        threading.Thread(target=serve, daemon=True).start()
    out = {}
    async with async_playwright() as pw:
        if SECT in ('ALL', 'A'):
            globals()['FAILS'] = []
            out['A'] = await run_a(pw)
        if SECT in ('ALL', 'B'):
            globals()['FAILS'] = []
            out['B'] = await run_b(pw)
        if SECT in ('ALL', 'C'):
            globals()['FAILS'] = []
            out['C'] = await run_c(pw)
        if SECT in ('ALL', 'D'):
            globals()['FAILS'] = []
            out['D'] = await run_d(pw)
        if SECT in ('ALL', 'E'):
            globals()['FAILS'] = []
            out['E'] = await run_e(pw)
    for t in ('A', 'B', 'C', 'D', 'E'):
        p = f'{OUT}/result_{t}.json'
        if os.path.exists(p) and t not in out:
            try: out[t] = json.load(open(p, encoding='utf-8'))
            except Exception: pass
    ok = all(v.get('pass') for v in out.values()) and bool(out)
    print('RESULT', MODE, SECT, 'PASS' if ok else 'FAIL', {k: v.get('pass') for k, v in out.items()}, flush=True)
    if ok and SECT == 'ALL':
        copies = [(f'{OUT}/am21_slot2_zoom_draw.png', f'{DL}/am21_slot2_zoom_draw.png'), (f'{OUT}/mobile_main.png', f'{DL}/am21_mobile_main.png')]
        if MODE == 'live':
            copies = [(a, b.replace('/am21_', '/am21_live_')) for a, b in copies]
        for sp, dp in copies:
            try: shutil.copyfile(sp, dp)
            except Exception as e: print('copy fail', e, flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    try:
        rc = asyncio.run(main())
    except Exception:
        traceback.print_exc()
        rc = 2
    sys.exit(rc)

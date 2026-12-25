"""am22 QA — 🤖 눈싸움 봇 · 눈오리 봇 밸런스 패치 검증

usage: python3 test/am22/qa_am22.py [local|live] [ver] [S|A|B|C|R|D|E|F|all]
  S = 정적 검사 (버전 쿼리 am22 · SF_BOT/DK_BOT · 옛 봇 tick 제거 · world.js 가드)
  A = 눈싸움 봇전 30초 시뮬 — '보통' 유저(560ms 간격 · 반응지연 0.22s · 부분 예측 0.30 · 조준 흔들림 ±0.28m)
  B = 눈싸움 봇전 30초 시뮬 — '잘하는' 유저(370ms 간격 · 지연 0.08s · 예측 0.85 · 흔들림 ±0.08m)
  C = 눈싸움 봇전 30초 시뮬 — '초보' 유저(760ms 간격 · 지연 0.30s · 예측 없음 · 흔들림 ±0.40m)
  R = 눈싸움 봇전 실시간 30초 (벽시계) — UI 경로 시작 · 봇 투척/이동/종료/기록 저장 확인
  D = PvP(실제 유저 1:1) 회귀 — 봇 AI 가 끼어들지 않음(눈사람 비활성 · 봇 점수 없음)
  E = 눈오리 봇전 28초 시뮬 — 보통 탭 속도(1.8회/s, 빈 눈밭 노림)
  F = 눈오리 봇전 28초 시뮬 — 빠른 탭 속도(3.6회/s, 빈 눈밭 노림)

시뮬은 __WT.debugStep(고정 dt=1/60) 로 게임 로직만 30초(1800프레임) 돌린다 — 헤드리스 소프트웨어 GL 의
프레임 저하(3~6fps → 게임 시간이 0.3배로 흐름)에 영향받지 않는 밸런스 측정용. 실시간 경로(R)는 따로 실측한다.
"""
import os, sys, json, asyncio, threading, http.server, functools, shutil, traceback
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8394
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261225am22'
SECT = (sys.argv[3] if len(sys.argv) > 3 else 'all').upper()
OUT = f'{ROOT}/test/am22/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
CFG = [{"nickname": "concert_2026", "species": "on"}, {"nickname": "birthday_2026", "species": "on"}, {"nickname": "edit_public_2026", "species": "on"},
       {"nickname": "popcorn_2026", "species": "off"}, {"nickname": "group_dance_2026", "species": "off"}, {"nickname": "anon_ball_2026", "species": "off"}]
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


async def prep_page(ctx, nick='QA점검용'):
    pg = await ctx.new_page()
    errs, cerr, http_bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: cerr.append(m.text[:110] + ' @' + str((m.location or {}).get('url', ''))[-32:] + ':' + str((m.location or {}).get('lineNumber'))) if m.type == 'error' else None)
    pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:110]}') if r.status >= 400 else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            body = ''
            try: body = (request.post_data or '')[:500]
            except Exception: pass
            STATE['writes'].append({'method': mt, 'url': u.split('/rest/v1/')[-1][:120], 'body': body})
            await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
        elif 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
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


def cerr_hard(cerr):
    if MODE != 'local': return list(cerr)
    return [c for c in cerr if ('winter-tv-media' not in c and 'THREE.WebGLProgram: Shader Error' not in c and 'VALIDATE_STATUS false' not in c)]


# ============================================================================ SECTION S — 정적 검사
async def run_s(pw):
    res = {}
    src = open(f'{ROOT}/main.js', encoding='utf-8').read(); idx_html = open(f'{ROOT}/index.html', encoding='utf-8').read()
    wsrc = open(f'{ROOT}/world.js', encoding='utf-8').read()
    st = {
        'ver_main': 'main.js?v=20261225am22' in idx_html,
        'ver_world': "'./world.js?v=20261225am22'" in src,
        'sf_bot_const': 'const SF_BOT = {' in src and 'function sfBotUpdate(dt)' in src and 'function sfBotThrow(b)' in src,
        'dk_bot_const': 'const DK_BOT = {' in src and 'function dkBotUpdate(dt)' in src,
        'old_sf_tick_gone': 'sf.botTick > 5.2' not in src and 'Math.random() < 0.55) { sf.oppScore' not in src,
        'old_dk_tick_gone': 'dk.botTick > 1.35' not in src and 'Math.random() < 0.35 && world.gameDucks' not in src,
        'loop_calls': "if (sf.oppId === '__bot__') sfBotUpdate(dt);" in src and 'dkBotUpdate(dt);' in src,
        'bot_only_in_duel': "if (oppId === '__bot__') sfBotStart();" in src,
        'world_guard': 'if (!b.aiOn) {' in wsrc and 'matchId, createdAt: Date.now() }' in wsrc,
        'fromBot_flag': 'fromBot: !!p.bot' in src and "b.fromBot && sf.active && sf.oppId === '__bot__'" in src,
        'iframe': 'bot.invulnT = SF_BOT.IFRAME' in src,
        'hooks': 'sfBotState:' in src and 'dkState:' in src and 'botEndNow:' in src,
        'ui_start_outdoor': "sfStartBtn.addEventListener('click', () => startDuel('__bot__', '눈사람 봇', true, Date.now() + 30000, 'outdoor'))" in src,
        'am21_keep': "window.addEventListener('pointerup', endPointer)" in src and 'function hudDragDown' in src,
    }
    res['static'] = st
    print('STATIC', json.dumps(st, ensure_ascii=False), flush=True)
    chk(st, 'static: am22 버전 쿼리 · SF_BOT/DK_BOT · 옛 봇 tick 제거 · 봇전 전용 · world.js 가드 · QA 훅')
    save_res(res, 'S')
    return res


DRAG_JS = """([x0, y0, x1, y1]) => {
  const cv = document.getElementById('scene');
  cv.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, clientX: x0, clientY: y0, button: 0, buttons: 1, pointerId: 91, pointerType: 'mouse', isPrimary: true }));
  for (let k = 1; k <= 8; k++) cv.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, cancelable: true, clientX: x0 + (x1 - x0) * k / 8, clientY: y0 + (y1 - y0) * k / 8, button: 0, buttons: 1, pointerId: 91, pointerType: 'mouse', isPrimary: true }));
  cv.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, cancelable: true, clientX: x1, clientY: y1, button: 0, buttons: 0, pointerId: 91, pointerType: 'mouse', isPrimary: true }));
  window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, cancelable: true, clientX: x1, clientY: y1, button: 0, buttons: 0, pointerId: 91, pointerType: 'mouse', isPrimary: true }));
  return true;
}"""


async def aim_view(pg, target_yaw, max_iter=5):
    """카메라 view.yaw 를 target_yaw 로 (드래그: 오른쪽 = yaw 감소)."""
    import math
    for _ in range(max_iter):
        ci = await pg.evaluate("() => window.__wcXmas.camInfo()")
        d = math.atan2(math.sin(target_yaw - ci['yaw']), math.cos(target_yaw - ci['yaw']))
        if abs(d) < 0.12: return ci
        dx = max(-300, min(300, -d * (110 / 0.68)))
        await pg.evaluate(DRAG_JS, [560, 300, 560 + dx, 300])
        await pg.wait_for_timeout(320)
    return await pg.evaluate("() => window.__wcXmas.camInfo()")


# ============================================================================ 눈싸움 봇전 시뮬레이터 (debugStep 고정 dt)
SF_SIM_JS = """(o) => {
  const WT = window.__WT;
  const p = WT.coverApi().player;
  const dt = 1 / 60;
  const st = { profile: o.profile, t: 0, throws: 0, samples: [], minX: 1e9, maxX: -1e9, minZ: 1e9, maxZ: -1e9,
               invulnFrames: 0, ballMax: 0 };
  let nextThrow = 0.35, frame = 0, sec = 0;
  const hist = [];                       // 봇 위치 히스토리 — 사람의 눈·손 반응 지연(lag)을 모델링
  const lagF = Math.max(0, Math.round((o.lag || 0) * 60));
  while (st.t < o.dur) {
    WT.debugStep(1, dt);
    st.t += dt; frame++;
    const s = WT.sfBotState();
    if (!s.active) break;
    hist.push(s.bots.map((b) => ({ x: b.x, z: b.z })));
    for (const b of s.bots) {
      st.minX = Math.min(st.minX, b.x); st.maxX = Math.max(st.maxX, b.x);
      st.minZ = Math.min(st.minZ, b.z); st.maxZ = Math.max(st.maxZ, b.z);
      if (b.invuln > 0) st.invulnFrames++;
    }
    st.ballMax = Math.max(st.ballMax, s.botBalls);
    if (st.t >= nextThrow) {
      nextThrow += o.period;
      let bi = 0, best = 1e9;
      s.bots.forEach((b, i) => { const d = Math.hypot(b.x - p.pos.x, b.z - p.pos.z); if (d < best) { best = d; bi = i; } });
      const cur = s.bots[bi];
      const old = hist[Math.max(0, hist.length - 1 - lagF)][bi];
      const old2 = hist[Math.max(0, hist.length - 2 - lagF)][bi];
      const v = { x: (old.x - old2.x) / dt, z: (old.z - old2.z) / dt };
      const tf = Math.hypot(cur.x - p.pos.x, cur.z - p.pos.z) / 17.5;
      let ax = old.x + v.x * ((o.lag || 0) + tf) * o.leadK, az = old.z + v.z * ((o.lag || 0) + tf) * o.leadK;
      const h = Math.hypot(ax - p.pos.x, az - p.pos.z) || 1;
      const j = (Math.random() * 2 - 1) * o.jitter;
      const dx = ax - p.pos.x, dz = az - p.pos.z;
      ax += (-dz / h) * j; az += (dx / h) * j;
      p.yaw = Math.atan2(ax - p.pos.x, az - p.pos.z);
      p.targetYaw = p.yaw;
      WT.throwSnowball();
      st.throws++;
    }
    if (Math.floor(st.t) > sec) { sec = Math.floor(st.t); st.samples.push({ t: sec, my: s.my, opp: s.opp, shot: s.shot, hit: s.hit, myHits: s.myHits }); }
  }
  st.final = WT.sfBotState();
  return st;
}"""


async def sf_sim(pw, profile, period, jitter, leadK, lag, tag, lo_my, hi_my, lo_opp, hi_opp, png=None, reps=3):
    res = {}
    br = await pw.chromium.launch(args=BR_ARGS)
    ctx = await br.new_context(viewport={'width': 1100, 'height': 720}, device_scale_factor=1)
    pg, errs, cerr, http_bad = await prep_page(ctx, 'QA점검용')
    STATE['writes'].clear()
    runs = []
    for rep in range(reps):
        # 트로피 시트 → ❄️ 1:1 눈싸움 → 🤖 눈사람 봇과 30초 연습  (UI 경로 그대로)
        if await pg.evaluate("() => document.getElementById('sf-hud').classList.contains('on')"):
            await pg.evaluate("() => window.__WT.botEndNow()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.openSfSheet()")
        await pg.wait_for_timeout(450)
        await pg.evaluate("() => document.getElementById('mg-tab-sf').click()")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => document.getElementById('sf-start-btn').click()")
        await pg.wait_for_timeout(600)
        s0 = await pg.evaluate("() => window.__WT.sfBotState()")
        pl = await pg.evaluate("() => { const p = window.__WT.coverApi().player; return { x: +p.pos.x.toFixed(2), z: +p.pos.z.toFixed(2) }; }")
        sim = await pg.evaluate(SF_SIM_JS, {'profile': profile, 'period': period, 'jitter': jitter, 'leadK': leadK, 'lag': lag, 'dur': 30.0})
        hud = await pg.evaluate("() => ({ cls: document.getElementById('sf-hud').className, score: document.getElementById('sf-score').textContent, timer: document.getElementById('sf-timer').textContent })")
        arena_mid = await pg.evaluate("() => window.__WT.sfBotState().arenaShown")
        if png and rep == 0:
            await aim_view(pg, 1.5708)          # 카메라를 대회장 쪽(-x)으로
            await pg.evaluate("() => { const WT = window.__WT; for (let i = 0; i < 30; i++) WT.debugStep(1, 1/60); }")
            await pg.wait_for_timeout(500)
            await shot(pg, png)
        await pg.evaluate("() => window.__WT.botEndNow()")
        for _ in range(40):
            await pg.wait_for_timeout(250)
            e = await pg.evaluate("() => window.__WT.sfBotState()")
            if not e['active']: break
        await pg.wait_for_timeout(500)
        e = await pg.evaluate("() => window.__WT.sfBotState()")
        hud_after = await pg.evaluate("() => ({ cls: document.getElementById('sf-hud').className, banner: (() => { const b = document.getElementById('dk-rule-banner'); return b ? b.style.display + '|' + document.getElementById('dk-rule-team').textContent.slice(0, 80) : null; })() })")
        runs.append({'start': {'active': s0['active'], 'oppId': s0['oppId'], 'player': pl, 'bots_on': [b['on'] for b in s0['bots']]},
                     'final': {'my': e['my'], 'opp': e['opp'], 'shot': e['shot'], 'hit': e['hit'], 'myHits': e['myHits']},
                     'throws': sim['throws'], 'botMove': round(max(sim['maxX'] - sim['minX'], sim['maxZ'] - sim['minZ']), 2),
                     'ballMax': sim['ballMax'], 'invulnFrames': sim['invulnFrames'], 'hud': hud, 'hudAfter': hud_after,
                     'arenaMid': arena_mid, 'arenaAfter': e.get('arenaShown'),
                     'activeAfter': e['active'], 'botsAfter': [b['on'] for b in e['bots']], 'botPosAfter': [(b['x'], b['z']) for b in e['bots']]})
    n = len(runs)
    mean = lambda k: round(sum(r['final'][k] for r in runs) / n, 1)
    rec = {'profile': profile, 'means': {'my': mean('my'), 'opp': mean('opp'), 'shot': mean('shot'), 'hit': mean('hit'), 'myHits': mean('myHits')},
           'runs': runs, 'timeline': sim['samples']}
    print('SF_SIM_' + tag, json.dumps({'means': rec['means'], 'runs': [r['final'] for r in runs], 'botMove': [r['botMove'] for r in runs], 'hud': runs[0]['hud']['score'], 'arenaMid': [r['arenaMid'] for r in runs]}, ensure_ascii=False), flush=True)
    res['duel'] = rec
    res['writes'] = STATE['writes'][-4:]
    rec_ok = any('score_a' in w['body'] and '999' in w['body'] and 'slot_index' in w['body'] for w in STATE['writes'])
    r0 = runs[0]
    chk({'started': all(r['start']['active'] and r['start']['oppId'] == '__bot__' and all(r['start']['bots_on']) for r in runs),
         'atArena': all(abs(r['start']['player']['x'] - 2.2) < 0.6 and abs(r['start']['player']['z'] + 32) < 0.6 for r in runs),
         'botThrew': rec['means']['shot'] >= 20, 'botScored': rec['means']['hit'] >= 6 and all(r['final']['opp'] == r['final']['hit'] for r in runs),
         'playerScored(mean)': lo_my <= rec['means']['my'] <= hi_my, 'oppInBand(mean)': lo_opp <= rec['means']['opp'] <= hi_opp,
         'botMoved': all(r['botMove'] >= 2.0 for r in runs), 'botBallSeen': all(r['ballMax'] >= 1 for r in runs), 'iframeSeen': all(r['invulnFrames'] > 0 for r in runs),
         'hudOn': all('on' in (r['hud']['cls'] or '') and '눈사람 봇' in (r['hud']['score'] or '') for r in runs),
         'arenaShownInDuel': all(r['arenaMid'] is True for r in runs), 'arenaHiddenAfter': all(r['arenaAfter'] is False for r in runs),
         'finished': all(r['activeAfter'] is False and not any(r['botsAfter']) for r in runs),
         'botsBack': all(abs(r['botPosAfter'][0][0] + 5.2) < 0.2 and abs(r['botPosAfter'][1][0] + 4.6) < 0.2 for r in runs),
         'hudOff': all('on' not in (r['hudAfter']['cls'] or '') for r in runs), 'recordSaved': rec_ok},
        f'snowfight bot duel [{profile}] {reps}판 평균: 나 {rec["means"]["my"]} : {rec["means"]["opp"]} 봇 (봇 투척 {rec["means"]["shot"]}·명중 {rec["means"]["hit"]}, 내 명중 {rec["means"]["myHits"]})')
    res['errors'] = {'pageerror': errs[:5], 'console': cerr_hard(cerr)[:5], 'http4xx': http_bad[:8]}
    chk({'pageerror': len(errs) == 0, 'console': len(cerr_hard(cerr)) == 0, 'http4xx': len(http_bad) == 0}, f'[{profile}] no pageerror / console error / 4xx')
    await pg.close(); await ctx.close(); await br.close()
    save_res(res, tag)
    return res


async def run_a(pw):
    return await sf_sim(pw, 'average', 0.56, 0.28, 0.30, 0.22, 'A', 10, 19, 10, 16, png=f'{OUT}/am22_sf_avg.png')


async def run_b(pw):
    return await sf_sim(pw, 'skilled', 0.37, 0.08, 0.85, 0.08, 'B', 14, 26, 10, 16)


async def run_c(pw):
    return await sf_sim(pw, 'casual', 0.76, 0.40, 0.0, 0.30, 'C', 6, 16, 10, 16)


# ============================================================================ SECTION R — 실시간 30초 (벽시계)
async def run_r(pw):
    res = {}
    br = await pw.chromium.launch(args=BR_ARGS)
    ctx = await br.new_context(viewport={'width': 1100, 'height': 720}, device_scale_factor=1)
    pg, errs, cerr, http_bad = await prep_page(ctx, 'QA점검용')
    STATE['writes'].clear()
    await pg.evaluate("() => window.__WT.openSfSheet()")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => document.getElementById('mg-tab-sf').click()")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => document.getElementById('sf-start-btn').click()")
    await pg.wait_for_timeout(500)
    s0 = await pg.evaluate("() => window.__WT.sfBotState()")
    # 실시간으로 몇 발 던져 본다(봇 쪽 조준)
    for i in range(5):
        await pg.evaluate("""() => { const WT = window.__WT; const p = WT.coverApi().player; const s = WT.sfBotState();
            let bi = 0, best = 1e9; s.bots.forEach((b, i) => { const d = Math.hypot(b.x - p.pos.x, b.z - p.pos.z); if (d < best) { best = d; bi = i; } });
            const b = s.bots[bi]; p.yaw = Math.atan2(b.x - p.pos.x, b.z - p.pos.z); WT.throwSnowball(); }""")
        await pg.wait_for_timeout(1600)
    peak = {'ball': 0, 'move': None, 'maxShot': 0, 'hud': None}
    t0 = asyncio.get_event_loop().time()
    poslog = []
    while True:
        s = await pg.evaluate("() => window.__WT.sfBotState()")
        if not s['active']: break
        peak['ball'] = max(peak['ball'], s['botBalls']); peak['maxShot'] = max(peak['maxShot'], s['shot'])
        poslog.append([b['x'] for b in s['bots']] + [b['z'] for b in s['bots']])
        if peak['hud'] is None: peak['hud'] = await pg.evaluate("() => document.getElementById('sf-score').textContent + ' / ' + document.getElementById('sf-timer').textContent")
        if asyncio.get_event_loop().time() - t0 > 45: break
        await pg.wait_for_timeout(500)
    wall = round(asyncio.get_event_loop().time() - t0, 1)
    await pg.wait_for_timeout(800)
    e = await pg.evaluate("() => window.__WT.sfBotState()")
    xs = [p[0] for p in poslog] + [p[1] for p in poslog]; zs = [p[2] for p in poslog] + [p[3] for p in poslog]
    rec = {'start': {'active': s0['active'], 'oppId': s0['oppId'], 'bots_on': [b['on'] for b in s0['bots']]},
           'wallAfterFirstSample': wall, 'peak': peak, 'end': {'active': e['active'], 'my': e['my'], 'opp': e['opp'], 'shot': e['shot'], 'hit': e['hit'], 'myHits': e['myHits']},
           'moveRange': round(max(max(xs) - min(xs), max(zs) - min(zs)), 2) if xs else 0, 'botsAfter': [b['on'] for b in e['bots']]}
    print('REALTIME', json.dumps(rec, ensure_ascii=False), flush=True)
    res['realtime'] = rec
    chk({'started': rec['start']['active'] and rec['start']['oppId'] == '__bot__',
         'botThrew': peak['maxShot'] >= 1, 'ballSeen': peak['ball'] >= 1, 'botMoved': rec['moveRange'] >= 0.3,
         'ended': rec['end']['active'] is False and not any(rec['botsAfter']) and wall < 40,
         'scoreConsistent': rec['end']['opp'] == rec['end']['hit']},
        f'realtime 30s (headless ~3-6fps → 게임시간 감속): 봇 투척 {rec["end"]["shot"]}·명중 {rec["end"]["hit"]} · 내 명중 {rec["end"]["myHits"]} · 봇 이동 {rec["moveRange"]}m · 종료 {wall}s')
    res['errors'] = {'pageerror': errs[:5], 'console': cerr_hard(cerr)[:5], 'http4xx': http_bad[:8]}
    chk({'pageerror': len(errs) == 0, 'console': len(cerr_hard(cerr)) == 0, 'http4xx': len(http_bad) == 0}, 'page R: no pageerror / console error / 4xx')
    await pg.close(); await ctx.close(); await br.close()
    save_res(res, 'R')
    return res


# ============================================================================ SECTION D — PvP 회귀
async def run_d(pw):
    res = {}
    br = await pw.chromium.launch(args=BR_ARGS)
    ctx = await br.new_context(viewport={'width': 1100, 'height': 720}, device_scale_factor=1)
    pg, errs, cerr, http_bad = await prep_page(ctx, 'QA점검용')
    myid = await pg.evaluate("() => window.__WT.myId")
    await pg.evaluate("([id]) => window.__WT.feedRt('sf_req', { toId: id, fromId: 'peerQA', fromNick: 'QA친구', arenaMode: 'outdoor' })", [myid])
    await pg.wait_for_timeout(600)
    vis = await pg.evaluate("() => document.getElementById('sf-invite').classList.contains('on')")
    await pg.evaluate("() => document.getElementById('sf-inv-ok').click()")
    await pg.wait_for_timeout(800)
    s0 = await pg.evaluate("() => window.__WT.sfBotState()")
    # 봇 쪽으로 눈덩이를 몇 발 던져 본다(맞아도 PvP 점수가 되면 안 된다)
    for _ in range(3):
        await pg.evaluate("""() => { const WT = window.__WT; const p = WT.coverApi().player; const s = WT.sfBotState();
            const b = s.bots[0]; p.yaw = Math.atan2(b.x - p.pos.x, b.z - p.pos.z); WT.throwSnowball(); }""")
        await pg.wait_for_timeout(900)
    s1 = await pg.evaluate("() => window.__WT.sfBotState()")
    await pg.evaluate("() => window.__WT.botEndNow()")
    for _ in range(30):
        await pg.wait_for_timeout(250)
        s2 = await pg.evaluate("() => window.__WT.sfBotState()")
        if not s2['active']: break
    res['pvp'] = {'inviteShown': vis, 'start': s0, 'after': s1, 'end': s2}
    print('PVP', json.dumps({'inviteShown': vis, 'oppId': s0['oppId'], 'start': {'my': s0['my'], 'opp': s0['opp']}, 'after': {'my': s1['my'], 'opp': s1['opp']}, 'end': {'active': s2['active'], 'my': s2['my'], 'opp': s2['opp'], 'shots': s2['shot'], 'myHits': s2['myHits']}}, ensure_ascii=False), flush=True)
    chk({'invite': vis, 'isPvp': s0['oppId'] == 'peerQA' and s0['active'],
         'noBotAi': not any(b['on'] for b in s0['bots']) and not any(b['on'] for b in s1['bots']),
         'noBotThrows': s0['shot'] == 0 and s1['shot'] == 0,
         'noBotScore': s0['opp'] == 0 and s1['opp'] == 0 and s2['opp'] == 0,
         'noPvpScoreFromBot': s1['my'] == 0,
         'ended': s2['active'] is False},
        'PvP 1:1: 봇 AI가 끼어들지 않음(눈사람 비활성·봇 투척 0·봇 점수 0) · 정상 종료')
    res['errors'] = {'pageerror': errs[:5], 'console': cerr_hard(cerr)[:5], 'http4xx': http_bad[:8]}
    chk({'pageerror': len(errs) == 0, 'console': len(cerr_hard(cerr)) == 0, 'http4xx': len(http_bad) == 0}, 'page D: no pageerror / console error / 4xx')
    await pg.close(); await ctx.close(); await br.close()
    save_res(res, 'D')
    return res


# ============================================================================ 눈오리 봇전 시뮬레이터
DK_SIM_JS = """(o) => {
  const WT = window.__WT;
  const world = WT.coverApi().world;
  const d = WT.dkState();
  const dt = 1 / 60;
  const st = { rate: o.rate, t: 0, taps: 0, placed: 0, pops: 0, wasted: 0, samples: [] };
  let nextTap = 0.2, sec = -1;
  const base = world.duckArenaPos || { x: 34, z: 24 };
  while (st.t < o.dur) {
    WT.debugStep(1, dt);
    st.t += dt;
    const s = WT.dkState();
    if (!s.active) break;
    if (st.t >= nextTap) {
      nextTap += (1 / o.rate) * (0.75 + Math.random() * 0.5);
      st.taps++;
      let done = false;
      for (let k = 0; k < 6 && !done; k++) {          // 사람처럼 빈 눈밭을 노린다
        const ang = Math.random() * Math.PI * 2, rr = Math.sqrt(Math.random()) * 6.5;
        const x = base.x + Math.cos(ang) * rr, z = base.z + Math.sin(ang) * rr;
        const near = world.gameDucks.find((g) => Math.hypot(g.x - x, g.z - z) < 0.5);
        if (!near) { WT.dkPlaceAt(x, z); st.placed++; done = true; }
        else if (k === 5) { if (near.team !== s.myTeam) { world.removeGameDuck(near.id); st.pops++; } else st.wasted++; done = true; }
      }
    }
    if (Math.floor(st.t) > sec) {
      sec = Math.floor(st.t);
      const c = WT.dkState();
      st.samples.push({ t: sec, pink: c.counts.pink, sky: c.counts.sky, spawns: c.spawns, kills: c.kills });
    }
  }
  st.final = WT.dkState();
  return st;
}"""


async def dk_sim(pw, tap_rate, tag, lo_my, hi_my, lo_opp, hi_opp, png=None):
    res = {}
    br = await pw.chromium.launch(args=BR_ARGS)
    ctx = await br.new_context(viewport={'width': 1100, 'height': 720}, device_scale_factor=1)
    pg, errs, cerr, http_bad = await prep_page(ctx, 'QA점검용')
    STATE['writes'].clear()
    await pg.evaluate("() => window.__WT.teleport(0, 12)")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__WT.openSfSheet()")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => document.getElementById('mg-tab-dk').click()")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => document.getElementById('dk-bot-btn').click()")
    await pg.wait_for_timeout(600)
    d0 = await pg.evaluate("() => window.__WT.dkState()")
    pl = await pg.evaluate("() => { const p = window.__WT.coverApi().player; return { x: +p.pos.x.toFixed(2), z: +p.pos.z.toFixed(2) }; }")
    # 준비!(2초) 가 지나길 기다림 (Date.now 기준)
    for _ in range(40):
        d = await pg.evaluate("() => window.__WT.dkState()")
        if d['prepMs'] <= 0: break
        await pg.wait_for_timeout(200)
    sim = await pg.evaluate(DK_SIM_JS, {'rate': tap_rate, 'dur': 28.0})
    f = sim['final']
    count = f['counts']
    myn = count['pink'] if d0['myTeam'] == 'pink' else count['sky']
    opp = count['sky'] if d0['myTeam'] == 'pink' else count['pink']
    hud = await pg.evaluate("() => document.getElementById('sf-score').textContent + ' | ' + document.getElementById('sf-timer').textContent")
    if png: await shot(pg, png)
    await pg.evaluate("() => window.__WT.botEndNow()")
    for _ in range(40):
        await pg.wait_for_timeout(250)
        e = await pg.evaluate("() => window.__WT.dkState()")
        if not e['active']: break
    await pg.wait_for_timeout(600)
    e2 = await pg.evaluate("() => window.__WT.dkState()")
    rec = {'tapRate': tap_rate, 'player': pl, 'start': {'active': d0['active'], 'isBot': d0['isBot'], 'mode': d0['mode'], 'myTeam': d0['myTeam']},
           'taps': sim['taps'], 'placed': sim['placed'], 'pops': sim['pops'], 'wasted': sim['wasted'],
           'final': {'my': myn, 'opp': opp, 'spawns': f['spawns'], 'kills': f['kills'], 'ducks': f['ducks']},
           'after': {'active': e2['active'], 'ducks': e2['ducks'], 'spawns': e2['spawns'], 'kills': e2['kills']},
           'hud': hud, 'timeline': sim['samples']}
    print('DK_SIM_' + tag, json.dumps({k: rec[k] for k in ('taps', 'placed', 'pops', 'wasted', 'final', 'after', 'hud')}, ensure_ascii=False), flush=True)
    res['duel'] = rec
    res['writes'] = STATE['writes'][-3:]
    rec_ok = any('998' in w['body'] and 'score_a' in w['body'] and 'slot_index' in w['body'] for w in STATE['writes'])
    chk({'atArena': abs(rec['player']['x'] - 34) < 3.5 and abs(rec['player']['z'] - 24) < 3.5, 'isBot': rec['start']['isBot'],
         'botSpawns': f['spawns'] >= 20, 'botKills': f['kills'] >= 8,
         'myInBand': lo_my <= myn <= hi_my, 'oppInBand': lo_opp <= opp <= hi_opp,
         'taut': abs(myn - opp) <= max(12, 0.4 * max(myn, opp)),
         'finished': rec['after']['active'] is False, 'cleared': rec['after']['ducks'] == 0, 'recordSaved': rec_ok},
        f'duck war bot [{tap_rate} taps/s]: 나 {myn} : {opp} 봇 (봇 생성 {f["spawns"]}·제거 {f["kills"]}, 내 탭 {sim["taps"]}) · 종료 후 정리')
    res['errors'] = {'pageerror': errs[:5], 'console': cerr_hard(cerr)[:5], 'http4xx': http_bad[:8]}
    chk({'pageerror': len(errs) == 0, 'console': len(cerr_hard(cerr)) == 0, 'http4xx': len(http_bad) == 0}, f'DK[{tap_rate}] no pageerror / console error / 4xx')
    await pg.close(); await ctx.close(); await br.close()
    save_res(res, tag)
    return res


async def run_e(pw):
    return await dk_sim(pw, 1.8, 'E', 18, 55, 18, 55, png=f'{OUT}/am22_duck_bot.png')


async def run_f(pw):
    return await dk_sim(pw, 3.6, 'F', 40, 115, 25, 70)


async def main():
    if MODE == 'local':
        threading.Thread(target=serve, daemon=True).start()
    out = {}
    async with async_playwright() as pw:
        for sec in ('S', 'A', 'B', 'C', 'R', 'D', 'E', 'F'):
            if SECT in ('ALL', sec):
                globals()['FAILS'] = []
                fn = {'S': run_s, 'A': run_a, 'B': run_b, 'C': run_c, 'R': run_r, 'D': run_d, 'E': run_e, 'F': run_f}[sec]
                out[sec] = await fn(pw)
    for t in ('S', 'A', 'B', 'C', 'R', 'D', 'E', 'F'):
        p = f'{OUT}/result_{t}.json'
        if os.path.exists(p) and t not in out:
            try: out[t] = json.load(open(p, encoding='utf-8'))
            except Exception: pass
    ok = all(v.get('pass') for v in out.values()) and bool(out)
    print('RESULT', MODE, SECT, 'PASS' if ok else 'FAIL', {k: v.get('pass') for k, v in out.items()}, flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    try:
        rc = asyncio.run(main())
    except Exception:
        traceback.print_exc()
        rc = 2
    sys.exit(rc)

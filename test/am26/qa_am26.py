"""am26 QA — 🛷 썰매 하차 시 한음이(장한음 NPC) 사라짐 수정

usage: python3 test/am26/qa_am26.py [local|live] [ver] [mobile|desktop|all]
  - 루돌프 썰매(중간 비행 하차 · 지상 하차) / 언덕 썰매(하차) 둘 다 검증
  - 하차 직후 +1s +3s +5s: 한음이 visible === true · 지면 좌표 · 화면 좌표
  - 하차 뒤 '즉시 스냅(사라짐)' 없이 걸어서 UTC 순회로 합류하는지 (rejoinRide · 이동 추적 · 합류 후 UTC 일치)
  - Supabase 쓰기는 라우트로 전부 스텁(POST/PATCH/DELETE 201) → 실 DB 무변경
"""
import os, sys, json, asyncio, threading, http.server, functools, shutil
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8409
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261226am26'
SECT = (sys.argv[3] if len(sys.argv) > 3 else 'all').lower()
OUT = f'{ROOT}/test/am26/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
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
  Fake.prototype.send = function (s) { try { const o = JSON.parse(s); if (o && o.event === 'broadcast' && o.payload && o.payload.event === 'pos') return; F.sent.push(o); } catch (e) {} };
  Fake.prototype.close = function () { this.readyState = 3; if (this.onclose) { try { this.onclose({}); } catch (e) {} } };
  Fake.prototype.addEventListener = function () {}; Fake.prototype.removeEventListener = function () {};
  Fake.prototype._emit = function (m) { if (this.onmessage) { try { this.onmessage({ data: JSON.stringify(m) }); } catch (e) {} } };
  window.WebSocket = function (url, proto) {
    if (String(url).indexOf('winter-rt-relay') >= 0) return new Fake(url);
    return proto === undefined ? new Real(url) : new Real(url, proto);
  };
  window.WebSocket.CONNECTING = 0; window.WebSocket.OPEN = 1; window.WebSocket.CLOSING = 2; window.WebSocket.CLOSED = 3;
})();
"""

STATE = {'writes': []}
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
    FAILS.append((name, ok))
    return ok


async def prep(ctx, nick='승이'):
    pg = await ctx.new_page()
    errs, cerr, http_bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: cerr.append(m.text[:140]) if m.type == 'error' else None)
    pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:110]}') if r.status >= 400 else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            STATE['writes'].append({'method': mt, 'url': u.split('/rest/v1/')[-1][:120]})
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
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
    for _ in range(90):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    if await pg.is_visible('#xmas-hour-banner'):
        await pg.evaluate("() => window.__wcXmas.end('timer')"); await pg.wait_for_timeout(400)
    for _ in range(10):
        st = await pg.evaluate("() => ({ n: !!(document.getElementById('update-notice-modal') && document.getElementById('update-notice-modal').classList.contains('open')), intro: !!(window.__WT && window.__WT.state && window.__WT.state.intro), started: !!(window.__WT && window.__WT.state && window.__WT.state.started) })")
        if st['n']:
            await pg.evaluate("() => document.getElementById('un-ok').click()"); await pg.wait_for_timeout(350); continue
        if st['intro'] or not st['started']:
            await pg.evaluate("() => { if (window.__wcEnter) window.__wcEnter(); }"); await pg.wait_for_timeout(700); continue
        break
    await pg.wait_for_timeout(1200)
    return pg, errs, cerr, http_bad


async def shot(pg, path):
    for _ in range(4):
        try:
            await pg.screenshot(path=path, timeout=60000); return True
        except Exception as e:
            print('shot retry', str(e)[:80], flush=True); await pg.wait_for_timeout(1200)
    return False


def static_checks():
    idx = open(f'{ROOT}/index.html').read(); mj = open(f'{ROOT}/main.js').read()
    a = mj.index('function npcSyncTick'); b = mj.index('\nfunction ', a + 10)
    sync = mj[a:b]
    c = mj.index('function updateNpc'); d2 = mj.index('\nfunction npcUpdateDuckProp', c)
    upd = mj[c:d2]
    chk({'index main.js?v=am26': 'main.js?v=20261226am26' in idx, 'main world.js?v=am26': "world.js?v=20261226am26" in mj,
         'no am25 version left': '20261225am25' not in idx and '20261225am25' not in mj,
         'am25 kakao inapp kept': 'inapp-kakao' in idx and 'inapp-kakao' in mj and 'watchOverlaySheets' in mj and 'sheet-open' in idx,
         'am24 tour no hall/hop kept': "addStay('hall'" not in mj and 'addHop(' not in mj,
         'am24 tour outdoor spots kept': all(x in mj for x in ["addStay('skate'", "addStay('vote'", "addStay('cake'", "addStay('board'", "addStay('plaza'"]),
         'am24 sled return kept': 'updateSledReturns(dt);' in mj and 'sledReturns' in mj,
         'am26 rideStay → walk rejoin': "NPCT.rejoin = { t: 0, ride: true }" in sync and 'if (NPCT.rejoin.ride)' in sync,
         'am26 join target helper': 'function npcTourJoinTarget' in mj and 'npcTourJoinTarget(now)' in sync,
         'am26 no instant snap for ride rejoin': 'npcTourJoinTarget' in sync and 'npcNavPath(p.x, p.z, tg.x, tg.z)' in sync,
         'am19 short rejoin kept for other interactions': 'd > 2.6 || NPCT.rejoin.t > 1.2' in sync,
         'npcUpdate order kept': 'if (npcRideStep(dt, t)) return;' in upd and 'if (!npcSyncTick(dt, t)) npcBrainStep(dt, t);' in upd},
        'S 정적(버전·am24/am25 회귀 마커·am26 수정)')


SNAP_JS = """() => { const W = window.__WT; const n = W.npc; const r = n.root; const st = W.npcState(); const ts = W.npcTourState();
  const wp = new (r.position.constructor)(); r.getWorldPosition(wp);
  const v = W.projectPoint(wp.x, wp.y + 1.2, wp.z);
  const cur = W.npcTourAt(Date.now());
  const rs = W.rudState();
  const s0 = W.world.sleds[0];
  const gr = W.npcRideState().ground;
  return { t: performance.now(), rud: rs.active, ride: W.ride.active, riding: W.state.riding,
    npcVis: r.visible, parentIsScene: r.parent === W.scene, parentType: r.parent ? r.parent.type : null,
    scale: +r.scale.x.toFixed(3),
    pos: { x: +r.position.x.toFixed(2), y: +r.position.y.toFixed(2), z: +r.position.z.toFixed(2) },
    ground: gr, dTour: +Math.hypot(r.position.x - cur.x, r.position.z - cur.z).toFixed(2),
    kind: n.kind, mode: n.mode, speed: +(n.speed || 0).toFixed(2),
    tourSeg: ts.seg, rideStay: ts.rideStay, rejoin: ts.rejoin, rejoinRide: ts.rejoinRide, override: ts.override,
    npcRideOn: W.npcRide.on,
    screen: { x: +v.x.toFixed(3), y: +v.y.toFixed(3) },
    player: { x: +W.player.pos.x.toFixed(2), y: +W.player.pos.y.toFixed(2), z: +W.player.pos.z.toFixed(2) },
    sled0: { vis: s0.group.visible, riding: !!s0.riding },
    labelVis: n.label ? n.label.visible : null, loopErr: window.__wcLoopErr }; }"""


async def snap(pg):
    return await pg.evaluate(SNAP_JS)


async def face_npc(pg, tx=0.30, ty=0.33):
    """카메라가 한음이 쪽을 보도록 view.yaw 를 맞춘다 (스크린샷용)
       한음이가 HUD(채팅바·버튼)에 가리지 않는 화면 위치(tx,ty)에 오도록 yaw 를 조금씩 돌려 찾는다"""
    info = await pg.evaluate("""([tx, ty]) => { const W = window.__WT; const n = W.npc.root.position; const p = W.player.pos;
        const dx = n.x - p.x, dz = n.z - p.z; const dist = Math.hypot(dx, dz);
        const base = Math.atan2(-dx, -dz);
        if (dist < 6) { W.view.yaw = base; W.view.pitch = 0.22; W.view.dist = Math.max(9.5, Math.min(16, dist * 0.9 + 6)); W.snapCamera(); return { near: true, dist: +dist.toFixed(1) }; }
        const dist2 = Math.max(10.5, Math.min(24, dist * 0.8 + 4));
        let best = null;
        for (let d = -1.2; d <= 1.2; d += 0.05) {
          W.view.yaw = base + d; W.view.pitch = 0.27; W.view.dist = dist2; W.snapCamera(); W.camera.updateMatrixWorld(true);
          const v = W.projectPoint(n.x, n.y + 1.1, n.z);
          const sc = Math.hypot(v.x - tx, v.y - ty) + (v.z > 1 ? 0.5 : 0);
          if (!best || sc < best.sc) best = { sc: +sc.toFixed(3), d: +d.toFixed(2), v };
        }
        W.view.yaw = base + best.d; W.view.pitch = 0.27; W.view.dist = dist2; W.snapCamera(); W.camera.updateMatrixWorld(true);
        return { best, dist: +dist.toFixed(1) }; }""", [tx, ty])
    await pg.wait_for_timeout(1200)
    return info


async def wait_sled_free(pg, idx=0, max_ms=90000):
    t0 = asyncio.get_event_loop().time()
    while (asyncio.get_event_loop().time() - t0) * 1000 < max_ms:
        ok = await pg.evaluate("(i) => { const W = window.__WT; const s = W.world.sleds[i]; const f = W.rudFlightFor(i); return !!(s && !s.riding && !(f && f.active)); }", idx)
        if ok: return True
        await pg.wait_for_timeout(700)
    return False


async def wait_ground_mount_target(pg, max_ms=60000):
    """지상에 서 있는(날고 있지 않은) 루돌프 썰매가 1번 자리 빈 상태로 잡힐 때까지"""
    t0 = asyncio.get_event_loop().time()
    while (asyncio.get_event_loop().time() - t0) * 1000 < max_ms:
        t = await pg.evaluate("() => { const W = window.__WT; const t = W.rudMountTarget(); return t ? { flying: !!t.flying, seat: t.seat, idx: t.sled.idx } : null; }")
        if t and (not t['flying']) and t['seat'] == 1: return t
        await pg.wait_for_timeout(600)
    return None


async def track_until_joined(pg, max_polls=260, gap=500):
    """하차 직후부터 합류(rejoin=null)까지 추적 — 한 번도 사라지면 안 되고, 순간이동(큰 점프)도 없어야 한다"""
    tr = []
    for i in range(max_polls):
        s = await snap(pg)
        tr.append(s)
        if s['rideStay'] is None and s['rejoin'] is None and s['rejoinRide'] is False and s['dTour'] < 1.5 and i > 2:
            break
        await pg.wait_for_timeout(gap)
    return tr


def analyse_track(tr):
    vis_all = all(x['npcVis'] and x['parentIsScene'] for x in tr)
    walked = any(x['rejoinRide'] and x['kind'] == 'walk' for x in tr)
    jumped = 0.0
    for i in range(1, len(tr)):
        a, b = tr[i - 1], tr[i]
        dt = max(0.05, (b['t'] - a['t']) / 1000)
        d = ((b['pos']['x'] - a['pos']['x']) ** 2 + (b['pos']['z'] - a['pos']['z']) ** 2) ** 0.5
        # 걷기 속도(4.4m/s)를 크게 넘는 한 프레임 이동 = 순간이동(사라짐)
        if d / dt > 12.0 and d > 3.0: jumped = max(jumped, round(d, 2))
    sky = max(x['pos']['y'] - x['ground'] for x in tr) if tr else 99
    low = min(x['pos']['y'] - x['ground'] for x in tr) if tr else -99
    return {'n': len(tr), 'visAll': vis_all, 'walked': walked, 'maxJump': jumped, 'maxAboveGround': round(sky, 2), 'minAboveGround': round(low, 2),
            'joined': (not tr[-1]['rejoinRide']) and tr[-1]['dTour'] < 1.5, 'dTourEnd': tr[-1]['dTour'], 'dur_ms': round(tr[-1]['t'] - tr[0]['t'])}


async def hill_checks(pg, label, is_mobile, res):
    """A) 언덕 썰매 탑승 → #dismount-btn 하차: 한음이 계속 보이고 정상 좌표·순회 유지 + 썰매 복귀(am24 유지)"""
    await pg.evaluate("() => window.__WT.teleport(-21.5, 7.9)")
    await pg.wait_for_timeout(800)
    home0 = await pg.evaluate("() => { const s = window.__WT.world.sleds[0]; return { x: +s.home.x.toFixed(2), z: +s.home.z.toFixed(2) }; }")
    await pg.evaluate("() => window.__WT.startSled()")
    await pg.wait_for_timeout(1500)
    riding = await snap(pg)
    chk({'hill ride on': riding['ride'] and riding['riding'], 'npc visible while riding': riding['npcVis'] and riding['parentIsScene']},
        f'{label} 언덕 썰매 탑승 — 한음이 visible {riding["npcVis"]} · 순회 {riding["tourSeg"]}')
    await pg.evaluate("() => document.getElementById('dismount-btn').click()")
    samples = []
    for wait in (200, 800, 2000, 2000):
        await pg.wait_for_timeout(wait)
        samples.append(await snap(pg))
    res['hillAfter'] = samples
    ok_vis = all(s['npcVis'] and s['parentIsScene'] for s in samples)
    ok_ground = all(abs(s['pos']['y'] - s['ground']) < 0.6 for s in samples)
    ok_tour = all((s['override'] is False) and (s['rejoin'] is None) and (s['rejoinRide'] is False) and s['dTour'] < 12.0 for s in samples) and min(s['dTour'] for s in samples) < 1.6 and all(not s['npcRideOn'] for s in samples)
    chk({'npc visible all (0/1/3/5s)': ok_vis, 'npc on ground': ok_ground, 'npc keeps UTC tour': ok_tour,
         'hill sled dismounted': not samples[-1]['ride'] and not samples[-1]['riding'],
         'sled still visible (am24)': all(s['sled0']['vis'] for s in samples)},
        f'{label} 🛷 언덕 썰매 하차 — 한음이 visible {[s["npcVis"] for s in samples]} · y-ground {[round(s["pos"]["y"] - s["ground"], 2) for s in samples]} · dTour {[s["dTour"] for s in samples]}')
    # 스크린샷: 한음이가 광장 쪽(언덕에서 가장 가까운 ~24m)에 올 때를 기다렸다가 카메라를 한음이 쪽으로 돌려 한 화면에 담는다
    dn = None
    for _ in range(110):
        st = await pg.evaluate("() => { const W = window.__WT; const n = W.npc.root.position; const p = W.player.pos; const ts = W.npcTourState(); return { d: +Math.hypot(n.x - p.x, n.z - p.z).toFixed(1), seg: ts.seg }; }")
        dn = st['d']
        if dn < 31 and str(st['seg']).endswith(':stay'): break   # 머무는 순간(정지) — 스크린샷 사이에 걸어가 버리지 않게
        await pg.wait_for_timeout(1000)
    res['hillNpcDistAtShot'] = dn
    res['hillFace'] = await face_npc(pg)
    after = await snap(pg)
    res['hillShot'] = after
    scr_ok = 0.02 <= after['screen']['x'] <= 0.98 and 0.02 <= after['screen']['y'] <= 0.98
    chk({'npc in camera view for shot': scr_ok, 'npc still visible': after['npcVis']},
        f'{label} 언덕 썰매 하차 후 한음이 화면 좌표 {after["screen"]} · pos {after["pos"]} · dTour {after["dTour"]}')
    await shot(pg, f'{OUT}/am26_hill_dismount_haneum.png')
    # 썰매가 언덕 위 home 으로 돌아오는지 (am24 회귀)
    back = False; last = None
    for _ in range(120):
        await pg.wait_for_timeout(700)
        last = await pg.evaluate("() => { const W = window.__WT; const s = W.world.sleds[0]; return { riding: !!s.riding, vis: s.group.visible, x: +s.group.position.x.toFixed(2), z: +s.group.position.z.toFixed(2) }; }")
        if not last['riding']: break
    back = (not last['riding']) and abs(last['x'] - home0['x']) < 0.3 and abs(last['z'] - home0['z']) < 0.3 and last['vis']
    chk({'sled returns home visible': back}, f'{label} 🛷 하차한 언덕 썰매가 홈으로 복귀 (am24) {last} home {home0}')


async def rudolph_checks(pg, label, is_mobile, res):
    """B) 루돌프 썰매: 탑승(한음이 2번 자리 동승) → 하늘 비행 중 #dismount-btn 하차
          → 한음이 visible·지면 좌표 유지 → 즉시 스냅(사라짐) 없이 걸어서 UTC 순회 합류"""
    await wait_sled_free(pg, 0)
    await pg.evaluate("() => window.__WT.teleport(-21.5, 7.9)")
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__WT.mountRudolph()")
    await pg.wait_for_timeout(700)
    st0 = await snap(pg)
    chk({'rudolph mounted': st0['rud'] and st0['riding'], 'npc riding seat 2': st0['npcRideOn']},
        f'{label} 🦌 루돌프 탑승 — 한음이 동승 {st0["npcRideOn"]} (kind {st0["kind"]})')
    # 중간 비행으로 보내고 잠시 진행
    await pg.evaluate("() => { const W = window.__WT; const f = W.rudFlightFor(0); if (f && f.active) { f.t = 22; f.netT = null; } }")
    await pg.wait_for_timeout(2500)
    fly = await snap(pg)
    chk({'flying mid-air': fly['rud'] and fly['pos']['y'] > 8, 'npc riding in air': fly['npcRideOn']},
        f'{label} 🦌 비행 중 — 한음이 y {fly["pos"]["y"]} (지면 {fly["ground"]}) · {fly["kind"]}')
    # 하차 버튼(#dismount-btn) — 오른쪽 액션 열의 내리기 버튼
    await pg.evaluate("() => document.getElementById('dismount-btn').click()")
    # 클릭 직후 첫 프레임에 NPC 가 썰매 자리에서 내려온다(저프레임이라 최대 몇 초 걸릴 수 있음) — 그 순간을 0초로 잡는다
    s0 = await snap(pg)
    for _ in range(40):
        if not s0['npcRideOn']: break
        await pg.wait_for_timeout(120)
        s0 = await snap(pg)
    samples = [s0]
    for wait in (1000, 2000, 2000):
        await pg.wait_for_timeout(wait)
        samples.append(await snap(pg))
    res['rudAfter'] = samples
    ok_vis = all(s['npcVis'] and s['parentIsScene'] for s in samples)
    ok_ground = all(abs(s['pos']['y'] - s['ground']) < 0.6 for s in samples)
    ok_stayed = all(s['dTour'] > 2.0 or s['dTour'] < 1.5 for s in samples)   # 참고용
    chk({'npc visible all (0/1/3/5s)': ok_vis, 'npc on ground': ok_ground, 'npc dismounted from sled': all(not s['npcRideOn'] for s in samples),
         'player dismounted': not samples[-1]['rud'] and not samples[-1]['riding']},
        f'{label} 🦌 루돌프 하차 — 한음이 visible {[s["npcVis"] for s in samples]} · y-ground {[round(s["pos"]["y"] - s["ground"], 2) for s in samples]} · dTour {[s["dTour"] for s in samples]}')
    # 스크린샷 — 하차 직후 한음이가 내 옆에 멀쩡히 서 있는 화면 (카메라가 한음이를 향하게)
    res['rudFace'] = await face_npc(pg, 0.30, 0.40)
    shot_s = await snap(pg)
    res['rudShot'] = shot_s
    chk({'npc in camera view right after dismount': 0.02 <= shot_s['screen']['x'] <= 0.98 and 0.02 <= shot_s['screen']['y'] <= 0.98 and shot_s['npcVis']},
        f'{label} 🦌 하차 직후 한음이 화면 좌표 {shot_s["screen"]} · pos {shot_s["pos"]} · stay {shot_s["rideStay"]} · rejoinRide {shot_s["rejoinRide"]}')
    await shot(pg, f'{OUT}/am26_rudolph_dismount_haneum.png')
    # 하차 직후(3초 머묾) + 걷기 합류 추적
    tr = await track_until_joined(pg)
    an = analyse_track(tr)
    res['rudTrack'] = an
    res['rudTrackFirst'] = tr[:3]
    chk({'never invisible during rejoin': an['visAll'], 'walked back (rejoinRide walk)': an['walked'],
         'no teleport/snap (max per-step speed ok)': an['maxJump'] == 0, 'y stayed on ground': an['maxAboveGround'] < 1.2 and an['minAboveGround'] > -0.8,
         'joined UTC tour (dTour<1.5)': an['joined']},
        f'{label} 🦌 하차 뒤 합류 추적 — {an["n"]}샘플 {an["dur_ms"]}ms · walked {an["walked"]} · maxJump {an["maxJump"]}m · y-ground {an["minAboveGround"]}~{an["maxAboveGround"]} · 끝 dTour {an["dTourEnd"]}')
    # 합류 뒤에는 다른 개인 반응과 같은 UTC 일치 상태
    await pg.wait_for_timeout(1500)
    fin = await snap(pg)
    res['rudFinal'] = fin
    chk({'UTC tour synced after join': fin['dTour'] < 1.5 and fin['rejoin'] is None and fin['rejoinRide'] is False and fin['npcVis'],
         'npc not on sled': not fin['npcRideOn']},
        f'{label} 🦌 합류 후 UTC 순회 일치 — dTour {fin["dTour"]} · seg {fin["tourSeg"]} · kind {fin["kind"]}')

    # 지상 하차(탑승 직후 바로 내리기): 한음이 바로 지면에 내려와 보이는지
    # (방금 내린 썰매 0번은 아직 하늘을 계속 날므로, 지상에 주차된 다른 썰매 곁으로 가서 탄다)
    tg = None
    for (tx, tz) in [(-24.0, -3.2), (-26.0, 13.2), (-21.5, 7.9)]:
        await pg.evaluate("([x, z]) => window.__WT.teleport(x, z)", [tx, tz])
        await pg.wait_for_timeout(700)
        tg = await wait_ground_mount_target(pg, 6000)
        if tg: break
    res['groundTarget'] = tg
    if tg:
        await pg.evaluate("() => window.__WT.mountRudolph()")
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => document.getElementById('dismount-btn').click()")
        g0 = await snap(pg)
        for _ in range(30):
            if not g0['npcRideOn']: break
            await pg.wait_for_timeout(120)
            g0 = await snap(pg)
        res['groundDismount'] = g0
        chk({'ground dismount: npc visible & on ground': g0['npcVis'] and abs(g0['pos']['y'] - g0['ground']) < 0.6 and not g0['npcRideOn']},
            f'{label} 🦌 지상 하차(탑승 직후 내리기) — 한음이 visible {g0["npcVis"]} · y {g0["pos"]["y"]} (지면 {g0["ground"]}) · stay {g0["rideStay"]}')
    else:
        chk({'ground sled available': False}, f'{label} 🦌 지상 하차 — 지상에 주차된 루돌프 썰매를 못 찾음')


async def run_view(label, vp, is_mobile, br, part='all'):
    ctx = await br.new_context(viewport=vp, device_scale_factor=2 if is_mobile else 1, is_mobile=is_mobile, has_touch=is_mobile, accept_downloads=True)
    pg, errs, cerr, bad = await prep(ctx)
    res = {'viewport': vp}
    if part in ('all', 'hill'): await hill_checks(pg, label, is_mobile, res)
    if part in ('all', 'rudolph'): await rudolph_checks(pg, label, is_mobile, res)
    res['writes'] = list(STATE['writes'])
    res['err'] = {'pageerror': errs[:4], 'console': cerr[:4], 'http_bad': bad[:4], 'loopErr': await pg.evaluate("() => window.__wcLoopErr")}
    chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(bad) == 0, 'loopErr none': res['err']['loopErr'] is None},
        f'{label} 오류 0 (pageerror {len(errs)} · console {len(cerr)} · http_bad {len(bad)}) · Supabase 쓰기 {len(STATE["writes"])}건 전부 스텁')
    if errs or cerr or bad: print('ERRDETAIL', json.dumps(res['err'], ensure_ascii=False)[:600], flush=True)
    await ctx.close()
    return res


async def main():
    static_checks()
    out = {}
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as p:
        plan = []
        if SECT in ('hill', 'rudolph'):
            plan = [(SECT, '모바일390', {'width': 390, 'height': 844}, True, SECT)]
        elif SECT in ('dhill', 'drudolph'):
            plan = [(SECT, '데스크톱1280', {'width': 1280, 'height': 800}, False, SECT[1:])]
        else:
            for key, label, vp, is_mob in [('mobile', '모바일390', {'width': 390, 'height': 844}, True), ('desktop', '데스크톱1280', {'width': 1280, 'height': 800}, False)]:
                if SECT not in ('all', key): continue
                plan.append((key, label, vp, is_mob, 'all'))
        for key, label, vp, is_mob, part in plan:
            STATE['writes'].clear()
            br = await p.chromium.launch(headless=True, args=BR_ARGS)
            try:
                out[key] = await run_view(label, vp, is_mob, br, part)
            finally:
                await br.close()
            json.dump({key: out[key]}, open(f'{OUT}/result_{key}.json', 'w'), ensure_ascii=False, indent=1)
    json.dump(out, open(f'{OUT}/result.json', 'w'), ensure_ascii=False, indent=1)
    pre = 'am26_' if MODE == 'local' else 'am26_live_'
    for nm in ['hill_dismount_haneum.png', 'rudolph_dismount_haneum.png']:
        try: shutil.copyfile(f'{OUT}/am26_{nm}', f'{DL}/{pre}{nm}')
        except Exception as e: pass
    print('SUMMARY', json.dumps({'mode': MODE, 'pass': sum(1 for _, o in FAILS if o), 'fail': sum(1 for _, o in FAILS if not o)}, ensure_ascii=False))
    print('DONE', MODE)

asyncio.run(main())

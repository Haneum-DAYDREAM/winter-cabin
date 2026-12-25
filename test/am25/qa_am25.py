"""am25 QA — 📱 카카오톡 인앱(402×675) 컴팩트 HUD · 렌더 픽셀 비율 1.05 · 시트 열림 시 🎆 폭죽 버튼 가림 수정

usage: python3 test/am25/qa_am25.py [local|live] [ver] [all|kakao|safari|desktop]
  - kakao   : 402×675 · KAKAOTALK UA (컴팩트 HUD · 겹침 0 · 클릭 · DPR 1.05 · 시트/폭죽 버튼 가림)
  - safari  : 390×844 · Safari UA (회귀 — 축소 없음, am24 값과 동일)
  - desktop : 1280×800 (회귀 — 축소 없음, am24 값과 동일)
  - Supabase 쓰기는 라우트로 전부 스텁(POST/PATCH/DELETE 201) → 실 DB 무변경
"""
import os, sys, json, asyncio, threading, http.server, functools, shutil
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8415
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261225am25'
SECT = (sys.argv[3] if len(sys.argv) > 3 else 'all').lower()
OUT = f'{ROOT}/test/am25/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
KAKAO_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 KAKAOTALK 10.5.2'
SAFARI_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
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

# am24(직전) 실측 크기 — 회귀 기준(사파리 390×844 · 데스크톱 1280×800) · 카카오 컴팩트 비율 기준
BASE_MOBILE = {
    'tt-open-btn': (100.0, 36.0), 'skate-btn': (100.0, 36.0), 'lightstick-btn': (131.0, 36.0), 'ctx-sign': (130.0, 36.0),
    'btn-tree': (140.0, 41.0), 'btn-snowman': (132.0, 39.0), 'btn-jump': (79.0, 35.0), 'btn-snow': (76.0, 76.0),
    'stick': (118.0, 118.0), 'btn-arena': (27.0, 27.0), 'online-pill': (46.0, 22.0), 'concert-btn': (101.0, 35.0),
    'firework-btn': (103.0, 35.0), 'chat-send': (46.0, 28.0), 'chat-bar': (194.0, 38.0),
}
BASE_KAKAO = {**BASE_MOBILE, 'chat-bar': (206.0, 38.0)}   # 402 폭에서는 chat-bar 가 206px
BASE_DESKTOP = {
    'tt-open-btn': (100.0, 36.0), 'skate-btn': (100.0, 36.0), 'lightstick-btn': (131.0, 36.0), 'ctx-sign': (130.0, 36.0),
    'btn-tree': (140.0, 41.0), 'btn-snowman': (132.0, 39.0), 'btn-jump': (79.0, 35.0), 'btn-snow': (84.0, 84.0),
    'stick': (128.0, 128.0), 'btn-arena': (36.0, 36.0), 'online-pill': (64.0, 32.0), 'concert-btn': (101.0, 35.0),
    'firework-btn': (103.0, 35.0), 'chat-send': (46.0, 28.0), 'chat-bar': (246.0, 38.0),
}

STATE = {'writes': []}
FAILS = []


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h:
            h.serve_forever()
    except OSError:
        pass


def chk(d, name):
    ok = all(bool(v) for v in d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False), flush=True)
    FAILS.append((name, ok))
    return ok


def summ(writes):
    out = {}
    for w in writes:
        k = w['method'] + ' ' + w['url'].split('?')[0]
        out[k] = out.get(k, 0) + 1
    return out


async def prep(ctx, nick='QA점검용'):
    pg = await ctx.new_page()
    errs, cerr, http_bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: cerr.append(m.text[:140]) if m.type == 'error' else None)
    pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:110]}') if r.status >= 400 else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            STATE['writes'].append({'method': mt, 'url': u.split('/rest/v1/')[-1][:120], 'body': (request.post_data or '')[:200]})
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
    await pg.wait_for_timeout(1500)
    return pg, errs, cerr, http_bad


async def shot(pg, path, clip=None):
    for _ in range(5):
        try:
            if clip: await pg.screenshot(path=path, timeout=60000, clip=clip)
            else: await pg.screenshot(path=path, timeout=60000)
            return True
        except Exception as e:
            print('shot retry', str(e)[:80], flush=True); await pg.wait_for_timeout(1200)
    return False


MEASURE_JS = """() => {
  const SELS = ['#btn-tree-jump', '.homebtn', '#online-pill', '#snow-pill', '#orn-pill', '#btn-arena', '#btn-photo', '#btn-profile', '#btn-sound',
                '#chat-bar', '#chat-send', '#stick', '#snow-draw-btn', '#tt-open-btn', '#skate-btn', '#lightstick-btn',
                '.actions .ctx.show', '.actions .dismountbtn', '#btn-tree', '#btn-snowman', '#btn-jump', '#btn-dance', '#btn-wave', '#btn-snow',
                '#concert-btn', '#concert-song-btn', '#concert-tv-btn', '#popcorn-btn', '#cake-eat-btn', '#firework-btn', '#ctx-gift'];
  const vis = (el) => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) return false;
    const r = el.getBoundingClientRect();
    return r.width >= 1 && r.height >= 1;
  };
  const items = [];
  for (const s of SELS) for (const el of document.querySelectorAll(s)) {
    if (!vis(el)) continue;
    const r = el.getBoundingClientRect();
    items.push({ id: el.id || 'homebtn', x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1), r:+r.right.toFixed(1), b:+r.bottom.toFixed(1) });
  }
  const vw = window.innerWidth, vh = window.innerHeight;
  const outside = items.filter(i => i.x < -0.5 || i.y < -0.5 || i.r > vw + 0.5 || i.b > vh + 0.5).map(i => i.id);
  const ov = [];
  const boxes = items.filter(i => i.id !== 'chat-send');   // chat-send 는 chat-bar 안에 포함
  for (let a = 0; a < boxes.length; a++) for (let b = a + 1; b < boxes.length; b++) {
    const A = boxes[a], B = boxes[b];
    const ix = Math.min(A.r, B.r) - Math.max(A.x, B.x);
    const iy = Math.min(A.b, B.b) - Math.max(A.y, B.y);
    if (ix > 0.5 && iy > 0.5) ov.push([A.id, B.id, +ix.toFixed(1), +iy.toFixed(1)]);
  }
  const hitFail = [], hitInfo = {};
  for (const i of items) {
    if (i.id === 'chat-bar' || i.id === 'chat-send') continue;   // chat-bar 는 아래에서 따로 확인
    const el = document.elementFromPoint(i.x + i.w / 2, i.y + i.h / 2);
    const own = i.id === 'homebtn' ? document.querySelector('.homebtn') : document.getElementById(i.id);
    const ok = !!(el && own && (el === own || own.contains(el) || el.contains(own)));
    hitInfo[i.id] = el ? (el.id || el.tagName + '.' + String(el.className || '').split(' ')[0]) : null;
    if (!ok) hitFail.push({ id: i.id, hit: hitInfo[i.id] });
  }
  for (const id of ['chat-bar']) {
    const i = items.find(x => x.id === id); if (!i) continue;
    const el = document.elementFromPoint(i.x + i.w / 2, i.y + i.h / 2);
    const own = document.getElementById(id);
    const ok = !!(el && own && (el === own || own.contains(el)));
    hitInfo[id] = el ? (el.id || el.tagName) : null;
    if (!ok) hitFail.push({ id, hit: hitInfo[id] });
  }
  const de = document.documentElement;
  const act = document.getElementById('actions').getBoundingClientRect();
  const tb = document.querySelector('.topbar').getBoundingClientRect();
  let pr = null; try { pr = window.__WT.flightPerfState().pixelRatio; } catch (e) {}
  const cv = document.getElementById('scene');
  return {
    vw, vh, dpr: window.devicePixelRatio || 1, cls: de.className,
    vvh: getComputedStyle(de).getPropertyValue('--vvh').trim(), kbh: getComputedStyle(de).getPropertyValue('--kb-h').trim(),
    pixelRatio: pr, canvas: { w: cv.width, h: cv.height, cssW: cv.clientWidth, cssH: cv.clientHeight },
    scroll: { w: de.scrollWidth, h: de.scrollHeight },
    actions: { y: +act.y.toFixed(1), h: +act.height.toFixed(1), r: +act.right.toFixed(1), b: +act.bottom.toFixed(1) },
    topbarBottom: +tb.bottom.toFixed(1),
    items, outside, overlaps: ov, hitFail, hitInfo,
  };
}"""

LIST_JS = """() => {
  const list = document.getElementById('list'); const card = list.querySelector('.list-card');
  const h2 = list.querySelector('.list-head h2');
  const cr = card.getBoundingClientRect(), hr = h2.getBoundingClientRect();
  const fw = document.getElementById('firework-btn'); const fcs = getComputedStyle(fw);
  const pts = [];
  for (const fy of [0.25, 0.5, 0.75]) for (const fx of [0.15, 0.5, 0.85]) pts.push([hr.x + hr.width * fx, hr.y + hr.height * fy]);
  const hits = pts.map(([x, y]) => { const e = document.elementFromPoint(x, y); return { id: e ? (e.id || e.tagName) : null, insideList: !!(e && list.contains(e)) }; });
  return {
    open: list.classList.contains('open'),
    sheetOpenCls: document.documentElement.classList.contains('sheet-open'),
    fwDisplay: fcs.display, fwVisible: fcs.display !== 'none' && fcs.visibility !== 'hidden' && fw.getClientRects().length > 0 && fw.getBoundingClientRect().width > 0,
    fwShowCls: fw.classList.contains('show'), fwText: fw.textContent.trim(),
    card: { x:+cr.x.toFixed(1), y:+cr.y.toFixed(1), w:+cr.width.toFixed(1), h:+cr.height.toFixed(1), r:+cr.right.toFixed(1), b:+cr.bottom.toFixed(1) },
    h2: { x:+hr.x.toFixed(1), y:+hr.y.toFixed(1), w:+hr.width.toFixed(1), h:+hr.height.toFixed(1), text: h2.textContent.trim() },
    hits, allHitsInside: hits.every(h => h.insideList),
    vw: window.innerWidth, vh: window.innerHeight,
  };
}"""

SHEET_JS = """(id) => {
  const sheet = document.getElementById(id); if (!sheet) return { missing: true };
  const card = sheet.querySelector('.list-card, .card, .who-card');
  const h2 = sheet.querySelector('.list-head h2, .sheet-head h2, h2');
  const cr = card ? card.getBoundingClientRect() : null;
  const hr = h2 ? h2.getBoundingClientRect() : null;
  const fw = document.getElementById('firework-btn'); const fcs = getComputedStyle(fw);
  let hit = null;
  if (hr) { const e = document.elementFromPoint(hr.x + hr.width / 2, hr.y + hr.height / 2); hit = e ? { id: e.id || e.tagName, inside: !!(e && sheet.contains(e)) } : null; }
  const de = document.documentElement;
  return {
    open: sheet.classList.contains('open'), sheetOpenCls: de.classList.contains('sheet-open'),
    fwDisplay: fcs.display, fwVisible: fcs.display !== 'none' && fcs.visibility !== 'hidden' && fw.getClientRects().length > 0 && fw.getBoundingClientRect().width > 0,
    card: cr ? { x:+cr.x.toFixed(1), y:+cr.y.toFixed(1), w:+cr.width.toFixed(1), h:+cr.height.toFixed(1), r:+cr.right.toFixed(1), b:+cr.bottom.toFixed(1) } : null,
    h2: hr ? { x:+hr.x.toFixed(1), y:+hr.y.toFixed(1), w:+hr.width.toFixed(1), h:+hr.height.toFixed(1), text: h2.textContent.trim() } : null,
    hit, vw: window.innerWidth, vh: window.innerHeight,
  };
}"""

STICK_DRAG_JS = """async (dir) => {
  const el = document.getElementById('stick'); const r = el.getBoundingClientRect();
  const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
  const mk = (type, x, y) => new PointerEvent(type, { pointerId: 77, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, bubbles: true, cancelable: true, button: 0, buttons: type === 'pointerup' ? 0 : 1 });
  const p0 = window.__WT.player.pos.clone();
  el.dispatchEvent(mk('pointerdown', cx, cy + 4));
  el.dispatchEvent(mk('pointermove', cx + dir[0] * 30, cy + dir[1] * 30));
  await new Promise(r => setTimeout(r, 700));
  const p1 = window.__WT.player.pos.clone();
  el.dispatchEvent(mk('pointerup', cx + dir[0] * 30, cy + dir[1] * 30));
  await new Promise(r => setTimeout(r, 150));
  return { moved: +p0.distanceTo(p1).toFixed(2) };
}"""


def static_checks():
    idx = open(f'{ROOT}/index.html', encoding='utf-8').read()
    mj = open(f'{ROOT}/main.js', encoding='utf-8').read()
    chk({
        'index main.js?v=am25': 'main.js?v=20261225am25' in idx,
        'main world.js?v=am25': "world.js?v=20261225am25" in mj,
        'index no am24': '20261225am24' not in idx,
        'main no am24': '20261225am24' not in mj,
        'kakao ua detect': 'KAKAOTALK' in mj and 'isKakaoInApp' in mj,
        'classes css': 'html.inapp-short' in idx and 'html.inapp-kakao' in idx and 'html.sheet-open' in idx,
        'dpr 1.05': 'isKakaoInApp ? 1.05 : 1.35' in mj and mj.count('isKakaoInApp ? 1.05 : 1.35') >= 2,
        'overlay observer': 'watchOverlaySheets' in mj and 'sheet-open' in mj,
        'vvh var': '--vvh' in mj and '--kb-h' in mj,
    }, 'S 정적(버전·클래스·DPR·시트 감시)')


def check_common(label, m, is_mobile, allowed=()):
    allowed_set = {tuple(sorted(a)) for a in allowed}
    ov = [o for o in m['overlaps'] if tuple(sorted((o[0], o[1]))) not in allowed_set]
    chk({
        'no outside': len(m['outside']) == 0, 'no overlaps': len(ov) == 0,
        'hit ok': len(m['hitFail']) == 0, 'no scroll overflow': m['scroll']['w'] <= m['vw'] + 1 and m['scroll']['h'] <= m['vh'] + 1,
    }, f'{label} HUD 전수 — 버튼 {len(m["items"])}개 · 화면밖 0 · 겹침 0 · 클릭가능 · 넘침 0' + (f' (am24 기존 {len(m["overlaps"])}건 유지: {m["overlaps"]})' if allowed else ''))
    if m['outside'] or ov or m['hitFail']:
        print('   detail outside=', m['outside'], 'overlaps=', m['overlaps'], 'hitFail=', m['hitFail'][:6], flush=True)


async def run_kakao(br):
    res = {'viewport': {'width': 402, 'height': 675}, 'ua': 'KAKAOTALK'}
    ctx = await br.new_context(viewport={'width': 402, 'height': 675}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=KAKAO_UA)
    pg, errs, cerr, bad = await prep(ctx)
    await pg.wait_for_timeout(1200)
    m = await pg.evaluate(MEASURE_JS); res['measure'] = m
    await shot(pg, f'{OUT}/am25_kakao_402x675.png')

    # 1) html 클래스 · 컴팩트 모드
    chk({'inapp-kakao': 'inapp-kakao' in m['cls'].split(), 'inapp-short': 'inapp-short' in m['cls'].split(),
         '--vvh 675px': m['vvh'] == '675px', '--kb-h 0px': m['kbh'] == '0px'},
        f'카톡402×675 html 클래스 · 변수 ("{m["cls"]}" · --vvh={m["vvh"]} · --kb-h={m["kbh"]})')

    # 2) 렌더 픽셀 비율 1.05 (프레임 버퍼 402×1.05=422 × 675×1.05=708)
    chk({'devicePixelRatio 2': m['dpr'] == 2, 'pixelRatio 1.05': abs((m['pixelRatio'] or 0) - 1.05) < 0.001,
         'canvas w 422': abs(m['canvas']['w'] - round(402 * 1.05)) <= 1, 'canvas h 708': abs(m['canvas']['h'] - round(675 * 1.05)) <= 1,
         'canvas css 402x675': m['canvas']['cssW'] == 402 and m['canvas']['cssH'] == 675},
        f'카톡402×675 DPR — devicePixelRatio={m["dpr"]} · renderer pixelRatio={m["pixelRatio"]} · canvas {m["canvas"]["w"]}×{m["canvas"]["h"]} (am24: 542×911)')

    # 3) HUD 전수 (겹침 0 · 화면 안 · 클릭 가능)
    check_common('카톡402×675', m, True)

    # 4) 컴팩트 비율 (am24 대비 82~88% 근처) + 시야 개방
    it = {i['id']: i for i in m['items']}
    ratios, bad_ratio = {}, []
    for k, (bw, bh) in BASE_KAKAO.items():
        if k not in it: bad_ratio.append(k + ':missing'); continue
        rw, rh = it[k]['w'] / bw, it[k]['h'] / bh
        ratios[k] = [round(rw, 3), round(rh, 3)]
        if not (0.78 <= rh <= 0.92 and 0.78 <= rw <= 0.95): bad_ratio.append(k)
    chk({'all compact 78~92%': len(bad_ratio) == 0}, f'카톡402×675 컴팩트 비율 (am24 대비) {json.dumps(ratios, ensure_ascii=False)}')
    if bad_ratio: print('   ratio out:', bad_ratio, flush=True)
    free = m['actions']['y'] - m['topbarBottom']
    base_free = 252.0 - 37.0
    chk({'actions top>=320': m['actions']['y'] >= 320, 'actions h<=344': m['actions']['h'] <= 344,
         'actions bottom in screen': m['actions']['b'] <= m['vh'] and m['actions']['r'] <= m['vw'],
         'free view +25%': free >= base_free * 1.25},
        f'카톡402×675 시야 개방 — actions y={m["actions"]["y"]} (am24 252) · h={m["actions"]["h"]} (am24 405) · 자유 시야 {free}px (am24 {base_free}px, +{round((free / base_free - 1) * 100)}%)')

    # 5) 최소 터치 영역
    mins = {i['id']: min(i['w'], i['h']) for i in m['items'] if i['id'] not in ('chat-bar', 'chat-send')}
    smallest = min(mins.items(), key=lambda kv: kv[1])
    col_ok = all(mins.get(k, 99) >= 28 for k in ['tt-open-btn', 'skate-btn', 'lightstick-btn', 'ctx-sign', 'btn-tree', 'btn-snowman', 'btn-jump', 'btn-dance', 'btn-wave', 'btn-snow'])
    chk({'min side >= 19': smallest[1] >= 19, 'action col >= 28': col_ok}, f'카톡402×675 최소 터치 — 가장 작은 버튼 {smallest[0]} {smallest[1]}px · 액션 열 최소 28px 이상')

    # 6) 버튼 클릭 동작
    st0 = await pg.evaluate("() => document.getElementById('skate-btn').className")
    await pg.click('#skate-btn'); await pg.wait_for_timeout(350)
    st1 = await pg.evaluate("() => document.getElementById('skate-btn').classList.contains('on')")
    await pg.click('#skate-btn'); await pg.wait_for_timeout(300)
    st2 = await pg.evaluate("() => document.getElementById('skate-btn').classList.contains('on')")
    li0 = await pg.evaluate("() => window.__party.LIGHT.idx")
    await pg.click('#lightstick-btn'); await pg.wait_for_timeout(250)
    li1 = await pg.evaluate("() => window.__party.LIGHT.idx")
    sh = await pg.evaluate("() => window.__party.LIGHT.shakeT")
    await pg.click('#btn-dance'); await pg.wait_for_timeout(300)
    dn = await pg.evaluate("() => window.__WT.danceState.t")
    await pg.evaluate("""() => { const b = document.getElementById('btn-jump'); b.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 91, pointerType: 'touch', isPrimary: true, bubbles: true, cancelable: true, button: 0, buttons: 1 })); }""")
    await pg.wait_for_timeout(140)
    jy = await pg.evaluate("() => +((window.__WT.player.jumpY || 0)).toFixed(2)")
    mv = await pg.evaluate(STICK_DRAG_JS, [0.0, -1.0])
    chk({'skate on': st1 is True, 'skate off': st2 is False, 'lightstick next color': li1 != li0, 'shake>0': (sh or 0) > 0,
         'dance on': dn is not None and dn >= 0, 'jumpY>0': jy > 0, 'joystick move>0.1m': mv['moved'] > 0.1},
        f'카톡402×675 버튼 클릭 — skate {st0.split(" ")[-1]}→on {st1}→off {st2} · 응원봉 색 {li0}→{li1} shakeT={round(sh or 0,2)} · 춤 t={round(dn or 0,2)} · 점프 jumpY={jy} · 조이스틱 이동 {mv["moved"]}m')

    # 7) ✉️(트리 편지함) 클릭 → #list 열림 · 🎆 폭죽 버튼 숨김 · 제목 안 가림 · 시트가 화면 안
    await pg.click('#orn-pill')
    await pg.wait_for_timeout(400)
    for _ in range(25):   # sheetUp(.28s) 애니메이션 종료 후 실측
        tr = await pg.evaluate("() => { const c = document.querySelector('#list .list-card'); return c ? getComputedStyle(c).transform : null; }")
        if tr == 'none': break
        await pg.wait_for_timeout(200)
    lj = await pg.evaluate(LIST_JS); res['list'] = lj
    c, h2 = lj['card'], lj['h2']
    chk({'list open': lj['open'], 'sheet-open class': lj['sheetOpenCls'], 'firework hidden': lj['fwDisplay'] == 'none' and not lj['fwVisible'],
         'still .show': lj['fwShowCls'], 'title is 트리 편지함': '트리 편지함' in h2['text'],
         'h2 points hit inside list': lj['allHitsInside'], 'card inside viewport': c['y'] >= 0 and c['b'] <= lj['vh'] + 0.5 and c['x'] >= 0 and c['r'] <= lj['vw'] + 0.5,
         'card h <= 88%': c['h'] <= lj['vh'] * 0.88 + 1},
        f'카톡402×675 트리 편지함(#list) 열림 — 🎆폭죽 display={lj["fwDisplay"]} visible={lj["fwVisible"]} · 제목 "{h2["text"]}" 가림 없음(hits inside {lj["allHitsInside"]}) · 카드 y={c["y"]}..b={c["b"]} h={c["h"]} (화면 {lj["vw"]}×{lj["vh"]})')
    await shot(pg, f'{OUT}/am25_kakao_letterbox.png')

    # 닫기 → 폭죽 버튼 복귀
    await pg.click('#list-close'); await pg.wait_for_timeout(500)
    after = await pg.evaluate("""() => { const fw = document.getElementById('firework-btn'); const cs = getComputedStyle(fw); const r = fw.getBoundingClientRect();
      const e = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2);
      return { open: document.getElementById('list').classList.contains('open'), sheetOpenCls: document.documentElement.classList.contains('sheet-open'),
        fwDisplay: cs.display, fwVisible: cs.display !== 'none' && fw.getClientRects().length > 0 && fw.getBoundingClientRect().width > 0, hit: e ? (e.id || e.tagName) : null, r: { x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1) } }; }""")
    res['afterClose'] = after
    chk({'list closed': not after['open'], 'sheet-open off': not after['sheetOpenCls'], 'firework back': after['fwDisplay'] == 'block' and after['fwVisible'],
         'firework hit self': after['hit'] == 'firework-btn'},
        f'카톡402×675 편지함 닫기 → 🎆 폭죽 버튼 복귀 (display={after["fwDisplay"]} · hit={after["hit"]} · {json.dumps(after["r"])})')

    # 7b) 키보드가 올라오면(visualViewport 높이 675→380) --kb-h 만큼 시트가 위로 올라와 키보드에 가리지 않는다
    await pg.click('#orn-pill'); await pg.wait_for_timeout(400)
    for _ in range(25):
        tr = await pg.evaluate("() => { const c = document.querySelector('#list .list-card'); return c ? getComputedStyle(c).transform : null; }")
        if tr == 'none': break
        await pg.wait_for_timeout(200)
    kb = await pg.evaluate("""() => {
      const vv = window.visualViewport; const orig = vv.height; const de = document.documentElement;
      let ok = true;
      try { Object.defineProperty(vv, 'height', { configurable: true, get: () => 380 }); } catch (e) { ok = false; }
      vv.dispatchEvent(new Event('resize'));
      return new Promise(res => setTimeout(() => {
        const card = document.querySelector('#list .list-card').getBoundingClientRect();
        const out = { ok, kbh: getComputedStyle(de).getPropertyValue('--kb-h').trim(), sheetPad: getComputedStyle(document.getElementById('list')).paddingBottom, cardBottom: +card.bottom.toFixed(1), cardTop: +card.y.toFixed(1) };
        try { delete vv.height; } catch (e) {}   // 384행 대입으로 덮어쓴 own property 제거 → 실제 visualViewport 로 복원
        vv.dispatchEvent(new Event('resize'));
        setTimeout(() => { const c2 = document.querySelector('#list .list-card').getBoundingClientRect(); out.kbhAfter = getComputedStyle(de).getPropertyValue('--kb-h').trim(); out.bottomAfter = +c2.bottom.toFixed(1); res(out); }, 250);
      }, 350));
    }""")
    res['keyboard'] = kb
    chk({'kb simulated': kb['ok'], '--kb-h 295px': kb['kbh'] == '295px', 'card bottom at keyboard top (<=380.5)': kb['cardBottom'] <= 380.5 and kb['cardTop'] >= 0,
         'restored --kb-h 0px': kb['kbhAfter'] == '0px', 'restored bottom 675': abs(kb['bottomAfter'] - 675) <= 0.5},
        f'카톡402×675 키보드 시뮬(visualViewport 380) — --kb-h={kb["kbh"]} · 시트 padding-bottom={kb["sheetPad"]} · 카드 bottom {kb["cardBottom"]} (380 이하) · 복원 {kb["kbhAfter"]}/{kb["bottomAfter"]}')
    await pg.click('#list-close'); await pg.wait_for_timeout(500)

    # 8) 다른 시트들 (#sf-sheet · #deco) 도 화면 안에 · 폭죽 버튼 숨김
    for sid, opener in [('sf-sheet', "() => window.__WT.openSfSheet()"), ('deco', "() => window.__WT.openDeco()")]:
        await pg.evaluate(opener); await pg.wait_for_timeout(500)
        for _ in range(25):
            tr2 = await pg.evaluate("(id) => { const c = document.querySelector('#' + id + ' .list-card, #' + id + ' .card'); return c ? getComputedStyle(c).transform : null; }", sid)
            if tr2 == 'none': break
            await pg.wait_for_timeout(200)
        sj = await pg.evaluate(SHEET_JS, sid)
        c2 = sj['card']
        chk({'open': sj['open'], 'sheet-open': sj['sheetOpenCls'], 'fw hidden': sj['fwDisplay'] == 'none' and not sj['fwVisible'],
             'card inside': bool(c2) and c2['y'] >= 0 and c2['b'] <= sj['vh'] + 0.5 and c2['x'] >= 0 and c2['r'] <= sj['vw'] + 0.5,
             'title not covered': bool(sj['hit']) and sj['hit']['inside']},
            f'카톡402×675 #{sid} 열림 — 🎆폭죽 {sj["fwDisplay"]} · 카드 {json.dumps(c2)} · 제목 hit {sj["hit"]}')
        res[sid] = sj
        await shot(pg, f'{OUT}/am25_kakao_{sid}.png')
        await pg.evaluate("(id) => { if (id === 'deco') window.__WT.closeDeco(); else window.__WT.closeSfSheet(); }", sid)
        await pg.wait_for_timeout(500)

    # 9) 리사이즈 시 컴팩트 클래스 갱신 (높이 844 로 키우면 해제 · 675 로 되돌리면 재적용)
    await pg.set_viewport_size({'width': 402, 'height': 844}); await pg.wait_for_timeout(800)
    cls_tall = await pg.evaluate("() => ({ cls: document.documentElement.className, vvh: getComputedStyle(document.documentElement).getPropertyValue('--vvh').trim(), iw: innerWidth, ih: innerHeight, vvh2: visualViewport.height })")
    await pg.set_viewport_size({'width': 402, 'height': 675}); await pg.wait_for_timeout(800)
    cls_back = await pg.evaluate("() => ({ cls: document.documentElement.className, vvh: getComputedStyle(document.documentElement).getPropertyValue('--vvh').trim(), iw: innerWidth, ih: innerHeight })")
    chk({'tall → inapp-short off': 'inapp-short' not in cls_tall['cls'].split() and 'inapp-kakao' in cls_tall['cls'].split() and cls_tall['vvh'] == '844px',
         'back → inapp-short on': 'inapp-short' in cls_back['cls'].split() and cls_back['vvh'] == '675px'},
        f'카톡402 리사이즈 갱신 — 844: "{cls_tall["cls"]}" --vvh={cls_tall["vvh"]} inner={cls_tall["iw"]}x{cls_tall["ih"]} vv={cls_tall.get("vvh2")} / 675: "{cls_back["cls"]}" --vvh={cls_back["vvh"]} inner={cls_back["iw"]}x{cls_back["ih"]}')

    res['err'] = {'pageerror': len(errs), 'console_error': len(cerr), 'http_bad': len(bad), 'loopErr': await pg.evaluate("() => window.__wcLoopErr")}
    if errs or cerr or bad: res['errDetail'] = {'e': errs[:4], 'c': cerr[:6], 'b': bad[:6]}
    print('   writes(stub):', json.dumps(summ(STATE['writes']), ensure_ascii=False), flush=True)
    chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(bad) == 0, 'loopErr none': res['err']['loopErr'] is None},
        f'카톡402×675 오류 0 (pageerror {len(errs)} · console {len(cerr)} · http {len(bad)})')
    if errs or cerr or bad: print(json.dumps(res.get('errDetail'), ensure_ascii=False), flush=True)
    await ctx.close()
    return res


async def run_regression(br, label, vp, ua, is_mobile, dsf, base, allowed=()):
    res = {'viewport': vp}
    ctx = await br.new_context(viewport=vp, device_scale_factor=dsf, is_mobile=is_mobile, has_touch=is_mobile, user_agent=ua)
    pg, errs, cerr, bad = await prep(ctx)
    await pg.wait_for_timeout(1200)
    m = await pg.evaluate(MEASURE_JS); res['measure'] = m
    await shot(pg, f'{OUT}/am25_{"safari" if is_mobile else "desktop"}_{vp["width"]}x{vp["height"]}.png')
    it = {i['id']: i for i in m['items']}
    diffs = []
    for k, (bw, bh) in base.items():
        if k not in it: diffs.append(k + ':missing'); continue
        if abs(it[k]['w'] - bw) > 0.6 or abs(it[k]['h'] - bh) > 0.6:
            diffs.append(f'{k}:{it[k]["w"]}x{it[k]["h"]}!= {bw}x{bh}')
    chk({'no inapp-kakao': 'inapp-kakao' not in m['cls'].split(), 'no inapp-short': 'inapp-short' not in m['cls'].split(),
         'no sheet-open': 'sheet-open' not in m['cls'].split(), 'sizes unchanged vs am24': len(diffs) == 0},
        f'{label} 회귀 — html "{m["cls"]}" · 축소 없음 (am24 크기 동일)')
    if diffs: print('   size diffs:', diffs, flush=True)
    exp_pr = 1.35 if is_mobile else 1.0
    chk({'pixelRatio': abs((m['pixelRatio'] or 0) - exp_pr) < 0.001, 'canvas': abs(m['canvas']['w'] - round(vp['width'] * exp_pr)) <= 1},
        f'{label} DPR 회귀 — devicePixelRatio={m["dpr"]} · renderer {m["pixelRatio"]} (기대 {exp_pr}) · canvas {m["canvas"]["w"]}×{m["canvas"]["h"]}')
    check_common(label, m, is_mobile, allowed)
    res['err'] = {'pageerror': len(errs), 'console_error': len(cerr), 'http_bad': len(bad), 'loopErr': await pg.evaluate("() => window.__wcLoopErr")}
    if errs or cerr or bad: res['errDetail'] = {'e': errs[:4], 'c': cerr[:6], 'b': bad[:6]}
    chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(bad) == 0, 'loopErr none': res['err']['loopErr'] is None},
        f'{label} 오류 0 (pageerror {len(errs)} · console {len(cerr)} · http {len(bad)})')
    if errs or cerr or bad: print(json.dumps(res.get('errDetail'), ensure_ascii=False), flush=True)
    await ctx.close()
    return res


async def main():
    static_checks()
    out = {}
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as p:
        if SECT in ('all', 'kakao'):
            STATE['writes'].clear()
            br = await p.chromium.launch(headless=True, args=BR_ARGS)
            try: out['kakao'] = await run_kakao(br)
            finally: await br.close()
            json.dump({'kakao': out['kakao']}, open(f'{OUT}/result_kakao.json', 'w'), ensure_ascii=False, indent=1)
        if SECT in ('all', 'safari'):
            STATE['writes'].clear()
            br = await p.chromium.launch(headless=True, args=BR_ARGS)
            try: out['safari'] = await run_regression(br, '사파리390×844', {'width': 390, 'height': 844}, SAFARI_UA, True, 2, BASE_MOBILE)
            finally: await br.close()
            json.dump({'safari': out['safari']}, open(f'{OUT}/result_safari.json', 'w'), ensure_ascii=False, indent=1)
        if SECT in ('all', 'desktop'):
            STATE['writes'].clear()
            br = await p.chromium.launch(headless=True, args=BR_ARGS)
            try: out['desktop'] = await run_regression(br, '데스크톱1280×800', {'width': 1280, 'height': 800}, None, False, 1, BASE_DESKTOP, allowed=[('chat-bar', 'tt-open-btn')])
            finally: await br.close()
            json.dump({'desktop': out['desktop']}, open(f'{OUT}/result_desktop.json', 'w'), ensure_ascii=False, indent=1)
    json.dump(out, open(f'{OUT}/result.json', 'w'), ensure_ascii=False, indent=1)
    # 대표 스크린샷 → downloads
    pre = 'am25_' if MODE == 'local' else 'am25_live_'
    pairs = [('kakao_402x675.png', 'kakao_402x675.png'), ('kakao_letterbox.png', 'kakao_letterbox.png'),
             ('safari_390x844.png', 'safari_390x844.png'), ('desktop_1280x800.png', 'desktop_1280x800.png'),
             ('kakao_sf-sheet.png', 'kakao_sf-sheet.png'), ('kakao_deco.png', 'kakao_deco.png')]
    for src, dst in pairs:
        try: shutil.copyfile(f'{OUT}/am25_{src}', f'{DL}/{pre}{dst}')
        except Exception: pass
    print('SUMMARY', json.dumps({'mode': MODE, 'ver': VER, 'pass': sum(1 for _, o in FAILS if o), 'fail': sum(1 for _, o in FAILS if not o)}, ensure_ascii=False))
    print('DONE', MODE)

asyncio.run(main())

"""am23 QA — ✉️ 트리 편지함 오른쪽 위 '편지 쓰기' 버튼 · 👑 꼬리잡기 버튼 크기 통일

usage: python3 test/am23/qa_am23.py [local|live] [ver]
  - 모바일 390×844 · 데스크톱 1280×800
  - Supabase 쓰기는 라우트로 전부 스텁(POST/PATCH/DELETE 가로채 201) → 실 DB 무변경
"""
import os, sys, json, asyncio, threading, http.server, functools, hashlib
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8396
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261225am23'
SECT = (sys.argv[3] if len(sys.argv) > 3 else 'all').lower()
OUT = f'{ROOT}/test/am23/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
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
    await pg.wait_for_timeout(1200)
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


BTN_JS = """() => {
  const one = (id) => {
    const el = document.getElementById(id); if (!el) return null;
    const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
    return { id, show: el.classList.contains('show'), text: el.textContent.trim(),
      rect: { x: +r.x.toFixed(2), y: +r.y.toFixed(2), w: +r.width.toFixed(2), h: +r.height.toFixed(2), r: +r.right.toFixed(2), b: +r.bottom.toFixed(2) },
      css: { paddingTop: cs.paddingTop, paddingRight: cs.paddingRight, paddingBottom: cs.paddingBottom, paddingLeft: cs.paddingLeft,
        fontSize: cs.fontSize, fontWeight: cs.fontWeight, borderWidth: cs.borderTopWidth, gap: cs.gap, lineHeight: cs.lineHeight, transform: cs.transform, height: cs.height } };
  };
  return { tt: one('tt-open-btn'), skate: one('skate-btn') };
}"""

HEAD_JS = """() => {
  const box = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return { x: +r.x.toFixed(1), y: +r.y.toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1), r: +r.right.toFixed(1), b: +r.bottom.toFixed(1) }; };
  const list = document.getElementById('list'); const card = list.querySelector('.list-card'); const lh = list.querySelector('.list-head');
  const h2 = lh.querySelector('h2'), p = lh.querySelector('p'), x = lh.querySelector('#list-close'), w = document.getElementById('list-btn-write');
  const wr = w ? w.getBoundingClientRect() : null;
  let hit = null;
  if (wr) { const e = document.elementFromPoint(wr.x + wr.width / 2, wr.y + wr.height / 2); hit = e ? (e.id || e.tagName) : null; }
  return { open: list.classList.contains('open'), card: box(card), head: box(lh), h2: box(h2), p: box(p), close: box(x), write: box(w),
    writeVisible: !!(w && w.offsetParent !== null && w.getBoundingClientRect().width > 0), writeText: w ? w.textContent.trim() : null,
    writeFont: w ? getComputedStyle(w).fontSize : null, hitAtWriteCenter: hit,
    headScrollW: lh.scrollWidth, headClientW: lh.clientWidth, cardScrollW: card.scrollWidth, cardClientW: card.clientWidth,
    docScrollW: document.documentElement.scrollWidth, innerW: window.innerWidth };
}"""

DECO_JS = """() => {
  const d = document.getElementById('deco');
  const vis = (id) => { const e = document.getElementById(id); return !!(e && e.offsetParent !== null && e.getBoundingClientRect().width > 0); };
  return { listOpen: document.getElementById('list').classList.contains('open'), decoOpen: d.classList.contains('open'),
    tgtTreeOn: document.getElementById('deco-tgt-tree').classList.contains('on'),
    tgtSnowmanOn: document.getElementById('deco-tgt-snowman').classList.contains('on'),
    nickVis: vis('deco-nick'), msgVis: vis('deco-msg'), submitVis: vis('deco-submit'),
    nOrn: window.__WT && window.__WT.ornamentList ? window.__WT.ornamentList.length : -1 };
}"""


def static_checks():
    idx = open(f'{ROOT}/index.html').read(); mj = open(f'{ROOT}/main.js').read()
    chk({'index main.js?v=am23': 'main.js?v=20261225am23' in idx, 'main.js world.js?v=am23': "world.js?v=20261225am23" in mj,
         'index no am22': '20261225am22' not in idx, 'main no am22': '20261225am22' not in mj,
         'write btn markup': 'id="list-btn-write"' in idx and '편지 쓰기' in idx,
         'write btn handler': "getElementById('list-btn-write')" in mj,
         'shared rule #tt-open-btn, #skate-btn': '#tt-open-btn, #skate-btn {' in idx and 'height:36px' in idx}, 'S 정적(버전·마크업·공통 규칙)')


async def run_view(label, vp, is_mobile, br):
    ctx = await br.new_context(viewport=vp, device_scale_factor=2 if is_mobile else 1, is_mobile=is_mobile, has_touch=is_mobile)
    pg, errs, cerr, bad = await prep(ctx)
    res = {'viewport': vp}
    # 1) HUD 버튼 실측 (꼬리잡기 · 스케이트 둘 다 노출 상태)
    for _ in range(20):
        st = await pg.evaluate("() => ({t: document.getElementById('tt-open-btn').classList.contains('show'), s: document.getElementById('skate-btn').classList.contains('show')})")
        if st['t'] and st['s']: break
        await pg.wait_for_timeout(500)
    await pg.wait_for_timeout(1200)   # popIn(.2s) 애니메이션(scale .92→1) 이 끝난 뒤 실측
    b = await pg.evaluate(BTN_JS)
    res['hud'] = b
    tt, sk = b['tt']['rect'], b['skate']['rect']
    chk({'tt show': b['tt']['show'] and b['skate']['show'], 'tt text': '꼬리잡기' in b['tt']['text'] and b['tt']['text'].startswith('👑'),
         'anim done (transform none)': b['tt']['css']['transform'] in ('none', None) and b['skate']['css']['transform'] in ('none', None),
         'height diff<=1': abs(tt['h'] - sk['h']) <= 1, 'width diff<=1': abs(tt['w'] - sk['w']) <= 1,
         'right edge same': abs(tt['r'] - sk['r']) <= 1, 'tt above skate': tt['b'] <= sk['y']},
        f'{label} HUD 꼬리잡기 {tt["w"]}x{tt["h"]} vs 스케이트 {sk["w"]}x{sk["h"]} (Δw={round(tt["w"]-sk["w"],2)}, Δh={round(tt["h"]-sk["h"],2)})')
    # HUD 스크린샷 (두 버튼 나란히)
    clip = {'x': max(0, min(tt['x'], sk['x']) - 14), 'y': max(0, tt['y'] - 14), 'width': max(tt['w'], sk['w']) + 28 + abs(tt['x'] - sk['x']), 'height': (sk['b'] - tt['y']) + 28}
    clip['width'] = min(clip['width'], vp['width'] - clip['x']); clip['height'] = min(clip['height'], vp['height'] - clip['y'])
    hp = f'{DL}/am23_hud_buttons.png' if is_mobile else f'{OUT}/am23_hud_buttons_desktop.png'
    await shot(pg, hp, clip=clip)
    res['hudShot'] = hp

    # 2) 트리 편지함 열기 — 실제 화면 경로: #ctx-sign 클릭 (없으면 openList)
    orn0 = await pg.evaluate("() => window.__WT.ornamentList.length")
    used_sign = False
    if await pg.evaluate("() => document.getElementById('ctx-sign').classList.contains('show')"):
        await pg.click('#ctx-sign'); used_sign = True
    else:
        await pg.evaluate("() => window.__WT.openList('all')")
    await pg.wait_for_timeout(600)
    h = await pg.evaluate(HEAD_JS)
    res['head'] = h; res['usedSign'] = used_sign
    w, x, c, h2r, pr = h['write'], h['close'], h['card'], h['h2'], h['p']
    chk({'list open': h['open'], 'write visible': h['writeVisible'], 'label': '편지 쓰기' in (h['writeText'] or ''),
         'same row as ✕': abs(w['y'] - x['y']) <= 1 and abs(w['h'] - x['h']) <= 1,
         'write left of ✕ gap 4~10': 4 <= (x['x'] - w['r']) <= 10,
         'inside card right': w['r'] <= c['r'] and x['r'] <= c['r'] and w['x'] >= c['x'],
         'no overlap with title': w['x'] >= h2r['r'] and w['x'] >= pr['r'],
         'not clipped/covered': h['hitAtWriteCenter'] == 'list-btn-write' or h['hitAtWriteCenter'] == 'SPAN',
         'no horiz overflow': h['headScrollW'] <= h['headClientW'] + 1 and h['cardScrollW'] <= h['cardClientW'] + 1 and h['docScrollW'] <= h['innerW'] + 1},
        f'{label} 트리 편지함 헤더 — write {w} / close {x} / h2 {h2r} / 카드 {c}')
    if is_mobile:
        await shot(pg, f'{DL}/am23_letterbox_write.png')
    else:
        await shot(pg, f'{OUT}/am23_letterbox_write_desktop.png')
    res['listShot'] = f'{DL}/am23_letterbox_write.png' if is_mobile else f'{OUT}/am23_letterbox_write_desktop.png'

    # 3) 전체 탭에서 [편지 쓰기] 클릭 → 목록 닫힘 + 편지 작성(#deco) 바로 열림 · 대상=🎄 트리
    await pg.click('#list-btn-write'); await pg.wait_for_timeout(700)
    d1 = await pg.evaluate(DECO_JS); res['writeAll'] = d1
    chk({'list closed': not d1['listOpen'], 'deco open': d1['decoOpen'], 'target tree': d1['tgtTreeOn'] and not d1['tgtSnowmanOn'],
         'compose fields visible': d1['nickVis'] and d1['msgVis'] and d1['submitVis'], 'ornaments unchanged': d1['nOrn'] == orn0},
        f'{label} [전체] 편지 쓰기 → #list 닫힘·#deco 열림(트리)')
    if is_mobile:
        await shot(pg, f'{OUT}/am23_deco_from_write.png')
    await pg.click('#deco-close'); await pg.wait_for_timeout(400)

    # 4) 장한음 왕눈사람 탭 → [편지 쓰기] → #deco · 대상=⛄ 왕눈사람
    if used_sign:
        await pg.click('#ctx-sign')
    else:
        await pg.evaluate("() => window.__WT.openList('all')")
    await pg.wait_for_timeout(500)
    await pg.click('#list-tab-sm'); await pg.wait_for_timeout(400)
    h2s = await pg.evaluate(HEAD_JS)
    chk({'write visible in snowman tab': h2s['writeVisible'] and '편지 쓰기' in (h2s['writeText'] or ''), 'no overflow sm tab': h2s['headScrollW'] <= h2s['headClientW'] + 1},
        f'{label} [장한음 왕눈사람] 탭에서도 [편지 쓰기] 노출')
    await pg.click('#list-btn-write'); await pg.wait_for_timeout(700)
    d2 = await pg.evaluate(DECO_JS); res['writeSnowman'] = d2
    chk({'list closed': not d2['listOpen'], 'deco open': d2['decoOpen'], 'target snowman': d2['tgtSnowmanOn'] and not d2['tgtTreeOn'],
         'compose fields visible': d2['nickVis'] and d2['msgVis'] and d2['submitVis'], 'ornaments unchanged': d2['nOrn'] == orn0},
        f'{label} [장한음 왕눈사람] 편지 쓰기 → #deco(왕눈사람)')
    await pg.click('#deco-close'); await pg.wait_for_timeout(300)

    # 5) 탭 원복(전체) + ✕ 닫기 확인
    await pg.evaluate("() => window.__WT.openList('all')"); await pg.wait_for_timeout(300)
    await pg.click('#list-tab-all'); await pg.wait_for_timeout(200)
    await pg.click('#list-close'); await pg.wait_for_timeout(300)
    res['closedOK'] = await pg.evaluate("() => !document.getElementById('list').classList.contains('open')")

    res['writes'] = list(STATE['writes'])
    ornWrites = [w for w in STATE['writes'] if 'winter_tree_ornaments' in w['url']]
    res['ornWrites'] = ornWrites
    res['err'] = {'pageerror': len(errs), 'console_error': len(cerr), 'http_bad': len(bad)}
    if errs or cerr or bad: res['errDetail'] = {'e': errs[:3], 'c': cerr[:6], 'b': bad[:6]}
    chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(bad) == 0,
         'no ornament-table writes': len(ornWrites) == 0, 'closed': res['closedOK']},
        f'{label} 오류 0 · winter_tree_ornaments 쓰기 0 (다른 배경 쓰기 {len(STATE["writes"])-len(ornWrites)}건은 전부 스텁)')
    if errs or cerr or bad: print(json.dumps(res.get('errDetail'), ensure_ascii=False), flush=True)
    await ctx.close()
    return res


async def main():
    static_checks()
    out = {}
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as p:
        for key, label, vp, is_mob in [('mobile', '모바일390', {'width': 390, 'height': 844}, True), ('desktop', '데스크톱1280', {'width': 1280, 'height': 800}, False)]:
            if SECT not in ('all', key): continue
            STATE['writes'].clear()
            br = await p.chromium.launch(headless=True, args=BR_ARGS)
            try:
                out[key] = await run_view(label, vp, is_mob, br)
            finally:
                await br.close()
            json.dump({key: out[key]}, open(f'{OUT}/result_{key}.json', 'w'), ensure_ascii=False, indent=1)
    json.dump(out, open(f'{OUT}/result.json', 'w'), ensure_ascii=False, indent=1)
    print('SUMMARY', json.dumps({'mode': MODE, 'pass': sum(1 for _, o in FAILS if o), 'fail': sum(1 for _, o in FAILS if not o)}, ensure_ascii=False))
    print('DONE', MODE)

asyncio.run(main())

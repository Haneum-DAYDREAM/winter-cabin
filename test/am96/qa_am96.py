"""am96 검증 — 🎧 BGM 미니 필 위로 이동 + 10초 자동 숨김
 · 모바일(≤430px): #bgm-now-pill 이 .topbar 바로 아래(3번째 줄)가 아니라 2번째 줄(콘서트장 버튼·프로필/음소거 아이콘과 같은 줄) 중앙
 · 데스크톱(1280×800): .topbar 바로 아래 중앙 유지
 · 곡 시작·전환·라디오 복귀 뒤 10초만 표시 → opacity 페이드아웃 · pointer-events:none
 · 전광판/콘서트 소리 양보 시 즉시 숨김(기존 동일) · 탭 시 #bgm-sheet 열림 유지
 · am94/am95 기존 기능(19곡 셔플 동기화·기본 ON·복주머니 8곳 히트박스·비번·불꽃 완화·세로 TV 16편) 무손상

usage: python3 test/am96/qa_am96.py [local|live]
- /rest/v1/** 는 전부 mock store → 실 DB 쓰기 0건
"""
import os, sys, json, asyncio, time, hashlib, urllib.request, urllib.parse, subprocess, re
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import CFG, launch, PORT, WS_BLOCK
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'
LVER = '20270101am96'
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
OUT = ROOT + '/test/am96/'
SHOT = '/workspace/work/_am96/shots/'
os.makedirs(SHOT, exist_ok=True)
DL = '/workspace/downloads/'
os.makedirs(DL, exist_ok=True)

RES = []
def chk(name, ok, info=''):
    RES.append({'name': name, 'ok': bool(ok), 'info': str(info)[:1500]})
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:500] if info != '' else ''), flush=True)


def serve_range(port=PORT):
    """Range 요청을 지원하는 정적 서버 (라디오 시크 검증용)"""
    import http.server, functools, threading
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def send_head(self):
            rng = self.headers.get('Range')
            path = self.translate_path(self.path)
            if rng and not os.path.isdir(path):
                m = re.match(r'bytes=(\d*)-(\d*)$', rng.strip())
                try: f = open(path, 'rb')
                except OSError:
                    self.send_error(404); return None
                size = os.fstat(f.fileno()).st_size
                if not m:
                    f.close(); return super().send_head()
                if m.group(1):
                    start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else size - 1
                else:
                    start = max(0, size - int(m.group(2))); end = size - 1
                end = min(end, size - 1)
                if start > end or start >= size:
                    f.close(); self.send_error(416); return None
                self.send_response(206)
                self.send_header('Content-type', self.guess_type(path))
                self.send_header('Accept-Ranges', 'bytes')
                self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
                self.send_header('Content-Length', str(end - start + 1))
                self.end_headers()
                self._range = (start, end)
                f.seek(start)
                return f
            try:
                f = super().send_head()
                if f and hasattr(f, 'seek'):
                    try: self.send_header('Accept-Ranges', 'bytes')
                    except Exception: pass
                return f
            except Exception:
                return super().send_head()
        def copyfile(self, source, outputfile):
            rg = getattr(self, '_range', None)
            if not rg:
                return super().copyfile(source, outputfile)
            remaining = rg[1] - rg[0] + 1
            while remaining > 0:
                buf = source.read(min(65536, remaining))
                if not buf: break
                try: outputfile.write(buf)
                except Exception: break
                remaining -= len(buf)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    h = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=ROOT))
    threading.Thread(target=h.serve_forever, daemon=True).start()
    time.sleep(0.5)


# ---------------- mock store (실 DB 쓰기 0) ----------------
def mk_store():
    return {'writes': [], 'deletes': [], 'posts': [], 'leaks': []}


def make_route(store):
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u:
            await route.continue_(); return
        if mt in ('POST', 'PATCH', 'DELETE'):
            store['posts'].append({'m': mt, 'mock': True, 'kind': (lambda b: (b or {}).get('kind') if isinstance(b, dict) else None)(json.loads(request.post_data) if request.post_data and request.post_data.strip().startswith('{') else {}), 'url': u[-90:], 'raw': (request.post_data or '')[:200]})
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    return _route


async def new_page(br, store, vp=None, mobile=False, owner='', base=None, live=False):
    kw = dict(viewport=vp or {'width': 1280, 'height': 800})
    if mobile: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    errs, cerrs, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}')
          if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '127.0.0.1' in r.url) else None)
    pg.on('request', lambda r: store['leaks'].append(r.url[:140]) if ('supabase.co' in r.url and '/rest/v1/' not in r.url) else None)
    await pg.route('**/rest/v1/**', make_route(store))
    await pg.add_init_script(WS_BLOCK)
    if owner:
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    if live:
        url = f'{LIVE}?v={LVER}'
    else:
        url = f'http://127.0.0.1:{PORT}/index.html?v={LVER}'
    t0 = time.time()
    await pg.goto(url, wait_until='domcontentloaded', timeout=180000)
    await pg.wait_for_timeout(2600)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception as e:
        print('  intro err', e)
    print(f'  [page ready {time.time()-t0:.1f}s]', flush=True)
    # 입장 직후부터 첫 reveal(실제 재생 시작) 순간을 바로 잡는다 — 타이머 10초를 정확히 재려면 놓치면 안 된다
    reveal_at = None
    k = 0
    while time.time() - t0 < 75:
        p = await pg.evaluate(PILL)
        if p and p['vis'] and not p['hidden'] and p['revealInMs'] > 9200:
            now = await page_now(pg)
            reveal_at = now - (p['showMs'] - p['revealInMs'])
            break
        if k % 6 == 0:
            try:
                if await pg.is_visible('#update-notice-modal.open'):
                    await pg.click('#un-close')
            except Exception: pass
        k += 1
        await pg.wait_for_timeout(70)
    print(f'  [first reveal at {time.time()-t0:.1f}s]', flush=True)
    try:
        if await pg.is_visible('#update-notice-modal.open'):
            await pg.click('#un-close'); await pg.wait_for_timeout(150)
    except Exception: pass
    return ctx, pg, errs, cerrs, bad, reveal_at


PILL = "() => window.__wcBgm ? window.__wcBgm.pill() : null"
RECTS = """() => {
  const R = (el) => { const r = el.getBoundingClientRect(); return { x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1), left:+r.left.toFixed(1), top:+r.top.toFixed(1), right:+r.right.toFixed(1), bottom:+r.bottom.toFixed(1) }; };
  const vis = (el) => { const s = getComputedStyle(el); if (s.display === 'none' || s.visibility === 'hidden') return false; const r = el.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
  const out = [];
  document.querySelectorAll('.topbar button, .topbar a, #concert-btn, #concert-song-btn, #concert-tv-btn, #popcorn-btn, #cake-eat-btn, #firework-btn, #ny-btn').forEach((el) => {
    if (el.id === 'bgm-now-pill') return;
    if (!vis(el)) return;
    out.push(Object.assign({ id: el.id || el.className || el.tagName }, R(el)));
  });
  const pill = document.getElementById('bgm-now-pill');
  const hint = document.getElementById('hint');
  const hintVis = hint && getComputedStyle(hint).opacity !== '0' && vis(hint);
  const hcs = hint ? getComputedStyle(hint) : null;
  return { vw: innerWidth, vh: innerHeight, topbar: R(document.querySelector('.topbar')), snow: R(document.getElementById('snow-pill')),
    concert: (vis(document.getElementById('concert-btn')) ? R(document.getElementById('concert-btn')) : null),
    profile: R(document.getElementById('btn-profile')), sound: R(document.getElementById('btn-sound')),
    pill: R(pill), hint: hintVis ? Object.assign(R(hint), { op: hcs.opacity }) : null, obstacles: out };
}"""

def overl(a, b):
    ix = max(0, min(a['x'] + a['w'], b['x'] + b['w']) - max(a['x'], b['x']))
    iy = max(0, min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y']))
    if ix > 0.5 and iy > 0.5:
        return (round(ix, 1), round(iy, 1))
    return None

def hits_of(rc):
    hits = []
    for o in rc['obstacles']:
        h = overl(rc['pill'], o)
        if h: hits.append((o['id'], h[0], h[1]))
    if rc.get('hint'):
        h = overl(rc['pill'], rc['hint'])
        if h: hits.append(('hint', h[0], h[1]))
    return hits


async def shot(pg, path):
    """헤드리스 WebGL 페이지에서 가끔 나는 captureScreenshot 오류를 다시 시도"""
    for i in range(4):
        try:
            await pg.screenshot(path=path)
            return True
        except Exception as e:
            print('  [shot retry]', str(e)[:120], flush=True)
            await pg.wait_for_timeout(400)
    return False

async def wait_pill_hidden(pg, max_s=45):
    """표시 중인 미니 필이 10초 타이머 만료로 숨을 때까지 기다린다(vis false → 페이드·정리 뒤 최종 상태).
       기다리는 사이 곡이 바뀌면(라디오 곡 경계) 새 타이머가 시작된 것이므로 새 기준으로 다시 잰다.
       덧붙이는 값: _delta = 목표 숨김 시각 대비 실제 ms · _changed = 기다리는 동안 곡이 바뀐 횟수"""
    f = await pg.evaluate("() => ({ now: Date.now(), p: window.__wcBgm ? window.__wcBgm.pill() : null })")
    key = f['p']['key']; deadline = f['now'] + f['p']['revealInMs']; changed = 0
    t0 = time.time()
    while time.time() - t0 < max_s:
        p = await pg.evaluate(PILL)
        if p['key'] != key:
            key = p['key']; changed += 1
            n2 = await pg.evaluate("() => ({ now: Date.now(), p: window.__wcBgm.pill() })")
            deadline = n2['now'] + n2['p']['revealInMs']
        if not p['vis']:
            break
        await pg.wait_for_timeout(150)
    t_hide = await page_now(pg)
    for _ in range(30):
        await pg.wait_for_timeout(120)
        p = await pg.evaluate(PILL)
        if p['hidden'] is True: break
    p['_delta'] = int(t_hide - deadline); p['_changed'] = changed
    return p

async def page_now(pg):
    return await pg.evaluate("() => Date.now()")

async def wait_fresh_reveal(pg, timeout_s=45):
    """미니 필이 새로 보이기 시작(vis · revealInMs 거의 10000)한 순간의 페이지 시각(ms)을 돌려준다"""
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        p = await pg.evaluate(PILL)
        if p and p['vis'] and not p['hidden'] and p['revealInMs'] > 9300:
            now = await page_now(pg)
            return now - (p['showMs'] - p['revealInMs'])
        await pg.wait_for_timeout(90)
    return None

async def dismiss_notice(pg):
    try:
        if await pg.is_visible('#update-notice-modal.open'):
            await pg.click('#un-close')
            await pg.wait_for_timeout(150)
    except Exception:
        pass

async def sleep_until(pg, target_ms):
    for _ in range(60):
        now = await page_now(pg)
        rem = target_ms - now
        if rem <= 0: break
        if rem <= 600:
            await pg.wait_for_timeout(int(rem))
        else:
            await dismiss_notice(pg)
            await pg.wait_for_timeout(min(rem - 450, 900))
    await dismiss_notice(pg)

async def tap_pill(pg, touch=False):
    """필 중심을 실제 좌표로 탭 (Playwright locator 클릭은 무거운 WebGL 페이지에서 10초를 넘겨 버림)"""
    c = await pg.evaluate("""() => { const el = document.getElementById('bgm-now-pill'); const r = el.getBoundingClientRect();
        const x = r.x + r.width / 2, y = r.y + r.height / 2; const t = document.elementFromPoint(x, y);
        return { x: x, y: y, hit: !!(t && t.closest && t.closest('#bgm-now-pill')) }; }""")
    if touch:
        await pg.touchscreen.tap(c['x'], c['y'])
    else:
        await pg.mouse.click(c['x'], c['y'])
    return c

async def wait_opaque(pg, max_ms=6000):
    """헤드리스에서 opacity 페이드인이 프레임 지연으로 늦을 수 있어 0.9 이상이 될 때까지 잠깐 기다린다"""
    t0 = time.time()
    p = await pg.evaluate(PILL)
    while time.time() - t0 < max_ms / 1000:
        if p and p['opacity'] >= 0.9: break
        await pg.wait_for_timeout(120)
        await dismiss_notice(pg)
        p = await pg.evaluate(PILL)
    return p


# ---------------- static ----------------
def static_checks():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    js = open(os.path.join(ROOT, 'main.js'), encoding='utf-8').read()
    chk('정적: index.html→main.js 캐시버스터 ?v=20270101am96', f'main.js?v={LVER}' in html)
    chk('정적: main.js→world.js 캐시버스터 ?v=20270101am96', f"./world.js?v={LVER}" in js)
    chk('정적: am95 캐시버스터(am95) 잔존 없음', 'v=20270101am95' not in html and 'v=20270101am95' not in js)
    chk('정적: 미니 필 10초 상수 BGM_PILL_SHOW_MS = 10000', 'const BGM_PILL_SHOW_MS = 10000;' in js)
    chk('정적: 필 타이머·복귀 변수(bgmPillRevealUntil · bgmPillKey · bgmPillWasAudible) · layoutBgmNowPill()', all(k in js for k in ('bgmPillRevealUntil', 'bgmPillKey', 'bgmPillWasAudible', 'function layoutBgmNowPill()', "matchMedia('(max-width: 430px)')")))
    chk('정적: CSS — 숨김 기본 opacity:0 · pointer-events:none · transition:opacity', '.bgm-now-pill{' in html and 'opacity:0; transition:opacity .55s ease' in html and 'pointer-events:none;\n' in html)
    chk('정적: CSS — .hud .bgm-now-pill (pointer-events:none) · .vis (pointer-events:auto · opacity:.94) 우선', '.hud .bgm-now-pill{ pointer-events:none; }' in html and '.hud .bgm-now-pill.vis{ pointer-events:auto; opacity:.94; }' in html)
    chk('정적: CSS — 모바일 .row2 배치(translate(-50%,-50%)) · 힌트 기본 top ≤430', '.bgm-now-pill.row2{' in html and 'translate(-50%,-50%)' in html and '@media (max-width: 430px){\n    .hint{ top:calc(var(--safe-t) + 96px); }' in html)
    chk('정적: 미니 필 탭 → onGramophoneTap(#bgm-sheet) 유지', "_bp.addEventListener('click', (e) => { e.stopPropagation(); try { onGramophoneTap(); } catch (e2) {} })" in js)
    # am94/am95 유지
    m = re.search(r'const REELS_BGM_TRACKS = \[(.*?)\n\];', js, re.S)
    arr = m.group(1) if m else ''
    chk('유지(am94): REELS_BGM_TRACKS 19곡 모두 assets/bgm_album', len(re.findall(r"src: '\./assets/bgm_album/", arr)) == 19)
    mm = re.search(r'const VERTICAL_TV_PLAYLIST = \[(.*?)\n\];', js, re.S)
    vids = re.findall(r"src: 'tv_vertical_(\d+)\.mp4'", mm.group(1) if mm else '')
    chk('유지(am94): VERTICAL_TV_PLAYLIST 16편 (01~16)', vids == [f'{i:02d}' for i in range(1, 17)], len(vids))
    chk('유지(am94): 소원 비번 input type=password · SHA-256 pwHash', 'id="wish-pw" type="password"' in html and "crypto.subtle.digest('SHA-256'" in js and 'pwHash' in js)
    chk('유지(am95): 복주머니 투명 히트박스(wishHitbox · colorWrite false · depthWrite false)', all(k in open(os.path.join(ROOT, 'world.js'), encoding='utf-8').read() for k in ('wishHitbox', 'colorWrite', 'depthWrite')))
    chk('유지(am95): 불꽃 완화 상수(0.108·0.152) 유지', '0.108' in js and '0.152' in js)


# ---------------- browser QA ----------------
async def browser_local():
    store = mk_store()
    async with async_playwright() as p:
        br = await launch(p)
        # ===== 1) 데스크톱 1280×800 =====
        ctx, pg, errs, cerrs, bad, trev = await new_page(br, store, owner='omxqaam96owner1')
        chk('시작1: 첫 재생 시작 → 미니 필 10초 타이머 시작(새 reveal)', trev is not None, {'trev': trev})
        st0 = await pg.evaluate("() => ({ st: window.__wcBgm.state(), pill: window.__wcBgm.pill() })")
        chk('시작1-b: reveal 은 실제 재생(음소거 아님·paused 아님) 중에 시작 · showMs=10000', st0['st']['paused'] is False and st0['st']['muted'] is False and st0['pill']['showMs'] == 10000 and st0['pill']['wasAudible'] is True, {'bgm': {k: st0['st'][k] for k in ('paused', 'muted', 'src')}, 'pill': st0['pill']})
        chk('시작1-c: 첫 표시 제목 = 현재 곡 제목', st0['pill']['title'] == st0['st']['title'], {'pillTitle': st0['pill']['title'], 'bgmTitle': st0['st']['title']})
        # 표시 중(≈1초) 실제 좌표 탭 → #bgm-sheet 열림 유지 (스크린샷보다 먼저 — 헤드리스 스크린샷이 느려 10초를 넘기지 않게)
        await sleep_until(pg, trev + 900)
        tc = await tap_pill(pg)
        await pg.wait_for_timeout(350)
        opened = await pg.evaluate("() => document.getElementById('bgm-sheet').classList.contains('open')")
        chk('데스크톱: 필 탭 → 음악 선택(#bgm-sheet) 팝업 열림 유지', opened and tc['hit'], tc)
        await pg.evaluate("() => document.getElementById('bgm-close-x').click()")
        await pg.wait_for_timeout(200)
        await sleep_until(pg, trev + 2000)
        p2 = await wait_opaque(pg)
        rc = await pg.evaluate(RECTS)
        hits = hits_of(rc)
        el_at = await pg.evaluate("""() => { const el = document.getElementById('bgm-now-pill'); const r = el.getBoundingClientRect(); const t = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2); return t ? (t.id || t.className || t.tagName) : null; }""")
        chk('데스크톱 t≈2s: 필 표시(.vis · hidden false · opacity≈.94 · pointer-events auto)', p2['vis'] and not p2['hidden'] and p2['opacity'] >= 0.9 and p2['pe'] == 'auto', {k: p2[k] for k in ('vis', 'hidden', 'opacity', 'pe', 'revealInMs')})
        chk('데스크톱 t≈2s: .topbar 바로 아래 중앙(top:100%+4px · row2 아님) · 겹침 0', (not p2['row2']) and abs(rc['pill']['y'] - (rc['topbar']['bottom'] + 4)) <= 1.2 and abs((rc['pill']['x'] + rc['pill']['w'] / 2) - rc['vw'] / 2) <= 0.8 and len(hits) == 0, {'pill': rc['pill'], 'topbar': rc['topbar'], 'hits': hits})
        chk('데스크톱 t≈2s: 필 중심 elementFromPoint = 필(자식 포함) — 클릭 가능', el_at in ('bgm-now-pill', 'bgm-now-title', 'bp-note', 'SPAN'), el_at)
        await shot(pg, SHOT + 'desktop_1280_t2.png')
        # 10초 타이머 만료 → 페이드아웃(.55s) → 숨김 (t≈11.5s)
        css_tr = await pg.evaluate("() => { const cs = getComputedStyle(document.getElementById('bgm-now-pill')); return { prop: cs.transitionProperty, dur: cs.transitionDuration }; }")
        p11 = await wait_pill_hidden(pg)
        pcx = rc['pill']['x'] + rc['pill']['w'] / 2; pcy = rc['pill']['y'] + rc['pill']['h'] / 2
        el_at11 = await pg.evaluate("([x, y]) => { const t = document.elementFromPoint(x, y); return t ? (t.id || t.className || t.tagName) : null; }", [pcx, pcy])
        chk('데스크톱: 10초 만료 시각에 맞춰 숨김(목표 대비 -600~+1500ms) · CSS opacity transition(페이드아웃 .55s)', -600 <= p11['_delta'] <= 1500 and 'opacity' in css_tr['prop'] and css_tr['dur'] == '0.55s', {'delta_ms': p11['_delta'], 'changed': p11['_changed'], 'css': css_tr})
        chk('데스크톱 t≈11.5s: 숨김 완료 — opacity 0 · pointer-events none · hidden true · aria-hidden', p11['opacity'] <= 0.01 and p11['pe'] == 'none' and p11['hidden'] is True and p11['ariaHidden'] == 'true', {k: p11[k] for k in ('vis', 'hidden', 'opacity', 'pe', 'ariaHidden')})
        chk('데스크톱 t≈11.5s: 숨은 필은 탭을 가로채지 않음(elementFromPoint ≠ 필)', el_at11 != 'bgm-now-pill' and el_at11 not in ('bgm-now-title', 'bp-note'), el_at11)
        base = await pg.evaluate("() => ({ st: window.__wcBgm.state(), radio: window.__wcBgm.radio(), order: window.__wcBgm.orderCheck(), a: window.__WT.outdoorAudioState(), tv: window.__WT.verticalTvList(), pw: document.getElementById('wish-pw') ? document.getElementById('wish-pw').type : null })")
        chk('유지: 광장 BGM 기본 ON(재생·음소거 해제·bgm_album) · paused/muted', base['st']['musicOn'] and base['st']['paused'] is False and base['st']['muted'] is False and str(base['st']['src']).startswith('bgm_album/'), {k: base['st'][k] for k in ('musicOn', 'paused', 'muted', 'src', 'title')})
        chk('유지: 19곡 셔플 라디오 동기화(order n=19 unique=19 sameSet isShuffled)', base['order']['n'] == 19 and base['order']['unique'] == 19 and base['order']['sameSet'] and base['order']['isShuffled'] and base['radio']['sync'] is True, base['order'])
        chk('유지: 전광판 소리 OFF · 콘서트장 소리 OFF 기본', base['a']['tvUserWantSound'] is False and base['a']['tvMuted'] is True and base['a']['concSoundUserOn'] is False and base['a']['concMuted'] is True, {k: base['a'].get(k) for k in ('tvMuted', 'tvUserWantSound', 'concMuted', 'concSoundUserOn')})
        chk('유지: 세로 TV 16편(13~16 포함)', len(base['tv']) == 16 and base['tv'][15]['title'].startswith('2026 무대 연말결산'), len(base['tv']))
        chk('유지: 소원 비번 입력칸 type=password', base['pw'] == 'password', base['pw'])

        # ===== 2) 곡 전환 → 다시 10초 =====
        t_before = await pg.evaluate("() => window.__wcBgm.state().title")
        await pg.evaluate("() => document.getElementById('bgm-sheet').classList.add('open')")
        await pg.click('#bgm-next-btn')
        await pg.wait_for_timeout(150)
        t1 = await wait_fresh_reveal(pg, 12)
        pnext = await pg.evaluate("() => ({ st: window.__wcBgm.state(), pill: window.__wcBgm.pill() })")
        chk('전환1: 다음 곡 → 곡이 바뀌고 10초 타이머가 새로 시작', t1 is not None and pnext['st']['title'] != t_before and pnext['pill']['title'] == pnext['st']['title'] and pnext['pill']['revealInMs'] > 9300, {'before': t_before, 'after': pnext['st']['title'], 'pill': pnext['pill']['title'], 'revealInMs': pnext['pill']['revealInMs']})
        await sleep_until(pg, t1 + 2000)
        pn2 = await wait_opaque(pg)
        chk('전환2: 새 곡 t≈2s 다시 표시(opacity≥.9 · pe auto)', pn2['vis'] and pn2['opacity'] >= 0.9 and pn2['pe'] == 'auto', {k: pn2[k] for k in ('vis', 'opacity', 'pe', 'revealInMs')})
        pn3 = await wait_pill_hidden(pg)
        chk('전환3: 새 곡도 10초 뒤 숨김(opacity 0 · pe none · hidden)', pn3['opacity'] <= 0.01 and pn3['pe'] == 'none' and pn3['hidden'] is True and -600 <= pn3['_delta'] <= 1500, {k: pn3[k] for k in ('vis', 'hidden', 'opacity', 'pe', '_delta')})
        chk('콘솔/오류(데스크톱): pageerror 0 · console error 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2]})
        await ctx.close()

        # ===== 3) 전광판 소리 ON(즉시 숨김) → OFF(라디오 복귀 → 다시 10초) =====
        ctx2, pg2, errs2, cerrs2, bad2, tr2 = await new_page(br, store, owner='omxqaam96owner2')
        chk('복귀0: 새 페이지 첫 재생 표시', tr2 is not None)
        await sleep_until(pg2, tr2 + 2000)
        await wait_opaque(pg2)
        # 전광판 소리 ON
        await pg2.click('#btn-sound')
        await pg2.wait_for_timeout(700)
        y1 = await pg2.evaluate("() => window.__wcBgm.pill()")
        chk('복귀1: 전광판 소리 ON → 미니 필 즉시 숨김(기존 동일 · hidden true · vis false · pe none)', y1['hidden'] is True and y1['vis'] is False and y1['pe'] == 'none', {k: y1[k] for k in ('hidden', 'vis', 'pe', 'opacity')})
        await pg2.click('#btn-sound')
        tr3 = await wait_fresh_reveal(pg2, 15)
        y2 = await pg2.evaluate("() => ({ a: window.__WT.outdoorAudioState(), st: window.__wcBgm.state(), pill: window.__wcBgm.pill() })")
        chk('복귀2: 전광판 소리 OFF → 광장 BGM 복귀하며 미니 필 다시 10초 표시', tr3 is not None and y2['a']['tvUserWantSound'] is False and y2['st']['paused'] is False and y2['st']['muted'] is False and y2['pill']['title'] == y2['st']['title'] and y2['pill']['vis'] is True, {'tvWant': y2['a']['tvUserWantSound'], 'bgm': {k: y2['st'][k] for k in ('paused', 'muted', 'title')}, 'pill': {k: y2['pill'][k] for k in ('vis', 'title', 'revealInMs')}})
        await sleep_until(pg2, tr3 + 2000)
        y3 = await wait_opaque(pg2)
        chk('복귀3: 복귀 t≈2s 표시(opacity≥.9 · pe auto)', y3['vis'] and y3['opacity'] >= 0.9 and y3['pe'] == 'auto', {k: y3[k] for k in ('vis', 'opacity', 'pe', 'revealInMs')})
        y4 = await wait_pill_hidden(pg2)
        chk('복귀4: 복귀 뒤에도 10초 만에 숨김(opacity 0 · pe none)', y4['opacity'] <= 0.01 and y4['pe'] == 'none' and y4['vis'] is False and -600 <= y4['_delta'] <= 1500, {k: y4[k] for k in ('vis', 'hidden', 'opacity', 'pe', '_delta')})
        chk('콘솔/오류(복귀 씬): pageerror 0 · console error 0 · 4xx/5xx 0', len(errs2) == 0 and len(cerrs2) == 0 and len(bad2) == 0, {'errs': errs2[:2], 'cerrs': cerrs2[:2], 'bad': bad2[:2]})
        await ctx2.close()

        # ===== 4) 모바일 390×844 · 402×874 · 430×932 (+375 여유) =====
        for i, (w, h, tag) in enumerate([(390, 844, '390'), (402, 874, '402'), (430, 932, '430'), (375, 812, '375'), (402, 700, '402short')]):
            ctxm, pgm, errsm, cerrsm, badm, trm = await new_page(br, store, vp={'width': w, 'height': h}, mobile=True, owner=f'omxqaam96mob{i}')
            if trm is None:
                chk(f'모바일 {w}×{h}: 첫 재생 표시', False)
                await ctxm.close(); continue
            opened_m = None; tcm = None
            if tag == '390':
                # 표시 중(≈1초) 실제 터치 탭 → 팝업 열림 유지 (스크린샷보다 먼저)
                await sleep_until(pgm, trm + 900)
                tcm = await tap_pill(pgm, touch=True)
                await pgm.wait_for_timeout(450)
                opened_m = await pgm.evaluate("() => document.getElementById('bgm-sheet').classList.contains('open')")
                await pgm.evaluate("() => document.getElementById('bgm-close-x').click()")
                await pgm.wait_for_timeout(200)
            await sleep_until(pgm, trm + 2000)
            pm2 = await wait_opaque(pgm)
            rcm = await pgm.evaluate(RECTS)
            hitsm = hits_of(rcm)
            cx = rcm['pill']['x'] + rcm['pill']['w'] / 2
            chk(f'모바일 {w}×{h} t≈2s: 필 표시(.vis · opacity≥.9 · pe auto) · 제목 = 현재 곡', pm2['vis'] and pm2['opacity'] >= 0.9 and pm2['pe'] == 'auto' and pm2['title'] == (await pgm.evaluate("() => window.__wcBgm.state().title")), {k: pm2[k] for k in ('vis', 'opacity', 'pe', 'title', 'row2', 'top', 'maxW')})
            chk(f'모바일 {w}×{h} t≈2s: 겹침 0 (콘서트장 버튼 · 프로필/음소거 아이콘 · 상단 HUD · 안내문구)', len(hitsm) == 0, {'pill': rcm['pill'], 'concert': rcm['concert'], 'profile': rcm['profile'], 'sound': rcm['sound'], 'hits': hitsm})
            snow = rcm['snow']
            chk(f'모바일 {w}×{h}: 30/30 눈송이 배지 아래 · 가로 중앙 정렬(±1px) · 화면 안', rcm['pill']['y'] >= snow['bottom'] and abs(cx - rcm['vw'] / 2) <= 1.0 and rcm['pill']['x'] >= 0 and rcm['pill']['x'] + rcm['pill']['w'] <= rcm['vw'], {'pill': rcm['pill'], 'snow': snow, 'cx': round(cx, 1), 'mid': rcm['vw'] / 2})
            if tag in ('390', '402', '430'):
                cb = rcm['concert']
                same_line = cb is not None and rcm['pill']['y'] < cb['bottom'] and (rcm['pill']['y'] + rcm['pill']['h']) > cb['top']
                chk(f'모바일 {w}×{h}: 콘서트장 버튼과 같은 줄(2번째 줄) 중앙으로 올라감 — 이전 3번째 줄(topbar 아래) 아님', same_line and pm2['row2'] is True and rcm['pill']['y'] < rcm['topbar']['bottom'] + 30, {'pillY': rcm['pill']['y'], 'concert': cb, 'topbar': rcm['topbar'], 'row2': pm2['row2']})
            if rcm.get('hint'):
                hy = rcm['hint']
                chk(f'모바일 {w}×{h}: #hint 안내문구가 미니 필·콘서트장 버튼과 안 겹침', overl(hy, rcm['pill']) is None and (rcm['concert'] is None or overl(hy, rcm['concert']) is None), {'hint': hy, 'pill': rcm['pill'], 'concert': rcm['concert']})
            if tag == '402':
                # 실기기처럼 .topright 가 줄바꿈(윗줄: 배지·아이콘 / 아랫줄: 👤·🔇)되는 배치를 흉내 내 2번째 줄 배치 검증
                await pgm.evaluate("""() => { const st = document.createElement('style'); st.id = 'qa-wrap'; st.textContent = '@media (max-width:430px){ .topright{ max-width:215px; } }'; document.head.appendChild(st); }""")
                await pgm.wait_for_timeout(700)
                rw = await pgm.evaluate(RECTS)
                pw = await pgm.evaluate(PILL)
                hw = hits_of(rw)
                cw = rw['pill']['x'] + rw['pill']['w'] / 2
                prof_r2 = rw['profile']['top'] > rw['topbar']['top'] + 20
                chk('모바일 402(줄바꿈 흉내) t≈2s: 윗줄에 👤·🔇 내려간 2줄 .topbar 에서도 2번째 줄 중앙 · 겹침 0', prof_r2 and pw['row2'] is True and len(hw) == 0 and abs(cw - rw['vw'] / 2) <= 1.0 and rw['pill']['right'] < rw['profile']['left'] and rw['pill']['left'] > rw['concert']['right'] and rw['pill']['top'] >= rw['topbar']['top'] + 20, {'pill': rw['pill'], 'concert': rw['concert'], 'profile': rw['profile'], 'sound': rw['sound'], 'hits': hw, 'profileRow2': prof_r2})
                await shot(pgm, SHOT + 'mobile_402_wrapped_t2.png')
                await pgm.evaluate("() => { const st = document.getElementById('qa-wrap'); if (st) st.remove(); }")
                await pgm.wait_for_timeout(500)
            await shot(pgm, SHOT + f'mobile_{tag}_t2.png')
            if tag == '390':
                chk('모바일 390: 필 탭 → 음악 선택 팝업 열림 유지', bool(opened_m) and tcm['hit'], tcm)
                pm11 = await wait_pill_hidden(pgm)
                chk('모바일 390 t≈11.5s: 숨김 완료(opacity 0 · pe none · hidden true)', pm11['opacity'] <= 0.01 and pm11['pe'] == 'none' and pm11['hidden'] is True and -600 <= pm11['_delta'] <= 1500, {k: pm11[k] for k in ('vis', 'hidden', 'opacity', 'pe', '_delta')})
                await shot(pgm, SHOT + 'mobile_390_t115.png')
            chk(f'콘솔/오류(모바일 {w}): pageerror 0 · console error 0 · 4xx/5xx 0', len(errsm) == 0 and len(cerrsm) == 0 and len(badm) == 0, {'errs': errsm[:2], 'cerrs': cerrsm[:2], 'bad': badm[:2]})
            await ctxm.close()
        await br.close()
    return store


async def browser_live():
    store = mk_store()
    # md5 일치 + HTTP 200
    for f in ('index.html', 'main.js', 'world.js'):
        rq = urllib.request.Request(f'{LIVE}{f}?v={LVER}', headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(rq, timeout=40) as r: remote = hashlib.md5(r.read()).hexdigest()
        loc = hashlib.md5(open(os.path.join(ROOT, f), 'rb').read()).hexdigest()
        chk(f'라이브 md5 일치: {f}', loc == remote, f'local={loc} remote={remote}')
    rq = urllib.request.Request(f'{LIVE}?v={LVER}', headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(rq, timeout=40) as r: page = r.read().decode('utf-8', 'ignore')
    chk('라이브 HTML 에 ?v=20270101am96 포함', f'main.js?v={LVER}' in page)

    async with async_playwright() as p:
        br = await launch(p)
        # 모바일 402×874 라이브
        ctx, pg, errs, cerrs, bad, tr = await new_page(br, store, vp={'width': 402, 'height': 874}, mobile=True, owner='omxqaam96live1', live=True)
        chk('라이브 모바일 402: 첫 재생 → 미니 필 10초 타이머 시작', tr is not None)
        await sleep_until(pg, tr + 2000)
        p2 = await wait_opaque(pg, 8000)
        rc = await pg.evaluate(RECTS)
        hits = hits_of(rc)
        chk('라이브 모바일 402 t≈2s: 표시(.vis · opacity≥.9 · pe auto) · 겹침 0 · 2번째 줄 중앙', p2['vis'] and p2['opacity'] >= 0.9 and p2['pe'] == 'auto' and len(hits) == 0 and p2['row2'] is True and abs((rc['pill']['x'] + rc['pill']['w'] / 2) - rc['vw'] / 2) <= 1.0, {'pill': rc['pill'], 'concert': rc['concert'], 'profile': rc['profile'], 'sound': rc['sound'], 'hits': hits, 'state': {k: p2[k] for k in ('vis', 'opacity', 'pe', 'row2', 'top', 'maxW', 'title')}})
        await shot(pg, DL + 'am96_live_mobile_pill.png')
        p11 = await wait_pill_hidden(pg)
        rcl = await pg.evaluate(RECTS)
        chk('라이브 모바일 402: 10초 만료 뒤 숨김(opacity 0 · pe none · hidden · 그 뒤 겹침 없음)', p11['opacity'] <= 0.01 and p11['pe'] == 'none' and p11['hidden'] is True and len(hits_of(rcl)) == 0, {k: p11[k] for k in ('vis', 'hidden', 'opacity', 'pe', '_delta', '_changed')})
        chk('라이브 모바일: 콘솔/오류 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2]})
        await ctx.close()

        # 데스크톱 1280×800 라이브
        ctxd, pgd, errsd, cerrsd, badd, trd = await new_page(br, store, vp={'width': 1280, 'height': 800}, owner='omxqaam96live2', live=True)
        chk('라이브 데스크톱: 첫 재생 → 미니 필 10초 타이머 시작', trd is not None)
        # 표시 중(≈1초) 실제 좌표 탭 → #bgm-sheet 열림
        await sleep_until(pgd, trd + 900)
        tcd = await tap_pill(pgd); await pgd.wait_for_timeout(400)
        chk('라이브 데스크톱: 필 탭 → #bgm-sheet 열림', await pgd.evaluate("() => document.getElementById('bgm-sheet').classList.contains('open')") and tcd['hit'], tcd)
        await pgd.evaluate("() => document.getElementById('bgm-close-x').click()")
        await sleep_until(pgd, trd + 2000)
        pd2 = await wait_opaque(pgd, 8000)
        rcd = await pgd.evaluate(RECTS)
        hitsd = hits_of(rcd)
        chk('라이브 데스크톱 1280 t≈2s: 표시 · .topbar 바로 아래 중앙 · 겹침 0', pd2['vis'] and pd2['opacity'] >= 0.9 and pd2['pe'] == 'auto' and (not pd2['row2']) and abs(rcd['pill']['y'] - (rcd['topbar']['bottom'] + 4)) <= 1.2 and len(hitsd) == 0, {'pill': rcd['pill'], 'topbar': rcd['topbar'], 'hits': hitsd})
        await shot(pgd, SHOT + 'live_desktop_1280_t2.png')
        # 다음 곡 → 다시 10초 (시트를 열고 다음 곡 버튼의 실제 핸들러를 누른다)
        tb = await pgd.evaluate("() => window.__wcBgm.state().title")
        await pgd.evaluate("() => { document.getElementById('bgm-sheet').classList.add('open'); document.getElementById('bgm-next-btn').click(); }")
        t1 = await wait_fresh_reveal(pgd, 15)
        await sleep_until(pgd, t1 + 2000)
        pn = await wait_opaque(pgd, 8000)
        await pgd.evaluate("() => document.getElementById('bgm-close-x').click()")
        chk('라이브: 다음 곡 전환 → 다시 표시(10초 새 타이머 · 제목 바뀜)', t1 is not None and pn['vis'] and pn['title'] != tb and pn['revealInMs'] > 6000, {'before': tb, 'after': pn['title'], 'revealInMs': pn['revealInMs']})
        pn3 = await wait_pill_hidden(pgd)
        chk('라이브: 전환된 곡도 10초 뒤 숨김(opacity 0 · pe none)', pn3['opacity'] <= 0.01 and pn3['pe'] == 'none' and -600 <= pn3['_delta'] <= 1500, {k: pn3[k] for k in ('vis', 'hidden', 'opacity', 'pe', '_delta')})
        chk('라이브 데스크톱: 콘솔/오류 0 · 4xx/5xx 0', len(errsd) == 0 and len(cerrsd) == 0 and len(badd) == 0, {'errs': errsd[:2], 'cerrs': cerrsd[:2], 'bad': badd[:2]})
        await ctxd.close()
        await br.close()
    chk('실 DB 쓰기 0건 — 모든 /rest/v1 쓰기는 mock 이 가로채 201 응답(실 supabase 도달 0)', len(store['leaks']) == 0 and all(p.get('mock') for p in store['posts']), {'posts': [(p['m'], p.get('kind')) for p in store['posts']], 'leaks': store['leaks'][:2]})
    return store


def main():
    if MODE == 'local':
        serve_range()
        static_checks()
        store = asyncio.run(browser_local())
        chk('실 DB 쓰기 0건 — 모든 /rest/v1 쓰기는 mock 이 가로채 201 응답(실 supabase 도달 0 · 소원 ny_wish 쓰기 0)', len(store['leaks']) == 0 and all(p.get('mock') for p in store['posts']) and not any(p.get('kind') == 'ny_wish_2027' for p in store['posts']), {'posts': [(p['m'], p.get('kind')) for p in store['posts']], 'leaks': store['leaks'][:2]})
    else:
        asyncio.run(browser_live())
    ok = sum(1 for r in RES if r['ok']); n = len(RES)
    json.dump({'mode': MODE, 'pass': ok, 'total': n, 'results': RES}, open(OUT + f'qa_am96_{MODE}.json', 'w'), ensure_ascii=False, indent=1)
    print(f'\n==== am96 {MODE} QA: {ok}/{n} PASS ====')
    for r in RES:
        if not r['ok']:
            print('FAIL ->', r['name'], '|', r['info'][:400])

if __name__ == '__main__':
    main()

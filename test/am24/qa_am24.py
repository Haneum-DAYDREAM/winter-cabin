"""am24 QA — 📸 눈밭 폴라로이드 실제 3D 화면 그대로 + 🧽 부분 지우개 / 🧹 전체 다 지우기
                     + 🧭 장한음 콘서트장 고정 방문 해제 + 🛷 썰매 하차 후 사라짐 수정

usage: python3 test/am24/qa_am24.py [local|live] [ver] [mobile|desktop|all]
  - 모바일 390×844 · 데스크톱 1280×800
  - Supabase 쓰기는 라우트로 전부 스텁(POST/PATCH/DELETE 201) → 실 DB 무변경
"""
import os, sys, json, struct, asyncio, threading, http.server, functools, base64
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8402
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261225am24'
SECT = (sys.argv[3] if len(sys.argv) > 3 else 'all').lower()
OUT = f'{ROOT}/test/am24/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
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
PTR_JS = """(a) => { const cv = document.getElementById('scene'); const t = a[0], id = a[1], x = a[2], y = a[3];
  const ev = new PointerEvent(t, { pointerId: id, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, bubbles: true, cancelable: true, button: 0, buttons: t === 'pointerup' ? 0 : 1 });
  cv.dispatchEvent(ev); }"""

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


def png_dims(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    return struct.unpack('>II', head[16:24])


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
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    if await pg.is_visible('#xmas-hour-banner'):
        await pg.evaluate("() => window.__wcXmas.end('timer')"); await pg.wait_for_timeout(400)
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
    for _ in range(4):
        try:
            if clip: await pg.screenshot(path=path, timeout=60000, clip=clip)
            else: await pg.screenshot(path=path, timeout=60000)
            return True
        except Exception as e:
            print('shot retry', str(e)[:80], flush=True); await pg.wait_for_timeout(1200)
    return False


async def stroke(pg, pid, p1, p2, steps=8):
    await pg.evaluate(PTR_JS, ['pointerdown', pid, p1['x'], p1['y']])
    for k in range(1, steps + 1):
        await pg.evaluate(PTR_JS, ['pointermove', pid, p1['x'] + (p2['x'] - p1['x']) * k / steps, p1['y'] + (p2['y'] - p1['y']) * k / steps])
    await pg.evaluate(PTR_JS, ['pointerup', pid, p2['x'], p2['y']])
    await pg.wait_for_timeout(220)


def static_checks():
    idx = open(f'{ROOT}/index.html').read(); mj = open(f'{ROOT}/main.js').read()
    a = mj.index('function sdMakePhotoDataUrl'); b = mj.index('function sdOpenPolaroidPhoto')
    sdphoto = mj[a:b]
    s1 = mj.index('function endSled'); e1 = mj.index('function updateRide', s1)
    endsled = mj[s1:e1]
    chk({'index main.js?v=am24': 'main.js?v=20261225am24' in idx, 'main.js world.js?v=am24': "world.js?v=20261225am24" in mj,
         'index no am23': '20261225am23' not in idx, 'main no am23': '20261225am23' not in mj,
         'sd photo uses captureSceneFrame': 'captureSceneFrame()' in sdphoto and 'shadeCv' not in sdphoto,
         'sd photo no old caption/border': 'Winter Daydream · 눈밭 그림' not in sdphoto and 'rgba(110,150,215,.6)' not in mj,
         'eraser button markup': 'id="sd-tool-eraser"' in idx and 'sdEraseDisc' in mj,
         'clear-all button text': 'id="sd-reset">🧹 전체 다 지우기' in idx and 'sd-confirm-yes">전체 다 지우기' in idx,
         'modal undo hint': '되돌리기로 다시 살릴 수 있어요' in idx,
         'sd-photo center crop': 'const srcY = (sdPhoto && ih > srcH)' in mj,
         'tour no hall stay/hop': "addStay('hall'" not in mj and 'addHop(' not in mj,
         'tour outdoor spots': all(x in mj for x in ["addStay('skate'", "addStay('vote'", "addStay('cake'", "addStay('board'", "addStay('plaza'"]),
         'npcConcertTick kept': 'function npcConcertTick' in mj and 'npcConcPlayerSeatIdx() >= 0' in mj,
         'sled endSled no hide': 'g.visible = false' not in endsled and 'sledReturnTimer' not in mj and 'updateSledReturns' in mj,
         'sled return loop call': mj.count('updateSledReturns(dt);') >= 2},
        'S 정적(버전·마크업·핵심 수정)')


SNOW_LAYOUT_JS = """() => { const bar = document.querySelector('.sd-bar'); const r = bar.getBoundingClientRect();
  const items = [...bar.querySelectorAll('button')].map(b => { const q = b.getBoundingClientRect(); return { id: b.id || b.dataset.stamp, t: b.textContent.trim(), x: +q.x.toFixed(1), y: +q.y.toFixed(1), w: +q.width.toFixed(1), h: +q.height.toFixed(1), r: +q.right.toFixed(1), b: +q.bottom.toFixed(1) }; });
  return { bar: { x: +r.x.toFixed(1), y: +r.y.toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1), r: +r.right.toFixed(1), b: +r.bottom.toFixed(1) }, vw: innerWidth, vh: innerHeight, items,
    sub: document.querySelector('.sd-sub').textContent }; }"""


async def snow_checks(pg, label, is_mobile, res):
    await pg.evaluate("() => window.__WT.teleport(64, -12.0)")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.__WT.snowDrawEnter(0)")
    await pg.wait_for_timeout(1500)

    lay = await pg.evaluate(SNOW_LAYOUT_JS)
    res['layout'] = lay
    items = {i['id']: i for i in lay['items']}
    bar = lay['bar']
    inside = all(it['x'] >= bar['x'] - 0.5 and it['r'] <= bar['r'] + 0.5 and it['y'] >= bar['y'] - 0.5 and it['b'] <= bar['b'] + 0.5 for it in lay['items'])
    def overlap(a, b):
        return not (a['r'] <= b['x'] + 0.5 or b['r'] <= a['x'] + 0.5 or a['b'] <= b['y'] + 0.5 or b['b'] <= a['y'] + 0.5)
    ids = list(items.keys())
    any_ov = any(overlap(items[ids[i]], items[ids[j]]) for i in range(len(ids)) for j in range(i + 1, len(ids)))
    tool_row_same_y = len({items[k]['y'] for k in ('sd-tool-twig', 'sd-tool-finger', 'sd-tool-eraser')}) == 1
    stamps = [items[k] for k in ('hoof', 'cat', 'dog', 'heart')]
    ys = sorted({s['y'] for s in stamps}); xs = sorted({s['x'] for s in stamps})
    stamps_2x2 = is_mobile and len(ys) == 2 and len(xs) == 2 and stamps[0]['y'] == stamps[1]['y'] and stamps[2]['y'] == stamps[3]['y'] and stamps[0]['x'] == stamps[2]['x'] and stamps[1]['x'] == stamps[3]['x']
    acts_same_y = len({items[k]['y'] for k in ('sd-undo', 'sd-reset', 'sd-photo')}) == 1
    chk({'bar in viewport': bar['x'] >= 0 and bar['r'] <= lay['vw'] + 0.5 and bar['b'] <= lay['vh'] + 0.5,
         'all inside bar': inside, 'no overlap': not any_ov, 'tools 1 row': tool_row_same_y,
         'stamps 2x2 (mobile)': (stamps_2x2 if is_mobile else len({s['y'] for s in stamps}) == 1),
         'acts 1 row': acts_same_y,
         'labels': '부분 지우개' in items['sd-tool-eraser']['t'] and '전체 다 지우기' in items['sd-reset']['t'] and '사진 저장' in items['sd-photo']['t'],
         'sub hints tools': '부분 지우개' in lay['sub'] and '전체 다 지우기' in lay['sub']},
        f'{label} 눈밭 툴바 배치 (bar {bar["w"]}×{bar["h"]} · 390 기준 한 줄/2×2)')
    if is_mobile:
        await shot(pg, f'{OUT}/am24_sd_bar.png')

    # --- 1) 그리기: 나뭇가지 / 손가락 / 도장 ---
    p1 = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.25, 0.34, 0)")
    p2 = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.75, 0.34, 0)")
    c0 = await pg.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
    await stroke(pg, 41, p1, p2, 10)
    c1 = await pg.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
    await pg.evaluate("() => document.getElementById('sd-tool-finger').click()")
    await pg.wait_for_timeout(150)
    t1 = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { tool: s.tool, on: s.toolOn, strokes: s.strokeCount }; }")
    q1 = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.28, 0.52, 0)")
    q2 = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.72, 0.52, 0)")
    await stroke(pg, 43, q1, q2, 10)
    c2 = await pg.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
    await pg.evaluate("() => document.querySelector('.sd-stamp[data-stamp=\"heart\"]').click()")
    await pg.wait_for_timeout(150)
    t2 = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { tool: s.tool, stamp: s.stamp, on: s.toolOn }; }")
    hs = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.5, 0.70, 0)")
    await pg.evaluate(PTR_JS, ['pointerdown', 44, hs['x'], hs['y']])
    await pg.evaluate(PTR_JS, ['pointerup', 44, hs['x'], hs['y']])
    await pg.wait_for_timeout(250)
    st3 = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { carved: s.heightStats.carved, stamps: s.stampCount, strokes: s.strokeCount, undo: s.undos }; }")
    res['draw'] = {'c0': c0, 'c1': c1, 'c2': c2, 'st3': st3, 't1': t1, 't2': t2}
    chk({'twig draws': c1 > c0 + 100, 'finger on': t1['tool'] == 'finger' and t1['on']['finger'] and not t1['on']['twig'],
         'finger draws more': c2 > c1 + 100, 'heart stamp active': t2['tool'] == 'stamp' and t2['stamp'] == 'heart' and t2['on']['stamps'] == ['heart'],
         'stamp placed': st3['stamps'] == 1 and st3['carved'] > c2, 'undo enabled': st3['undo']['has'] and not st3['undo']['btnDisabled']},
        f'{label} 그리기(나뭇가지·손가락·하트 도장) + 되돌리기 활성')

    # --- 2) 🧽 부분 지우개 ---
    await pg.evaluate("() => document.getElementById('sd-tool-eraser').click()")
    await pg.wait_for_timeout(200)
    te = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { tool: s.tool, on: s.toolOn }; }")
    oc1 = await pg.evaluate("() => window.__WT.snowDrawPixel(0.30, 0.34)")
    oc2 = await pg.evaluate("() => window.__WT.snowDrawPixel(0.50, 0.34)")
    ce = await pg.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
    e1 = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.42, 0.34, 0)")
    e2 = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.60, 0.34, 0)")
    await stroke(pg, 45, e1, e2, 8)
    ce2 = await pg.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
    ec1 = await pg.evaluate("() => window.__WT.snowDrawPixel(0.30, 0.34)")
    ec2 = await pg.evaluate("() => window.__WT.snowDrawPixel(0.50, 0.34)")
    fp = await pg.evaluate("() => window.__WT.snowDrawPixel(0.5, 0.52)")
    res['eraser'] = {'te': te, 'before': {'p030': oc1, 'p050': oc2, 'carved': ce}, 'after': {'p030': ec1, 'p050': ec2, 'carved': ce2, 'fingerLine': fp}}
    chk({'eraser tool on': te['tool'] == 'eraser' and te['on']['eraser'] and not te['on']['twig'] and not te['on']['finger'] and not te['on']['stamps'],
         'partial erase decreases carved': ce2 < ce - 200,
         'erased spot restored to snow': ec2 > 0.97 and oc2 < 0.5,
         'other drawing untouched': abs(ec1 - oc1) < 0.02 and ec1 < 0.9 and fp < 0.9,
         'undo depth grew': await pg.evaluate("() => window.__WT.snowDrawState().undos.depth") >= 4},
        f'{label} 🧽 부분 지우개 — 문지른 부분만 눈으로 덮고(0.50: {oc2}→{ec2}) 나머지 그림 유지(0.30: {oc1}→{ec1})')
    if is_mobile:
        await shot(pg, f'{OUT}/am24_sd_eraser.png')
    # 되돌리기(지우개)
    await pg.evaluate("() => document.getElementById('sd-undo').click()")
    await pg.wait_for_timeout(250)
    cu = await pg.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
    pu = await pg.evaluate("() => window.__WT.snowDrawPixel(0.50, 0.34)")
    chk({'undo restores erased': abs(cu - ce) <= 30 and abs(pu - oc2) < 0.03},
        f'{label} ↩ 되돌리기(지우개) — carved {ce2}→{cu} (원래 {ce})')

    # --- 3) 🧹 전체 다 지우기 (확인 모달 + 되돌리기 복구) ---
    await pg.evaluate("() => document.getElementById('sd-reset').click()")
    await pg.wait_for_timeout(300)
    cf = await pg.evaluate("""() => { const el = document.getElementById('sd-confirm'); const card = el.querySelector('.sd-confirm-card');
        return { on: el.classList.contains('on'), title: document.querySelector('.sd-confirm-title').textContent, msg: document.querySelector('.sd-confirm-msg').textContent,
          yes: document.getElementById('sd-confirm-yes').textContent, no: document.getElementById('sd-confirm-no').textContent, aria: el.getAttribute('aria-label') }; }""")
    res['confirm'] = cf
    chk({'confirm opens': cf['on'], 'title full clear': '전체' in cf['title'] and '지울까요' in cf['title'],
         'msg mentions undo': '되돌리기' in cf['msg'], 'yes/no labels': '전체 다 지우기' in cf['yes'] and '취소' in cf['no']},
        f'{label} 🧹 전체 다 지우기 확인 모달')
    if is_mobile:
        await shot(pg, f'{OUT}/am24_sd_clear_confirm.png')
    await pg.evaluate("() => document.getElementById('sd-confirm-no').click()")
    await pg.wait_for_timeout(250)
    cc = await pg.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
    chk({'cancel keeps drawing': cc == cu and cc > 200}, f'{label} 확인 모달 [취소] → 그림 유지 (carved {cc})')
    await pg.evaluate("() => document.getElementById('sd-reset').click()")
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => document.getElementById('sd-confirm-yes').click()")
    await pg.wait_for_timeout(450)
    z = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { hs: s.heightStats, undos: s.undos, confirmOn: s.confirmOn }; }")
    chk({'all cleared': z['hs']['carved'] == 0 and z['hs']['min'] > 0.99 and z['hs']['avg'] > 0.995,
         'confirm closed': not z['confirmOn'], 'undo still available': z['undos']['has'] and not z['undos']['btnDisabled']},
        f'{label} 🧹 전체 다 지우기 → 눈밭 높이 전부 1 (carved {z["hs"]["carved"]})')
    await pg.evaluate("() => document.getElementById('sd-undo').click()")
    await pg.wait_for_timeout(350)
    uz = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { carved: s.heightStats.carved, min: s.heightStats.min }; }")
    chk({'undo restores cleared': uz['carved'] > 500 and uz['min'] < 0.5}, f'{label} ↩ 되돌리기(전체 지우기) → 그림 복구 (carved {uz["carved"]})')

    # --- 4) 📸 폴라로이드: 실제 3D 화면 그대로 ---
    exp = await pg.evaluate("""() => { const cv = document.getElementById('scene'); const iw = cv.width, ih = cv.height; const OUTN = Math.min(iw, 1280); const k = OUTN / iw;
        const srcH = ih > Math.round(iw * 4 / 3) ? Math.round(iw * 4 / 3) : ih; const w = Math.round(iw * k), h = Math.round(srcH * k);
        const pad = Math.max(12, Math.round(w * 0.05)); const labelH = Math.max(Math.round(w * 0.235), Math.round(h * 0.16));
        return { canvas: [iw, ih], compose: [w + pad * 2, h + pad + labelH], centerCrop: [Math.round((ih - srcH) / 2), srcH] }; }""")
    res['expectDims'] = exp
    before_photo = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { cam: s.cam, carved: s.heightStats.carved }; }")
    await pg.evaluate("() => document.getElementById('sd-photo').click()")
    await pg.wait_for_timeout(1700)
    ph = await pg.evaluate("""() => { const el = document.getElementById('photo'); const img = document.getElementById('photo-img'); const s = window.__WT.snowDrawState();
        return { open: el.classList.contains('open'), cls: el.className, title: document.getElementById('photo-title').textContent,
          nw: img.naturalWidth, nh: img.naturalHeight, srcLen: (img.src || '').length, srcHead: (img.src || '').slice(0, 22),
          framing: window.__WT.snowDrawPhotoFraming(), cam: s.cam, photoCount: s.photoCount,
          memo: !!document.getElementById('photo-memo'), save: !!document.getElementById('photo-save'), share: !!document.getElementById('photo-share') }; }""")
    res['photo'] = ph
    expw, exph = exp['compose']
    chk({'modal open': ph['open'] and 'sd-photo' in ph['cls'], 'title': ph['title'] == '📸 눈밭 그림',
         'img is 3D frame PNG': ph['srcLen'] > 50000 and ph['srcHead'] == 'data:image/png;base64,',
         'same polaroid frame size as plaza': ph['nw'] == expw and ph['nh'] == exph,
         'not old 2D crop (836×937)': not (ph['nw'] == 836 and ph['nh'] == 937),
         'framing screen (default view)': ph['framing'] == 'screen', 'photo count': ph['photoCount'] == 1,
         'camera unchanged after capture': ph['cam']['dist'] == before_photo['cam']['dist'] and ph['cam']['pitch'] == before_photo['cam']['pitch'],
         'controls': ph['memo'] and ph['save'] and ph['share']},
        f'{label} 📸 폴라로이드 — 실제 3D 화면 그대로 · 프레임 {ph["nw"]}×{ph["nh"]} (광장 폴라로이드와 동일) · 문구/이중 테두리 없음')
    if is_mobile:
        await shot(pg, f'{OUT}/am24_sd_polaroid.png')
    else:
        await shot(pg, f'{OUT}/am24_desktop_sd_polaroid.png')
    # 저장 이미지 추출
    data_url = await pg.evaluate("() => document.getElementById('photo-img').src")
    open(f'{OUT}/am24_sd_polaroid_img.png', 'wb').write(base64.b64decode(data_url.split(',')[1]))
    # 💾 사진 저장 다운로드
    try:
        async with pg.expect_download(timeout=20000) as dl_info:
            await pg.evaluate("() => document.getElementById('photo-save').click()")
        dl = await dl_info.value
        dp = f'{OUT}/am24_sd_polaroid_saved.png'
        await dl.save_as(dp)
        dims = png_dims(dp)
        res['download'] = {'name': dl.suggested_filename, 'dims': dims}
        chk({'name snowfield': dl.suggested_filename.startswith('winter-daydream-snowfield-') and dl.suggested_filename.endswith('.png'),
             'saved dims match': dims == (expw, exph)}, f'{label} 💾 사진 저장 다운로드 {dl.suggested_filename} {dims}')
    except Exception as e:
        res['download'] = {'err': str(e)[:140]}
        chk({'dl': False}, f'{label} 💾 사진 저장 다운로드')
    await pg.evaluate("() => document.getElementById('photo-close').click()")
    await pg.wait_for_timeout(450)

    # 폴라로이드 3:4 크롭 안에 캐릭터가 들어오는지(기본 구도) — 프로젝션으로 확인
    proj = await pg.evaluate("""() => { const W = window.__WT; const s = W.snowDrawState(); const SD = W.snowDrawSlots()[0];
        const p = W.player.pos; const cv = document.getElementById('scene'); const cw = cv.width, ch = cv.height;
        const cropH = Math.min(ch, Math.round(cw * 4 / 3)); const cropY = Math.round((ch - cropH) / 2);
        const pts = [0, 0.9, 1.8].map(dy => { const v = W.projectPoint(p.x, p.y + dy, p.z); return { x: Math.round(v.x * cw), y: Math.round(v.y * ch) }; });
        return { crop: [0, cropY, cw, cropY + cropH], canvas: [cw, ch], pts,
          inside: pts.every(q => q.x > cw * 0.05 && q.x < cw * 0.95 && q.y > cropY + cropH * 0.05 && q.y < cropY + cropH * 0.96) }; }""")
    res['projection'] = proj
    chk({'player inside middle 3:4 crop': proj['inside']}, f'{label} 내 캐릭터가 폴라로이드 3:4 크롭 안에 들어옴 {proj["pts"]} / crop {proj["crop"]}')

    # --- 5) 눈밭 종료 + 광장 폴라로이드 회귀 ---
    await pg.evaluate("() => window.__WT.snowDrawExit()")
    await pg.wait_for_timeout(800)
    ex = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { active: s.active, uiOn: s.uiOn, bodyOn: s.bodyOn }; }")
    chk({'exit ok': not ex['active'] and not ex['uiOn'] and not ex['bodyOn']}, f'{label} ✕ 완료 → 눈밭 종료')
    await pg.evaluate("() => document.getElementById('btn-photo').click()")
    await pg.wait_for_timeout(1600)
    pp = await pg.evaluate("""() => { const el = document.getElementById('photo'); const img = document.getElementById('photo-img');
        return { open: el.classList.contains('open'), cls: el.className, title: document.getElementById('photo-title').textContent,
          nw: img.naturalWidth, nh: img.naturalHeight, framing: window.__WT.snowDrawPhotoFraming() }; }""")
    res['plazaPhoto'] = pp
    chk({'plaza polaroid opens': pp['open'] and 'sd-photo' not in pp['cls'] and '광장' in pp['title'],
         'plaza polaroid same frame size': pp['nw'] == expw and pp['nh'] == exph},
        f'{label} 광장 폴라로이드 회귀 — {pp["title"]} {pp["nw"]}×{pp["nh"]} (눈밭과 동일 프레임)')
    await pg.evaluate("() => document.getElementById('photo-close').click()")
    await pg.wait_for_timeout(300)


async def npc_checks(pg, label, res):
    segs = await pg.evaluate("() => window.__WT.npcTourSegs()")
    res['npcSegs'] = segs
    poses = [s['pose'] for s in segs if s['kind'] == 'stay']
    hops = [s for s in segs if s['kind'] == 'hop']
    chk({'no hall stay': 'hall' not in poses, 'no hall hop': not hops,
         'outdoor stays': all(p in poses for p in ('plaza', 'cake', 'skate', 'board', 'vote')),
         'hall absent altogether': all(s['pose'] != 'hall' for s in segs),
         'period reasonable': 90 <= sum(s['dur'] for s in segs) <= 170},
        f'{label} 장한음 NPC 순회 — 고정 콘서트장(무대 응원 60초·소파 폴짝) 제거 · 광장 {poses}')

    tour = await pg.evaluate("""() => { const W = window.__WT; const segs = W.npcTourSegs(); const period = segs.reduce((a, s) => a + s.dur, 0);
        const cols = W.world.colliders; const hall = W.world.concertHallPos;
        const clear = (x, z) => { let best = 1e9, kind = ''; for (const c of cols) { let d;
            if (c.type === 'circle') d = Math.hypot(x - c.x, z - c.z) - (c.r || 0);
            else { const cr = Math.cos(c.rot || 0), sr = Math.sin(c.rot || 0); const dx = x - c.x, dz = z - c.z;
              const lx = dx * cr - dz * sr, lz = dx * sr + dz * cr; d = Math.max(Math.abs(lx) - c.hw, Math.abs(lz) - c.hd); }
            if (d < best) { best = d; kind = c.type + (c.cake ? ':cake' : c.hall ? ':hall' : ''); } } return [best, kind]; };
        const base = Math.floor(Date.now() / 1000 / period) * period * 1000;
        let minClear = 1e9, at = null, minHall = 1e9, poseSet = {}, n = 0, bad = 0;
        for (let t = 0; t < period; t += 0.25) {
          const o = W.npcTourAt(base + t * 1000); n++;
          if (!isFinite(o.x) || !isFinite(o.z)) { bad++; continue; }
          poseSet[o.seg] = (poseSet[o.seg] || 0) + 1;
          const [d, k] = clear(o.x, o.z); if (d < minClear) { minClear = d; at = { t: +t.toFixed(1), x: o.x, z: o.z, k }; }
          if (hall) { const dh = Math.hypot(o.x - hall.x, o.z - hall.z); if (dh < minHall) minHall = dh; }
        }
        const a1 = W.npcTourAt(1782000000000), a2 = W.npcTourAt(1782000000000);
        return { period: +period.toFixed(2), n, bad, minClear: +minClear.toFixed(2), at, minHall: +minHall.toFixed(2), poses: poseSet,
          deterministic: a1.x === a2.x && a1.z === a2.z && a1.seg === a2.seg, base }; }""")
    res['tourSample'] = tour
    chk({'no halls in cycle': tour['minHall'] > 14, 'all points clear of colliders': tour['minClear'] > 0.4,
         'finite': tour['bad'] == 0, 'poses only outdoor': all(('hall' not in p) for p in tour['poses']),
         'deterministic (UTC)': tour['deterministic']},
        f'{label} 순회 전체 주기({tour["period"]}s) 샘플 — 콘서트장 최소거리 {tour["minHall"]}m · 충돌체 최소여유 {tour["minClear"]}m · {list(tour["poses"].keys())}')
    # 실제 화면의 한음이 위치가 UTC 순회 자리와 일치하는지
    await pg.wait_for_timeout(1400)
    live = await pg.evaluate("""() => { const W = window.__WT; const now = Date.now(); const o = W.npcTourAt(now); const st = W.npcState(); const ts = W.npcTourState();
        return { d: +Math.hypot(st.x - o.x, st.z - o.z).toFixed(2), seg: o.seg, segName: ts.seg, hallCheer: ts.hallCheer, lightOn: ts.lightOn, npc: { x: st.x, z: st.z }, tour: { x: o.x, z: o.z } }; }""")
    res['npcLive'] = live
    chk({'npc follows UTC tour': live['d'] < 1.5 and live['hallCheer'] is False and live['lightOn'] is False},
        f'{label} 화면 속 한음이 위치 = UTC 순회 자리 (Δ{live["d"]}m · seg {live["segName"]} · 콘서트 응원봉 off)')


async def sled_checks(pg, label, is_mobile, res):
    # A) 언덕 썰매: 타기 → 하차 버튼 → 사라지지 않고 언덕 위로 돌아온다
    await pg.evaluate("() => window.__WT.teleport(-21.5, 7.9)")
    await pg.wait_for_timeout(700)
    home0 = await pg.evaluate("() => { const s = window.__WT.world.sleds[0]; return { x: +s.home.x.toFixed(2), z: +s.home.z.toFixed(2) }; }")
    await pg.evaluate("() => window.__WT.startSled()")
    await pg.wait_for_timeout(1200)
    riding = await pg.evaluate("() => { const W = window.__WT; const s = W.world.sleds[0]; return { ride: W.ride.active, riding: W.state.riding, vis: s.group.visible, sriding: !!s.riding, pos: { x: +s.group.position.x.toFixed(2), y: +s.group.position.y.toFixed(2), z: +s.group.position.z.toFixed(2) }, p: { x: +W.player.pos.x.toFixed(2), y: +W.player.pos.y.toFixed(2), z: +W.player.pos.z.toFixed(2) } }; }")
    res['sledRide'] = riding
    chk({'hill sled ride on': riding['ride'] and riding['riding'] and riding['vis'] and riding['sriding']}, f'{label} 언덕 썰매 탑승')
    # 실제 하차 버튼(#dismount-btn)
    await pg.evaluate("() => document.getElementById('dismount-btn').click()")
    await pg.wait_for_timeout(180)
    d0 = await pg.evaluate("() => { const W = window.__WT; const s = W.world.sleds[0]; const d = W.deer.root; return { ride: W.ride.active, riding: W.state.riding, vis: s.group.visible, sriding: !!s.riding, x: +s.group.position.x.toFixed(2), y: +s.group.position.y.toFixed(2), z: +s.group.position.z.toFixed(2), px: +W.player.pos.x.toFixed(2), pz: +W.player.pos.z.toFixed(2), deerVis: d.visible, deerY: +d.position.y.toFixed(2), ground: +W.player.pos.y.toFixed(2) }; }")
    res['sledDismount0'] = d0
    chk({'dismounted': not d0['ride'] and not d0['riding'], 'sled stays visible at dismount spot': d0['vis'] and d0['sriding'],
         'player stays visible on ground': d0['deerVis'] and abs(d0['deerY'] - d0['ground']) < 0.7},
        f'{label} 🛷 하차 직후 — 썰매 사라지지 않음(visible {d0["vis"]}) · 플레이어 정상')
    if is_mobile:
        await shot(pg, f'{OUT}/am24_sled_dismount.png')
    # 돌아가는 동안 0.5초 간격 추적: 항상 visible 유지, 마지막에 홈으로 돌아옴(스위프트셰이더 저프레임이라 최대 16초까지)
    trace = []
    for i in range(32):
        await pg.wait_for_timeout(500)
        t = await pg.evaluate("() => { const W = window.__WT; const s = W.world.sleds[0]; return { vis: s.group.visible, sriding: !!s.riding, x: +s.group.position.x.toFixed(2), y: +s.group.position.y.toFixed(2), z: +s.group.position.z.toFixed(2), deerVis: W.deer.root.visible }; }")
        trace.append(t)
        if not t['sriding']: break
    res['sledTrace'] = trace
    last = trace[-1]
    all_vis = all(t['vis'] and t['deerVis'] for t in trace)
    back_home = abs(last['x'] - home0['x']) < 0.25 and abs(last['z'] - home0['z']) < 0.25 and last['sriding'] is False
    chk({'stays visible during return': all_vis, 'returns to hilltop home': back_home},
        f'{label} 🛷 하차 후 복귀 추적({len(trace)}회 샘플) — 사라짐 0회 · home({home0["x"]},{home0["z"]}) 복귀 {last}')

    # B) 루돌프 썰매: 탑승 → 공중 하차 → 내 캐릭터·썰매/루돌프 정상 유지
    await pg.evaluate("() => window.__WT.teleport(-21.5, 7.9)")
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => window.__WT.mountRudolph()")
    await pg.wait_for_timeout(1500)
    mnt = await pg.evaluate("() => window.__WT.rudState()")
    await pg.evaluate("() => window.__WT.unmountRudolph()")
    await pg.wait_for_timeout(250)
    um = await pg.evaluate("() => { const W = window.__WT; const s = W.world.sleds[0]; return { r: W.rudState(), deerVis: W.deer.root.visible, sledVis: s.group.visible, npcVis: W.npc.root.visible, npcRide: W.npcRideState().on }; }")
    res['rudMount'] = {'active': mnt['active'], 't': mnt['t'], 'sled': mnt['sled']}
    res['rudUnmount'] = {'active': um['r']['active'], 'riding': um['r']['pos'], 'ground': um['r']['ground'], 'deerVis': um['deerVis'], 'sledVis': um['sledVis'], 'npcVis': um['npcVis']}
    chk({'rudolph mounted & flying': mnt['active'] and mnt['sled'] == 0,
         'unmounted to ground': (not um['r']['active']) and abs(um['r']['pos']['y'] - um['r']['ground']) < 0.35,
         'player & sled & npc visible': um['deerVis'] and um['sledVis'] and um['npcVis']},
        f'{label} 🦌 루돌프 공중 하차 — 착지 y={um["r"]["pos"]["y"]} (지면 {um["r"]["ground"]}) · 캐릭터·썰매·한음이 모두 표시')
    await pg.wait_for_timeout(1500)
    um2 = await pg.evaluate("() => { const W = window.__WT; const s = W.world.sleds[0]; return { deerVis: W.deer.root.visible, sledVis: s.group.visible, npcVis: W.npc.root.visible, r: W.rudState(), loopErr: window.__wcLoopErr }; }")
    res['rudAfter'] = {'deerVis': um2['deerVis'], 'sledVis': um2['sledVis'], 'npcVis': um2['npcVis'], 'pos': um2['r']['pos'], 'ground': um2['r']['ground'], 'fly': um2['r']['sleds'][0]['fly']}
    chk({'after 1.5s still visible': um2['deerVis'] and um2['sledVis'] and um2['npcVis'] and um2['loopErr'] is None,
         'player still on ground': abs(um2['r']['pos']['y'] - um2['r']['ground']) < 0.35},
        f'{label} 🦌 하차 1.5초 뒤에도 캐릭터·썰매 표시 유지 · player y={um2["r"]["pos"]["y"]} / ground {um2["r"]["ground"]}')


async def zoom_checks(pg, label, res):
    """확대한 상태에서 📸 사진 저장 → '내 캐릭터 + 눈밭 전체' 기본 구도로 찍고 원래 시점으로 복원.
    (페이지 스크린샷 여러 장을 찍은 뒤 헤드리스 스위프트셰이더에서 WebGL 캔버스 toDataURL 이 빈 값이 되는 일이 있어
     이 섹션은 스크린샷 없는 새 페이지에서 돈다)"""
    await pg.evaluate("() => window.__WT.teleport(64, -12.0)")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.__WT.snowDrawEnter(0)")
    await pg.wait_for_timeout(1500)
    p1 = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.3, 0.4, 0)")
    p2 = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.7, 0.4, 0)")
    await stroke(pg, 51, p1, p2, 8)
    await pg.evaluate("() => { const W = window.__WT; W.view.dist = 11; W.snapCamera(); }")
    await pg.wait_for_timeout(600)
    zc0 = await pg.evaluate("() => window.__WT.snowDrawState().cam")
    await pg.evaluate("() => document.getElementById('sd-photo').click()")
    await pg.wait_for_timeout(1800)
    zp = await pg.evaluate("""() => { const img = document.getElementById('photo-img'); const s = window.__WT.snowDrawState(); const cv = document.getElementById('scene');
        const iw = cv.width, ih = cv.height; const OUTN = Math.min(iw, 1280); const k = OUTN / iw; const srcH = ih > Math.round(iw * 4 / 3) ? Math.round(iw * 4 / 3) : ih;
        const w = Math.round(iw * k), h = Math.round(srcH * k); const pad = Math.max(12, Math.round(w * 0.05)); const labelH = Math.max(Math.round(w * 0.235), Math.round(h * 0.16));
        return { framing: window.__WT.snowDrawPhotoFraming(), cam: s.cam, nw: img.naturalWidth, nh: img.naturalHeight, exp: [w + pad * 2, h + pad + labelH] }; }""")
    zd = await pg.evaluate("() => document.getElementById('photo-img').src")
    open(f'{OUT}/am24_sd_zoom_img.png', 'wb').write(base64.b64decode(zd.split(',')[1]))
    from PIL import Image
    im = Image.open(f'{OUT}/am24_sd_zoom_img.png').convert('RGB'); W, H = im.size
    px = [im.getpixel((W // 2, int(H * 0.25))), im.getpixel((W // 2, int(H * 0.45))), im.getpixel((W // 2, int(H * 0.6)))]
    blank = all(abs(p[0] - 251) < 8 and abs(p[1] - 244) < 8 and abs(p[2] - 230) < 8 for p in px)
    res['zoomPhoto'] = {'before': zc0, 'after': zp, 'pixels': px, 'blank': blank}
    chk({'fallback framing used': zp['framing'] == 'default', 'camera restored to zoomed view': abs(zp['cam']['dist'] - 11) < 0.05,
         'frame size same': zp['nw'] == zp['exp'][0] and zp['nh'] == zp['exp'][1], 'photo has scene (not blank)': not blank},
        f'{label} 확대(dist 11)에서 저장 → 기본 구도 캡처 + 원래 시점 복원 (dist {zp["cam"]["dist"]} · img {zp["nw"]}×{zp["nh"]} · blank {blank})')
    await shot(pg, f'{OUT}/am24_sd_polaroid_zoom_fallback.png')
    await pg.evaluate("() => document.getElementById('photo-close').click()")
    await pg.wait_for_timeout(350)


async def run_view(label, vp, is_mobile, br):
    ctx = await br.new_context(viewport=vp, device_scale_factor=2 if is_mobile else 1, is_mobile=is_mobile, has_touch=is_mobile, accept_downloads=True)
    pg, errs, cerr, bad = await prep(ctx)
    res = {'viewport': vp}
    await snow_checks(pg, label, is_mobile, res)
    if is_mobile:
        await npc_checks(pg, label, res)
        await sled_checks(pg, label, is_mobile, res)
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
        for key, label, vp, is_mob in [('mobile', '모바일390', {'width': 390, 'height': 844}, True), ('desktop', '데스크톱1280', {'width': 1280, 'height': 800}, False)]:
            if SECT not in ('all', key): continue
            STATE['writes'].clear()
            br = await p.chromium.launch(headless=True, args=BR_ARGS)
            try:
                out[key] = await run_view(label, vp, is_mob, br)
            finally:
                await br.close()
            json.dump({key: out[key]}, open(f'{OUT}/result_{key}.json', 'w'), ensure_ascii=False, indent=1)
        if SECT in ('all', 'zoom'):
            br = await p.chromium.launch(headless=True, args=BR_ARGS)
            try:
                ctx = await br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
                pg, errs, cerr, bad = await prep(ctx)
                res = {'viewport': {'width': 390, 'height': 844}}
                await zoom_checks(pg, '모바일390-확대', res)
                res['err'] = {'pageerror': errs[:4], 'console': cerr[:4], 'http_bad': bad[:4], 'loopErr': await pg.evaluate("() => window.__wcLoopErr")}
                chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(bad) == 0, 'loopErr none': res['err']['loopErr'] is None},
                    f'모바일390-확대 오류 0 (pageerror {len(errs)} · console {len(cerr)})')
                out['zoom'] = res
                await ctx.close()
            finally:
                await br.close()
            json.dump({'zoom': out['zoom']}, open(f'{OUT}/result_zoom.json', 'w'), ensure_ascii=False, indent=1)
    json.dump(out, open(f'{OUT}/result.json', 'w'), ensure_ascii=False, indent=1)
    # 대표 스크린샷을 downloads 로 복사
    import shutil
    pre = 'am24_' if MODE == 'local' else 'am24_live_'
    for nm in ['sd_polaroid.png', 'sd_bar.png', 'sd_eraser.png', 'sd_clear_confirm.png', 'sd_polaroid_zoom_fallback.png',
               'sled_dismount.png', 'sd_polaroid_img.png', 'desktop_sd_polaroid.png']:
        srcp = f'{OUT}/am24_{"desktop_" if nm == "desktop_sd_polaroid.png" else ""}{nm[len("desktop_"):] if nm == "desktop_sd_polaroid.png" else nm}'
        try: shutil.copyfile(srcp, f'{DL}/{pre}{nm}')
        except Exception as e: pass
    print('SUMMARY', json.dumps({'mode': MODE, 'pass': sum(1 for _, o in FAILS if o), 'fail': sum(1 for _, o in FAILS if not o)}, ensure_ascii=False))
    print('DONE', MODE)

asyncio.run(main())

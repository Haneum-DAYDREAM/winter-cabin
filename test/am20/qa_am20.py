"""am20 QA — ① 2호 눈밭 최대 확장(기존 그림 호환) · ② 🏆 트로피 기본 탭 👑 꼬리잡기 ·
③ 오두막 세로형 TV 재생 시작 최적화(프리워밍) · ④ 3D 전광판 비-16:9 블러 피팅 ·
⑤ elv 팬콘 직캠 14편 곡 제목 교체 · ⑥ 🎵 음악방송 탭 2번째 이동 + Santa tell me 맨 위 + 🎤 팬콘 기본 탭
usage: python3 test/am20/qa_am20.py [local|live] [ver] [A|B|C|all]
  (셸 한 번에 300초 제한이 있어 섹션별로 실행 → result_<섹션>.json 으로 합친다)
"""
import os, sys, json, asyncio, threading, http.server, functools, shutil, subprocess, traceback
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8381; PORT_OLD = 8382
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261225am20'
SECT = (sys.argv[3] if len(sys.argv) > 3 else 'all').upper()
OUT = f'{ROOT}/test/am20/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
OLD_DIR = f'{ROOT}/test/am20/_old_am19'; OLD_URL = f'http://127.0.0.1:{PORT_OLD}/?v=20261225am19'
CFG = [{"nickname":"concert_2026","species":"on"},{"nickname":"birthday_2026","species":"on"},{"nickname":"edit_public_2026","species":"on"},{"nickname":"popcorn_2026","species":"off"},{"nickname":"group_dance_2026","species":"off"},{"nickname":"anon_ball_2026","species":"off"}]
SNOW_ROW = json.load(open(f'{ROOT}/test/am20/fixtures/row_real.json'))[0]
TT_ROW = {'id': 'tt_qa1', 'kind': 'tt_match', 'nickname': '승이', 'created_at': '2026-12-25T04:00:00.000Z',
          'species': json.dumps({'roundId': 'qa_r1', 'dur': 60, 'botFill': True, 'winner': '승이', 'winnerSec': 52.1,
                                 'scores': [{'nick': '승이', 'sec': 52.1}, {'nick': '🤖 꼬리봇1', 'sec': 41.3, 'isBot': True}, {'nick': '🤖 꼬리봇2', 'sec': 33.0, 'isBot': True}],
                                 'createdAt': '2026-12-25T04:00:00.000Z'})}
SONGS = {26: 'Midsummer Night + Hélas + WANNA', 27: 'LUCKY BOY', 28: 'SHINE', 29: 'Imagine + Daydream + FIRE FLOWER',
         30: 'Santa tell me + Underneath the tree', 31: "It's Christmas", 32: 'Omnibus', 33: '스물셋', 34: 'Standing Next to You',
         35: 'find your own way', 36: 'Kingdom come', 37: 'After the dream', 38: 'i&i', 39: 'Imperfect'}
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
  const ev = new PointerEvent(t, { pointerId: id, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, bubbles: true, cancelable: true, button: 0, buttons: t === 'pointerup' ? 0 : 1 });
  cv.dispatchEvent(ev); }"""
STATE = {'writes': [], 'gets': []}


def serve(dir_, port):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Q, directory=dir_)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', port), h) as httpd: httpd.serve_forever()
    except OSError: pass


def chk(d, name):
    ok = all(bool(v) for v in d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False), flush=True)
    return ok


async def prep_page(ctx, nick='QA점검용', with_fixtures=False):
    pg = await ctx.new_page()
    errs, cerr, http_bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: cerr.append(m.text) if m.type == 'error' else None)
    pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:110]}') if r.status >= 400 else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            body = ''
            try: body = (request.post_data or '')[:400]
            except Exception: pass
            STATE['writes'].append({'method': mt, 'url': u.split('/rest/v1/')[-1][:120], 'body': body})
            await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
        elif 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif mt == 'GET' and with_fixtures and 'winter_snow_creations' in u and 'kind=eq.snow_canvas_2' in u:
            STATE['gets'].append('snow_canvas_2')
            await route.fulfill(status=200, body=json.dumps([SNOW_ROW]), headers={'content-type': 'application/json'})
        elif mt == 'GET' and with_fixtures and 'winter_snow_creations' in u and 'kind=eq.tt_match' in u:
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
    return pg, errs, cerr, http_bad


async def shot(pg, path):
    for _ in range(2):
        try: await pg.screenshot(path=path, timeout=40000); return True
        except Exception as e: print('shot retry', str(e)[:80], flush=True); await pg.wait_for_timeout(500)
    return False


def save_res(res, tag):
    p = f'{OUT}/result_{tag}.json'
    open(p, 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1))
    return p


# ============================================================================ SECTION A
async def run_a(pw):
    res = {}; fails = []
    src = open(f'{ROOT}/main.js', encoding='utf-8').read()
    idx_html = open(f'{ROOT}/index.html', encoding='utf-8').read()
    conc_block = src[src.index('const CONCERT_SCREEN_PLAYLIST = ['):src.index('const CONCERT_SCREEN_PLAYLIST_LEGACY')]
    edit_block = src[src.index('const TV_EDIT_CHANNELS = ['):src.index('/* 전광판 카테고리 자동 분류')]
    t_ok_conc = all(f'[팬콘] elv · {s}' in conc_block for s in SONGS.values())
    t_ok_edit = all((f"title: '[팬콘] elv · {s.replace(chr(39), chr(92) + chr(39))}',") in edit_block for s in SONGS.values())
    st = {'ver_main': 'main.js?v=20261225am20' in idx_html, 'ver_world': "world.js?v=20261225am20" in src,
          'titles_concert': t_ok_conc, 'titles_edit': t_ok_edit,
          'no_old_title': '팬콘 직캠 #' not in src.split('const CONCERT_SCREEN_PLAYLIST = [')[1].split('/* 전광판 카테고리 자동 분류')[0],
          'preconnect': 'rel="preconnect" href="https://haneum-daydream.github.io"' in idx_html and 'dns-prefetch' in idx_html}
    res['static'] = st
    print('STATIC', json.dumps(st, ensure_ascii=False), flush=True)
    fails.append(chk({'verMain': st['ver_main'], 'verWorld': st['ver_world'], 'titleC': t_ok_conc, 'titleE': t_ok_edit,
                      'noOld': st['no_old_title'], 'preconn': st['preconnect']}, 'static: ?v=am20 · elv 14곡 제목(두 목록) · preconnect'))

    br = await pw.chromium.launch(args=BR_ARGS)
    ctxA = await br.new_context(viewport={'width': 430, 'height': 932}, accept_downloads=True)
    pg, errs, cerr, http_bad = await prep_page(ctxA, 'QA점검용S', with_fixtures=True)
    slots = await pg.evaluate("() => window.__WT.snowDrawSlots()")
    s0, s1 = slots[0], slots[1]
    res['slots'] = {'s0': s0, 's1': s1}
    print('SLOTS', json.dumps(res['slots'], ensure_ascii=False), flush=True)
    area_old, area_new = 21.0 * 18.9, s1['w'] * s1['d']
    res['area'] = {'old': round(area_old, 1), 'new': round(area_new, 1), 'pct': round((area_new / area_old - 1) * 100, 1)}
    fails.append(chk({'s0same': s0['x0'] == 58 and s0['x1'] == 70 and s0['z0'] == -24 and abs(s0['z1'] + 10.5) < 0.01,
                      's1coords': s1['x0'] == 35.5 and s1['x1'] == 57.75 and s1['z0'] == -75.5 and abs(s1['z1'] + 49.6) < 0.01,
                      's1size': s1['w'] == 22.25 and s1['d'] == 25.9, 's1bigger': area_new > area_old * 1.4 and s1['kind'] == 'snow_canvas_2'},
                     f"slot2 expanded 21×18.9 → 22.25×25.9 (+{res['area']['pct']}%) · slot1 untouched"))

    blk = await pg.evaluate("""() => { const B = window.__WT.snowDrawBlockedAt; const W = window.__WT;
      const s = W.snowDrawSlots()[1]; let tot = 0, blocked = 0, north = 0, southFree = 0, cakeB = 0;
      for (let z = s.z0 + 0.25; z < s.z1; z += 0.25) for (let x = s.x0 + 0.25; x < s.x1; x += 0.25) {
        tot++; const b = B(x, z, 1); if (b) blocked++; else { if (z < -68.5) north++; if (z > -52.5) southFree++; }
        if (b && Math.hypot(x - 64, z + 37) < 16.75) cakeB++;
      }
      return { tot, blocked, freePct: +(100 * (tot - blocked) / tot).toFixed(2), northFree: north, southFree, cakeBlockedCells: cakeB,
        cake: B(55, -50.3, 1), cakeFar: B(46, -62, 1), northBand: B(46, -73, 1), northBand2: B(56, -74, 1), westNew: B(36, -55, 1), eastNew: B(57, -60, 1),
        oldOnlyNorth: B(46, -69.5, 1), minitree: B(27.5, -64, 1), fir: B(32.8, -49.2, 1), rink: B(24, -50, 1) }; }""")
    res['blocked'] = blk
    print('BLOCKED', json.dumps(blk, ensure_ascii=False), flush=True)
    fails.append(chk({'freePct': blk['freePct'] >= 98.5, 'cake': blk['cake'] is True, 'cakeFar': blk['cakeFar'] is False,
                      'north': blk['northBand'] is False and blk['northBand2'] is False, 'west': blk['westNew'] is False, 'east': blk['eastNew'] is False,
                      'northBandBig': blk['northFree'] > 2000, 'southFree': blk['southFree'] > 700,
                      'notHitting': blk['minitree'] is True and blk['fir'] is True and blk['rink'] is True},
                     'slot2 free snow % (cake corner masked · north/west/east new area free · mini-tree/fir/rink blocked)'))
    mstats = await pg.evaluate("() => ({ s0: window.__WT.snowDrawMaskStats(0), s1: window.__WT.snowDrawMaskStats(1) })")
    res['maskStats'] = mstats
    print('MASKSTATS', json.dumps(mstats, ensure_ascii=False), flush=True)
    fails.append(chk({'s1total': mstats['s1']['total'] == 512 * 596 and mstats['s1']['hasMask'] and mstats['s1']['blocked'] > 500 and mstats['s1']['free'] > mstats['s1']['blocked'] * 20,
                      's0same': mstats['s0']['total'] == 512 * 576}, 'slot masks rebuilt for 512×596 (cake corner blocked · slot1 512×576 unchanged)'))

    await pg.evaluate("() => window.__WT.teleport(46.6, -50.2)")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.__WT.snowDrawEnter(1)")
    await pg.wait_for_timeout(2200)
    e1 = await pg.evaluate("""() => { const s = window.__WT.snowDrawState(); return { active: s.active, cur: s.cur, cam: s.cam, patch: s.patch, W: s.W, H: s.H,
      remote: s.remote, sub: document.querySelector('.sd-sub') ? document.querySelector('.sd-sub').textContent : null, loopErr: window.__wcLoopErr }; }""")
    res['enter1'] = e1
    print('ENTER1', json.dumps(e1, ensure_ascii=False), flush=True)
    fails.append(chk({'active': e1['active'] and e1['cur'] == 1, 'W512H596': e1['W'] == 512 and e1['H'] == 596,
                      'camFits': 60 <= e1['cam']['dist'] <= 96 and abs(e1['cam']['dist'] - 72.52) < 0.2,
                      'camTarget': abs(e1['cam']['tx'] - 46.625) < 0.01 and abs(e1['cam']['tz'] + 62.55) < 0.01,
                      'remote': bool(e1['remote'] and e1['remote']['id'] == SNOW_ROW['id']), 'loop': e1['loopErr'] is None},
                     'slot2 enter · 512×596 · default cam dist 72.52 fits 22.25×25.9 · remote fixture loaded'))
    await shot(pg, f'{OUT}/slot2_enter.png')

    leg = await pg.evaluate("""() => { const W = window.__WT; let tot = 0, carved = 0, topBand = 0, maxV = 0, minV = 1, minU = 1, maxU = 0;
        const N = 150, M = 180;
        for (let j = 0; j < M; j++) for (let i = 0; i < N; i++) {
          const u = (i + 0.5) / N, v = (j + 0.5) / M; const p = W.snowDrawPixel(u, v); tot++;
          if (p < 0.9) { carved++; if (v < 0.60) topBand++; minV = Math.min(minV, v); maxV = Math.max(maxV, v); minU = Math.min(minU, u); maxU = Math.max(maxU, u); }
        }
        return { tot, carved, topBand, minV: +minV.toFixed(3), maxV: +maxV.toFixed(3), minU: +minU.toFixed(3), maxU: +maxU.toFixed(3),
          atMapped: W.snowDrawPixel((35 + 0.6 * 21 - 35.5) / 22.25, (-68.5 + 0.9 * 18.9 + 75.5) / 25.9),
          atMapped2: W.snowDrawPixel((35 + 0.7 * 21 - 35.5) / 22.25, (-68.5 + 0.85 * 18.9 + 75.5) / 25.9),
          expMinV: +((-68.5 + 0.5 * 18.9 + 75.5) / 25.9).toFixed(3) }; }""")
    res['legacy'] = leg
    print('LEGACY', json.dumps(leg, ensure_ascii=False), flush=True)
    fails.append(chk({'carved': leg['carved'] > 600, 'noTop': leg['topBand'] == 0, 'minV': abs(leg['minV'] - leg['expMinV']) < 0.03,
                      'mapped': leg['atMapped'] is not None and leg['atMapped'] < 0.9 and leg['atMapped2'] < 0.9, 'uRange': leg['minU'] > 0.24 and leg['maxU'] < 0.86},
                     'legacy am19 snow_canvas_2 (256×231) loads at old position/aspect (minV≈0.635, not stretched from v 0.5)'))

    pn = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.30, 0.08, 1)")
    pn2 = await pg.evaluate("() => window.__WT.snowDrawUVToScreen(0.62, 0.08, 1)")
    c0 = await pg.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
    await pg.evaluate(PTR_JS, ['pointerdown', 21, pn['x'], pn['y']])
    for k in range(1, 7):
        await pg.evaluate(PTR_JS, ['pointermove', 21, pn['x'] + (pn2['x'] - pn['x']) * k / 6, pn['y'] + (pn2['y'] - pn['y']) * k / 6])
    await pg.evaluate(PTR_JS, ['pointerup', 21, pn2['x'], pn2['y']])
    await pg.wait_for_timeout(300)
    c1 = await pg.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
    await pg.evaluate("() => window.__WT.snowDrawSetTool('stamp', 'heart')")
    await pg.evaluate("() => window.__WT.snowDrawStampAt('heart', 0.78, 0.10, 0)")
    await pg.wait_for_timeout(250)
    c2 = await pg.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
    res['draw'] = {'before': c0, 'afterStroke': c1, 'afterStamp': c2}
    print('DRAW', json.dumps(res['draw']), flush=True)
    fails.append(chk({'stroke': c1 > c0 + 150, 'stamp': c2 > c1 + 100}, 'slot2: draw stroke + heart stamp in new north band (v≈0.08)'))
    await shot(pg, f'{OUT}/slot2_drawn.png')

    await pg.evaluate("() => { const cv = document.getElementById('scene'); const r = cv.getBoundingClientRect(); cv.dispatchEvent(new WheelEvent('wheel', { deltaY: 6000, clientX: r.left + 215, clientY: r.top + 400, bubbles: true, cancelable: true })); }")
    await pg.wait_for_timeout(200)
    zmax = await pg.evaluate("() => window.__WT.snowDrawState().cam.dist")
    await pg.evaluate("() => { const cv = document.getElementById('scene'); const r = cv.getBoundingClientRect(); cv.dispatchEvent(new WheelEvent('wheel', { deltaY: -800, clientX: r.left + 215, clientY: r.top + 400, bubbles: true, cancelable: true })); }")
    await pg.wait_for_timeout(200)
    zd0 = await pg.evaluate("() => window.__WT.snowDrawState().cam.dist")
    await pg.evaluate(PTR_JS, ['pointerdown', 31, 140, 500]); await pg.evaluate(PTR_JS, ['pointerdown', 32, 290, 500])
    await pg.wait_for_timeout(80)
    for k in range(1, 6):
        await pg.evaluate(PTR_JS, ['pointermove', 31, 140 - k * 12, 500]); await pg.evaluate(PTR_JS, ['pointermove', 32, 290 + k * 12, 500])
    await pg.wait_for_timeout(120)
    zd1 = await pg.evaluate("() => window.__WT.snowDrawState().cam.dist")
    await pg.evaluate(PTR_JS, ['pointerup', 31, 80, 500]); await pg.evaluate(PTR_JS, ['pointerup', 32, 350, 500])
    res['zoom'] = {'wheelMax': zmax, 'beforePinch': zd0, 'afterPinch': zd1}
    print('ZOOM', json.dumps(res['zoom']), flush=True)
    fails.append(chk({'max96': abs(zmax - 96) < 0.05, 'pinchIn': zd1 < zd0 - 3}, 'zoom: wheel-out clamps at 96 · pinch (spread) zooms in'))

    st = None
    for _ in range(20):
        await pg.wait_for_timeout(500)
        st = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { savedOk: s.savedOk, lastSize: s.lastSize, saving: s.saving, pending: s.pendingSave, lastDataUrlPrefix: s.lastDataUrlPrefix, lastSaveMode: s.lastSaveMode }; }")
        if st['savedOk']: break
    res['save'] = st
    res['writes'] = STATE['writes'][-6:]
    print('SAVE', json.dumps(st, ensure_ascii=False), flush=True)
    snow_posts = [w for w in STATE['writes'] if w['method'] == 'POST' and 'winter_snow_creations' in w['url'] and 'snow_canvas_2' in w['body']]
    fails.append(chk({'savedOk': st['savedOk'] is True, 'size': st['lastSize'] > 3000, 'jpeg': st['lastDataUrlPrefix'].startswith('data:image/jpeg'),
                      'stubPost': len(snow_posts) >= 1}, 'save (stubbed Supabase): POST snow_canvas_2 · 256px JPEG dataURL · savedOk'))
    await shot(pg, f'{OUT}/slot2_after.png')
    await pg.evaluate("() => window.__WT.snowDrawExit()")
    await pg.wait_for_timeout(600)
    ex = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { active: s.active, uiOn: s.uiOn, bodyOn: s.bodyOn }; }")
    print('EXIT', json.dumps(ex), flush=True)
    fails.append(chk({'exit': ex['active'] is False and ex['uiOn'] is False and ex['bodyOn'] is False}, 'slot2 exit → UI/body classes cleared'))
    res['errorsA'] = {'pageerror': errs[:5], 'console': cerr[:5], 'http4xx': http_bad[:8]}
    fails.append(chk({'pageerror': len(errs) == 0, 'console': len(cerr) == 0, 'http4xx': len(http_bad) == 0}, 'page A: no pageerror / console error / 4xx'))
    await pg.close(); await ctxA.close(); await br.close()
    res['fails'] = sum(1 for f in fails if not f); res['total'] = len(fails); res['pass'] = all(fails)
    save_res(res, 'A')
    print('SECTION A', 'PASS' if res['pass'] else 'FAIL', f'({sum(fails)}/{len(fails)})', flush=True)
    return res


# ============================================================================ SECTION B
async def run_b(pw):
    res = {}; fails = []
    br = await pw.chromium.launch(args=BR_ARGS)
    ctxB = await br.new_context(viewport={'width': 430, 'height': 932})
    pg, errs, cerr, http_bad = await prep_page(ctxB, 'QA점검용T', with_fixtures=True)

    await pg.evaluate("() => document.getElementById('btn-arena').click()")
    await pg.wait_for_timeout(1200)
    tr = await pg.evaluate("""() => { const sheet = document.getElementById('sf-sheet'); const tabs = [...sheet.querySelectorAll('.list-tabs .list-tab')].map(b => ({ id: b.id, text: b.textContent.trim(), on: b.classList.contains('on') }));
        const p = (id) => { const el = document.getElementById(id); return el ? getComputedStyle(el).display : null; };
        return { open: sheet.classList.contains('open'), tabs, panels: { sf: p('mg-panel-sf'), dk: p('mg-panel-dk'), tt: p('mg-panel-tt') },
          ttRecords: sheet.querySelectorAll('#tt-board-body .tt-rec').length, ttText: document.getElementById('tt-board-body').textContent.replace(/\\s+/g, ' ').trim().slice(0, 120),
          title: document.getElementById('sf-modal-title').textContent }; }""")
    res['trophy'] = tr
    print('TROPHY', json.dumps(tr, ensure_ascii=False), flush=True)
    fails.append(chk({'open': tr['open'], 'order': [t['id'] for t in tr['tabs']] == ['mg-tab-tt', 'mg-tab-sf', 'mg-tab-dk'],
                      'ttOn': tr['tabs'][0]['on'] and not tr['tabs'][1]['on'] and not tr['tabs'][2]['on'], 'ttLabel': tr['tabs'][0]['text'] == '👑 꼬리잡기',
                      'panelTt': tr['panels']['tt'] != 'none' and tr['panels']['sf'] == 'none' and tr['panels']['dk'] == 'none',
                      'ttRecord': tr['ttRecords'] == 1 and '승이' in tr['ttText'] and '52.1' in tr['ttText']},
                     '🏆 button → sf-sheet opens with 👑 꼬리잡기 first & default .on · tail-tag record shown'))
    await shot(pg, f'{OUT}/trophy_default_tt.png')

    sw = {}
    await pg.evaluate("() => document.getElementById('mg-tab-sf').click()"); await pg.wait_for_timeout(300)
    sw['sf'] = await pg.evaluate("() => ({ on: [...document.querySelectorAll('#sf-sheet .list-tab.on')].map(b => b.id), sf: getComputedStyle(document.getElementById('mg-panel-sf')).display, dk: getComputedStyle(document.getElementById('mg-panel-dk')).display, tt: getComputedStyle(document.getElementById('mg-panel-tt')).display, body: document.getElementById('sf-body').innerHTML.length })")
    await pg.evaluate("() => document.getElementById('mg-tab-dk').click()"); await pg.wait_for_timeout(300)
    sw['dk'] = await pg.evaluate("() => ({ on: [...document.querySelectorAll('#sf-sheet .list-tab.on')].map(b => b.id), sf: getComputedStyle(document.getElementById('mg-panel-sf')).display, dk: getComputedStyle(document.getElementById('mg-panel-dk')).display, tt: getComputedStyle(document.getElementById('mg-panel-tt')).display, lobby: document.getElementById('dk-body').innerHTML.length + ':' + (document.getElementById('dk-lobby-status') || {}).textContent })")
    await pg.evaluate("() => document.getElementById('mg-tab-tt').click()"); await pg.wait_for_timeout(300)
    sw['tt'] = await pg.evaluate("() => ({ on: [...document.querySelectorAll('#sf-sheet .list-tab.on')].map(b => b.id), sf: getComputedStyle(document.getElementById('mg-panel-sf')).display, dk: getComputedStyle(document.getElementById('mg-panel-dk')).display, tt: getComputedStyle(document.getElementById('mg-panel-tt')).display, rec: document.querySelectorAll('#tt-board-body .tt-rec').length })")
    res['trophySwitch'] = sw
    print('TROPHY_SWITCH', json.dumps(sw, ensure_ascii=False), flush=True)
    fails.append(chk({'sf': sw['sf']['on'] == ['mg-tab-sf'] and sw['sf']['sf'] != 'none' and sw['sf']['dk'] == 'none' and sw['sf']['tt'] == 'none',
                      'dk': sw['dk']['on'] == ['mg-tab-dk'] and sw['dk']['dk'] != 'none' and sw['dk']['sf'] == 'none' and sw['dk']['tt'] == 'none',
                      'tt': sw['tt']['on'] == ['mg-tab-tt'] and sw['tt']['tt'] != 'none' and sw['tt']['sf'] == 'none' and sw['tt']['dk'] == 'none' and sw['tt']['rec'] == 1},
                     'trophy tab switch sf ↔ dk ↔ tt: panel/tab states + tt record intact'))
    await pg.evaluate("() => document.getElementById('sf-close').click()")
    await pg.wait_for_timeout(300)

    await pg.evaluate("() => window.__WT.openTvSheet()")
    await pg.wait_for_timeout(900)
    tv0 = await pg.evaluate("""() => { const tabs = [...document.querySelectorAll('#tk-tabs .tk-tab')].map(b => ({ key: b.dataset.tvTab, text: b.textContent.trim(), on: b.classList.contains('on'), sel: b.getAttribute('aria-selected'), hidden: b.hidden }));
        const rows = [...document.querySelectorAll('#tk-list .tk-row')].map(r => ({ name: r.querySelector('.tk-name').textContent, sub: r.querySelector('.tk-sub2') ? r.querySelector('.tk-sub2').textContent : '' }));
        return { open: document.getElementById('tiktok-modal').style.display, tabs, firstRows: rows.slice(0, 3), n: rows.length }; }""")
    res['tvSheet'] = tv0
    print('TVSHEET', json.dumps(tv0, ensure_ascii=False), flush=True)
    fails.append(chk({'order': [t['key'] for t in tv0['tabs']] == ['edit', 'music', 'vlog'], 'editOn': tv0['tabs'][0]['on'] and tv0['tabs'][0]['sel'] == 'true' and not tv0['tabs'][1]['on'],
                      'editFirst': tv0['firstRows'][0]['name'].startswith('[팬콘]'), 'n': tv0['n'] >= 39}, 'TV sheet: tabs 🎤 팬콘 → 🎵 음악방송 → 🎬 자컨 브이로그 · default 🎤 팬콘'))

    rows_edit = await pg.evaluate("() => [...document.querySelectorAll('#tk-list .tk-row .tk-name')].map(e => e.textContent)")
    elv_rows = [r for r in rows_edit if r.startswith('[팬콘] elv ·')]
    res['elvTitles'] = elv_rows
    want = [f'[팬콘] elv · {s}' for s in SONGS.values()]
    missing = [w for w in want if w not in rows_edit]
    fails.append(chk({'elv14': len(elv_rows) >= 14, 'allSongs': len(missing) == 0, 'noHash': not any('직캠 #' in r for r in rows_edit)},
                     '🎤 팬콘 list: elv 14편 titles are song names (#26~#39)'))
    if missing: print('MISSING_TITLES', missing, flush=True)

    await pg.evaluate("() => document.querySelector('#tk-tabs [data-tv-tab=\"music\"]').click()")
    await pg.wait_for_timeout(500)
    tv1 = await pg.evaluate("() => ({ on: [...document.querySelectorAll('#tk-tabs .tk-tab.on')].map(b => b.dataset.tvTab), names: [...document.querySelectorAll('#tk-list .tk-row .tk-name')].map(e => e.textContent), n: document.querySelectorAll('#tk-list .tk-row').length })")
    res['tvMusic'] = {'on': tv1['on'], 'first': tv1['names'][0], 'first3': tv1['names'][:3], 'n': tv1['n'], 'namesHead': tv1['names'][:6] }
    print('TVMUSIC', json.dumps(res['tvMusic'], ensure_ascii=False), flush=True)
    fails.append(chk({'on': tv1['on'] == ['music'], 'santaFirst': res['tvMusic']['first'] == 'Santa tell me (Cover)', 'count': tv1['n'] >= 12}, '🎵 음악방송 list: Santa tell me (Cover) is the 1st row'))
    await shot(pg, f'{OUT}/tv_music_santa_top.png')
    await pg.evaluate("() => document.querySelector('#tk-tabs [data-tv-tab=\"vlog\"]').click()")
    await pg.wait_for_timeout(400)
    tv2 = await pg.evaluate("() => ({ on: [...document.querySelectorAll('#tk-tabs .tk-tab.on')].map(b => b.dataset.tvTab), n: document.querySelectorAll('#tk-list .tk-row').length, first: (document.querySelector('#tk-list .tk-name') || {}).textContent })")
    print('TVVLOG', json.dumps(tv2, ensure_ascii=False), flush=True)
    fails.append(chk({'on': tv2['on'] == ['vlog'], 'n': tv2['n'] > 0}, '🎬 자컨 브이로그 tab renders list'))
    await pg.evaluate("() => window.__WT.closeTvSheet()")
    await pg.wait_for_timeout(300)

    chans = await pg.evaluate("() => window.__WT.tvState().channels")
    i_santa = next((i for i, c in enumerate(chans) if 'tv_cover_santa_tell_me.mp4' in c['src']), -1)
    i_elv26 = next((i for i, c in enumerate(chans) if c['src'].endswith('tv_fancon_26.mp4')), -1)
    print('IDX', i_santa, i_elv26, chans[i_elv26] and chans[i_elv26]['title'], flush=True)

    async def wait_board(idx):
        await pg.evaluate("(i) => window.__WT.tvSelect(i)", idx)
        st = None
        for _ in range(50):
            await pg.wait_for_timeout(500)
            st = await pg.evaluate("""() => { const s = window.__WT.tvState(); const f = window.__WT.tvBoardFit();
                return { idx: s.idx, rs: s.readyState, vw: s.videoWidth, vh: s.videoHeight, boardVideo: s.boardShowsVideo, elPaused: s.elPaused, ct: s.currentTime, fit: f }; }""")
            if st['idx'] == idx and (st['rs'] or 0) >= 2 and st['boardVideo']: break
        return st

    b16 = await wait_board(i_santa)
    res['board169'] = b16
    print('BOARD_169', json.dumps(b16), flush=True)
    fails.append(chk({'dims': (b16['vw'], b16['vh']) == (1280, 720), 'video': b16['boardVideo'], 'fitOff': b16['fit'] and b16['fit']['fitOn'] is False}, '16:9 Santa tell me on board: plain fit (fitOn=false)'))
    b43 = await wait_board(i_elv26)
    res['board43'] = b43
    print('BOARD_43', json.dumps(b43), flush=True)
    fails.append(chk({'dims': (b43['vw'], b43['vh']) == (960, 720), 'video': b43['boardVideo'], 'fitOn': b43['fit'] and b43['fit']['fitOn'] is True,
                      'aspect': abs((b43['fit'] or {}).get('videoAspect', 0) - 4 / 3) < 0.01 and abs((b43['fit'] or {}).get('screenAspect', 0) - 16 / 9) < 0.01},
                     '4:3 elv #26 on board: blur-side fit (fitOn=true · videoAspect 1.3333 / screen 16:9)'))
    await pg.evaluate("() => { const W = window.__WT; const b = W.world.tiktokBoard.pos; W.teleport(b.x, b.z - 13.5); W.view.yaw = Math.PI; W.view.pitch = 0.12; W.view.dist = 15; W.snapCamera(); }")
    await pg.wait_for_timeout(1500)
    await shot(pg, f'{OUT}/tv_elv_blur.png')
    idle = await pg.evaluate("() => { const tb = window.__WT.world.tiktokBoard; tb.useIdleScreen(0); return window.__WT.tvBoardFit(); }")
    res['idleFit'] = idle
    fails.append(chk({'idleOff': idle and idle['fitOn'] is False}, 'useIdleScreen resets fitOn=false (channel card back)'))
    res['errorsB'] = {'pageerror': errs[:5], 'console': cerr[:5], 'http4xx': http_bad[:10]}
    fails.append(chk({'pageerror': len(errs) == 0, 'console': len(cerr) == 0, 'http4xx': len(http_bad) == 0}, 'page B: no pageerror / console error / 4xx'))
    await pg.close(); await ctxB.close(); await br.close()
    res['fails'] = sum(1 for f in fails if not f); res['total'] = len(fails); res['pass'] = all(fails)
    save_res(res, 'B')
    print('SECTION B', 'PASS' if res['pass'] else 'FAIL', f'({sum(fails)}/{len(fails)})', flush=True)
    return res


# ============================================================================ SECTION C
TTFF_JS = """() => new Promise((res) => { const W = window.__WT; const t0 = performance.now();
    try { window.__enterCabinForGame(); } catch (e) { return res({ err: String(e) }); }
    const check = () => { const r = W.world.roomTV; const v = r && r.video;
      if (v && v.readyState >= 2 && r.usingVideo && !v.paused) return res({ ms: Math.round(performance.now() - t0), rs: v.readyState, usingVideo: r.usingVideo, ct: +(v.currentTime || 0).toFixed(2), muted: v.muted, src: (v.currentSrc || v.src || '').split('/').pop(), w: v.videoWidth, h: v.videoHeight });
      if (performance.now() - t0 > 18000) return res({ ms: -1, rs: v ? v.readyState : -1, usingVideo: r ? r.usingVideo : null, paused: v ? v.paused : null, src: v ? (v.currentSrc || '').split('/').pop() : null });
      requestAnimationFrame(check); };
    check(); })"""


async def ttff_run(pw, url, near_wait_ms, label):
    brx = await pw.chromium.launch(args=BR_ARGS)
    cx = await brx.new_context(viewport={'width': 430, 'height': 932})
    pgx = await cx.new_page(); errsx = []; cerrx = []; badx = []
    pgx.on('pageerror', lambda e: errsx.append(str(e)))
    pgx.on('console', lambda m: cerrx.append(m.text) if m.type == 'error' else None)
    pgx.on('response', lambda r: badx.append(f'{r.status} {r.url[:100]}') if r.status >= 400 else None)

    async def _r(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            STATE['writes'].append({'method': mt, 'url': u.split('/rest/v1/')[-1][:100]})
            await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
        elif 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u: await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else: await route.continue_()
    await pgx.route('**/rest/v1/**', _r)
    await pgx.add_init_script(FAKE_WS)
    await pgx.goto(url, wait_until='load', timeout=180000)
    await pgx.wait_for_timeout(2500)
    if await pgx.is_visible('#gift-notice.on'): await pgx.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pgx.is_visible('#intro-nick'):
        await pgx.fill('#intro-nick', 'QA점검용V'); await pgx.evaluate("() => document.getElementById('intro-start').click()")
    await pgx.wait_for_timeout(2500)
    if await pgx.is_visible('#update-notice-modal.open'): await pgx.evaluate("() => document.getElementById('un-ok').click()")
    for _ in range(60):
        if await pgx.evaluate("() => !!(window.__WT && window.__WT.ready)"): break
        await pgx.wait_for_timeout(1000)
    await pgx.wait_for_timeout(800)
    if await pgx.is_visible('#xmas-hour-banner'):
        await pgx.evaluate("() => window.__wcXmas.end('timer')"); await pgx.wait_for_timeout(400)
    door = await pgx.evaluate("() => { const d = window.__WT.world.cabinDoorPos; return d ? { x: d.x, z: d.z } : { x: -16.5, z: -17 }; }")
    await pgx.evaluate("(d) => window.__WT.teleport(d.x + 1.5, d.z + 2.5)", door)
    pre = None; ready_ms = None
    if near_wait_ms > 0:
        # 프리워밍이 버퍼를 채워 준비될 때까지(최대 near_wait_ms) 기다렸다 들어간다 — 길을 걸어와 문 앞에 다다른 상황
        t0r = asyncio.get_event_loop().time()
        while True:
            await pgx.wait_for_timeout(400)
            pre = await pgx.evaluate("""() => { const n = window.__WT.verticalTvNow ? window.__WT.verticalTvNow() : null; const r = window.__WT.world.roomTV; const v = r && r.video;
                return n ? { idx: n.idx, title: n.title, prewarmOn: n.prewarmOn, prewarmed: n.prewarmed, src: n.src ? n.src.split('/').pop() : '', rs: v ? v.readyState : null, ct: v ? +v.currentTime.toFixed(2) : null, paused: v ? v.paused : null, muted: v ? v.muted : null } : null; }""")
            if pre and (pre.get('rs') or 0) >= 2: break
            if (asyncio.get_event_loop().time() - t0r) * 1000 > near_wait_ms: break
        ready_ms = int((asyncio.get_event_loop().time() - t0r) * 1000)
        print('PREWARM_READY', label, ready_ms, json.dumps(pre, ensure_ascii=False), flush=True)
    r = await pgx.evaluate(TTFF_JS)
    await pgx.wait_for_timeout(1200)
    st = await pgx.evaluate("() => { const n = window.__WT.verticalTvNow(); return { idx: n.idx, title: n.title, readyState: n.readyState, paused: n.paused, muted: n.muted, ct: n.currentTime, w: n.w, h: n.h, prewarmed: n.prewarmed }; }")
    print('TTFF', label, json.dumps({'pre': pre, 'ttff': r, 'after': st}, ensure_ascii=False), flush=True)
    await pgx.close(); await cx.close(); await brx.close()
    return {'pre': pre, 'prewarmReadyMs': ready_ms, 'ttff': r, 'after': st, 'errs': errsx[:3], 'cerr': cerrx[:3], 'http4xx': badx[:5]}


async def run_c(pw):
    res = {}; fails = []
    new_v = await ttff_run(pw, URL, 16000, 'NEW')
    res['ttffNew'] = new_v
    fails.append(chk({'ms': 0 < new_v['ttff'].get('ms', -1) < 2000, 'playing': new_v['ttff'].get('usingVideo') is True and new_v['ttff'].get('rs', 0) >= 2,
                      'prewarm': bool(new_v['pre'] and new_v['pre'].get('prewarmOn') and new_v['pre'].get('prewarmed') and new_v['pre'].get('rs') is not None and new_v['pre']['rs'] >= 1),
                      'audio': new_v['after'].get('muted') is False,
                      'clean': len(new_v['errs']) == 0 and len(new_v['cerr']) == 0 and len(new_v['http4xx']) == 0},
                     'vertical TV (new am20): prewarmed near cabin → first frame after enter <2s · sound on · no errors'))
    if MODE == 'local':
        if not os.path.exists(f'{OLD_DIR}/main.js'):
            os.makedirs(OLD_DIR, exist_ok=True)
            subprocess.run(f'cd {ROOT} && git archive 83ebb11 | tar -x -C {OLD_DIR}', shell=True, check=True)
        threading.Thread(target=serve, args=(OLD_DIR, PORT_OLD), daemon=True).start()
        old_v = await ttff_run(pw, OLD_URL, 0, 'OLD')
        res['ttffOld'] = old_v
        if old_v['ttff'].get('ms', -1) > 0 and new_v['ttff'].get('ms', -1) > 0:
            res['ttffGain'] = {'old_ms': old_v['ttff']['ms'], 'new_ms': new_v['ttff']['ms'], 'x': round(old_v['ttff']['ms'] / max(1, new_v['ttff']['ms']), 2)}
            print('TTFF_GAIN', json.dumps(res['ttffGain']), flush=True)
        fails.append(chk({'oldOk': old_v['ttff'].get('ms', -1) > 0}, f"vertical TV (old am19 baseline) measured: {old_v['ttff'].get('ms')}ms"))
    res['fails'] = sum(1 for f in fails if not f); res['total'] = len(fails); res['pass'] = all(fails)
    save_res(res, 'C')
    print('SECTION C', 'PASS' if res['pass'] else 'FAIL', f'({sum(fails)}/{len(fails)})', flush=True)
    return res


async def main():
    if MODE == 'local':
        threading.Thread(target=serve, args=(ROOT, PORT), daemon=True).start()
    out = {}
    async with async_playwright() as pw:
        if SECT in ('ALL', 'A'):
            out['A'] = await run_a(pw)
        if SECT in ('ALL', 'B'):
            out['B'] = await run_b(pw)
        if SECT in ('ALL', 'C'):
            out['C'] = await run_c(pw)
    # 섹션별 결과 합치기 (다른 실행에서 만든 결과도 포함)
    for t in ('A', 'B', 'C'):
        p = f'{OUT}/result_{t}.json'
        if os.path.exists(p) and t not in out:
            try: out[t] = json.load(open(p, encoding='utf-8'))
            except Exception: pass
    ok = all(v.get('pass') for v in out.values()) and bool(out)
    print('RESULT', MODE, SECT, 'PASS' if ok else 'FAIL', {k: v.get('pass') for k, v in out.items()}, flush=True)
    if ok and SECT in ('ALL', 'C'):
        copies = [(f'{OUT}/slot2_enter.png', f'{DL}/am20_slot2_expanded.png'), (f'{OUT}/trophy_default_tt.png', f'{DL}/am20_trophy_default_tt.png'),
                  (f'{OUT}/tv_elv_blur.png', f'{DL}/am20_tv_elv_blur.png'), (f'{OUT}/tv_music_santa_top.png', f'{DL}/am20_tv_music_santa_top.png'),
                  (f'{OUT}/slot2_drawn.png', f'{DL}/am20_slot2_drawn.png'), (f'{OUT}/slot2_after.png', f'{DL}/am20_slot2_after.png')]
        if MODE == 'live':
            copies = [(s, d.replace('/am20_', '/am20_live_')) for s, d in copies]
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

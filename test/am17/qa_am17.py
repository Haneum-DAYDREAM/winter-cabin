"""am17 QA — ① ✍️ 케이크 앞 눈밭 그림그리기(드로잉·도장·쉐이딩·뽀득·저장 디바운스·초기화·사진·나가기)
② 🏆 대회장 👑 꼬리잡기 카드 글씨 대비
③ 👑 꼬리잡기 모집 배너(룰 카드를 안 연 사람 화면 · 참여하기 · ✕ · 자동 숨김)
④ 🧭 장한음 NPC UTC 순회 저프레임 지터 완화
⑤ 🎆 콘서트장에서 정각 폭죽(무대·객석 상공 앵커 + 수동 폭죽)
usage: python3 test/am17/qa_am17.py [local|live] [ver]
"""
import os, sys, json, asyncio, threading, http.server, functools, math
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8341
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261224am17'
OUT = f'{ROOT}/test/am17/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
CFG = [{"nickname":"concert_2026","species":"on"},{"nickname":"birthday_2026","species":"on"},{"nickname":"edit_public_2026","species":"on"},{"nickname":"popcorn_2026","species":"off"},{"nickname":"group_dance_2026","species":"off"},{"nickname":"anon_ball_2026","species":"off"}]
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
SAMPLE_RECS = [
  {"roundId":"ttq1","dur":60,"botFill":True,"count":5,
   "scores":[{"nick":"눈송이","sec":30.0,"isBot":True},{"nick":"QA점검용","sec":22.0,"isBot":False},{"nick":"핫초코","sec":16.0,"isBot":True},{"nick":"루돌프","sec":9.0,"isBot":True},{"nick":"종소리","sec":3.0,"isBot":True}],
   "winner":"눈송이","winnerSec":30.0,"createdAt":"2026-12-24T13:30:00.000Z"},
  {"roundId":"ttq2","dur":60,"botFill":True,"count":5,
   "scores":[{"nick":"루돌프","sec":26.0,"isBot":True},{"nick":"눈송이","sec":18.0,"isBot":True},{"nick":"핫초코","sec":11.0,"isBot":True},{"nick":"루돌프2","sec":7.0,"isBot":True},{"nick":"QA점검용","sec":4.0,"isBot":False}],
   "winner":"루돌프","winnerSec":26.0,"createdAt":"2026-12-24T12:10:00.000Z"},
]

STATE = {'snow_rows': [], 'writes': [], 'snow_writes': []}

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Q, directory=ROOT)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h) as httpd: httpd.serve_forever()
    except OSError: pass

async def shot(pg, path, full=False):
    for _ in range(3):
        try: await pg.screenshot(path=path, timeout=45000, full_page=full); return True
        except Exception as e: print('shot retry', path, str(e)[:60]); await pg.wait_for_timeout(500)
    return False

def chk(d, name):
    ok = all(d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False))
    return ok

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
            if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
                try: bd = json.loads(request.post_data or '{}')
                except Exception: bd = {}
                STATE['writes'].append(mt + ' ' + u.split('/rest/v1/')[-1][:80])
                if isinstance(bd, dict) and bd.get('kind') == 'snow_canvas':
                    STATE['snow_writes'].append({'method': mt, 'url': u, 'id': bd.get('id'), 'kind': bd.get('kind'), 'nick': bd.get('nickname'), 'species': bd.get('species', '')})
                    if mt == 'PATCH':
                        await route.fulfill(status=204, body='', headers={'content-type': 'application/json', 'content-range': '*/1'})
                    else:
                        await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
                        # 이후 이 행이 서버에 저장됐다고 가정
                        STATE['snow_rows'] = [{'id': bd.get('id'), 'nickname': bd.get('nickname'), 'species': bd.get('species'), 'created_at': bd.get('created_at')}]
                else:
                    await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif 'kind=eq.snow_canvas' in u:
                await route.fulfill(status=200, body=json.dumps(STATE['snow_rows'], ensure_ascii=False), headers={'content-type': 'application/json'})
            elif 'kind=eq.tt_match' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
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
            if await pg.evaluate("() => !!(window.__WT && window.__WT.ready && window.__WT.snowDrawState)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800)
        if await pg.is_visible('#xmas-hour-banner'): await pg.evaluate("() => window.__wcXmas.end('timer')"); await pg.wait_for_timeout(400)
        # 대회장 기록 로컬 시드
        await pg.evaluate("(recs) => { localStorage.setItem('wc_tt_records_v1', JSON.stringify(recs)); localStorage.setItem('wc_tt_skill_mul_v1','1'); }", SAMPLE_RECS)
        await pg.wait_for_timeout(200)

        # ============================================================ ① 눈밭 그림그리기
        res['patchCheck'] = await pg.evaluate("""() => { const W = window.__WT, sd = W.snowDrawState(); const p = sd.patch; let bad = 0, hmin = 9, hmax = -9; const samples = [];
          for (let i = 0; i <= 12; i++) for (let j = 0; j <= 12; j++) { const x = p.x0 + (p.w * i) / 12, z = p.z0 + (p.d * j) / 12;
            const ice = W.skateIceAt(x, z); const cy = W.world.cakeHeightAt ? W.world.cakeHeightAt(x, z) : 0; const inz = W.world.inCakeStairZone ? W.world.inCakeStairZone(x, z) : false;
            if (ice || cy > 0 || inz) bad++;
            W.teleport(x, z); const gy = W.player.pos.y; if (gy < hmin) hmin = gy; if (gy > hmax) hmax = gy; }
          return { bad, hmin: +hmin.toFixed(2), hmax: +hmax.toFixed(2), cake: { x: W.world.birthdayCakePos.x, z: W.world.birthdayCakePos.z }, center: { x: p.cx, z: p.cz },
            distCake: +Math.hypot(p.cx - W.world.birthdayCakePos.x, p.cz - W.world.birthdayCakePos.z).toFixed(1), mesh: !!W.snowDraw.mesh }; }""")
        print('PATCH', json.dumps(res['patchCheck'], ensure_ascii=False))
        chk({'free': res['patchCheck']['bad'] == 0, 'mesh': res['patchCheck']['mesh'],
             'front_of_cake': res['patchCheck']['center']['x'] == res['patchCheck']['cake']['x'] and 15 < res['patchCheck']['distCake'] < 30}, 'patch placement')

        await pg.evaluate("() => window.__WT.teleport(64, -12.2)")
        await pg.wait_for_timeout(1500)
        s_near = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { btnShown: s.btnShown, btnText: (document.getElementById('snow-draw-btn')||{}).textContent, btnVis: !!document.getElementById('snow-draw-btn').offsetParent }; }")
        print('NEAR', json.dumps(s_near, ensure_ascii=False))
        chk({'btn_shown': s_near['btnShown'] and s_near['btnVis'], 'btn_text': '눈밭 그리기' in (s_near['btnText'] or '')}, 'near field button')
        # 멀리 있으면 버튼 숨김
        await pg.evaluate("() => window.__WT.teleport(0, 8)")
        await pg.wait_for_timeout(900)
        far = await pg.evaluate("() => window.__WT.snowDrawState().btnShown")
        chk({'far_hidden': far is False}, 'far button hidden')
        await pg.evaluate("() => window.__WT.teleport(64, -12.2)")
        await pg.wait_for_timeout(1000)

        await pg.evaluate("() => document.getElementById('snow-draw-btn').click()")
        await pg.wait_for_timeout(1500)
        res['enter'] = await pg.evaluate("""() => { const s = window.__WT.snowDrawState(); return { ...s, stick: getComputedStyle(document.getElementById('stick')).display,
          actions: getComputedStyle(document.getElementById('actions')).display, title: document.querySelector('.sd-title').textContent, sub: document.querySelector('.sd-sub').textContent,
          done: document.getElementById('sd-done').textContent, tools: [...document.querySelectorAll('.sd-tool')].map(b => b.textContent.trim()), acts: [...document.querySelectorAll('.sd-act')].map(b => b.textContent.trim()) }; }""")
        print('ENTER', json.dumps({k: res['enter'][k] for k in ['active','uiOn','bodyOn','toolOn','cam','player','stick','actions','title','sub','done','tools','acts']}, ensure_ascii=False))
        chk({'active': res['enter']['active'] and res['enter']['uiOn'] and res['enter']['bodyOn'],
             'topdown_cam': abs(res['enter']['cam']['pitch'] - 1.17) < 0.02 and abs(res['enter']['cam']['yaw']) < 0.02 and abs(res['enter']['cam']['tz'] + 15.3) < 0.1 and res['enter']['cam']['dist'] >= 16,
             'lock_ui': res['enter']['stick'] == 'none' and res['enter']['actions'] == 'none',
             'share_text': '다 같이 공유' in res['enter']['sub'] and '다른 사람들한테도 보여요' in res['enter']['sub'],
             'tools5': sum(1 for t in res['enter']['tools'] if any(e in t for e in ['발굽','고양이','강아지','하트','별'])) == 5,
             'two_brushes': any('나뭇가지' in t for t in res['enter']['tools']) and any('손가락' in t for t in res['enter']['tools']),
             'acts': any('눈으로 덮기' in t for t in res['enter']['acts']) and any('사진 저장' in t for t in res['enter']['acts'])}, 'enter draw mode')
        # 이동 잠금 — 키 입력으로 걸어도 자리 그대로
        p0 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
        await pg.evaluate("() => { window.__WT.keys.up = true; }")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { window.__WT.keys.up = false; }")
        p1 = await pg.evaluate("() => ({ x: window.__WT.player.pos.x, z: window.__WT.player.pos.z })")
        chk({'move_locked': abs(p1['x'] - p0['x']) < 0.01 and abs(p1['z'] - p0['z']) < 0.01}, 'movement locked')

        # ---- 나뭇가지 드래그(진짜 포인터 이벤트) ----
        pts = [(0.16, 0.62), (0.22, 0.40), (0.30, 0.56), (0.36, 0.36), (0.44, 0.60)]   # 'M' 처럼 굽이치는 선
        scr = []
        for (u, v) in pts:
            s = await pg.evaluate("([u, v]) => window.__WT.snowDrawUVToScreen(u, v)", [u, v])
            scr.append((s['x'], s['y']))
        print('SCREEN_PTS', json.dumps([(round(a,1), round(b,1)) for a, b in scr]))
        await pg.mouse.move(scr[0][0], scr[0][1])
        await pg.mouse.down()
        for (x, y) in scr[1:]:
            await pg.mouse.move(x, y, steps=10)
        await pg.mouse.up()
        await pg.wait_for_timeout(250)
        s_after_drag = await pg.evaluate("""() => { const W = window.__WT; const s = W.snowDrawState();
          const along = [[0.19, 0.51], [0.26, 0.48], [0.33, 0.46], [0.40, 0.48], [0.22, 0.40], [0.30, 0.56]];
          const px = along.map(([u, v]) => W.snowDrawPixel(u, v));
          return { ...s, alongPx: px, carvePx: W.snowDrawPixel(0.22, 0.45) }; }""")
        print('AFTER_DRAG', json.dumps({k: s_after_drag[k] for k in ['strokeCount','stampCount','sfxCount','paintCount','pendingSave','saveCount','dirty'] if k in s_after_drag}, ensure_ascii=False), 'heightStats', s_after_drag['heightStats'], 'alongPx', s_after_drag['alongPx'])
        chk({'stroke': s_after_drag['strokeCount'] >= 1, 'carved': s_after_drag['heightStats']['carved'] > 50, 'sfx': s_after_drag['sfxCount'] >= 1,
             'repaint': s_after_drag['paintCount'] >= 2, 'debounce_pending': s_after_drag['pendingSave'] is True and s_after_drag['saveCount'] == 0,
             'line_depth': max(s_after_drag['alongPx']) < 0.6}, 'twig drag + debounce pending')
        # 디바운스: 1.5초 전엔 저장 안 됨
        await pg.wait_for_timeout(700)
        mid_save = await pg.evaluate("() => ({ saveCount: window.__WT.snowDrawState().saveCount, pendingSave: window.__WT.snowDrawState().pendingSave })")
        chk({'no_early_save': mid_save['saveCount'] == 0 and mid_save['pendingSave'] is True}, 'debounce not yet saved (≈1s)')
        for _ in range(30):
            sc = await pg.evaluate("() => window.__WT.snowDrawState().saveCount")
            if sc >= 1: break
            await pg.wait_for_timeout(200)
        s_saved = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return s; }")
        w1 = STATE['snow_writes'][-1] if STATE['snow_writes'] else None
        print('SAVED1', json.dumps({'saveCount': s_saved['saveCount'], 'lastSize': s_saved['lastSize'], 'mode': s_saved['lastSaveMode'], 'savedOk': s_saved['savedOk'], 'status': s_saved['status']}, ensure_ascii=False), 'write', (w1 or {}).get('method'), (w1 or {}).get('url', '')[-60:])
        chk({'saved_once': s_saved['saveCount'] == 1 and s_saved['savedOk'] is True, 'size_ok': 800 < s_saved['lastSize'] <= 40 * 1024,
             'dataurl_jpeg': (w1 or {}).get('species', '').startswith('data:image/jpeg'), 'row_id': (w1 or {}).get('id') == 'snow_canvas_main' and (w1 or {}).get('kind') == 'snow_canvas'}, 'first save (debounced)')
        # 저장 dataURL 디코드 크기
        dec = await pg.evaluate("""async (u) => { const img = new Image(); await new Promise((res, rej) => { img.onload = res; img.onerror = rej; img.src = u; }); const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight; const g = c.getContext('2d'); g.drawImage(img, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data; let dark = 0; for (let i = 0; i < d.length; i += 4) if (d[i] < 230) dark++; return { w: img.naturalWidth, h: img.naturalHeight, dark, len: u.length }; }""", (w1 or {}).get('species', ''))
        print('DECODE', json.dumps(dec))
        chk({'decode_size': dec['w'] == 256 and dec['h'] == 205, 'decode_has_marks': dec['dark'] > 40 and dec['len'] <= 40 * 1024}, 'saved jpeg content')

        # ---- 도장 5종 콕콕 ----
        stamp_uv = {'hoof': (0.62, 0.36), 'cat': (0.70, 0.36), 'dog': (0.78, 0.36), 'heart': (0.66, 0.62), 'star': (0.80, 0.62)}
        for kind, (u, v) in stamp_uv.items():
            await pg.evaluate("(k) => { const b = document.querySelector(`.sd-stamp[data-stamp=\"${k}\"]`); b.click(); }", kind)
            await pg.wait_for_timeout(120)
            s = await pg.evaluate("([u, v]) => window.__WT.snowDrawUVToScreen(u, v)", [u, v])
            await pg.mouse.move(s['x'], s['y'])
            await pg.mouse.down(); await pg.wait_for_timeout(60); await pg.mouse.up()
            await pg.wait_for_timeout(160)
        s_st = await pg.evaluate("""() => { const W = window.__WT; const s = W.snowDrawState(); const px = {}; const uv = {hoof:[0.62,0.36],cat:[0.70,0.36],dog:[0.78,0.36],heart:[0.66,0.62],star:[0.80,0.62]};
          for (const [k, [u, v]] of Object.entries(uv)) { let mn = 1; for (let du = -0.05; du <= 0.05; du += 0.0125) for (let dv = -0.05; dv <= 0.05; dv += 0.0125) { const h = W.snowDrawPixel(u + du, v + dv); if (h < mn) mn = h; } px[k] = +mn.toFixed(3); }
          return { stampCount: s.stampCount, toolOn: s.toolOn, px, carved: s.heightStats.carved, dirty: s.dirty, pendingSave: s.pendingSave }; }""")
        print('STAMPS', json.dumps(s_st, ensure_ascii=False))
        chk({'five_stamps': s_st['stampCount'] == 5 and s_st['toolOn']['stamps'] == ['star'],
             'stamp_depth': all(v < 0.7 for v in s_st['px'].values())}, 'five stamps')
        # 두번째 저장(도장 후 디바운스) — 이번엔 PATCH(1행 갱신)
        for _ in range(30):
            sc = await pg.evaluate("() => window.__WT.snowDrawState().saveCount")
            if sc >= 2: break
            await pg.wait_for_timeout(200)
        s_saved2 = await pg.evaluate("() => window.__WT.snowDrawState()")
        w2 = STATE['snow_writes'][-1] if STATE['snow_writes'] else None
        print('SAVED2', json.dumps({'saveCount': s_saved2['saveCount'], 'lastSize': s_saved2['lastSize'], 'mode': s_saved2['lastSaveMode'], 'status': s_saved2['status']}, ensure_ascii=False), 'write', (w2 or {}).get('method'), (w2 or {}).get('url', '')[-60:])
        chk({'saved2': s_saved2['saveCount'] == 2 and s_saved2['savedOk'] is True, 'patch_1row': (w2 or {}).get('method') == 'PATCH' and 'id=eq.snow_canvas_main' in (w2 or {}).get('url', ''),
             'size_ok': 800 < s_saved2['lastSize'] <= 40 * 1024, 'stamp_count_in_save': s_saved2['lastSaveMode'] == 'patch:ok'}, 'second save via PATCH')
        # 입체 쉐이딩 — 그림자(#9db0d4 계열)와 하이라이트(#fff) 픽셀이 실제로 생겼는지
        shade = await pg.evaluate("""() => { const sd = window.__WT.snowDraw; const d = sd.shadeCtx.getImageData(0, 0, sd.W, sd.H).data; let shadow = 0, hi = 0, base = 0, minR = 255, alphaEdge = 0, alphaIn = 0;
          for (let i = 0; i < d.length; i += 4) { const r = d[i], g = d[i + 1], b = d[i + 2], a = d[i + 3];
            if (r < 215 && b > r + 20) shadow++; if (r >= 250 && g >= 252 && b >= 253) hi++; if (r > 235 && r < 250) base++; if (r < minR) minR = r; }
          // 가장자리 알파 페이드: 첫 줄/가운데 줄 alpha
          const W = sd.W, H = sd.H; alphaEdge = d[(Math.floor(H / 2) * W + 0) * 4 + 3]; alphaIn = d[(Math.floor(H / 2) * W + 40) * 4 + 3];
          return { shadow, hi, base, minR, alphaEdge, alphaIn, n: d.length / 4 }; }""")
        print('SHADE', json.dumps(shade))
        chk({'shadow_px': shade['shadow'] > 100, 'highlight_px': shade['hi'] > 500, 'base_snow': shade['base'] > 1000, 'edge_alpha_fade': shade['alphaEdge'] < 30 and shade['alphaIn'] == 255}, '3D shading bake')
        await pg.wait_for_timeout(400)
        await shot(pg, f'{DL}/am17_snow_draw_mode.png')
        await pg.wait_for_timeout(300)

        # ---- 📸 사진 저장 ----
        try:
            async with pg.expect_download(timeout=20000) as dlinfo:
                await pg.evaluate("() => document.getElementById('sd-photo').click()")
            dl = await dlinfo.value
            await dl.save_as(f'{OUT}/photo_download.jpg')
            psize = os.path.getsize(f'{OUT}/photo_download.jpg')
            photo = {'name': dl.suggested_filename, 'size': psize, 'photoCount': await pg.evaluate("() => window.__WT.snowDrawState().photoCount")}
        except Exception as e:
            photo = {'err': str(e)[:120], 'photoCount': await pg.evaluate("() => window.__WT.snowDrawState().photoCount")}
        print('PHOTO', json.dumps(photo, ensure_ascii=False))
        chk({'photo_dl': photo.get('photoCount') == 1 and photo.get('size', 0) > 20000 and photo.get('name', '').endswith('.jpg')}, 'photo save download')

        # ---- 🧹 눈으로 덮기 (확인 1번) ----
        await pg.evaluate("() => document.getElementById('sd-reset').click()")
        await pg.wait_for_timeout(300)
        c_on = await pg.evaluate("() => ({ confirmOn: window.__WT.snowDrawState().confirmOn, carved: window.__WT.snowDrawState().heightStats.carved })")
        await pg.evaluate("() => document.getElementById('sd-confirm-no').click()")
        await pg.wait_for_timeout(200)
        c_no = await pg.evaluate("() => ({ confirmOn: window.__WT.snowDrawState().confirmOn, carved: window.__WT.snowDrawState().heightStats.carved })")
        chk({'confirm_opens': c_on['confirmOn'] is True and c_on['carved'] > 0, 'cancel_keeps': c_no['confirmOn'] is False and c_no['carved'] == c_on['carved']}, 'reset confirm (cancel)')
        await pg.evaluate("() => document.getElementById('sd-reset').click()")
        await pg.wait_for_timeout(250)
        await pg.evaluate("() => document.getElementById('sd-confirm-yes').click()")
        await pg.wait_for_timeout(400)
        c_yes = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { carved: s.heightStats.carved, avg: s.heightStats.avg, min: s.heightStats.min, status: s.status }; }")
        for _ in range(30):
            sc = await pg.evaluate("() => window.__WT.snowDrawState().saveCount")
            if sc >= 3: break
            await pg.wait_for_timeout(200)
        s_r = await pg.evaluate("() => window.__WT.snowDrawState()")
        w3 = STATE['snow_writes'][-1] if STATE['snow_writes'] else None
        print('RESET', json.dumps({'carved': c_yes['carved'], 'avg': c_yes['avg'], 'saveCount': s_r['saveCount'], 'mode': s_r['lastSaveMode'], 'size': s_r['lastSize']}, ensure_ascii=False))
        chk({'reset_clears': c_yes['carved'] == 0 and c_yes['avg'] == 1.0, 'reset_saves': s_r['saveCount'] == 3 and s_r['savedOk'] is True and (w3 or {}).get('method') == 'PATCH'}, 'reset (snow cover) + save')

        # ---- 다른 사람이 그리면: 릴레이 알림 → 최신 눈밭 다시 읽기 ----
        saved_before_reset = None
        for w in STATE['snow_writes']:
            if w['method'] == 'PATCH' and w['species'] and len(w['species']) > 5000: saved_before_reset = w  # reset 이전(PATCH) 중 큰 것
        prev_draw = [w for w in STATE['snow_writes'] if w['method'] == 'PATCH'][0]  # 두번째 저장(도장 포함)
        STATE['snow_rows'] = [{'id': 'snow_canvas_main', 'nickname': 'QA친구', 'species': prev_draw['species'], 'created_at': '2026-12-24T14:00:00.000Z'}]
        await pg.evaluate("() => window.__WT.snowDrawRemoteChanged({ nick: 'QA친구', at: 'x' })")
        await pg.wait_for_timeout(1800)
        s_rem = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { carved: s.heightStats.carved, remote: s.remote, appliedAt: s.remoteAppliedAt, status: s.status, notice: s.remoteNotice }; }")
        print('REMOTE', json.dumps(s_rem, ensure_ascii=False))
        chk({'remote_applied': s_rem['carved'] > 50 and (s_rem['remote'] or {}).get('nick') == 'QA친구' and s_rem['appliedAt'] > 0,
             'status_remote': 'QA친구' in (s_rem['status'] or '')}, 'remote broadcast → reload canvas')

        # ---- ✕ 완료/나가기 → 평소 카메라 복귀 ----
        cam_before = res['enter']['cam']
        await pg.evaluate("() => document.getElementById('sd-done').click()")
        await pg.wait_for_timeout(800)
        res['exit'] = await pg.evaluate("() => { const s = window.__WT.snowDrawState(); return { active: s.active, uiOn: s.uiOn, bodyOn: s.bodyOn, cam: s.cam, player: s.player, btnShown: s.btnShown }; }")
        print('EXIT', json.dumps(res['exit'], ensure_ascii=False))
        chk({'exited': res['exit']['active'] is False and res['exit']['uiOn'] is False and res['exit']['bodyOn'] is False,
             'cam_restored': abs(res['exit']['cam']['pitch'] - cam_before['pitch']) > 0.3 and res['exit']['cam']['dist'] <= 27.5}, 'exit restores camera')
        # 광장 3인칭으로 그림 보기
        await pg.evaluate("() => { const W = window.__WT; W.teleport(63.2, -8.6); W.view.yaw = 0.0; W.view.pitch = 0.5; W.view.dist = 17; W.view.target.set(64, W.player.pos.y + 1.15, -8.6); W.view.target.set(64, W.player.pos.y + 1.15, -8.6); }")
        await pg.evaluate("() => { const W = window.__WT; W.player.yaw = W.player.targetYaw = Math.PI; }")
        await pg.wait_for_timeout(1400)
        await shot(pg, f'{DL}/am17_snow_draw_plaza.png')

        # ============================================================ ② 대회장 👑 꼬리잡기 카드 글씨 대비
        await pg.evaluate("() => window.__WT.openSfSheet()")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => document.getElementById('mg-tab-tt').click()")
        await pg.wait_for_timeout(800)
        res['trophy'] = await pg.evaluate("""() => { const cards = [...document.querySelectorAll('#tt-board-body .tt-rec')]; const c0 = cards[0]; if (!c0) return { n: 0 };
          const cs = (sel) => { const e = c0.querySelector(sel); if (!e) return null; const s = getComputedStyle(e); return { color: s.color, weight: s.fontWeight, text: e.textContent.trim() }; };
          return { n: cards.length, main: cs('.sf-rec-main'), meta: cs('.tt-rec-meta'), ranks: cs('.tt-rec-ranks'), time: cs('.tt-rec-time'), date: cs('.sf-rec-time'),
            texts: cards.slice(0, 2).map(c => c.textContent.replace(/\\s+/g, ' ').trim()) }; }""")
        print('TROPHY', json.dumps(res['trophy'], ensure_ascii=False))

        def rgb(s):
            return [int(x) for x in s.replace('rgb(', '').replace(')', '').split(',')[:3]]
        def lum(c):
            def f(v):
                v = v / 255
                return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
            return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])
        def contrast(a, b):
            l1, l2 = lum(a), lum(b)
            if l1 < l2: l1, l2 = l2, l1
            return (l1 + 0.05) / (l2 + 0.05)
        bgc = [248, 241, 223]   # 카드 크림 배경 (#fdf6e6~#f2e5c9 중간)
        t = res['trophy']
        cr = {}
        if t.get('n'):
            cr = {'time': contrast(rgb(t['time']['color']), bgc), 'meta': contrast(rgb(t['meta']['color']), bgc), 'ranks': contrast(rgb(t['ranks']['color']), bgc), 'main': contrast(rgb(t['main']['color']), bgc)}
        print('TROPHY_CONTRAST', json.dumps({k: round(v, 2) for k, v in cr.items()}), 'colors', {k: (t.get(k) or {}).get('color') for k in ['time', 'meta', 'ranks', 'main']})
        chk({'cards': t.get('n', 0) == 2, 'time_amber': rgb(t['time']['color']) == [154, 91, 0] and int(t['time']['weight']) >= 700,
             'meta_navy': rgb(t['meta']['color']) == [51, 65, 85], 'ranks_slate': rgb(t['ranks']['color']) == [71, 85, 105],
             'contrast_all': all(v >= 4.5 for v in cr.values())}, 'trophy card contrast')
        await shot(pg, f'{DL}/am17_trophy_contrast.png')
        await pg.evaluate("() => { window.__WT.closeSfSheet(); }")
        await pg.wait_for_timeout(500)

        # ============================================================ ③ 꼬리잡기 모집 배너 (룰 카드 안 연 사람 화면)
        await pg.evaluate("() => window.__WT.teleport(0, 2)")
        await pg.wait_for_timeout(900)
        st0 = await pg.evaluate("() => { const s = window.__WT.tailTagState(); return { rulesOpen: s.rulesOpen, active: s.active, cdOn: s.dom.cdOn, inviteOn: s.dom.inviteOn, inCabin: window.__WT.state.inCabin, sent: s.net.sent }; }")
        print('TT_PRE', json.dumps(st0, ensure_ascii=False))
        # 모의 릴레이: 방장이 [시작하기] → tag_countdown 도착 (룰 카드 안 엶)
        await pg.evaluate("""() => { window.__TT_T0 = Date.now(); window.__WT.tailTagRemote('tag_countdown', { hostId: 'peerHost', hostNick: 'QA방장', startedAt: window.__TT_T0, sec: 10, botFill: true }); }""")
        await pg.wait_for_timeout(500)
        res['invite1'] = await pg.evaluate("() => { const s = window.__WT.tailTagState(); const b = document.getElementById('tt-invite-banner'); return { inviteOn: s.dom.inviteOn, text: s.dom.inviteText, join: s.dom.inviteJoin, disp: getComputedStyle(b).display, rulesOpen: s.rulesOpen, cdOn: s.dom.cdOn, invite: s.invite }; }")
        print('INVITE1', json.dumps(res['invite1'], ensure_ascii=False))
        chk({'banner_on': res['invite1']['inviteOn'] and res['invite1']['disp'] == 'flex' and res['invite1']['rulesOpen'] is False and res['invite1']['cdOn'] is False,
             'text': 'QA방장' in (res['invite1']['text'] or '') and '꼬리잡기 모집 중!' in (res['invite1']['text'] or '') and '초' in (res['invite1']['text'] or ''),
             'join_btn': res['invite1']['join'] == '참여하기', 'host': (res['invite1']['invite'] or {}).get('hostId') == 'peerHost'}, 'invite banner shown (rules closed)')
        await shot(pg, f'{DL}/am17_tt_invite_banner.png')
        await pg.wait_for_timeout(1300)
        t2 = await pg.evaluate("() => window.__WT.tailTagState().dom.inviteText")
        print('INVITE_TICK', t2)
        chk({'ticks': t2 != res['invite1']['text']}, 'invite banner counts down')
        # 스샷을 찍는 동안 시간이 흘렀을 수 있으니 — 새 10초 모집으로 다시 띄워 놓고 바로 [참여하기]
        await pg.evaluate("() => { window.__TT_T0b = Date.now() + 20; window.__WT.tailTagRemote('tag_countdown', { hostId: 'peerHost2', hostNick: 'QA방장', startedAt: window.__TT_T0b, sec: 10, botFill: true }); }")
        await pg.wait_for_timeout(250)
        await pg.evaluate("() => document.getElementById('tt-invite-join').click()")
        await pg.wait_for_timeout(400)
        res['invite2'] = await pg.evaluate("() => { const s = window.__WT.tailTagState(); return { inviteOn: s.dom.inviteOn, rulesOn: s.dom.rulesOn, cdOn: s.dom.cdOn, cdNum: s.dom.cdNum, cdMsg: s.dom.cdMsg, cd: s.cd, hostId: s.hostId, active: s.active, sent: s.net.sent, bodyOn: document.body.classList.contains('tt-on') }; }")
        print('INVITE_JOIN', json.dumps(res['invite2'], ensure_ascii=False))
        chk({'joined': res['invite2']['rulesOn'] is True and res['invite2']['cdOn'] is True and (res['invite2']['cd'] or {}).get('hostId') == 'peerHost2',
             'modal_shown': res['invite2']['cdNum'] in ('10', '9', '8') and '친구 기다리는 중' in (res['invite2']['cdMsg'] or ''),
             'banner_off': res['invite2']['inviteOn'] is False, 'join_sent': res['invite2']['sent'] > st0['sent']}, 'invite [참여하기] → rules + countdown join')
        # tag_cancel → 카운트다운 정리
        await pg.evaluate("() => window.__WT.tailTagRemote('tag_cancel', { hostId: 'peerHost2', reason: 'cancel' })")
        await pg.wait_for_timeout(300)
        res['invite3'] = await pg.evaluate("() => { const s = window.__WT.tailTagState(); return { cdOn: s.dom.cdOn, cd: s.cd, inviteOn: s.dom.inviteOn }; }")
        chk({'cancel_clears_cd': res['invite3']['cdOn'] is False and res['invite3']['cd'] is None}, 'tag_cancel clears countdown')
        await pg.evaluate("() => { const c = document.getElementById('tt-rules-close'); if (c) c.click(); }")
        await pg.wait_for_timeout(300)
        # 다시 tag_countdown → 배너 → ✕ 닫기 → 같은 라운드 재전송은 안 뜸 → 새 라운드는 뜸
        await pg.evaluate("() => { window.__TT_T1 = Date.now(); window.__WT.tailTagRemote('tag_countdown', { hostId: 'peerHost', hostNick: 'QA방장', startedAt: window.__TT_T1, sec: 10, botFill: true }); }")
        await pg.wait_for_timeout(300)
        b1 = await pg.evaluate("() => window.__WT.tailTagState().dom.inviteOn")
        await pg.evaluate("() => document.getElementById('tt-invite-x').click()")
        await pg.wait_for_timeout(200)
        b2 = await pg.evaluate("() => { const s = window.__WT.tailTagState(); return { inviteOn: s.dom.inviteOn, closedAt: s.inviteClosedAt, t1: window.__TT_T1 }; }")
        await pg.evaluate("() => window.__WT.tailTagRemote('tag_countdown', { hostId: 'peerHost', hostNick: 'QA방장', startedAt: window.__TT_T1, sec: 10, botFill: true })")
        await pg.wait_for_timeout(300)
        b3 = await pg.evaluate("() => window.__WT.tailTagState().dom.inviteOn")
        await pg.evaluate("() => { window.__TT_T2 = Date.now() + 5; window.__WT.tailTagRemote('tag_countdown', { hostId: 'peerHost', hostNick: 'QA방장', startedAt: window.__TT_T2, sec: 6, botFill: true }); }")
        await pg.wait_for_timeout(300)
        b4 = await pg.evaluate("() => window.__WT.tailTagState().dom.inviteOn")
        # 0초 되면 자동 숨김
        await pg.evaluate("() => { window.__TT_T3 = Date.now() - 9000; window.__WT.tailTagRemote('tag_countdown', { hostId: 'peerHost', hostNick: 'QA방장', startedAt: window.__TT_T3, sec: 10, botFill: true }); }")
        await pg.wait_for_timeout(250)
        b5 = await pg.evaluate("() => window.__WT.tailTagState().dom.inviteOn")
        await pg.wait_for_timeout(1300)
        b6 = await pg.evaluate("() => window.__WT.tailTagState().dom.inviteOn")
        chk({'shown_again': b1 is True, 'x_closes': b2['inviteOn'] is False and b2['closedAt'] == b2['t1'], 'same_round_stays_closed': b3 is False,
             'new_round_shows': b4 is True, 'auto_hide_0s': b5 is True and b6 is False}, 'banner ✕ close / new round / 0s auto hide')
        # tag_start 수신 시 배너 자동 숨김
        await pg.evaluate("() => { window.__TT_T4 = Date.now() + 10; window.__WT.tailTagRemote('tag_countdown', { hostId: 'peerHost', hostNick: 'QA방장', startedAt: window.__TT_T4, sec: 10, botFill: true }); }")
        await pg.wait_for_timeout(250)
        b7 = await pg.evaluate("() => window.__WT.tailTagState().dom.inviteOn")
        await pg.evaluate("() => window.__WT.tailTagRemote('tag_start', { hostId: 'peerHost', roundId: 'ttpeer_banner', startedAt: Date.now(), dur: 60, holderId: 'other', seed: 7, botFill: 1, participants: [{ id: 'other', n: 'QA다른밤비' }] })")
        await pg.wait_for_timeout(250)
        b8 = await pg.evaluate("() => window.__WT.tailTagState().dom.inviteOn")
        chk({'tag_start_hides': b7 is True and b8 is False}, 'tag_start hides banner')
        # 오두막 안에서는 안 뜸
        await pg.evaluate("() => { window.__enterCabinForGame(); }")
        await pg.wait_for_timeout(1500)
        inc = await pg.evaluate("() => window.__WT.state.inCabin")
        await pg.evaluate("() => { window.__TT_T5 = Date.now() + 50; window.__WT.tailTagRemote('tag_countdown', { hostId: 'peerHost', hostNick: 'QA방장', startedAt: window.__TT_T5, sec: 10, botFill: true }); }")
        await pg.wait_for_timeout(300)
        b9 = await pg.evaluate("() => window.__WT.tailTagState().dom.inviteOn")
        await pg.evaluate("() => { window.__exitCabinForGame(); }")
        await pg.wait_for_timeout(1000)
        chk({'cabin_hidden': inc is True and b9 is False}, 'banner hidden in cabin')

        # ============================================================ ③-b 꼬리잡기 한 판 끝나면 깔끔하게 종료 (am17 — 한 판하고 끝)
        await pg.evaluate("() => window.__WT.teleport(0, 2)")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => window.__WT.tailTagOpen()")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => document.getElementById('tt-start').click()")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => document.getElementById('tt-cd-go').click()")
        await pg.wait_for_timeout(700)
        st_host = await pg.evaluate("() => { const s = window.__WT.tailTagState(); return { active: s.active, isHost: s.isHost, n: s.players.length, recs: s.records }; }")
        print('TT_HOST_START', json.dumps(st_host))
        chk({'host_started': st_host['active'] and st_host['isHost'] and st_host['n'] == 5}, 'host round started')
        end1 = await pg.evaluate("""() => { const W = window.__WT, T = W.tailTag; const recsBefore = JSON.parse(localStorage.getItem('wc_tt_records_v1')||'[]').length;
          T.t = T.dur - 0.01; W.tailTagStep(0.06);
          const s1 = W.tailTagState(); const again = document.getElementById('tt-again');
          const btns = [...document.querySelectorAll('#tt-result .tt-btns button')].map(b => ({ id: b.id, text: b.textContent.trim(), disp: getComputedStyle(b).display }));
          W.tailTagEnd(); W.tailTagEnd();   // 두 번 불렀을 때도 중복 저장·재종료 없음
          const recsAfter = JSON.parse(localStorage.getItem('wc_tt_records_v1')||'[]').length;
          const s2 = W.tailTagState();
          return { ended: s1.ended, resultOn: s1.dom.resultOn, againExists: !!again, btns, recsBefore, recsAfter, rows: s1.dom.resultRows.length, t: s2.t, ended2: s2.ended, resultSub: document.getElementById('tt-result-sub').textContent }; }""")
        print('TT_END1', json.dumps(end1, ensure_ascii=False))
        chk({'ended_once': end1['ended'] is True and end1['ended2'] is True and end1['t'] == 60 and end1['resultOn'] is True,
             'no_again_btn': end1['againExists'] is False and len(end1['btns']) == 1 and end1['btns'][0]['id'] == 'tt-exit' and '닫기' in end1['btns'][0]['text'] and '광장' in end1['btns'][0]['text'],
             'single_record': end1['recsAfter'] == end1['recsBefore'] + 1, 'result_rows5': end1['rows'] == 5}, 'one round ends: no 다시하기, single record')
        await shot(pg, f'{OUT}/tt_result_end.png')
        await pg.evaluate("() => document.getElementById('tt-exit').click()")
        await pg.wait_for_timeout(600)
        exit1 = await pg.evaluate("""() => { const W = window.__WT, T = W.tailTag; return { active: T.active, ended: T.ended, players: T.players.length, bodyOn: document.body.classList.contains('tt-on'),
          hudOn: document.getElementById('tt-hud').classList.contains('on'), resultOn: document.getElementById('tt-result').classList.contains('on'), rulesOn: document.getElementById('tt-rules').classList.contains('on'),
          groupVis: !!(T.group && T.group.visible), shieldVis: !!(T.shield && T.shield.visible), savedCleared: T.saved === null, btnShown: W.tailTagState().dom.openBtn, playersLen: T.players.length,
          openBtnVis: !!document.getElementById('tt-open-btn').offsetParent && document.getElementById('tt-open-btn').classList.contains('show'), stickVis: getComputedStyle(document.getElementById('stick')).display !== 'none' }; }""")
        print('TT_EXIT', json.dumps(exit1, ensure_ascii=False))
        chk({'exit_clean': exit1['active'] is False and exit1['ended'] is False and exit1['playersLen'] == 0 and exit1['bodyOn'] is False and exit1['hudOn'] is False and exit1['resultOn'] is False and exit1['rulesOn'] is False,
             'scene_clean': exit1['groupVis'] is False and exit1['shieldVis'] is False and exit1['savedCleared'] is True,
             'back_to_plaza': exit1['btnShown'] is True and exit1['openBtnVis'] is True and exit1['stickVis'] is True}, 'exit from result → plaza clean')
        # 게스트: 타이머 0초(실제 시각 기준)에 무조건 1회 종료
        guest = await pg.evaluate("""() => { const W = window.__WT; const myId = W.myId; const recsB = JSON.parse(localStorage.getItem('wc_tt_records_v1')||'[]').length;
          W.tailTagRemote('tag_start', { hostId: 'ghost', roundId: 'ttguest1', startedAt: Date.now(), dur: 60, holderId: 'ghost', seed: 11, botFill: 1, participants: [{ id: myId, n: 'QA점검용' }, { id: 'ghost', n: 'QA방장' }] });
          const s1 = W.tailTagState(); const T = W.tailTag;
          T.startedAt = Date.now() - 65000;   // 실제 시각 기준 65초 경과 — T.t 는 작아도 wall-clock 보정으로 종료
          W.tailTagStep(0.016);
          const s2 = W.tailTagState(); const recsA = JSON.parse(localStorage.getItem('wc_tt_records_v1')||'[]').length;
          return { active: s1.active, isHost: s1.isHost, n: s1.players.length, ended: s2.ended, resultOn: s2.dom.resultOn, t: s2.t, recSaved: s2.recordSaved, recDelta: recsA - recsB, rows: s2.dom.resultRows.length }; }""")
        print('TT_GUEST', json.dumps(guest, ensure_ascii=False))
        chk({'guest_active': guest['active'] and guest['isHost'] is False and guest['n'] == 2, 'guest_wallclock_end': guest['ended'] is True and guest['resultOn'] is True and guest['t'] == 60,
             'guest_no_record': guest['recSaved'] is False and guest['recDelta'] == 0}, 'guest ends once at 60s (wall clock)')
        await pg.evaluate("() => document.getElementById('tt-exit').click()")
        await pg.wait_for_timeout(500)
        g2 = await pg.evaluate("() => { const W = window.__WT; return { active: W.tailTagState().active, bodyOn: document.body.classList.contains('tt-on'), players: W.tailTag.players.length }; }")
        chk({'guest_exit_clean': g2['active'] is False and g2['bodyOn'] is False and g2['players'] == 0}, 'guest exit clean')

        # ============================================================ ③-c 야외 소파(전광판 앞) 앉았을 때 [일어나기] 버튼 숨김 + 점프/조이스틱으로 일어나기
        sofa0 = await pg.evaluate("""() => { const W = window.__WT; const seats = W.sofaSeats(); let idx = seats.findIndex((s) => !s.concert); if (idx < 0) idx = 0; W.sitOnSofa(idx); return { idx, n: seats.length, seat: seats[idx] }; }""")
        await pg.wait_for_timeout(600)
        s1 = await pg.evaluate("""() => { const e = document.getElementById('ctx-pose'); const lbl = e.querySelector('.lbl').textContent; return { outSofa: window.__WT.state.outSofa, show: e.classList.contains('show'), label: lbl, mode: e._lastMode, disp: getComputedStyle(e).display }; }""")
        print('SOFA1', json.dumps({'seat': sofa0, **s1}, ensure_ascii=False))
        chk({'no_stand_btn': s1['outSofa'] is not None and s1['show'] is False and s1['label'] != '일어나기'}, 'outdoor sofa: no stand button')
        await pg.evaluate("() => window.__WT.doJump()")
        await pg.wait_for_timeout(400)
        s2 = await pg.evaluate("() => ({ outSofa: window.__WT.state.outSofa, outSeat: window.__WT.state.outSeat, jumpY: +(window.__WT.player.jumpY || 0).toFixed(2) })")
        print('SOFA2', json.dumps(s2))
        chk({'jump_stands': s2['outSofa'] is None and s2['outSeat'] is None}, 'jump stands up from outdoor sofa')
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { const W = window.__WT; const seats = W.sofaSeats(); const idx = seats.findIndex((s) => !s.concert); W.sitOnSofa(idx < 0 ? 0 : idx); }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { const W = window.__WT; W.stick.x = 0.8; W.stick.y = -0.6; }")
        await pg.wait_for_timeout(700)
        s3 = await pg.evaluate("() => ({ outSofa: window.__WT.state.outSofa, outSeat: window.__WT.state.outSeat })")
        await pg.evaluate("() => { const W = window.__WT; W.stick.x = 0; W.stick.y = 0; }")
        print('SOFA3', json.dumps(s3))
        chk({'joy_stands': s3['outSofa'] is None and s3['outSeat'] is None}, 'joystick stands up from outdoor sofa')
        await pg.wait_for_timeout(400)

        # ============================================================ ④ 장한음 NPC 저프레임 지터
        # UTC 시계를 '걷기 구간(lt≈13초)'으로 옮겨 놓고, 헤드리스 저프레임으로 프레임 간 변동을 잰다
        npc = await pg.evaluate("""() => new Promise((resolve) => {
          const W = window.__WT; const period = W.npcTourState().period;
          const realNow = Date.now.bind(Date); const cur = (realNow() / 1000) % period;
          let offMs = (13.2 - cur) * 1000; while (cur + offMs / 1000 < 0) offMs += period * 1000;
          Date.now = () => realNow() + offMs;
          window.__TT_DATE_RESTORE = () => { Date.now = realNow; };
          const samples = []; const t0 = performance.now();
          function step() { const s = W.npcState(); const ts = W.npcTourState(); const o = W.npcTourAt(Date.now());
            samples.push({ t: +(performance.now() - t0).toFixed(1), x: s.x, z: s.z, y: +s.y.toFixed(3), yaw: s.yaw, kind: s.kind, seg: ts.seg, tx: o.x, tz: o.z, lt: o.lt });
            if (performance.now() - t0 < 6500) requestAnimationFrame(step); else resolve(samples); }
          requestAnimationFrame(step); });""")
        await pg.evaluate("() => { if (window.__TT_DATE_RESTORE) window.__TT_DATE_RESTORE(); }")
        if len(npc) > 6: npc = npc[3:]   # 시계를 걷기 구간으로 옮긴 직후의 합류 스냅 제외
        print('NPC_N', len(npc), 'first', npc[0], 'last', npc[-1])
        steps = []; lags = []; yaws = []; revs = 0; prevd = None; tsteps = []; ratios = []
        for i in range(1, len(npc)):
            a, b = npc[i - 1], npc[i]
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            tdx, tdz = b['tx'] - a['tx'], b['tz'] - a['tz']
            dist = math.hypot(dx, dz); tdist = math.hypot(tdx, tdz)
            steps.append(round(dist, 3)); tsteps.append(tdist)
            if tdist > 0.05: ratios.append(dist / tdist)
            lags.append(math.hypot(b['tx'] - b['x'], b['tz'] - b['z']))
            dyaw = abs((b['yaw'] - a['yaw'] + math.pi) % (2 * math.pi) - math.pi)
            yaws.append(round(dyaw, 3))
            if prevd and dist > 0.005:
                if (dx * prevd[0] + dz * prevd[1]) < -1e-6: revs += 1
                prevd = (dx / dist, dz / dist)
        res['npc'] = {'n': len(npc), 'segs': sorted(set(s['seg'] for s in npc)), 'maxStep': max(steps) if steps else 0, 'avgStep': round(sum(steps) / max(1, len(steps)), 3),
                      'maxTargetStep': round(max(tsteps), 3) if tsteps else 0, 'stepRatioAvg': round(sum(ratios) / max(1, len(ratios)), 3),
                      'maxLag': round(max(lags), 3) if lags else 0, 'avgLag': round(sum(lags) / max(1, len(lags)), 3), 'maxYawStep': max(yaws) if yaws else 0, 'reversals': revs,
                      'dtAvg': round(sum((npc[i]['t'] - npc[i-1]['t']) for i in range(1, len(npc))) / max(1, len(npc) - 1), 1)}
        print('NPC', json.dumps(res['npc'], ensure_ascii=False))
        chk({'walking': any('walk' in s for s in res['npc']['segs']), 'no_overshoot': res['npc']['avgStep'] <= res['npc']['maxTargetStep'] * 1.25 and res['npc']['stepRatioAvg'] <= 1.05,
             'no_back_forth': res['npc']['reversals'] == 0, 'avg_lag_small': res['npc']['avgLag'] <= 0.35, 'max_lag_ok': res['npc']['maxLag'] <= 1.3,
             'yaw_smooth': res['npc']['maxYawStep'] < 0.6, 'low_fps_covered': res['npc']['dtAvg'] >= 45}, 'NPC low-fps smooth follow')
        # 머무름(대기) 구간에서도 미세 바운스·시선이 과하게 떨지 않는다
        npc_idle = await pg.evaluate("""() => new Promise((resolve) => {
          const W = window.__WT; const period = W.npcTourState().period;
          const realNow = Date.now.bind(Date); const cur = (realNow() / 1000) % period;
          let offMs = (2.0 - cur) * 1000;
          Date.now = () => realNow() + offMs;
          const samples = []; const t0 = performance.now();
          function step() { const s = W.npcState(); const ts = W.npcTourState();
            samples.push({ t: +(performance.now() - t0).toFixed(1), y: +s.y.toFixed(3), yaw: s.yaw, seg: ts.seg, x: s.x, z: s.z });
            if (performance.now() - t0 < 4200) requestAnimationFrame(step); else { Date.now = realNow; resolve(samples); } }
          requestAnimationFrame(step); });""")
        dy = [abs(npc_idle[i]['y'] - npc_idle[i-1]['y']) for i in range(1, len(npc_idle))]
        dyaw2 = [abs((npc_idle[i]['yaw'] - npc_idle[i-1]['yaw'] + math.pi) % (2 * math.pi) - math.pi) for i in range(1, len(npc_idle))]
        res['npcIdle'] = {'n': len(npc_idle), 'seg': npc_idle[0]['seg'] if npc_idle else None, 'maxDy': round(max(dy), 4) if dy else 0, 'maxDyaw': round(max(dyaw2), 4) if dyaw2 else 0,
                          'yRange': round(max(s['y'] for s in npc_idle) - min(s['y'] for s in npc_idle), 4) if npc_idle else 0}
        print('NPC_IDLE', json.dumps(res['npcIdle'], ensure_ascii=False))
        chk({'idle_stay': bool(npc_idle) and ('stay' in (res['npcIdle']['seg'] or '')), 'calm_yaw': res['npcIdle']['maxDyaw'] < 0.25, 'calm_bounce': res['npcIdle']['yRange'] <= 0.06}, 'NPC idle calm')

        # ============================================================ ⑤ 콘서트장 정각 폭죽
        # (NPC 테스트의 Date.now 이동으로 정각 쇼가 저절로 튔 수 있으니 먼저 정리)
        await pg.evaluate("() => { try { if (window.__wcXmas.state().active) window.__wcXmas.end('timer'); } catch (e) {} const b = document.getElementById('xmas-hour-banner'); if (b) b.style.display = 'none'; }")
        await pg.wait_for_timeout(1200)
        pre = await pg.evaluate("() => ({ active: window.__wcXmas.state().active, banner: getComputedStyle(document.getElementById('xmas-hour-banner')).display, pink: window.__wcXmas.state().pink })")
        print('FW_PRE', json.dumps(pre))
        await pg.evaluate("() => { window.__party.enterConcertHall(); }")
        await pg.wait_for_timeout(1500)
        res['hall'] = await pg.evaluate("() => ({ inHall: !!window.__party.CONC.inHall, pos: { x: +window.__WT.player.pos.x.toFixed(1), z: +window.__WT.player.pos.z.toFixed(1) }, viewYaw: +window.__WT.view.yaw.toFixed(2), hall: { x: window.__WT.world.concertHallPos.x, z: window.__WT.world.concertHallPos.z }, stage: { x: +window.__WT.world.concertStagePos.x.toFixed(1), z: +window.__WT.world.concertStagePos.z.toFixed(1) } })")
        print('HALL', json.dumps(res['hall'], ensure_ascii=False))
        fw = await pg.evaluate("() => window.__wcXmas.fireworks()")
        await pg.wait_for_timeout(300)
        res['fw1'] = await pg.evaluate("() => { const s = window.__wcXmas.state(); const r = window.__wcXmas.fwRockets(); const sp = window.__wcXmas.fwSpot(); const h = window.__WT.world.concertHallPos; const hx = h.x, hz = h.z; const dists = r.map(q => +Math.hypot(q.tx - hx, q.tz - hz).toFixed(1)); return { ret: null, spotInHall: sp.inHall, anchors: sp.anchors.map(a => ({ x: +a.x.toFixed(1), z: +a.z.toFixed(1), aMin: a.aMin, aMax: a.aMax })), rockets: r.length, inHallFlag: r.filter(q => q.inHall).length, distMax: Math.max(...dists), distMin: Math.min(...dists), tyMin: Math.min(...r.map(q => q.ty)), tyMax: Math.max(...r.map(q => q.ty)) }; }")
        print('FW1', json.dumps({'returned': fw, **res['fw1']}, ensure_ascii=False))
        chk({'in_hall_fw': fw.get('inHall') is True and res['fw1']['spotInHall'] is True and res['fw1']['inHallFlag'] == res['fw1']['rockets'],
             'anchors_hall': all(math.hypot(a['x'] - res['hall']['hall']['x'], a['z'] - res['hall']['hall']['z']) < 30 for a in res['fw1']['anchors']),
             'rockets_near_hall': res['fw1']['distMax'] < 40, 'rockets_high': res['fw1']['tyMin'] >= 12.0 and res['fw1']['tyMax'] <= 28}, 'hall fireworks anchors')
        await pg.wait_for_timeout(2600)
        # 헤드리스 저프레임에서는 FW.t 가 느리게 흐르므로 — 쉘이 실제로 펴져(0.55초 이상) 있을 때까지 기다렸다가 찍는다
        best = []
        for _ in range(70):
            ts = await pg.evaluate("() => window.__wcXmas.fwShellTs ? window.__wcXmas.fwShellTs() : []")
            if ts and max(ts) >= 0.7: best = ts; break
            await pg.wait_for_timeout(250)
        res['fw2'] = await pg.evaluate("() => { const s = window.__wcXmas.state(); const r = window.__wcXmas.fwRockets(); const W = window.__WT; const vis = r.map(q => W.projectPoint(q.tx, q.ty, q.tz)); const on = vis.filter(v => v.z < 1 && v.x >= -0.02 && v.x <= 1.02 && v.y >= -0.02 && v.y <= 1.02); return { shells: s.shells, sparks: s.sparks, rockets: s.rockets, playing: s.fwPlaying, projOnScreen: on.length, projTot: vis.length, sampleProj: vis.slice(0, 3), shellTs: (window.__wcXmas.fwShellTs ? window.__wcXmas.fwShellTs() : []) }; }")
        print('FW2', json.dumps({'waitedTs': best, **res['fw2']}, ensure_ascii=False))
        # 스샷 동안 폭죽이 식지 않도록 잠시 얼려 두고 찍는다
        await pg.evaluate("() => window.__wcXmas.fwFreeze(true)")
        ts_b = await pg.evaluate("() => window.__wcXmas.fwShellTs()")
        await shot(pg, f'{DL}/am17_hall_fireworks.png')
        ts_a = await pg.evaluate("() => window.__wcXmas.fwShellTs()")
        res['fwPost'] = await pg.evaluate("() => { const s = window.__wcXmas.state(); return { shells: s.shells, sparks: s.sparks, rockets: s.rockets, playing: s.fwPlaying, info: window.__wcXmas.fwShellInfo(), cam: window.__wcXmas.camInfo(), toasts: document.getElementById('toast').textContent }; }")
        print('FW_POST', json.dumps({'before': ts_b, 'after': ts_a, **res['fwPost']}, ensure_ascii=False))
        await pg.evaluate("() => window.__wcXmas.fwFreeze(false)")
        chk({'bursting': res['fw2']['shells'] > 0 and max(res['fw2'].get('shellTs') or [0]) >= 0.6, 'on_screen_ratio': res['fw2']['projOnScreen'] >= res['fw2']['projTot'] * 0.45}, 'hall fireworks visible particles')

        # 수동 폭죽(btn-firework) — 콘서트장에서 눌러도 보이는 자리에 뜬다
        manual = await pg.evaluate("""() => { const b = document.getElementById('firework-btn'); const before = window.__wcXmas.fwRockets().length; b.click(); const r = window.__wcXmas.fwRockets(); return { clicked: true, before, after: r.length, nearPlayer: r.slice(-5).map(q => +Math.hypot(q.tx - window.__WT.player.pos.x, q.tz - window.__WT.player.pos.z).toFixed(1)), ty: r.slice(-5).map(q => q.ty), toast: document.getElementById('toast').textContent }; }""")
        print('MANUAL', json.dumps(manual, ensure_ascii=False))
        chk({'manual_fireworks': manual['after'] >= manual['before'] + 1 and all(10 <= d <= 22 for d in manual['nearPlayer']) and all(12 <= t <= 25 for t in manual['ty'])}, 'manual firework in hall')
        await pg.wait_for_timeout(900)
        await shot(pg, f'{OUT}/hall_manual_firework.png')

        # 정각 이벤트 진행 중 입·퇴장 보강(1회)
        await pg.evaluate("() => { const s = window.__wcXmas.state(); if (!s.active) window.__wcXmas.trigger({ fireworks: false, confetti: false }); }")
        await pg.wait_for_timeout(500)
        act = await pg.evaluate("() => window.__wcXmas.state().active")
        topup1 = await pg.evaluate("() => { const before = window.__wcXmas.fwRockets().length; const n = window.__wcXmas.fwTopUp(); const r = window.__wcXmas.fwRockets().slice(-n); const h = window.__WT.world.concertHallPos; return { n, added: window.__wcXmas.fwRockets().length - before, inHall: r.filter(q => q.inHall).length, dist: r.map(q => +Math.hypot(q.tx - h.x, q.tz - h.z).toFixed(1)) }; }")
        print('TOPUP_HALL', json.dumps(topup1, ensure_ascii=False))
        await pg.evaluate("() => window.__party.leaveConcertHall()")
        await pg.wait_for_timeout(900)
        topup2 = await pg.evaluate("() => { const r = window.__wcXmas.fwRockets(); const c = window.__WT.world.birthdayCakePos, t = window.__WT.world.tree.pos; const last = r.slice(-4); return { inHallFalse: last.filter(q => !q.inHall).length, nearPlazaAnchor: last.filter(q => Math.hypot(q.tx - c.x, q.tz - c.z) < 22 || Math.hypot(q.tx - t.x, q.tz - t.z) < 24).length, total: r.length }; }")
        print('TOPUP_PLAZA', json.dumps(topup2, ensure_ascii=False))
        chk({'topup_active': act is True and topup1['added'] == 4 and topup1['inHall'] == 4,
             'topup_plaza': topup2['inHallFalse'] == 4 and topup2['nearPlazaAnchor'] >= 2}, 'xmas fireworks top-up on enter/leave hall')
        await pg.evaluate("() => { try { window.__wcXmas.end('timer'); } catch (e) {} }")
        await pg.wait_for_timeout(600)

        # ============================================================ 마무리
        res['errs'] = errs[:8]; res['cerrs'] = cerr[:8]; res['http_bad'] = http_bad[:8]
        print('ERRS', errs[:5], 'CERR', cerr[:5], 'HTTP_BAD', http_bad[:5])
        chk({'pageerror_0': len(errs) == 0, 'console_error_0': len(cerr) == 0, 'http_ok': len([h for h in http_bad if 'favicon' not in h]) == 0}, 'no runtime errors')
        print('SNOW_WRITES_N', len(STATE['snow_writes']), [w['method'] + ':' + str(len(w['species'])) for w in STATE['snow_writes']])
        with open(f'{OUT}/result.json', 'w') as f: json.dump(res, f, ensure_ascii=False, indent=1)
        await br.close()
    print('DONE')

asyncio.run(main())

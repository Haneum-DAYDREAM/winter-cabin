"""am30 QA — 🖼️ 헤브 팬콘 사진 3장 오두막(광장) 폴라로이드 액자 추가 (CABIN_PHOTOS 29 → 32장)
usage: python3 test/am30/qa_am30.py [local|live] [ver]
  · 정적: index.html main.js?v=20261226am30 · main.js world.js?v=20261226am30 · am29 잔존 0 · CABIN_PHOTOS 끝에 heb_06~08
  · 라이브: cabinPhotos 32장 · heb_06~08 HTTP 200/h1200/비율/용량 · 오두막 액자 슬라이드 모달 30~32/32 · 3D 액자 실사진 ·
    am29 양면 투표판(앞 동물 / 뒤 머리색) 정상 유지 · pageerror 0 / console error 0 / HTTP 4xx·5xx 0
  · Supabase 쓰기(POST/PATCH/DELETE)는 전부 스텁 → 실 DB 변경 0건
"""
import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8430
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261226am30'
OUT = f'{ROOT}/test/am30/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
CFG = [{"nickname": "concert_2026", "species": "on"}, {"nickname": "birthday_2026", "species": "on"}, {"nickname": "edit_public_2026", "species": "on"},
       {"nickname": "popcorn_2026", "species": "off"}, {"nickname": "group_dance_2026", "species": "off"}, {"nickname": "anon_ball_2026", "species": "off"}]
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
NEW = [('06', 0.6385, 766, 1200), ('07', 0.6281, 754, 1200), ('08', 0.6861, 823, 1200)]
FAILS = []
WRITES = []

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass

async def shot(pg, path):
    for _ in range(4):
        try: await pg.screenshot(path=path, timeout=60000); return True
        except Exception as e: print('shot retry', path, str(e)[:60], flush=True); await pg.wait_for_timeout(800)
    return False

def chk(d, name):
    ok = all(bool(v) for v in d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False), flush=True)
    FAILS.append((name, ok))
    return ok

def static_checks():
    idx = open(f'{ROOT}/index.html').read(); mj = open(f'{ROOT}/main.js').read()
    chk({'index main.js?v=am30': f'main.js?v={VER}' in idx, 'main world.js?v=am30': f"world.js?v={VER}" in mj,
         'no am29 in index': '20261226am29' not in idx, 'no am29 world import': 'world.js?v=20261226am29' not in mj,
         'CABIN_PHOTOS heb_06~08': all(f"./assets/fancon_frames/heb_0{n}.jpg" in mj for n in ('6', '7', '8')),
         'heb_01~05 intact': all(f"./assets/fancon_frames/heb_0{n}.jpg" in mj for n in ('1', '2', '3', '4', '5')),
         'files exist': all(os.path.getsize(f'{ROOT}/assets/fancon_frames/heb_0{n}.jpg') > 100000 for n in ('6', '7', '8'))},
        'S 정적 — 버전 am30 · CABIN_PHOTOS 에 heb_06~08 추가(기존 heb_01~05 유지)')

async def main():
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    res = {}
    static_checks()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800}); pg = await ctx.new_page()
        errs, cerr, http_bad = [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: cerr.append(m.text[:200]) if m.type == 'error' else None)
        pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:140]}') if r.status >= 400 else None)

        async def _route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
                WRITES.append(mt + ' ' + u.split('/rest/v1/')[-1][:60])
                await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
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
        res['scripts'] = await pg.evaluate("() => Array.from(document.scripts).map(s => s.src).filter(s => s.includes('main.js'))")
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', 'QA점검용'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => document.getElementById('un-ok').click()")
        for _ in range(60):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.world.skate && window.__WT.cabinPhotos && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800)
        for _ in range(8):
            if await pg.is_visible('#xmas-hour-banner'): await pg.evaluate("() => window.__wcXmas && window.__wcXmas.end && window.__wcXmas.end('timer')"); await pg.wait_for_timeout(500); break
            break
        chk({'scripts am30': any(f'main.js?v={VER}' in s for s in res['scripts'])}, '로드 스크립트 main.js?v=' + VER + ' :: ' + json.dumps(res['scripts'], ensure_ascii=False)[:200])

        # ① CABIN_PHOTOS 32장 · 끝 3장 heb_06~08
        photos = await pg.evaluate("() => window.__WT.cabinPhotos()")
        res['photoN'] = len(photos); res['photoTail'] = photos[-4:]
        chk({'count32': len(photos) == 32,
             'tail_srcs': [p['src'] for p in photos[-3:]] == [f'./assets/fancon_frames/heb_0{i}.jpg' for i in (6, 7, 8)],
             'tail_titles': ('헤브' in photos[-3]['title'] and '헤브' in photos[-2]['title'] and '루돌프' in photos[-1]['title']),
             'prev29_intact': photos[0]['src'].endswith('kkikki_01.jpg') and photos[23]['src'].endswith('muen_03.jpg') and photos[28]['src'].endswith('heb_05.jpg')},
            '① cabinPhotos 32장 — 끝 3장 heb_06~08 · 기존 29장 순서 그대로')

        # ② heb_06~08 fetch 검증
        imgs = await pg.evaluate("""async (ver) => { const out = []; for (const n of ['06','07','08']) {
          const r = await fetch('./assets/fancon_frames/heb_' + n + '.jpg?v=' + ver); const b = await r.blob();
          const d = await new Promise(res => { const i = new Image(); i.onload = () => res({ w: i.naturalWidth, h: i.naturalHeight }); i.onerror = () => res(null); i.src = URL.createObjectURL(b); });
          out.push({ n, status: r.status, size: b.size, w: d && d.w, h: d && d.h, a: d ? +(d.w / d.h).toFixed(4) : null }); } return out; }""", VER)
        res['hebImgs'] = imgs; print('HEB_IMGS', json.dumps(imgs), flush=True)
        chk({'http200': all(i['status'] == 200 for i in imgs),
             'h1200': all(i['h'] == 1200 for i in imgs),
             'w match': all(i['w'] == e[2] for i, e in zip(imgs, NEW)),
             'aspect_match': all(abs(i['a'] - e[1]) < 0.003 for i, e in zip(imgs, NEW)),
             'size_ok': all(120000 < i['size'] < 300000 for i in imgs)},
            '② heb_06~08 이미지 — HTTP 200 · 1200px · 비율 일치 · 용량 184~203KB')

        # ③ 오두막 입장 → 사진 모달 30 / 31 / 32 (새 3장)
        await pg.evaluate("() => { const W = window.__WT; if (W.world.roomOriginY) window.__enterCabinForGame(); }")
        await pg.wait_for_timeout(2200)
        res['inCabin'] = await pg.evaluate("() => !!window.__WT.state.inCabin")
        chk({'inCabin': res['inCabin'] is True}, '③ 오두막 입장')
        modal_shots = []
        for i, n in zip((29, 30, 31), ('06', '07', '08')):
            await pg.evaluate("(i) => window.__WT.cabinPhotoOpen(i)", i)
            try: await pg.wait_for_function("() => document.getElementById('pm-img') && document.getElementById('pm-img').naturalWidth > 0", timeout=15000)
            except Exception as e: print('photo wait', str(e)[:60], flush=True)
            await pg.wait_for_timeout(500)
            md = await pg.evaluate("""() => ({ disp: getComputedStyle(document.getElementById('photo-modal')).display, count: (document.getElementById('pm-count') || {}).textContent,
                title: (document.getElementById('pm-title') || {}).textContent, src: (document.getElementById('pm-img') || {}).src,
                nw: (document.getElementById('pm-img') || {}).naturalWidth, nh: (document.getElementById('pm-img') || {}).naturalHeight })""")
            res['modal_' + n] = md; print('PHOTO_MODAL_' + n, json.dumps(md, ensure_ascii=False), flush=True)
            chk({'modal_open': md['disp'] == 'flex', 'count': md['count'] == f'{i + 1} / 32', 'title': '헤브' in (md['title'] or ''),
                 'src': f'heb_{n}.jpg' in (md['src'] or ''), 'img_loaded': md['nw'] == NEW[i - 29][2] and md['nh'] == 1200}, f'③-모달 heb_{n} ({i + 1} / 32)')
            sp = f'{DL}/am30_hebu_frames_live.png' if (MODE == 'live' and n == '06') else (
                 f'{DL}/am30_hebu_frames_live_2.png' if (MODE == 'live' and n == '07') else f'{OUT}/am30_modal_heb_{n}.png')
            await shot(pg, sp); modal_shots.append(sp)
        res['modal_shots'] = modal_shots
        await pg.evaluate("() => { document.getElementById('pm-close').click(); }")
        await pg.wait_for_timeout(400)

        # ④ 실제 3D 액자에 새 사진 걸기 — 0번 ← heb_06 · 1번 ← heb_07 · 4번 ← heb_08
        applied = await pg.evaluate("() => [window.__applyRoomFrameByIdx(0, 29), window.__applyRoomFrameByIdx(1, 30), window.__applyRoomFrameByIdx(4, 31)]")
        await pg.wait_for_timeout(2500)
        finfo = await pg.evaluate("() => window.__WT.framePhotoInfo()")
        print('FRAME_INFO', json.dumps(finfo, ensure_ascii=False), flush=True)
        tex = await pg.evaluate("""() => (window.__WT.world.roomFrames || []).map(f => { let pic = null; f.traverse(c => { if (c.isMesh && c.geometry && c.geometry.type === 'PlaneGeometry') pic = c; });
            const m = pic && pic.material; const tx = m && m.map; return { idx: f.userData.frameIdx, cur: f.userData.curPhotoIdx, hasMap: !!tx, iw: tx && tx.image ? tx.image.naturalWidth || tx.image.width : 0, ih: tx && tx.image ? tx.image.naturalHeight || tx.image.height : 0, toneMapped: m ? m.toneMapped : null, scale: [+f.scale.x.toFixed(2), +f.scale.y.toFixed(2)] }; })""")
        res['frameTex'] = tex; print('FRAME_TEX', json.dumps(tex, ensure_ascii=False), flush=True)
        by_idx = {t['idx']: t for t in tex}
        chk({'applied': applied == [True, True, True],
             'frame0 heb_06': finfo[0]['cur'] == 29 and 'heb_06.jpg' in (finfo[0]['src'] or '') and by_idx[0]['iw'] == 766 and by_idx[0]['ih'] == 1200 and by_idx[0]['toneMapped'] is False,
             'frame1 heb_07': finfo[1]['cur'] == 30 and 'heb_07.jpg' in (finfo[1]['src'] or '') and by_idx[1]['iw'] == 754 and by_idx[1]['ih'] == 1200,
             'frame4 heb_08': finfo[4]['cur'] == 31 and 'heb_08.jpg' in (finfo[4]['src'] or '') and by_idx[4]['iw'] == 823 and by_idx[4]['ih'] == 1200},
            '④ 3D 액자 3개(0·1·4번)에 heb_06~08 실제 텍스처 로드(원본 색감 toneMapped=false)')
        await pg.wait_for_timeout(500)
        sp3d = f'{DL}/am30_hebu_frames_live_3d.png' if MODE == 'live' else f'{OUT}/am30_cabin_3d.png'
        await shot(pg, sp3d); res['shot_3d'] = sp3d
        # 액자 쪽으로 카메라 — 북쪽 벽 두 액자(0·1번) 보이게
        await pg.evaluate("""() => { const W = window.__WT; W.view.yaw = 0; W.view.pitch = 0.12; W.view.dist = 15.5; W.snapCamera(); }""")
        await pg.wait_for_timeout(900)
        sp3d2 = f'{DL}/am30_hebu_frames_live_3d_wall.png' if MODE == 'live' else f'{OUT}/am30_cabin_3d_wall.png'
        await shot(pg, sp3d2); res['shot_3d_wall'] = sp3d2
        await pg.evaluate("() => { if (window.__WT.state.inCabin) window.__exitCabinForGame(); }")
        await pg.wait_for_timeout(1200)

        # ⑤ am29 양면 투표판 정상 유지 (앞 동물 / 뒤 머리색)
        POSE_JS = """([gap, dist, pitch, off, back]) => { const W = window.__WT; const vb = W.world.voteBoard;
          const yaw = vb.yaw + (back ? Math.PI : 0) + off; const nx = Math.sin(yaw), nz = Math.cos(yaw);
          W.teleport(vb.pos.x + nx * gap, vb.pos.z + nz * gap);
          W.player.yaw = yaw + Math.PI; W.player.targetYaw = W.player.yaw;
          W.view.yaw = yaw; W.view.pitch = pitch; W.view.dist = dist; W.snapCamera();
          return { back: W.voteBoardBackSide() }; }"""
        board = await pg.evaluate("""() => { const W = window.__WT; const vb = W.world.voteBoard, hb = W.world.hairVoteBoard;
          return { vb: vb ? { pos: [vb.pos.x, +vb.pos.y.toFixed(2), vb.pos.z], vis: vb.visible, opts: vb.options.map(o => o.key + ':' + o.label) } : null,
                   hb: hb ? { sameGroup: hb.group === vb.group, faceRotY: +hb.face.rotation.y.toFixed(3), faceZ: +hb.face.position.z.toFixed(3), visible: hb.group.visible, opts: hb.options.map(o => o.key) } : null,
                   vote: W.voteState().keys, hair: W.hairVoteState().keys }; }""")
        res['board'] = board; print('BOARD', json.dumps(board, ensure_ascii=False), flush=True)
        chk({'voteBoard (20,53)': board['vb'] and board['vb']['pos'] == [20, 0.02, 53] and board['vb']['vis'] is True,
             'front 5 동물': [o.split(':')[0] for o in board['vb']['opts']] == ['cat', 'dog', 'deer', 'sheep', 'mouse'],
             'hair back face': board['hb'] and board['hb']['sameGroup'] is True and abs(board['hb']['faceRotY'] - 3.142) < 0.01 and abs(board['hb']['faceZ'] + 0.185) < 0.001 and board['hb']['visible'] is True,
             'hair 5 keys': board['hb']['opts'] == ['blonde', 'silver', 'brown', 'black', 'pink']},
            '⑤ am29 양면 투표판 상태 — 앞 동물 5종 · 뒤(같은 판 180°) 머리색 5종')
        await pg.evaluate(POSE_JS, [6.5, 11.0, 0.06, 0, False])
        await pg.wait_for_timeout(2000)
        ctxf = await pg.evaluate("() => { const b = document.getElementById('ctx-vote'); const lbl = b ? b.querySelector('.lbl') : null; const W = window.__WT; const o = W.world.voteBoard.obb; const p = W.projectPoint(o.cx, o.cy, o.cz); return { show: b ? b.classList.contains('show') : null, label: lbl ? lbl.textContent : null, x: p.x * window.innerWidth, y: p.y * window.innerHeight }; }")
        print('CTX_FRONT', json.dumps(ctxf, ensure_ascii=False), flush=True)
        chk({'ctx show': ctxf['show'] is True, 'label 동물 투표': ctxf['label'] == '동물 투표'}, '⑤-앞면 ctx-vote "동물 투표"')
        await pg.evaluate("([x, y]) => window.__WT.tapAt(x, y)", [ctxf['x'], ctxf['y']])
        await pg.wait_for_timeout(1200)
        sheet = await pg.evaluate("""() => { const s = document.getElementById('vote-sheet'); const h = document.getElementById('hair-vote-sheet');
            return { disp: s ? s.style.display : null, title: s && s.querySelector('b') ? s.querySelector('b').textContent : '',
                     rows: Array.from(document.querySelectorAll('#vote-opts > *')).map(r => r.textContent.replace(/\\s+/g, ' ').trim()),
                     imgs: Array.from(document.querySelectorAll('#vote-opts img')).map(i => i.getAttribute('src')),
                     hairDisp: h ? h.style.display : null }; }""")
        res['sheet_front'] = sheet; print('SHEET_FRONT', json.dumps(sheet, ensure_ascii=False), flush=True)
        chk({'front sheet opens': sheet['disp'] == 'flex' and sheet['hairDisp'] in (None, 'none'),
             'title': sheet['title'] == '🐾 한음이는 어떤 동물일까?',
             '5 rows': len(sheet['rows']) == 5 and all(k in json.dumps(sheet['rows'], ensure_ascii=False) for k in ['고양이', '강아지', '사슴', '양', '쥐양이']),
             '5 thumbs': len(sheet['imgs']) == 5 and all('animal_' in (i or '') for i in sheet['imgs'])},
            '⑤-앞면 탭 → 동물 투표 모달(제목 · 5후보 · 사진 5장)')
        spv = f'{DL}/am30_am29_vote_live.png' if MODE == 'live' else f'{OUT}/am30_vote_front.png'
        await shot(pg, spv); res['shot_vote'] = spv
        await pg.evaluate("() => document.getElementById('vote-close').click()"); await pg.wait_for_timeout(500)
        closed = await pg.evaluate("() => document.getElementById('vote-sheet').style.display")
        chk({'vote sheet closes': closed == 'none'}, '⑤-앞면 모달 ✕ 닫기')
        await pg.evaluate(POSE_JS, [6.5, 11.0, 0.06, 0, True])
        await pg.wait_for_timeout(2000)
        ctxb = await pg.evaluate("() => { const b = document.getElementById('ctx-vote'); const lbl = b ? b.querySelector('.lbl') : null; const W = window.__WT; const o = W.world.voteBoard.obb; const p = W.projectPoint(o.cx, o.cy + 1.0, o.cz); return { show: b ? b.classList.contains('show') : null, label: lbl ? lbl.textContent : null, back: W.voteBoardBackSide(), x: p.x * window.innerWidth, y: p.y * window.innerHeight }; }")
        print('CTX_BACK', json.dumps(ctxb, ensure_ascii=False), flush=True)
        chk({'back side': ctxb['back'] is True, 'label 머리색 투표': ctxb['label'] == '머리색 투표'}, '⑤-뒷면 ctx-vote "머리색 투표"')
        await pg.evaluate("([x, y]) => window.__WT.tapAt(x, y)", [ctxb['x'], ctxb['y']])
        await pg.wait_for_timeout(1200)
        hsheet = await pg.evaluate("""() => { const s = document.getElementById('hair-vote-sheet'); const a = document.getElementById('vote-sheet');
            return { disp: s ? s.style.display : null, title: s && s.querySelector('b') ? s.querySelector('b').textContent : '',
                     rows: Array.from(document.querySelectorAll('#hair-vote-opts > *')).map(r => r.textContent.replace(/\\s+/g, ' ').trim()),
                     imgs: Array.from(document.querySelectorAll('#hair-vote-opts img')).map(i => i.getAttribute('src')),
                     animalDisp: a ? a.style.display : null }; }""")
        res['sheet_hair'] = hsheet; print('SHEET_HAIR', json.dumps(hsheet, ensure_ascii=False), flush=True)
        chk({'hair sheet opens': hsheet['disp'] == 'flex' and hsheet['animalDisp'] in (None, 'none'),
             'title': hsheet['title'] == '🗳️ 한음이 머리색 취향 투표',
             '5 rows': len(hsheet['rows']) == 5 and all(k in json.dumps(hsheet['rows'], ensure_ascii=False) for k in ['금발', '은발', '갈발', '흑발', '핑크']),
             '5 thumbs': hsheet['imgs'] == ['./assets/solo_006.jpg', './assets/vote_silver.jpg', './assets/vote_brown.jpg', './assets/top_12.jpg', './assets/vote_pink.jpg']},
            '⑤-뒷면 탭 → 머리색 취향 투표 모달(제목 · 5후보 · 사진 5장)')
        spl = f'{DL}/am30_am29_hair_live.png' if MODE == 'live' else f'{OUT}/am30_vote_hair.png'
        await shot(pg, spl); res['shot_hair'] = spl
        await pg.evaluate("() => { const b = document.getElementById('hair-vote-close'); if (b) b.click(); }"); await pg.wait_for_timeout(400)
        hclosed = await pg.evaluate("() => document.getElementById('hair-vote-sheet').style.display")
        chk({'hair sheet closes': hclosed == 'none'}, '⑤-뒷면 모달 ✕ 닫기')

        # ⑥ 오류 0
        res['errs'] = errs[:5]; res['cerr'] = cerr[:5]; res['http_bad'] = http_bad[:5]; res['writes'] = WRITES[:10]
        print('ERRORS', json.dumps({'pageerror': errs[:5], 'console': cerr[:5], 'http_bad': http_bad[:5], 'writes_stubbed': len(WRITES)}, ensure_ascii=False), flush=True)
        chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(http_bad) == 0,
             'no real DB writes (all stubbed)': all(w.startswith(('POST', 'PATCH', 'DELETE')) for w in WRITES)},
            '⑥ pageerror 0 / console error 0 / HTTP 4xx·5xx 0 / DB 쓰기 전부 스텁')
        await br.close()
    fails = [n for n, ok in FAILS if not ok]
    print('SUMMARY', json.dumps({'mode': MODE, 'ver': VER, 'total': len(FAILS), 'fail': len(fails), 'fails': fails}, ensure_ascii=False), flush=True)
    print('SHOTS', json.dumps({k: v for k, v in res.items() if 'shot' in k or 'modal_shots' in k}, ensure_ascii=False), flush=True)
    return 0 if not fails else 1

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))

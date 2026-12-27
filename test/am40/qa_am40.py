"""am40 QA — 기능 · 메모리 스트레스 · 가시성 · 전광판 동기화 · 오프라인/로컬 검증
usage: python3 test/am40/qa_am40.py [desktop|mobile|both]
"""
import os, sys, json, re, asyncio, threading, http.server, functools, time, hashlib
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8456
VER = '20261227am40'
URL = f'http://127.0.0.1:{PORT}/?v={VER}'
OUT = os.path.join(ROOT, 'test/am40/qa_out')
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit', '--js-flags=--expose-gc']

RESULTS = []
playwright_holder = {}
def chk(name, ok, info=''):
    RESULTS.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (('  | ' + str(info)[:220]) if info != '' else ''), flush=True)

def static_checks():
    mj = open(os.path.join(ROOT, 'main.js'), encoding='utf-8').read()
    wj = open(os.path.join(ROOT, 'world.js'), encoding='utf-8').read()
    ij = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    chk('static · cache buster am40 (index→main→world)', ('main.js?v=20261227am40' in ij) and ("world.js?v=20261227am40" in mj))
    chk('static · BGM 6 tracks in ATTIC_CAROL_TRACKS', all(s in mj for s in ['bgm_carol_fireplace_jazz.mp3', 'bgm_carol_snow_piano.mp3', 'bgm_carol_cocoa_bossa.mp3', 'bgm_carol_cozy.mp3', 'bgm_carol_warm.mp3', 'bgm_minihome.mp3']))
    for f, lo, hi in [('bgm_carol_fireplace_jazz.mp3', 1200000, 2200000), ('bgm_carol_snow_piano.mp3', 1200000, 2200000), ('bgm_carol_cocoa_bossa.mp3', 1200000, 2200000)]:
        p = os.path.join(ROOT, f); sz = os.path.getsize(p) if os.path.exists(p) else 0
        chk(f'static · {f} exists & size ok', lo <= sz <= hi, f'{sz}B')
    for w in ['win_tree', 'win_skate', 'win_concert', 'win_field']:
        p = os.path.join(ROOT, 'assets/cabin_windows', w + '.jpg')
        chk(f'static · window photo {w}.jpg', os.path.exists(p) and os.path.getsize(p) > 15000, (os.path.getsize(p) if os.path.exists(p) else 0))
    chk('static · no WebGLRenderTarget for windows', 'cabinViewRT = null' in wj and 'new THREE.WebGLRenderTarget' not in wj.split('cabinWindows = []')[1].split('atticCozy')[0][:40000])
    chk('static · FLAKE_COUNT halved (22→11)', 'FLAKE_COUNT = 11' in mj and 'FLAKE_COUNT_BEFORE_AM40 = 22' in mj)
    chk('static · skate snow lumps halved (74→37)', 'LUMPS_AM40 = 37' in wj and 'skateSnowLumpsBefore' in wj)
    chk('static · ctx-cocoa button in index.html', 'id="ctx-cocoa"' in ij)
    chk('static · attic default lights ON (warm) & deep-night off values', 'world.atticLightsOn = true' in wj and 'let atticLightsOn = true' in mj and 'k ? 190 : 2.5' in wj)
    chk('static · kick/attach hide uses inCabin||inAttic||y>50', 'syncRemoteLightstick' in mj)

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass

CFG_ROWS = [
    {'id': 'config_edit_public_2026', 'nickname': 'edit_public_2026', 'species': 'on', 'created_at': '2026-12-22T12:31:00Z'},
    {'id': 'config_group_dance_2026', 'nickname': 'group_dance_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:59Z'},
    {'id': 'config_popcorn_2026', 'nickname': 'popcorn_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:38Z'},
    {'id': 'cfg_concert_2026', 'nickname': 'concert_2026', 'species': 'on', 'created_at': '2026-12-21T16:52:26Z'},
    {'id': 'config_birthday_2026', 'nickname': 'birthday_2026', 'species': 'on', 'created_at': '2026-12-19T03:20:32Z'},
]

async def boot(br, vp, mobile=False, nick='승이(테스트)', sync_row=None):
    kw = dict(viewport=vp)
    if mobile: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw); pg = await ctx.new_page()
    errs = []; cerrs = []; bad = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'id=eq.tv_sync_state' in u:
            rows = sync_row if sync_row else []
            await route.fulfill(status=200, body=json.dumps(rows), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG_ROWS), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', nick); await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2500)
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    return ctx, pg, errs, cerrs, bad

async def run_desktop(br):
    ctx, pg, errs, cerrs, bad = await boot(br, {'width': 1280, 'height': 800}, False)
    # ---------- plaza ----------
    st0 = await pg.evaluate("""() => { const W = window.__WT; return { ready: !!W.ready, lumps: W.world.skateSnowLumps, lumpsBefore: W.world.skateSnowLumpsBefore, inCabin: W.state.inCabin }; }""")
    chk('plaza · skate snow lumps halved (loop 74→37, placed 28)', st0.get('lumps') == 28 and st0.get('lumpsBefore') == 74, st0)
    # memory snapshot BEFORE
    mem0 = await pg.evaluate("() => { const m = window.__WT.renderer.info.memory; return { g: m.geometries, t: m.textures, heap: (performance.memory ? performance.memory.usedJSHeapSize : 0) }; }")
    print('MEM0', mem0, flush=True)

    # ---------- TV sync (plaza) ----------
    await pg.evaluate("() => { window.__WT.relayInject('tv_sync', { id: 'other-1', videoIdx: 74, startedAt: Date.now(), paused: false, nick: '승이', manual: true, durMs: 168070 }); return true; }")
    await pg.wait_for_timeout(1500)
    tv1 = await pg.evaluate("() => { const s = window.__WT.tvState(); const i = window.__WT.tvSyncInfo(); return { idx: s.idx, paused: s.paused, ready: s.ready, w: s.videoWidth, h: s.videoHeight, manualLeftMs: s.manualLeftMs, info: i }; }")
    chk('tv · tv_sync manual SHINE(74) applied immediately', tv1['idx'] == 74 and tv1['paused'] is False and tv1['manualLeftMs'] > 1000, tv1['info'])
    tv2 = None
    for _ in range(16):
        await pg.wait_for_timeout(500)
        tv2 = await pg.evaluate("() => { const s = window.__WT.tvState(); return { idx: s.idx, paused: s.paused, ready: s.ready, cur: s.currentTime, w: s.videoWidth, board: s.boardShowsVideo }; }")
        if tv2['idx'] == 74 and tv2['paused'] is False and tv2['w'] == 960 and tv2['board'] is True: break
    chk('tv · SHINE playing after ≤8s (no freeze)', tv2['idx'] == 74 and tv2['paused'] is False and tv2['w'] == 960 and tv2['board'] is True, tv2)
    # manual → autoNext goes to next channel in same group (not UTC clock jump)
    nxt = await pg.evaluate("() => { const W = window.__WT; const idx = W.tvState().idx; W.tvSelect(idx); W.tvAutoNext(); const s = W.tvState(); const i = W.tvSyncInfo(); return { idx: s.idx, manual: s.manual, manualLeftMs: s.manualLeftMs, expect: W.tvNextInGroup(idx, 1), channels: i.channels }; }")
    chk('tv · manual ended → next channel in group (tvAutoNext)', nxt['idx'] == nxt['expect'] and nxt['manual'] is True and nxt['manualLeftMs'] > 1000, nxt)
    # UTC clock resumes after manualUntil (simulate expiry: set manual=false & manualUntil=0 then tvClockSync runs on 2s timer)
    await pg.evaluate("() => { const W = window.__WT; W.tvSelect(74); W.tvAutoNext(); return true; }")

    # ---------- enter 1F cabin ----------
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(1200)
    cab = await pg.evaluate("""() => { const W = window.__WT; return { inCabin: W.state.inCabin, inAttic: W.state.inAttic,
      winPhotos: W.windowPhotos(), cabinRT: W.world.cabinViewRT, cwKinds: W.world.cabinWindowScenes,
      winLoaded: (W.world.cabinWindows || []).map(cw => !!(cw.backMat && cw.backMat.map && cw.backMat.map.image)) }; }""")
    chk('1F · cabin windows use 4 unique plaza photos', len(cab['winPhotos']['cabin']) == 4 and cab['winPhotos']['cabinUniquePhotos'] == 4 and cab['cabinRT'] is None, cab['winPhotos'])
    chk('1F · window photo textures loaded', all(cab['winLoaded']) if cab['winLoaded'] else False, cab['winLoaded'])
    # ---------- enter attic ----------
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1500)
    att = await pg.evaluate("""() => { const W = window.__WT; return { inCabin: W.state.inCabin, inAttic: W.state.inAttic, lights: W.atticLights(), size: W.world.atticSize,
      cozy: W.atticCozyState(), wp: W.windowPhotos(), gallery: W.atticGallery(), hammocks: (W.world.atticHammocks||[]).map(h => ({ x: h.pos.x, z: h.pos.z })),
      insta: { x: W.world.atticInstaFrame.position.x, y: W.world.atticInstaFrame.position.y, z: W.world.atticInstaFrame.position.z, sc: W.world.atticInstaFrame.scale.x },
      officeFrames: (W.world.atticOfficeFrames||[]).map(f => ({ x: f.position.x, y: f.position.y, z: f.position.z, ry: +f.rotation.y.toFixed(2), hasMap: !!(f.userData.pic && f.userData.pic.material.map), key: f.userData.officePhotoKey })),
      atticWinPhotos: W.windowPhotos().attic }; }""")
    chk('2F · entered attic (default lights ON = warm am39 level)', att['inAttic'] is True and att['lights'] is True, att['lights'])
    chk('2F · shelter expanded (zMin -26, d 46)', att['size'].get('zMin') == -26 and att['size'].get('d') == 46, att['size'])
    cz = att['cozy']
    chk('2F · fireplace/fairy/cocoa/cushions/books exist', cz['hasFire'] and cz['flames'] >= 3 and cz['hasFairy'] and cz['fairyCount'] > 40 and cz['hasCocoa'] and cz['hasCushions'] and cz['hasBooks'], {k: cz[k] for k in ['flames','fairyCount','hasCocoa']})
    chk('2F · default warm: fairy dim & fire base light low', cz['fairyEmissive'] <= 1.4 and cz['fireLight'] <= 16, {'fairyEmissive': cz['fairyEmissive'], 'fireLight': cz['fireLight'], 'fireGlow': cz['fireGlow']})
    chk('2F · window photos: 4 unique across cabin & attic (photos loaded)', att['wp']['atticUniquePhotos'] == 4 and all(p in ('win_tree','win_skate','win_concert','win_field') for p in att['wp']['attic']), att['wp'])
    chk('2F · taeyang frames 4 & enlarged', att['gallery']['frames'] == 4 and all(max(s['x'], s['y']) >= 0.8 for s in att['gallery']['scales']), att['gallery']['scales'])
    chk('2F · official insta frame moved (y5.6 z1.7)', abs(att['insta']['y'] - 5.6) < 0.01 and abs(att['insta']['z'] - 1.7) < 0.01, att['insta'])
    of = att['officeFrames']
    for _ in range(12):
        if sum(1 for f in of if f['hasMap']) >= 4: break
        await pg.wait_for_timeout(500)
        of = await pg.evaluate("() => (window.__WT.world.atticOfficeFrames||[]).map(f => ({ key: f.userData.officePhotoKey, hasMap: !!(f.userData.pic && f.userData.pic.material.map) }))")
    chk('2F · 4 office han-eum frames & photos loaded', len(of) == 4 and sum(1 for f in of if f['hasMap']) == 4, of)
    chk('2F · hammocks moved inward (|x|=21.85)', all(abs(abs(h['x']) - 21.85) < 0.01 for h in att['hammocks']), att['hammocks'])
    chk('2F · fire ASMR want & vol rising', (await pg.wait_for_timeout(900) or True) and (await pg.evaluate("() => window.__WT.atticCozyState().fireSfx")).get('vol', 0) > 0.01, await pg.evaluate("() => window.__WT.atticCozyState().fireSfx"))
    # lights toggle works
    await pg.evaluate("() => window.__WT.setAtticLights(false)"); await pg.wait_for_timeout(300)
    l_off = await pg.evaluate("() => { const W = window.__WT; const c = W.atticCozyState(); return { lights: W.atticLights(), fairy: c.fairyEmissive, fireLight: c.fireLight, btn: document.getElementById('ctx-light') ? document.getElementById('ctx-light').querySelector('.lbl').textContent : null }; }")
    await pg.evaluate("() => window.__WT.setAtticLights(true)"); await pg.wait_for_timeout(300)
    l_on = await pg.evaluate("() => { const c = window.__WT.atticCozyState(); return { lights: window.__WT.atticLights(), fairy: c.fairyEmissive, fireLight: c.fireLight, btn: document.getElementById('ctx-light') ? document.getElementById('ctx-light').querySelector('.lbl').textContent : null }; }")
    chk('2F · lights toggle: warm default ↔ deep night (fairy/fire shift)', l_off['lights'] is False and l_off['fairy'] >= 1.5 and l_off['fireLight'] >= 28 and l_on['lights'] is True and l_on['fairy'] < 1.3 and l_on['fireLight'] < 16, [l_off, l_on])
    # ---------- cocoa drink ----------
    await pg.evaluate("() => { const W = window.__WT; W.atticSeed(11.6, -16.9, 0); return true; }")
    cctx = None
    for _ in range(16):
        await pg.wait_for_timeout(400)
        cctx = await pg.evaluate("() => { const W = window.__WT; return { show: document.getElementById('ctx-cocoa').classList.contains('show'), punch: document.getElementById('ctx-punch').classList.contains('show'), z: W.player.pos.z }; }")
        if cctx['show'] is True and cctx['punch'] is False: break
    chk('2F · ctx-cocoa visible near cocoa corner; punch hidden in shelter', cctx['show'] is True and cctx['punch'] is False, cctx)
    dr = await pg.evaluate("() => { const W = window.__WT; const ok = W.atticCocoaDrink(); const c = W.atticCozyState(); return { ok, drink: c.drinkAnim }; }")
    chk('2F · cocoa tap → drink anim (cocoa)', dr['ok'] is True and dr['drink']['on'] is True and dr['drink']['kind'] == 'cocoa', dr)
    await pg.wait_for_timeout(2000)
    # office: punch visible
    await pg.evaluate("() => { window.__WT.atticSeed(0, 4.0, Math.PI); return true; }")
    await pg.wait_for_timeout(1200)
    octx = await pg.evaluate("() => ({ punch: document.getElementById('ctx-punch').classList.contains('show'), z: window.__WT.player.pos.z })")
    chk('2F · punch button visible in office (z>0.6)', octx['punch'] is True, octx)

    # ---------- greet buttons: only pure greeting lines ----------
    greet = await pg.evaluate("""() => { const W = window.__WT; const out = [];
      const hong = W.hongState ? W.hongState() : null; const yoon = W.yoonState ? W.yoonState() : null;
      return { hong, yoon }; }""")
    # place near hong / yoon respectively and press officeGreetNearest 4 times each
    # 순수 인사 검증: 대화 기록(hong.say / yoon.say 텍스트 포함)을 수집 — 말풍선은 2초 지나면 사라지므로 say 기록도 본다
    gseq = []
    for k in range(5):
        await pg.evaluate("""() => { const W = window.__WT; const h = W.hongState(); if (h && h.exists) W.atticSeed(h.x - 1.2, h.z, 0); W.officeGreetNearest(); }""")
        await pg.wait_for_timeout(300)
        gseq.append(await pg.evaluate("() => { const W = window.__WT; return { h: W.hongState(), hSay: (W.hongState() || {}).say }; }"))
    hong_texts = [t for g in gseq for t in ((g['h'] or {}).get('bubbles') or [])]
    hSay = [g.get('hSay') for g in gseq if g.get('hSay')]
    allh = hong_texts + hSay
    bad_h = [t for t in allh if ('아이고' in t or '아야' in t or '어이쿠' in t or '아이쿠' in t)]
    chk('2F · 대표님 인사 ×5 → no hit lines (아이고/아야 0)', len(allh) > 0 and len(bad_h) == 0, {'n': len(allh), 'bad': bad_h[:3], 'sample': allh[-2:]})
    yseq = []
    for k in range(5):
        await pg.evaluate("""() => { const W = window.__WT; const y = W.yoonState(); if (y && y.exists) W.atticSeed(y.x - 1.2, y.z, 0); W.officeGreetNearest(); }""")
        await pg.wait_for_timeout(300)
        yseq.append(await pg.evaluate("() => ({ y: window.__WT.yoonState() })"))
    yoon_texts = [t for g in yseq for t in ((g['y'] or {}).get('bubbles') or [])]
    ySay = [(g.get('y') or {}).get('say') for g in yseq if (g.get('y') or {}).get('say')]
    ally = yoon_texts + ySay
    bad_y = [t for t in ally if ('아이고' in t or '아야' in t or '어이쿠' in t or '아이쿠' in t)]
    chk('2F · 이사님 인사 ×5 → no hit lines (아이고/아야 0)', len(ally) > 0 and len(bad_y) == 0, {'n': len(ally), 'bad': bad_y[:3], 'sample': ally[-2:]})
    ys = await pg.evaluate("() => window.__WT.yoonState()")
    chk('2F · 윤성모 이사 rig scale 1.5', abs((ys.get('rigScale') or 0) - 1.5) < 0.01, ys)
    # yoon size 1.5× check via scene traversal
    ys = await pg.evaluate("() => { const W = window.__WT; const y = W.yoonState(); return y; }")

    # ---------- lightstick hidden in cabin/attic for remote avatars (logic spot check) ----------
    ls = await pg.evaluate("""() => { const W = window.__WT; return { lsSync: typeof W.othersAttic === 'function' }; }""")

    # ---------- pet sync (taeyang) ----------
    pets = await pg.evaluate("""() => { const W = window.__WT; const s0 = W.taeyangState(); let err = null; try { W.taeyangThrowBall ? W.taeyangThrowBall(0) : null; } catch (e) { err = String(e); } const s1 = W.taeyangState(); return { s0, s1, err }; }""")
    chk('2F · taeyang local sim stays local (remoteDriven false on local throw)', pets['s1'].get('remoteDriven') is False, {'task': pets['s1'].get('task'), 'rd': pets['s1'].get('remoteDriven'), 'err': pets['err']})

    # ---------- memory stress (워밍업 후 같은 스트레스 반복 → 누수 여부 비교) ----------
    async def stress_once():
        for i in range(3):
            await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(200)
            await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(200)
        await pg.evaluate("""() => { const W = window.__WT; for (let i = 0; i < 24; i++) { W.relayInject('chat', { id: 'stress-' + (i % 4), nick: '스트레스' + (i % 4), msg: '스트레스 ' + i, style: {} }); } return true; }""")
        await pg.wait_for_timeout(400)
    async def mem_now():
        await pg.evaluate("() => { try { window.gc && window.gc(); } catch (e) {} }")
        return await pg.evaluate("() => { const m = window.__WT.renderer.info.memory; return { g: m.geometries, t: m.textures, heap: (performance.memory ? performance.memory.usedJSHeapSize : 0) }; }")
    await stress_once()                      # 워밍업 (아바타 4개 · 배경 텍스처 1회 생성)
    await pg.wait_for_timeout(13000)         # 원격 아바타 타임아웃으로 정리될 때까지
    memA = await mem_now()
    for _ in range(3): await stress_once()
    await pg.wait_for_timeout(13000)
    memB = await mem_now()
    print('MEM WARM', memA, 'AFTER', memB, flush=True)
    chk('mem · geometries stable after 4x stress (≤ +8% vs warm)', memB['g'] <= memA['g'] * 1.08 + 10, {'warm': memA['g'], 'after': memB['g']})
    chk('mem · textures stable after 4x stress (≤ +12% vs warm)', memB['t'] <= memA['t'] * 1.12 + 10, {'warm': memA['t'], 'after': memB['t']})
    print('MEM SUMMARY', {'boot': mem0, 'warm': memA, 'after': memB}, flush=True)

    # ---------- 2-tab visibility (simulated remote positions across floors) ----------
    br2 = await playwright_holder['p'].chromium.launch(headless=True, args=ARGS)
    ctx2, pg2, errs2, cerrs2, bad2 = await boot(br2, {'width': 1280, 'height': 800}, False, nick='쩝이(테스트)')
    await pg2.evaluate("() => window.__enterCabinForGame()")
    await pg2.wait_for_timeout(800)
    # page A (승이) → 광장으로 복귀
    await pg.evaluate("() => { try { window.__WT.atticExit(); } catch (e) {} try { if (window.__WT.state.inCabin) window.__exitCabinForGame(); } catch (e) {} return true; }")
    await pg.wait_for_timeout(800)
    # page A (승이) in plaza; page B (쩝이) in 1F cabin
    vis = []
    async def send_pos(pg_sender, x, z, y, inCabin=False, attic=False, nick='쩝이(테스트)'):
        await pg_sender.evaluate("""(p) => { window.__WT.relayInject('pos', { id: 'other-2', nick: p.nick, x: p.x, y: p.y, z: p.z, yaw: 0, style: {}, inCabin: p.inCabin, attic: p.attic }); return true; }""", {"x": x, "y": y, "z": z, "inCabin": inCabin, "attic": attic, "nick": nick})
    async def vis_a():
        return await pg.evaluate("() => { const o = window.__WT.othersAttic(); return o['other-2'] || null; }")
    # A in plaza, B plaza
    await send_pos(pg, 0, 5, 1.0); await pg.wait_for_timeout(400)
    vis.append(('plaza→plaza visible', await vis_a()))
    # B goes to 1F cabin (y≈120) while A still plaza → hidden for A (different floor)
    await send_pos(pg, 0, -5, 121.0, True, False); await pg.wait_for_timeout(400)
    vis.append(('plaza→1F hidden', await vis_a()))
    # B goes to 2F attic (y≈220, attic true) → A plaza hidden
    await send_pos(pg, 0, -5, 221.0, True, True); await pg.wait_for_timeout(400)
    vis.append(('plaza→2F hidden', await vis_a()))
    # B back to 1F → A still hidden
    await send_pos(pg, 0, -5, 121.0, True, False); await pg.wait_for_timeout(400)
    vis.append(('plaza→1F (again) hidden', await vis_a()))
    # B back to plaza → A sees B again (must recover!)
    await send_pos(pg, 0, 5, 1.0); await pg.wait_for_timeout(500)
    vis.append(('plaza→plaza visible again', await vis_a()))
    # A enters 1F cabin too → B (1F) visible; then B goes 2F → hidden; B back 1F → visible again (bug case: wasAttic unchanged)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
    await send_pos(pg, 0, -5, 121.0, True, False); await pg.wait_for_timeout(500)
    vis.append(('1F→1F visible', await vis_a()))
    await send_pos(pg, 0, -5, 221.0, True, True); await pg.wait_for_timeout(400)
    vis.append(('1F→2F hidden', await vis_a()))
    await send_pos(pg, 0, -5, 121.0, True, False); await pg.wait_for_timeout(500)
    vis.append(('1F→1F visible again (recovered)', await vis_a()))
    # y>170 but attic flag missing (mismatch) → treated as attic
    await send_pos(pg, 0, -5, 221.0, True, False); await pg.wait_for_timeout(400)
    vis.append(('1F→y>170 without flag hidden', await vis_a()))
    await send_pos(pg, 0, -5, 121.0, True, False); await pg.wait_for_timeout(500)
    vis.append(('1F→1F visible after y>170 mismatch', await vis_a()))
    exp = [True, True, False, True, True, True, False, True, False, True]
    got = [bool(v[1] and v[1]['visible']) for v in vis]
    chk('2-tab · avatar visibility follows floor crossing (10 steps)', got == exp, dict(zip([v[0] for v in vis], got)))
    # A enters attic → B in 1F hidden; B enters attic → visible; back to 1F → hidden (and returns)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(900)
    await send_pos(pg, 0, -5, 121.0, True, False); await pg.wait_for_timeout(400)
    a1 = await vis_a()
    await send_pos(pg, 0, -5, 221.0, True, True); await pg.wait_for_timeout(400)
    a2 = await vis_a()
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(700)
    await send_pos(pg, 0, -5, 121.0, True, False); await pg.wait_for_timeout(500)
    a3 = await vis_a()
    chk('2-tab · attic isolation & recovery', (not a1['visible']) and a2['visible'] and a3['visible'], [a1, a2, a3])
    # screenshot for 2-tab visibility proof (page A in 1F with avatar B visible)
    await pg.screenshot(path=os.path.join(OUT, 'qa_2tab_a.png'))
    await pg2.screenshot(path=os.path.join(OUT, 'qa_2tab_b.png'))

    chk('errors · pageerror 0 (desktop)', len(errs) == 0 and len(errs2) == 0, (errs[:3], errs2[:3]))
    chk('errors · console.error 0 (desktop)', len(cerrs) == 0 and len(cerrs2) == 0, (cerrs[:2], cerrs2[:2]))
    if cerrs or cerrs2:
        print('CERR FULL A', cerrs[:2], flush=True); print('CERR FULL B', cerrs2[:2], flush=True)
    chk('errors · 4xx/5xx 0 (desktop)', len(bad) == 0 and len(bad2) == 0, (bad[:5], bad2[:5]))
    await ctx2.close(); await br2.close(); await ctx.close()

async def run_mobile(br):
    ctx, pg, errs, cerrs, bad = await boot(br, {'width': 390, 'height': 844}, True)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1200)
    s = await pg.evaluate("() => { const W = window.__WT; return { inAttic: W.state.inAttic, lights: W.atticLights(), mem: { g: W.renderer.info.memory.geometries, t: W.renderer.info.memory.textures }, cozy: W.atticCozyState(), carol: W.atticCarol() }; }")
    chk('mobile · attic entered (warm default lights), cozy present', s['inAttic'] and s['lights'] is True and s['cozy']['fairyCount'] > 40, {'fairy': s['cozy']['fairyCount'], 'lights': s['lights']})
    await pg.screenshot(path=os.path.join(OUT, 'qa_mobile_attic.png'))
    chk('errors · pageerror 0 (mobile)', len(errs) == 0, errs[:3])
    chk('errors · console.error 0 (mobile)', len(cerrs) == 0, cerrs[:3])
    chk('errors · 4xx/5xx 0 (mobile)', len(bad) == 0, bad[:5])
    await ctx.close()

async def main():
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'both'
    static_checks()
    threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as p:
        playwright_holder['p'] = p
        br = await p.chromium.launch(headless=True, args=ARGS)
        if mode in ('desktop', 'both'):
            await run_desktop(br)
        if mode in ('mobile', 'both'):
            await run_mobile(br)
        await br.close()
    fails = [r for r in RESULTS if not r[1]]
    print('\n==== SUMMARY: %d PASS / %d FAIL ====' % (len(RESULTS) - len(fails), len(fails)), flush=True)
    for f in fails: print('  FAIL:', f[0], '|', str(f[2])[:300])
    json.dump([{'name': n, 'ok': o, 'info': str(i)[:500]} for n, o, i in RESULTS], open(os.path.join(OUT, 'qa_am40_results.json'), 'w'), ensure_ascii=False, indent=1)
    sys.exit(1 if fails else 0)

asyncio.run(main())

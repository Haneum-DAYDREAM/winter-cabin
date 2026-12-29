import os, sys, json, asyncio, time, base64, math
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
from PIL import Image

URL = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261229am56'
DL = '/workspace/downloads/'
TMP = '/workspace/tmp_am56/'
os.makedirs(TMP, exist_ok=True)
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
WS_BLOCK = """(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"""
CFG = [
    {"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"},
    {"nickname": "birthday_2026", "species": "on", "created_at": "2026-12-19T03:20:32Z"},
    {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"},
    {"nickname": "popcorn_2026", "species": "off", "created_at": "2026-12-22T12:30:38Z"},
    {"nickname": "group_dance_2026", "species": "off", "created_at": "2026-12-22T12:30:59Z"},
]
WARNS = []
T0 = [time.time()]
RES = []


def chk(name, ok, info=''):
    RES.append((name, bool(ok)))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:300] if info != '' else ''), flush=True)


async def wait_js(pg, js, timeout=12000):
    try:
        await pg.wait_for_function(js, timeout=timeout, polling=200)
        return True
    except Exception:
        return False


def cam(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / dist), 'dist': dist}


RENDER_JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  if (a.hideDeer) { try { W.deer.root.visible = false; } catch (e) {} }
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz);
  c.updateMatrixWorld(true);
  try { r.render(s, c); } catch (e) { return 'ERR ' + String(e); }
  const url = r.domElement.toDataURL('image/png');
  if (a.hideDeer) { try { W.deer.root.visible = true; } catch (e) {} }
  return url; }"""


async def shot(pg, path, a, fov=None):
    old = None
    if fov:
        old = await pg.evaluate("() => window.__WT.camera.fov")
        await pg.evaluate("(f) => { const c = window.__WT.camera; c.fov = f; c.updateProjectionMatrix(); }", fov)
    await pg.wait_for_timeout(200)
    url = await pg.evaluate(RENDER_JS, a)
    await pg.wait_for_timeout(200)
    if fov:
        await pg.evaluate("(f) => { const c = window.__WT.camera; c.fov = f; c.updateProjectionMatrix(); }", old)
    if not url or url.startswith('ERR'):
        print('SHOT ERR', path, url, flush=True); return False
    raw = base64.b64decode(url.split(',', 1)[1])
    tmp = path + '.png'; open(tmp, 'wb').write(raw)
    Image.open(tmp).convert('RGB').save(path); os.remove(tmp)
    print('shot', path, flush=True)
    return True


INV_JS = """() => {
  const W = window.__WT, w = W.world;
  const attic = w.atticRoom; attic.updateMatrixWorld(true);
  let jjimMeshes = 0, plAlcove = 0, westPieces = 0, southClosed = 0, castleMeshes = 0;
  attic.traverse((o) => {
    if (o.userData && (o.userData.jjimMatIdx != null || o.userData.jjimTray || o.userData.jjimTowel)) jjimMeshes++;
    if ((o.name || '').toLowerCase().indexOf('jjim') === 0) jjimMeshes++;
    if (o.isPointLight) { const e = o.matrixWorld.elements; if (e[12] < -25.6 && e[14] > 8 && e[14] < 20) plAlcove++; }
    if (o.name === 'atticSouthWallClosed') southClosed++;
    if (o.isMesh && o.geometry && o.geometry.type === 'PlaneGeometry' && Math.abs(o.rotation.y - Math.PI / 2) < 0.01) { const e = o.matrixWorld.elements; if (Math.abs(e[12] + 26) < 0.05) westPieces++; }
  });
  const cs = w.atticAlbumCastle;
  if (cs) cs.group.traverse((o) => { if (o.isMesh) castleMeshes++; });
  const coll = w.atticColliders;
  return { flag: window.__JJIM_ENABLED, jjim: W.jjimState(), room: w.atticJjimRoom,
    fridge: [w.atticFridge.pos.x, w.atticFridge.pos.z], ice: [w.atticIceCream.pos.x, w.atticIceCream.pos.z],
    karaoke: w.atticKaraoke ? [w.atticKaraoke.pos.x, w.atticKaraoke.pos.z] : null,
    jjimMeshes, plAlcove, westPieces, southClosed, castleMeshes,
    castle: cs ? { x: cs.x, z: cs.z, hw: +cs.hw.toFixed(2), hd: +cs.hd.toFixed(2), topY: +cs.topY.toFixed(2), radius: +cs.radius.toFixed(2), scale: cs.scale, layers: cs.layers, flags: cs.flags, crenels: cs.bridgeCrenels, info: cs.group.userData.castleInfo } : null,
    inCastleColl: !!(cs && coll.some(c => c.type === 'box' && Math.abs(c.x - cs.x) < 0.01 && Math.abs(c.hw - cs.hw) < 0.05)),
    light: w.atticLightState ? w.atticLightState() : null, atticSize: w.atticSize,
    desks: W.attDesks().map((d) => [d.x, d.z]),
    btn: document.getElementById('btn-stealth') && document.getElementById('btn-stealth').textContent,
    rec: !!document.getElementById('btn-recfilm'),
    res: (performance.getEntriesByType('resource') || []).map((e) => e.name.split('/').pop()).filter((n) => n.indexOf('main.js') === 0 || n.indexOf('world.js') === 0) };
}"""


async def main():
    T0[0] = time.time()
    async with async_playwright() as p:
        br = await p.chromium.launch(args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        cdp = await ctx.new_cdp_session(pg)
        await cdp.send('Log.enable'); await cdp.send('Runtime.enable')
        errs, cerrs, bad = [], [], []
        cdp.on('Runtime.exceptionThrown', lambda e: cerrs.append('EXC:' + json.dumps(e.get('exceptionDetails', {}), ensure_ascii=False)[:400]))
        cdp.on('Log.entryAdded', lambda ev: (cerrs.append('CDP:' + json.dumps({k: ev.get('entry', {}).get(k) for k in ('level', 'text', 'url', 'lineNumber', 'source')}, ensure_ascii=False)[:300]) if ev.get('entry', {}).get('level') == 'error' else WARNS.append(ev.get('entry', {}).get('text', '')[:160])))
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.type + ':' + m.text[:300]) if m.type == 'error' else None)
        pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)

        async def _route(route, request):
            u = request.url
            if '/rest/v1/' in u and 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u or '/realtime/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("window.addEventListener('error', function (e) { try { (window.__errLog = window.__errLog || []).push([String(e.message||''), String(e.filename||''), e.lineno||0, e.colno||0]); } catch (_) {} }, true);")
        await pg.add_init_script("window.addEventListener('unhandledrejection', function (e) { try { (window.__errLog = window.__errLog || []).push(['REJ', String(e.reason && e.reason.stack || e.reason).slice(0,300)]); } catch (_) {} });")
        await pg.add_init_script("try { localStorage.setItem('wc_owner_id_v1','omxdw1bhwqkcvsr26'); } catch (e) {}")
        t0 = time.time()
        await pg.goto(URL + '?v=' + VER, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(3000)
        for i in range(120):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
                break
            await pg.wait_for_timeout(1000)
        print('loaded in', round(time.time() - t0, 1), 's', flush=True)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m){m.classList.remove('open'); m.style.display='none';} }")
        try:
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)')
                await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception:
            pass
        await pg.wait_for_timeout(2500)
        scr = await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('main.js'))")
        chk('live-main.js?v=20261229am56 로드', any('v=' + VER in s for s in scr), scr)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(400)

        inv = await pg.evaluate(INV_JS)
        jj = inv['jjim']; room = inv['room']; cs = inv['castle'] or {}
        chk('live-world.js?v=20261229am56 로드 (main import 캐시버스트)', any('world.js?v=' + VER in r for r in inv['res']), inv['res'])
        chk('live-am56 찜질방 ON · 서쪽 벽 웰컴드링크 옆 (axis west z 8.6~19.8 · openZ 9.1~19.4 · x -37~-26)', inv['flag'] is True and jj.get('enabled') is True and room and room.get('axis') == 'west' and abs(room['z0'] - 8.6) < 0.01 and abs(room['z1'] - 19.8) < 0.01 and abs(room['openZ0'] - 9.1) < 0.01 and abs(room['openZ1'] - 19.4) < 0.01 and abs(room['x0'] + 37) < 0.01, {'flag': inv['flag'], 'room': room})
        chk('live-am56 찜질방 매트4·트레이·수건·메쉬·남쪽벽 닫힘·서쪽벽 3조각·PointLight 0', len(jj.get('mats') or []) == 4 and jj.get('trayPos') and jj.get('towelPos') and inv['jjimMeshes'] > 20 and inv['southClosed'] == 1 and inv['westPieces'] == 3 and inv['plAlcove'] == 0,
            {'mats': [(m['x'], m['z']) for m in jj.get('mats', [])], 'tray': jj.get('trayPos'), 'towel': jj.get('towelPos'), 'meshes': inv['jjimMeshes'], 'southClosed': inv['southClosed'], 'westPieces': inv['westPieces'], 'plAlcove': inv['plAlcove']})
        chk('live-am56 냉장고·아이스크림·노래방 새 위치 (fridge z7.4 · ice z5.2 · karaoke -17.2,18.55)', inv['fridge'][1] == 7.4 and inv['ice'][1] == 5.2 and inv['karaoke'] and abs(inv['karaoke'][0] + 17.2) < 0.05 and abs(inv['karaoke'][1] - 18.55) < 0.05, {'fridge': inv['fridge'], 'ice': inv['ice'], 'karaoke': inv['karaoke']})
        chk('live-am56 앨범 성 풀사이즈 2안 (30층·폭 7.36m·topY 3.74·scale 1.85·깃발2·흉벽6·메쉬 250+)', cs.get('layers') == 30 and abs(cs.get('info', {}).get('width', 0) - 7.36) < 0.05 and 3.5 <= cs.get('topY', 0) <= 3.9 and cs.get('scale') == 1.85 and cs.get('flags') == 2 and cs.get('crenels') == 6 and inv['castleMeshes'] >= 250 and inv['inCastleColl'] and abs(cs.get('x', 0) - 4.0) < 0.01 and abs(cs.get('z', 0) - 19.25) < 0.01, cs)
        chk('live-am53 불변식 (책상 3개 z=4.9 · 고정조명 · 남쪽벽 zMax=20)', [round(d[1], 2) for d in inv['desks']] == [4.9, 4.9, 4.9] and inv['light'].get('lightsOn') is False and inv['light'].get('ambAttic') == 0 and inv['atticSize'].get('zMax') == 20, {'desks': inv['desks'], 'light': {k: inv['light'].get(k) for k in ('ambAttic', 'officeLight', 'lightsOn')}})

        # am54 #3 응원봉
        await pg.evaluate("() => window.__party.enterConcertHall()"); await pg.wait_for_timeout(900)
        l1 = await pg.evaluate("() => window.__WT.lightstickState()")
        await pg.evaluate("() => window.__party.leaveConcertHall()"); await pg.wait_for_timeout(800)
        l2 = await pg.evaluate("() => window.__WT.lightstickState()")
        chk('live-am54유지 #3 콘서트장 퇴장 시 응원봉 자동 해제', l1.get('on') and (not l2.get('on')) and (not l2.get('deerVis')), {'hall': l1.get('on'), 'after': l2.get('on')})

        # am54 #2 1층 아늑화 + 해먹
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
        cozy = await pg.evaluate("() => window.__WT.cabinCozyState()")
        chk('live-am54유지 #2 1층 아늑화 4종 (해먹·좌식·벽난로FX·꼬마전구)', bool(cozy.get('hammock')) and bool(cozy.get('cozy')) and cozy.get('hearthFx') and bool(cozy.get('fairy')) and cozy['fairy']['count'] > 50, {'fairy': cozy.get('fairy')})

        # ---- 다락방: 코타츠 카메라 (북쪽 방석) + 찜질방 + 성
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1700)
        await pg.evaluate("() => { try { window.__WT.renderer.setSize(320, 200, false); } catch (e) {} }")
        await pg.evaluate("() => window.__WT.atticPoseToggle('cushion', 11)"); await pg.wait_for_timeout(1200)
        k = await pg.evaluate("() => { const W=window.__WT; const c=W.camera.position, v=W.view; return { pose:W.state.roomPose, cam:[+c.x.toFixed(2),+c.y.toFixed(2),+c.z.toFixed(2)], yaw:+v.yaw.toFixed(2), pitch:+v.pitch.toFixed(2) }; }")
        chk('live-am56 코타츠 북쪽 방석(idx 11) 카메라 실내 안 (외벽 밖 z<-26 아님 · 각도 보정)', k['pose'] == 'cushion' and -25.31 <= k['cam'][0] <= 25.31 and -25.31 <= k['cam'][2] <= 19.31 and 221 <= k['cam'][1] <= 230.8, k)
        await pg.evaluate("() => window.__WT.atticPoseToggle()"); await pg.wait_for_timeout(300)

        # 찜질방: 상황버튼 + 수건 + 매트 눕기 + 걷기
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-22.5, 17.8, 0); W.view.yaw = 1.5708; W.view.target.set(-22.5, 221.2, 17.8); }"); await pg.wait_for_timeout(600)
        okTw = await wait_js(pg, "() => document.getElementById('ctx-jjim-towel').classList.contains('show')", 6000)
        await pg.evaluate("() => document.getElementById('ctx-jjim-towel').click()"); await pg.wait_for_timeout(500)
        tw = await pg.evaluate("() => { const j=window.__WT.jjimState(); return {on:j.towelOn, mesh:j.towelMesh}; }")
        chk('live-am56 찜질방 양머리 수건 바구니 상황버튼·착용', okTw and tw['on'] and tw['mesh'], tw)
        await pg.evaluate("() => { window.__WT.jjimTowel(false); }"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-28.4, 14.2, 0); }"); await pg.wait_for_timeout(500)
        near = await pg.evaluate("() => window.__WT.atticNearPose()")
        await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 1)"); await pg.wait_for_timeout(1000)
        lm = await pg.evaluate("() => { const W=window.__WT, d=W.deer.root; const c=W.camera.position; return { pose:W.state.roomPose, order:d.rotation.order, rotX:+d.rotation.x.toFixed(2), cam:[+c.x.toFixed(2),+c.y.toFixed(2),+c.z.toFixed(2)] }; }")
        chk('live-am56 찜질방 매트 눕기 (YXZ · 카메라 실내)', near and near.get('mode') == 'jjimmat' and lm['pose'] == 'jjimmat' and lm['order'] == 'YXZ' and lm['rotX'] < -1.3 and -37 <= lm['cam'][0] <= 25.5, {'near': near, 'lie': lm})
        await pg.evaluate("() => window.__WT.atticPoseToggle()"); await pg.wait_for_timeout(300)
        # 걷기: 사무실 → 개구부 → 평상 앞 막힘
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-23.5, 14.2, 0); W.view.yaw = 1.5708; W.view.target.set(-23.5, 221.2, 14.2); }"); await pg.wait_for_timeout(300)
        await pg.keyboard.down('w')
        okw = False
        for _ in range(60):
            await pg.evaluate("() => window.__WT.debugStep(3, 1/30)")
            if await pg.evaluate("() => window.__WT.player.pos.x < -28.6"): okw = True; break
            await pg.wait_for_timeout(20)
        for _ in range(20): await pg.evaluate("() => window.__WT.debugStep(3, 1/30)")
        await pg.keyboard.up('w'); await pg.wait_for_timeout(150)
        pw = await pg.evaluate("() => ({x:+window.__WT.player.pos.x.toFixed(2), z:+window.__WT.player.pos.z.toFixed(2)})")
        chk('live-am56 찜질방 개구부 걸어 들어가 평상 앞(-28.73)에서 막힘', okw and abs(pw['x'] + 28.73) < 0.06, pw)

        # 앨범 성 상황버튼 + 결제 1탭
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(4.0, 16.4, 0); W.view.yaw = 0; W.view.target.set(4.0, 221.2, 16.4); }"); await pg.wait_for_timeout(700)
        okAlb = await wait_js(pg, "() => document.getElementById('ctx-album').classList.contains('show') && document.querySelector('#ctx-album .lbl').textContent === '홍동명 카드로 결제하기'", 6000)
        await pg.evaluate("() => window.__WT.albumPay.click()"); await pg.wait_for_timeout(400)
        s1 = await pg.evaluate("() => window.__WT.albumPay.state()")
        chk('live-am56 앨범 성 근처 [홍동명 카드] 버튼 · 1탭 → 한도 초과 말풍선 · [윤성모 카드] 전환', okAlb and s1['step'] == 1 and any(b['who'] == 'deer' and b['text'] == '삐빅- 한도 초과입니다.' for b in s1['bubbles']) and '윤성모' in (await pg.evaluate("() => document.querySelector('#ctx-album .lbl').textContent")), {'step': s1['step'], 'bub': s1['bubbles'][-1:]})
        await pg.evaluate("() => window.__WT.albumPay.reset(false, 'qa')")

        # am54 #4 NPC 충돌 + #5 코타츠 코코아
        await pg.evaluate("() => window.__WT.atticPoseToggle('cushion', 10)")
        okk = await wait_js(pg, "() => window.__WT.state.roomPose === 'cushion' && document.getElementById('ctx-cocoa').classList.contains('show')", 6000)
        chk('live-am54유지 #5 코타츠에 앉으면 코코아 버튼 표시', okk, await pg.evaluate("() => document.getElementById('ctx-cocoa').classList.contains('show')"))
        await pg.evaluate("() => window.__WT.atticPoseToggle()")
        await wait_js(pg, "() => !window.__WT.state.roomPose", 4000)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 4.4); window.__WT.yoonPut(-13.4, 4.2); const W = window.__WT; W.player.pos.set(-16.0, 220.04, 4.6); W.deer.root.position.copy(W.player.pos); }")
        okn = await wait_js(pg, "() => window.__WT.npcCollideState().hong.d >= 1.02", 6000)
        chk('live-am54유지 #4 NPC(홍동명) 겹침 자동 분리', okn, await pg.evaluate("() => window.__WT.npcCollideState().hong"))

        el = await pg.evaluate("() => window.__errLog || []")
        print('ERRLOC', json.dumps(el, ensure_ascii=False)[:800], flush=True)
        chk('live pageerror=0', len(errs) == 0, errs[:3])
        chk('live console error=0', len(cerrs) == 0, cerrs[:3])
        chk('live http4xx/5xx=0', len(bad) == 0, bad[:3])
        print('GL', await pg.evaluate("() => (window.__WT.glState ? window.__WT.glState() : null)"), flush=True)
        print('ERRORS', len(errs), 'CERRS', len(cerrs), 'BAD', len(bad), 'WARNS', len(WARNS), WARNS[:3], flush=True)
        await br.close()
    fails = [r for r in RES if not r[1]]
    print('\nLIVE SUMMARY total=%d pass=%d fail=%d' % (len(RES), len(RES) - len(fails), len(fails)), flush=True)
    sys.exit(1 if fails else 0)


asyncio.run(main())

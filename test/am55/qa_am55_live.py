import os, sys, json, asyncio, time, base64, math
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
from PIL import Image

URL = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261229am55'
DL = '/workspace/downloads/'
TMP = '/workspace/tmp_am55/'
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
  const attic = w.atticRoom;
  attic.updateMatrixWorld(true);
  let jjimMeshes = 0, zoneObjs = 0, plAlcove = 0, closedWall = null, southPlaned = 0;
  const zNames = [];
  attic.traverse((o) => {
    if (o.userData && (o.userData.jjimMatIdx != null || o.userData.jjimTray || o.userData.jjimTowel)) jjimMeshes++;
    if ((o.name || '').toLowerCase().indexOf('jjim') === 0) jjimMeshes++;
    if (o.isMesh) {
      const wz = o.matrixWorld.elements[14];
      if (wz > 20.35) { zoneObjs++; if (zNames.length < 6) zNames.push((o.name || (o.parent && o.parent.name) || '?') + '@' + wz.toFixed(2)); }
      if (o.geometry && o.geometry.type === 'PlaneGeometry' && o.geometry.parameters && Math.abs(o.geometry.parameters.width - 52) < 0.01 && Math.abs(o.geometry.parameters.height - 12) < 0.01 && Math.abs(o.position.z - 20) < 0.01) southPlaned++;
    }
    if (o.isPointLight && o.position.z > 20.5 && o.position.z < 32 && o.position.x > -25 && o.position.x < -11) plAlcove++;
    if (o.name === 'atticSouthWallClosed') closedWall = { w: o.geometry.parameters.width, h: o.geometry.parameters.height, x: o.position.x, y: o.position.y, z: o.position.z, ry: +o.rotation.y.toFixed(3) };
  });
  const southCollider = w.atticColliders.find((c) => c.type === 'box' && c.x === 0 && Math.abs(c.z - 20) < 1e-6 && c.hw === 26 && c.hd === 0.5) || null;
  const zoneColliders = w.atticColliders.filter((c) => c.z > 20.5).length;
  return { flag: window.__JJIM_ENABLED, jjim: W.jjimState(),
    jjimMeshes, zoneObjs, zNames, plAlcove, closedWall, southPlaned,
    southCollider: !!southCollider, zoneColliders,
    worldJjim: !!w.atticJjim, jjimRoom: w.atticJjimRoom || null,
    jjimLamps: !!w.atticJjimLamps, jjimMats: !!w.atticJjimMats, jjimTray: !!w.atticJjimTray, jjimTowel: !!w.atticJjimTowel,
    desks: W.attDesks().map((d) => [d.x, d.z]),
    btn: document.getElementById('btn-stealth') && document.getElementById('btn-stealth').textContent,
    rec: !!document.getElementById('btn-recfilm'), track: typeof window.__trackClick,
    light: w.atticLightState ? w.atticLightState() : null,
    atticSize: w.atticSize,
    res: (performance.getEntriesByType('resource') || []).map((e) => e.name.split('/').pop()).filter((n) => n.indexOf('main.js') === 0 || n.indexOf('world.js') === 0) };
}"""


async def main():
    T0[0] = time.time()
    async with async_playwright() as p:
        br = await p.chromium.launch(args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        cdp = await ctx.new_cdp_session(pg)
        await cdp.send('Log.enable')
        await cdp.send('Runtime.enable')
        errs, cerrs, bad = [], [], []
        cdp.on('Runtime.exceptionThrown', lambda e: cerrs.append('EXC:' + json.dumps(e.get('exceptionDetails', {}), ensure_ascii=False)[:400]))
        cdp.on('Log.entryAdded', lambda ev: (cerrs.append('CDP:' + json.dumps({k: ev.get('entry', {}).get(k) for k in ('level', 'text', 'url', 'lineNumber', 'source')}, ensure_ascii=False)[:300]) if ev.get('entry', {}).get('level') == 'error' else WARNS.append(ev.get('entry', {}).get('text', '')[:160])))
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.type + ':' + m.text[:300]) if m.type in ('error',) else None)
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
        chk('live-main.js?v=20261229am55 로드', any('v=' + VER in s for s in scr), scr)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(400)

        # ---- am55: 찜질방 OFF 데이터·벽·콜라이더·am53 불변식
        inv = await pg.evaluate(INV_JS)
        jj = inv['jjim']
        chk('live-am55 world.js?v=20261229am55 로드 (main import 캐시버스트)', any('world.js?v=' + VER in r for r in inv['res']), inv['res'])
        chk('live-am55 JJIM_ENABLED=false 플래그', inv['flag'] is False and jj.get('enabled') is False, {'flag': inv['flag'], 'enabled': jj.get('enabled')})
        chk('live-am55 찜질방 데이터 전부 없음 (room null·mats 0·tray/towel null·lamps 없음)', jj.get('room') is None and len(jj.get('mats') or []) == 0 and jj.get('trayPos') is None and jj.get('towelPos') is None and not inv['worldJjim'] and not inv['jjimLamps'] and not inv['jjimTray'] and not inv['jjimTowel'], {'room': jj.get('room'), 'mats': len(jj.get('mats') or []), 'worldJjim': inv['worldJjim']})
        chk('live-am55 찜질방 메쉬·확장부 오브젝트 0 (간판/평상/매트/벤치/트레이/수건·z>20.35)', inv['jjimMeshes'] == 0 and inv['zoneObjs'] == 0, {'jjimMeshes': inv['jjimMeshes'], 'zoneObjs': inv['zoneObjs'], 'zNames': inv['zNames']})
        cw = inv['closedWall']
        chk('live-am55 닫힌 남쪽 벽 1장 (52×12·z=20·rotY=π) · 전체 폭 충돌박스(x0 hw26 z20 hd0.5) · 확장부 콜라이더 0', bool(cw) and cw['w'] == 52 and cw['h'] == 12 and abs(cw['z'] - 20) < 1e-6 and abs(cw['ry'] - math.pi) < 0.01 and inv['southPlaned'] == 1 and inv['southCollider'] and inv['zoneColliders'] == 0, {'wall': cw, 'southCollider': inv['southCollider'], 'zoneColliders': inv['zoneColliders']})
        chk('live-am53 불변식 (책상 3개 z=4.9 · 찜질방 PointLight 0 · 관리자모드·녹화 · 고정조명 · zMax=20)', [round(d[1], 2) for d in inv['desks']] == [4.9, 4.9, 4.9] and inv['plAlcove'] == 0 and '관리자 모드' in (inv['btn'] or '') and inv['rec'] and inv['light'].get('lightsOn') is False and inv['atticSize'].get('zMax') == 20, {'desks': inv['desks'], 'plAlcove': inv['plAlcove'], 'btn': inv['btn']})

        # ---- am54 #3 응원봉 (유지)
        await pg.evaluate("() => window.__party.enterConcertHall()"); await pg.wait_for_timeout(900)
        l1 = await pg.evaluate("() => window.__WT.lightstickState()")
        await pg.evaluate("() => window.__party.leaveConcertHall()"); await pg.wait_for_timeout(800)
        l2 = await pg.evaluate("() => window.__WT.lightstickState()")
        chk('live-am54유지 #3 콘서트장 퇴장 시 응원봉 자동 해제', l1.get('on') and (not l2.get('on')) and (not l2.get('deerVis')), {'hall': l1.get('on'), 'after': l2.get('on')})

        # ---- am54 #2 1층 아늑화 + 해먹 (유지)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
        cozy = await pg.evaluate("() => window.__WT.cabinCozyState()")
        chk('live-am54유지 #2 1층 아늑화 4종 (해먹·좌식·벽난로FX·꼬마전구)', bool(cozy.get('hammock')) and bool(cozy.get('cozy')) and cozy.get('hearthFx') and bool(cozy.get('fairy')) and cozy['fairy']['count'] > 50, {'fairy': cozy.get('fairy')})
        await pg.evaluate("() => { const W = window.__WT; W.player.pos.set(-21.6, 120.04, -9.8); W.deer.root.position.copy(W.player.pos); }")
        okh = await wait_js(pg, "() => { const b = document.getElementById('ctx-pose'); return b.classList.contains('show') && b.querySelector('.lbl').textContent.indexOf('해먹') >= 0; }")
        await pg.evaluate("() => document.getElementById('ctx-pose').click()")
        okp = await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock'")
        chk('live-am54유지 #2 1층 해먹 눕기 포즈', okh and okp, await pg.evaluate("() => window.__WT.state.roomPose"))
        await pg.evaluate("() => document.getElementById('ctx-pose').click()")
        await wait_js(pg, "() => !window.__WT.state.roomPose", 4000)

        # ---- 다락방: am55 OFF 동작 (경계·상황버튼·상호작용) + 확인샷
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
        # 옛 찜질방 자리(z=22)로 시드 후 한 발 움직이면 사무실 안(z<=19.4)으로 복귀
        await pg.evaluate("() => { try { window.__WT.renderer.setSize(320, 200, false); } catch (e) {} }")
        await pg.evaluate("() => window.__WT.atticSeed(-18.3, 22.0, 0)")
        await pg.keyboard.down('w')
        ok_back = await wait_js(pg, "() => window.__WT.player.pos.z < 19.4", 20000)
        await pg.keyboard.up('w')
        await pg.wait_for_timeout(300)
        p1 = await pg.evaluate("() => ({ x: +window.__WT.player.pos.x.toFixed(2), z: +window.__WT.player.pos.z.toFixed(2), attic: !!window.__WT.state.inAttic })")
        chk('live-am55 옛 찜질방 자리(-18.3, 22.0)에서 움직이면 사무실 안 z<=19.4 로 복귀', ok_back and p1['attic'] and p1['z'] <= 19.4, p1)
        # 개구부 자리 남쪽 벽 막힘 (키보드 걷기)
        rows = []
        for sx in (-18.3, -23.3, -13.0):
            await pg.evaluate("([x, z]) => { const W = window.__WT; W.atticSeed(x, z, 0); }", [sx, 18.9])
            await pg.keyboard.down('s')
            okw = await wait_js(pg, "() => window.__WT.player.pos.z >= 19.05", 25000)
            await pg.wait_for_timeout(2500)
            await pg.keyboard.up('s')
            await pg.wait_for_timeout(200)
            st = await pg.evaluate("() => ({ x: +window.__WT.player.pos.x.toFixed(2), z: +window.__WT.player.pos.z.toFixed(2) })")
            rows.append((sx, okw, st['z']))
        chk('live-am55 개구부 자리 3곳 모두 남쪽 벽에 막힘 (19.0<=z<=19.35)', all(r[1] and 19.0 <= r[2] <= 19.35 for r in rows), rows)
        # 상황버튼·상호작용 차단
        await pg.evaluate("() => window.__WT.atticSeed(-22.6, 19.0, 0)"); await pg.wait_for_timeout(500)
        c1 = await pg.evaluate("() => { const g = (id) => { const e = document.getElementById(id); const r = e.getBoundingClientRect(); return { show: e.classList.contains('show'), disp: getComputedStyle(e).display, w: Math.round(r.width) }; }; return { tw: g('ctx-jjim-towel'), sn: g('ctx-jjim-snack') }; }")
        await pg.evaluate("() => window.__WT.atticSeed(-14.5, 19.0, 0)"); await pg.wait_for_timeout(500)
        c2 = await pg.evaluate("() => { const g = (id) => { const e = document.getElementById(id); const r = e.getBoundingClientRect(); return { show: e.classList.contains('show'), disp: getComputedStyle(e).display, w: Math.round(r.width) }; }; return { tw: g('ctx-jjim-towel'), sn: g('ctx-jjim-snack') }; }")
        chk('live-am55 #ctx-jjim-towel·#ctx-jjim-snack 미표시(수건 자리·트레이 자리)', (not c1['tw']['show']) and (not c1['sn']['show']) and (not c2['tw']['show']) and (not c2['sn']['show']), {'towelSpot': c1, 'traySpot': c2})
        r = await pg.evaluate("""() => { const W = window.__WT;
            const tw = W.jjimTowel(true), eg = W.jjimEgg(), po = W.atticPoseToggle('jjimmat', 0);
            document.getElementById('ctx-jjim-towel').click(); document.getElementById('ctx-jjim-snack').click();
            const s = W.jjimState();
            return { tw, eg, po, towelOn: s.towelOn, towelCount: s.towelCount, eatCount: s.eatCount, towelMesh: s.towelMesh, pose: W.state.roomPose || null }; }""")
        chk('live-am55 수건·계란·매트눕기·버튼클릭 전부 차단(false·카운트0·포즈없음)', (r['tw'] is False) and (r['eg'] is False) and (r['po'] is False) and (not r['towelOn']) and r['towelCount'] == 0 and r['eatCount'] == 0 and (not r['towelMesh']) and r['pose'] is None, r)

        # ---- 확인샷: 사무실 남쪽 벽 닫힘 (am54 입구 확인샷과 같은 앵글) → downloads/am55_jjim_off.png
        await pg.evaluate("() => window.dispatchEvent(new Event('resize'))"); await pg.wait_for_timeout(400)
        await pg.evaluate("() => { try { window.__WT.hongPut(3, 6); window.__WT.yoonPut(4.5, 8); } catch (e) {} }")
        await pg.evaluate("() => window.__WT.atticSeed(-18.3, 10.0, 0)"); await pg.wait_for_timeout(900)
        OY = 220
        ok1 = await shot(pg, TMP + 'jjim_off_wide.png', {'tx': -18.3, 'ty': OY + 2.0, 'tz': 20.0, **{k: v for k, v in cam(-18.3, OY + 2.0, 20.0, -18.3, OY + 3.6, 6.6).items() if k not in ('tx', 'ty', 'tz')}, 'hideDeer': True}, fov=62)
        ok2 = await shot(pg, TMP + 'jjim_off_close.png', {'tx': -18.3, 'ty': OY + 2.0, 'tz': 20.0, **{k: v for k, v in cam(-18.3, OY + 2.0, 20.0, -18.3, OY + 2.3, 12.5).items() if k not in ('tx', 'ty', 'tz')}, 'hideDeer': True}, fov=70)
        if ok1 and ok2:
            ims = [Image.open(TMP + 'jjim_off_wide.png').convert('RGB'), Image.open(TMP + 'jjim_off_close.png').convert('RGB')]
            pad = 14; w = sum(i.width for i in ims) + pad * 3; h = max(i.height for i in ims) + pad * 2
            canvas = Image.new('RGB', (w, h), (22, 24, 34)); x = pad
            for im in ims:
                canvas.paste(im, (x, pad)); x += im.width + pad
            canvas.save(DL + 'am55_jjim_off.png'); print('saved', DL + 'am55_jjim_off.png', flush=True)
        chk('live-am55 확인샷 downloads/am55_jjim_off.png 저장', ok1 and ok2 and os.path.exists(DL + 'am55_jjim_off.png'), os.path.getsize(DL + 'am55_jjim_off.png') if os.path.exists(DL + 'am55_jjim_off.png') else None)

        # ---- am54 #5 코타츠 코코아 + #4 NPC 충돌 (유지)
        await pg.evaluate("() => window.__WT.atticPoseToggle('cushion', 10)")
        okk = await wait_js(pg, "() => window.__WT.state.roomPose === 'cushion' && document.getElementById('ctx-cocoa').classList.contains('show')")
        chk('live-am54유지 #5 코타츠에 앉으면 코코아 버튼 표시', okk, await pg.evaluate("() => document.getElementById('ctx-cocoa').classList.contains('show')"))
        await pg.evaluate("() => window.__WT.atticPoseToggle()")
        await wait_js(pg, "() => !window.__WT.state.roomPose", 4000)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 4.4); window.__WT.yoonPut(-13.4, 4.2); const W = window.__WT; W.player.pos.set(-16.0, 220.04, 4.6); W.deer.root.position.copy(W.player.pos); }")
        okn = await wait_js(pg, "() => window.__WT.npcCollideState().hong.d >= 1.02", 6000)
        ns = await pg.evaluate("() => window.__WT.npcCollideState()")
        chk('live-am54유지 #4 NPC(홍동명) 겹침 자동 분리', okn, ns.get('hong'))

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


asyncio.run(main())

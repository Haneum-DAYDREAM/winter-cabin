import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am55')
from am55_util import *

OWNER = 'omxdw1bhwqkcvsr26'
RES = []


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info) if info != '' else ''), flush=True)


def cam(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / dist), 'dist': dist}


async def shot(pg, path, a, fov=None):
    for _ in range(3):
        await canvas_shot(pg, path, a, fov=fov)
        try:
            im = Image.open(path).convert('L')
            if sum(im.resize((32, 20)).getdata()) / 640 > 8:
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(400)
    print('SHOT_DARK', path, flush=True)
    return False


async def wait_js(pg, js, timeout=8000):
    try:
        await pg.wait_for_function(js, timeout=timeout, polling=120)
        return True
    except Exception:
        return False


async def pstate(pg):
    return await pg.evaluate("() => { const W = window.__WT; return { x: +W.player.pos.x.toFixed(2), y: +W.player.pos.y.toFixed(2), z: +W.player.pos.z.toFixed(2), pose: W.state.roomPose || null, attic: !!W.state.inAttic, cab: !!W.state.inCabin }; }")


async def seed(pg, x, z):
    await pg.evaluate("""([x, z]) => { const W = window.__WT; W.atticSeed(x, z, 0); W.view.yaw = 0; W.view.pitch = 0.30; W.view.dist = 12.2; W.view.target.set(x, 220 + 1.2, z); }""", [x, z])
    await pg.wait_for_timeout(150)


async def small_on(pg):
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(320, 200, false); } catch (e) {} }")


async def small_off(pg):
    await pg.evaluate("() => window.dispatchEvent(new Event('resize'))")
    await pg.wait_for_timeout(400)


async def hold_walk(pg, key, ms):
    await pg.keyboard.down(key)
    await pg.wait_for_timeout(ms)
    await pg.keyboard.up(key)
    await pg.wait_for_timeout(200)


async def walk_until(pg, key, js, timeout=25000):
    await pg.keyboard.down(key)
    ok = await wait_js(pg, js, timeout)
    await pg.keyboard.up(key)
    await pg.wait_for_timeout(250)
    return ok


async def enter_attic(pg):
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1500)


async def glstate(pg):
    try:
        return await pg.evaluate("() => (window.__WT.glState ? window.__WT.glState() : null)")
    except Exception:
        return None


def errchecks(tag, errs, cerrs, bad):
    chk('errors[%s] pageerror=0' % tag, len(errs) == 0, errs[:3])
    chk('errors[%s] console=0' % tag, len(cerrs) == 0, cerrs[:3])
    chk('errors[%s] http4xx/5xx=0' % tag, len(bad) == 0, bad[:3])


# ---------------------------------------------------------------- Part A: 플래그 OFF 데이터 + am53 불변식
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
    atticSize: w.atticSize };
}"""


async def part_off_data(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 1280, 'height': 800})
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.wait_for_timeout(400)
    inv = await pg.evaluate(INV_JS)
    jj = inv['jjim']
    chk('am55-flag JJIM_ENABLED=false (window.__JJIM_ENABLED·jjimState.enabled)', inv['flag'] is False and jj.get('enabled') is False, {'flag': inv['flag'], 'enabled': jj.get('enabled')})
    chk('am55-off 찜질방 데이터 전부 없음 (room null·mats 0·tray/towel null)', jj.get('room') is None and len(jj.get('mats') or []) == 0 and jj.get('trayPos') is None and jj.get('towelPos') is None and not inv['worldJjim'] and not inv['jjimLamps'] and not inv['jjimMats'] and not inv['jjimTray'] and not inv['jjimTowel'], {'room': jj.get('room'), 'mats': len(jj.get('mats') or []), 'worldJjim': inv['worldJjim'], 'lamps': inv['jjimLamps']})
    chk('am55-off 찜질방 메쉬·확장부 오브젝트 0 (jjimMat/간판/평상/벤치/트레이/수건·z>20.35)', inv['jjimMeshes'] == 0 and inv['zoneObjs'] == 0, {'jjimMeshes': inv['jjimMeshes'], 'zoneObjs': inv['zoneObjs'], 'zNames': inv['zNames']})
    cw = inv['closedWall']
    chk('am55-wall 닫힌 남쪽 벽 1장 (52×12 · z=20 · rotY=π)', bool(cw) and cw['w'] == 52 and cw['h'] == 12 and abs(cw['z'] - 20) < 1e-6 and abs(cw['x']) < 1e-6 and abs(cw['ry'] - math.pi) < 0.01 and inv['southPlaned'] == 1, cw)
    chk('am55-wall 남쪽 벽 전체 폭 충돌 박스 (x0 hw26 z20 hd0.5) · 확장부 콜라이더 0', inv['southCollider'] and inv['zoneColliders'] == 0, {'south': inv['southCollider'], 'zone': inv['zoneColliders']})
    chk('am53-invariants 책상 3개 z=4.9 정렬 · 찜질방 PointLight 0', [round(d[1], 2) for d in inv['desks']] == [4.9, 4.9, 4.9] and [round(d[0], 1) for d in inv['desks']] == [10.2, 14.6, 18.8] and inv['plAlcove'] == 0, inv['desks'])
    chk('am53-invariants 관리자모드·녹화버튼·trackClick', '관리자 모드' in (inv['btn'] or '') and inv['rec'] and inv['track'] == 'function', (inv['btn'], inv['rec'], inv['track']))
    chk('am53-invariants 2층 고정조명 상태 유지', inv['light'] and inv['light'].get('lightsOn') is False, {k: inv['light'].get(k) for k in ('officeLight', 'ambAttic', 'officeEastLight', 'exposure')} if inv['light'] else None)
    chk('am53-invariants atticSize zMax=20 유지', inv['atticSize'] and inv['atticSize'].get('zMax') == 20 and inv['atticSize'].get('zMin') == -26, inv['atticSize'])
    errchecks('off_data', errs, cerrs, bad)
    print('GL(off_data)', await glstate(pg), flush=True)
    await ctx.close(); await br.close()


# ---------------------------------------------------------------- Part B: 걷기 경계·상황버튼·상호작용 차단
async def part_off_behave(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 1280, 'height': 800})
    await enter_attic(pg)
    await small_on(pg)
    # 1) 옛 찜질방 자리(z=22) 안에 있으면 한 발만 움직여도 바로 사무실 안(z<=19.4)으로 되돌아옴 (경계는 이동 프레임에 적용)
    await seed(pg, -18.3, 22.0)
    ok_back = await walk_until(pg, 'w', "() => window.__WT.player.pos.z < 19.4", 20000)
    p1 = await pstate(pg)
    chk('am55-walk 옛 찜질방 자리(-18.3,22.0)에서 움직이면 사무실 안 z<=19.4 로 복귀', ok_back and p1['attic'] and p1['z'] <= 19.4, p1)
    # 2) 실제 키보드 걷기: 개구부가 있던 세 x 위치 모두 남쪽 벽에서 막힘 (예전 개구부 자리로 못 들어감)
    rows = []
    for sx in (-18.3, -23.3, -13.0):
        await seed(pg, sx, 18.9)
        okw = await walk_until(pg, 's', "() => window.__WT.player.pos.z >= 19.05", 25000)
        await hold_walk(pg, 's', 2500)
        st = await pstate(pg)
        rows.append((sx, okw, st['z'], st['x']))
    chk('am55-walk 개구부 자리 3곳 모두 남쪽 벽에 막힘 (19.0<=z<=19.35)', all(r[1] and 19.0 <= r[2] <= 19.35 for r in rows), rows)
    # 3) 상황 버튼 미표시 (예전 수건 바구니·트레이 앞 최근접 위치)
    await seed(pg, -22.6, 19.0)
    await pg.wait_for_timeout(500)
    c1 = await pg.evaluate("() => { const a = document.getElementById('ctx-jjim-towel'), b = document.getElementById('ctx-jjim-snack'); const g = (e) => { const r = e.getBoundingClientRect(); return { show: e.classList.contains('show'), disp: getComputedStyle(e).display, w: Math.round(r.width), h: Math.round(r.height) }; }; return { tw: g(a), sn: g(b) }; }")
    await seed(pg, -14.5, 19.0)
    await pg.wait_for_timeout(500)
    c2 = await pg.evaluate("() => { const a = document.getElementById('ctx-jjim-towel'), b = document.getElementById('ctx-jjim-snack'); const g = (e) => { const r = e.getBoundingClientRect(); return { show: e.classList.contains('show'), disp: getComputedStyle(e).display, w: Math.round(r.width), h: Math.round(r.height) }; }; return { tw: g(a), sn: g(b) }; }")
    chk('am55-ctx 양머리 수건·계란 상황버튼 미표시(수건 앞)', (not c1['tw']['show']) and (not c1['sn']['show']), c1)
    chk('am55-ctx 양머리 수건·계란 상황버튼 미표시(트레이 앞)', (not c2['tw']['show']) and (not c2['sn']['show']), c2)
    # 4) 상호작용 함수 직접 호출 + 버튼 강제 클릭 모두 무효
    r = await pg.evaluate("""() => { const W = window.__WT;
        const tw = W.jjimTowel(true), eg = W.jjimEgg(), po = W.atticPoseToggle('jjimmat', 0);
        const st0 = W.jjimState();
        document.getElementById('ctx-jjim-towel').click(); document.getElementById('ctx-jjim-snack').click();
        const st1 = W.jjimState();
        return { tw, eg, po, towelOn: st1.towelOn, towelCount: st1.towelCount, eatCount: st1.eatCount, towelMesh: st1.towelMesh, pose: st1.roomPose, pose2: W.state.roomPose || null, bubbles: st1.bubbles }; }""")
    chk('am55-act 수건·계란·매트눕기 전부 차단(반환 false · 카운트 0 · 포즈 없음)', (r['tw'] is False) and (r['eg'] is False) and (r['po'] is False) and (not r['towelOn']) and r['towelCount'] == 0 and r['eatCount'] == 0 and (not r['towelMesh']) and r['pose'] is None and r['pose2'] is None, r)
    # 5) 확인샷 — 사무실에서 남쪽 벽(옛 개구부 자리)이 닫혀 있는 모습 (am54 찜질방 입구 확인샷과 같은 앵글 · NPC는 잠시 멀리)
    await small_off(pg)
    await pg.evaluate("() => { try { window.__WT.hongPut(3, 6); window.__WT.yoonPut(4.5, 8); } catch (e) {} }")
    await seed(pg, -18.3, 10.0)
    await pg.wait_for_timeout(900)
    OY = 220
    await shot(pg, TMP + 'jjim_off_wide.png', {'tx': -18.3, 'ty': OY + 2.0, 'tz': 20.0, **{k: v for k, v in cam(-18.3, OY + 2.0, 20.0, -18.3, OY + 3.6, 6.6).items() if k not in ('tx', 'ty', 'tz')}, 'hideDeer': True}, fov=62)
    await shot(pg, TMP + 'jjim_off_close.png', {'tx': -18.3, 'ty': OY + 2.0, 'tz': 20.0, **{k: v for k, v in cam(-18.3, OY + 2.0, 20.0, -18.3, OY + 2.3, 12.5).items() if k not in ('tx', 'ty', 'tz')}, 'hideDeer': True}, fov=70)
    hcat([TMP + 'jjim_off_wide.png', TMP + 'jjim_off_close.png'], DL + 'am55_jjim_off.png')

    # 6) 원격 jjim 이벤트도 무시
    await pg.evaluate("() => { const W = window.__WT; W.relayInject('pos', { id: 'qaPeerA', nick: '밤비QA', x: -18.3, y: 220.04, z: 10.0, yaw: 0, act: 'idle', inCabin: true, attic: true }); }")
    okp = await wait_js(pg, "() => !!window.__WT.others.get('qaPeerA')", 6000)
    await pg.evaluate("() => window.__WT.relayInject('jjim_towel', { by: 'qaPeerA', on: true })")
    await pg.evaluate("() => window.__WT.relayInject('jjim_eat', { by: 'qaPeerA', kind: 'egg', text: '톡톡— 맥반석 계란 까먹는 중!' })")
    await pg.wait_for_timeout(600)
    rt = await pg.evaluate("() => { const a = window.__WT.others.get('qaPeerA'); return { peer: !!a, hat: !!(a && a.deer && a.deer._jjimTowel && a.deer._jjimTowel.visible), on: !!(a && a._jjimTowelOn), bubbles: window.__WT.jjimState().bubbles }; }")
    chk('am55-remote 원격 jjim_towel·jjim_eat 이벤트 무시 (수건·말풍선 없음)', okp and rt['peer'] and (not rt['hat']) and (not rt['on']) and not any('톡톡' in b for b in rt['bubbles']), rt)
    errchecks('off_behave', errs, cerrs, bad)
    print('GL(off_behave)', await glstate(pg), flush=True)
    await ctx.close(); await br.close()


# ---------------------------------------------------------------- Part C: am54 나머지 4건 회귀 (아늑화·응원봉·NPC충돌·코타츠 코코아)
async def part_am54_keep(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 1280, 'height': 800})
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.wait_for_timeout(300)
    # 응원봉 자동 해제 (#3)
    l0 = await pg.evaluate("() => window.__WT.lightstickState()")
    await pg.evaluate("() => window.__party.enterConcertHall()"); await pg.wait_for_timeout(900)
    l1 = await pg.evaluate("() => window.__WT.lightstickState()")
    await pg.evaluate("() => window.__party.leaveConcertHall()"); await pg.wait_for_timeout(800)
    l2 = await pg.evaluate("() => window.__WT.lightstickState()")
    chk('am54-keep #3 콘서트장 퇴장 시 응원봉 자동 해제', l1.get('on') and (not l2.get('on')) and (not l2.get('deerVis')), {'boot': l0.get('on'), 'hall': l1.get('on'), 'after': l2.get('on')})
    # 1층 아늑화 (#2)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
    cz = await pg.evaluate("() => window.__WT.cabinCozyState()")
    chk('am54-keep #2 1층 아늑화 4종 데이터 (해먹·좌식·벽난로FX·꼬마전구)', bool(cz.get('hammock')) and bool(cz.get('cozy')) and cz.get('hearthFx') and bool(cz.get('fairy')) and cz['fairy']['count'] > 50, {'ham': bool(cz.get('hammock')), 'fairy': cz.get('fairy')})
    await pg.evaluate("() => { const W = window.__WT; W.player.pos.set(-21.6, 120.04, -9.8); W.deer.root.position.copy(W.player.pos); }")
    okh = await wait_js(pg, "() => { const b = document.getElementById('ctx-pose'); return b.classList.contains('show') && b.querySelector('.lbl').textContent.indexOf('해먹') >= 0; }")
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    okp = await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock'")
    chk('am54-keep #2 1층 해먹 눕기 포즈', okh and okp, await pg.evaluate("() => window.__WT.state.roomPose"))
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await wait_js(pg, "() => !window.__WT.state.roomPose", 4000)
    # 다락방: 코타츠 코코아 (#5) + NPC 충돌 (#4)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
    await pg.evaluate("() => window.__WT.atticPoseToggle('cushion', 10)")
    okk = await wait_js(pg, "() => window.__WT.state.roomPose === 'cushion' && document.getElementById('ctx-cocoa').classList.contains('show')")
    chk('am54-keep #5 코타츠에 앉으면 코코아 버튼 표시', okk, await pg.evaluate("() => document.getElementById('ctx-cocoa').classList.contains('show')"))
    await pg.evaluate("() => window.__WT.atticPoseToggle()")
    await wait_js(pg, "() => !window.__WT.state.roomPose", 4000)
    await pg.evaluate("() => { window.__WT.hongPut(-16.4, 4.4); window.__WT.yoonPut(-13.4, 4.2); const W = window.__WT; W.player.pos.set(-16.0, 220.04, 4.6); W.deer.root.position.copy(W.player.pos); }")
    okn = await wait_js(pg, "() => window.__WT.npcCollideState().hong.d >= 1.02", 6000)
    ns = await pg.evaluate("() => window.__WT.npcCollideState()")
    chk('am54-keep #4 NPC(홍동명) 겹침 자동 분리', okn, ns.get('hong'))
    errchecks('am54_keep', errs, cerrs, bad)
    print('GL(am54_keep)', await glstate(pg), flush=True)
    await ctx.close(); await br.close()


PART_MAP = {'off_data': part_off_data, 'off_behave': part_off_behave, 'am54_keep': part_am54_keep}


async def main():
    serve()
    parts = sys.argv[1].split(',') if len(sys.argv) > 1 else list(PART_MAP.keys())
    async with async_playwright() as p:
        for name in parts:
            print('=== PART', name, flush=True)
            await PART_MAP[name](p)
    fails = [r for r in RES if not r[1]]
    print('\nLOCAL SUMMARY total=%d pass=%d fail=%d' % (len(RES), len(RES) - len(fails), len(fails)), flush=True)
    for f in fails:
        print('  FAILED:', f[0], str(f[2])[:300], flush=True)


asyncio.run(main())

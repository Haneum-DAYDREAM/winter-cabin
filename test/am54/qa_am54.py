import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am54')
from am54_util import *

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
    try:
        diag = await pg.evaluate("""() => { const W = window.__WT; const w = W.world; return { pose: W.state.roomPose, inCab: W.state.inCabin, inAttic: W.state.inAttic, exp: +W.renderer.toneMappingExposure.toFixed(2), cw: W.renderer.domElement.width, ctxLost: W.renderer.getContext().isContextLost ? W.renderer.getContext().isContextLost() : null, gl: W.glState ? W.glState() : null }; }""")
        print('  DIAG', diag, flush=True)
    except Exception as e:
        print('  DIAG_ERR', e, flush=True)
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


# ---------------------------------------------------------------- Part A: 불변식 + #3 응원봉
async def part_light(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 1280, 'height': 800})
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.wait_for_timeout(400)
    inv = await pg.evaluate("""() => { const W = window.__WT; const w = W.world;
        let plAlcove = 0, plAll = 0; w.atticRoom.traverse((o) => { if (o.isPointLight) { plAll++; if (o.position.z > 20.5 && o.position.z < 32 && o.position.x > -25 && o.position.x < -11) plAlcove++; } });
        return { desks: W.attDesks().map((d) => [d.x, d.z]), plAlcove, plAll, btn: document.getElementById('btn-stealth') && document.getElementById('btn-stealth').textContent,
          rec: !!document.getElementById('btn-recfilm'), track: typeof window.__trackClick, light: w.atticLightState ? w.atticLightState() : null }; }""")
    chk('am53-invariants 책상 3개 z=4.9 정렬', [round(d[1], 2) for d in inv['desks']] == [4.9, 4.9, 4.9] and [round(d[0], 1) for d in inv['desks']] == [10.2, 14.6, 18.8], inv['desks'])
    chk('am53-invariants 찜질방 코너 PointLight 0개', inv['plAlcove'] == 0, {'alcove': inv['plAlcove'], 'atticAll': inv['plAll']})
    chk('am53-invariants 관리자모드·녹화버튼·trackClick', '관리자 모드' in (inv['btn'] or '') and inv['rec'] and inv['track'] == 'function', (inv['btn'], inv['rec'], inv['track']))
    chk('am53-invariants 2층 고정조명 상태 유지', inv['light'] and inv['light'].get('lightsOn') is False, {k: inv['light'].get(k) for k in ('officeLight', 'ambAttic', 'officeEastLight', 'exposure')})

    l0 = await pg.evaluate("() => window.__WT.lightstickState()")
    chk('light-boot 팬콘 모드로 응원봉 들고 있음', l0['on'] and l0['deerVis'] and l0['btnShow'], l0)
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(900)
    l1 = await pg.evaluate("() => window.__WT.lightstickState()")
    chk('light-hall 콘서트장 안 응원봉 유지', l1['inHall'] and l1['on'] and l1['deerVis'], l1)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(700)
    l2 = await pg.evaluate("() => window.__WT.lightstickState()")
    chk('light-exit 퇴장 즉시 응원봉 해제', (not l2['inHall']) and (not l2['on']) and (not l2['deerVis']) and (not l2['btnShow']), l2)
    chk('light-exit 퇴장 즉시 pos 강제 재방송', l2['posForce'] >= l1['posForce'] + 1, (l1['posForce'], l2['posForce']))
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(800)
    l3 = await pg.evaluate("() => window.__WT.lightstickState()")
    chk('light-reenter 재입장 시 응원봉 복구', l3['on'] and l3['deerVis'] and l3['btnShow'], l3)
    await pg.evaluate("() => window.__WT.teleport(0, 0)")
    okw = await wait_js(pg, "() => !window.__WT.lightstickState().inHall && !window.__WT.lightstickState().on", 15000)
    l4 = await pg.evaluate("() => window.__WT.lightstickState()")
    chk('light-walkout 걸어서 퇴장해도 자동 해제', okw and (not l4['inHall']) and (not l4['on']) and (not l4['deerVis']), l4)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(1500)
    l5 = await pg.evaluate("() => window.__WT.lightstickState()")
    chk('light-cabin 오두막 안 응원봉 없음', (not l5['on']) and (not l5['deerVis']), l5)
    # 갈아입어도(스타일 교체) 오두막 안에서 응원봉이 다시 보이지 않는다 — applyMyStyle 경유 트리거
    await pg.evaluate("""() => { try { const W = window.__WT; if (typeof W.styleApply === 'function') W.styleApply(); } catch (e) {} }""")
    await pg.wait_for_timeout(500)
    l6 = await pg.evaluate("() => window.__WT.lightstickState()")
    chk('light-cabin 오두막 안에서 응원봉 잔존 없음', (not l6['deerVis']), l6)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1500)
    l7 = await pg.evaluate("() => window.__WT.lightstickState()")
    chk('light-attic 다락방 안에서도 응원봉 없음', (not l7['on']) and (not l7['deerVis']), l7)
    errchecks('light', errs, cerrs, bad)
    print('GL(light)', await glstate(pg), flush=True)
    await ctx.close(); await br.close()


# ---------------------------------------------------------------- Part B: #2 1층 아늑화
async def part_cozy(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 1280, 'height': 800})
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(1500)
    cozy = await pg.evaluate("() => window.__WT.cabinCozyState()")
    chk('cozy-구성 해먹·좌식·벽난로FX·꼬마전구', bool(cozy['hammock']) and bool(cozy['cozy']) and cozy['hearthFx'] and bool(cozy['fairy']) and cozy['fairy']['count'] > 50, cozy)
    chk('cozy-am53 조명 유지(amb ffc98c·78)', cozy['ambient'] and cozy['ambient']['hex'] == 'ffc98c', cozy['ambient'])
    await pg.evaluate("""() => { const W = window.__WT; W.player.pos.set(-21.6, 120.04, -9.8); W.deer.root.position.copy(W.player.pos); }""")
    okc = await wait_js(pg, "() => { const b = document.getElementById('ctx-pose'); return b.classList.contains('show') && b.querySelector('.lbl').textContent.indexOf('해먹') >= 0; }", 8000)
    ctxp = await pg.evaluate("() => { const b = document.getElementById('ctx-pose'); return { show: b.classList.contains('show'), lbl: b.querySelector('.lbl').textContent }; }")
    chk('cozy-hammock 해먹 근처 ctxPose=해먹에 눕기', okc, ctxp)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock'", 6000)
    await pg.wait_for_timeout(500)
    hs = await pg.evaluate("""() => { const W = window.__WT; return { pose: W.state.roomPose, pos: [+W.player.pos.x.toFixed(2), +W.player.pos.y.toFixed(2), +W.player.pos.z.toFixed(2)], rotX: +W.deer.root.rotation.x.toFixed(2), clicks: Object.assign({}, window.__clicks) }; }""")
    chk('cozy-hammock 눕기 포즈 진입', hs['pose'] == 'chammock' and abs(hs['pos'][1] - 121.81) < 0.05 and hs['rotX'] < -1.2 and hs['clicks'].get('cabin_hammock', 0) >= 1, hs)
    await shot(pg, TMP + 'cab_ham_lie.png', cam(-23.9, 121.7, -9.8, -16.4, 123.6, -5.2), fov=56)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    okst = await wait_js(pg, "() => !window.__WT.state.roomPose && window.__WT.player.pos.y < 120.2", 6000)
    hs2 = await pstate(pg)
    chk('cozy-hammock 일어나기', okst and hs2['pose'] is None and abs(hs2['y'] - 120.04) < 0.05, hs2)
    # 3D 탭으로 해먹 눕기
    await pg.evaluate("""() => { const W = window.__WT; W.player.pos.set(-21.2, 120.04, -9.8); W.deer.root.position.copy(W.player.pos); W.view.yaw = 0.98; W.view.pitch = 0.15; W.view.dist = 8.4; W.view.target.set(-23.9, 121.7, -9.8); }""")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.__WT.tapAt(window.innerWidth * 0.5, window.innerHeight * 0.45)")
    ok_tap = await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock'", 5000)
    if ok_tap:
        await pg.evaluate("() => document.getElementById('ctx-pose').click()")
        await wait_js(pg, "() => !window.__WT.state.roomPose", 4000)
    chk('cozy-hammock 해먹 3D 탭으로도 눕기', ok_tap, await pstate(pg))
    # 1층 확인샷 4종
    oy = 120
    await pg.evaluate("() => { const W = window.__WT; W.player.pos.set(-21.6, 120.04, -9.8); W.deer.root.position.copy(W.player.pos); }")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { try { window.__WT.cabinHammockPose(); } catch (e) {} }")
    okhm2 = await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock' && window.__WT.deer.root.rotation.x < -1.2", 8000)
    await pg.wait_for_timeout(400)
    await shot(pg, TMP + 'cab_cozy_seat.png', cam(13.6, oy + 0.8, 12.0, 19.8, oy + 4.4, 18.6), fov=58)
    await shot(pg, TMP + 'cab_hammock.png', cam(-23.9, 121.7, -9.8, -16.4, 123.4, -5.2), fov=56)
    await shot(pg, TMP + 'cab_hearth.png', cam(-0.6, oy + 1.2, -17.6, 5.2, oy + 2.0, -13.2), fov=58)
    await shot(pg, TMP + 'cab_wide.png', cam(2, oy + 2.2, -4.0, 6.0, oy + 5.2, 19.0), fov=66)
    chk('cozy-hammock 사진용 눕기 포즈 재진입', okhm2, await pstate(pg))
    hcat2([TMP + 'cab_cozy_seat.png', TMP + 'cab_hammock.png', TMP + 'cab_hearth.png', TMP + 'cab_wide.png'], DL + 'am54_cabin_cozy4.png')
    errchecks('cozy', errs, cerrs, bad)
    print('GL(cozy)', await glstate(pg), flush=True)
    await ctx.close(); await br.close()


# ---------------------------------------------------------------- Part C: #1 걷기·충돌 경계
async def part_jjim_walk(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 960, 'height': 600})
    await enter_attic(pg)
    jj = await pg.evaluate("() => window.__WT.jjimState()")
    chk('jjim-구성 방·매트4·양머리수건·계란트레이', jj['room'] and len(jj['mats']) == 4 and jj['trayPos'] and jj['towelPos'] and jj['towelMesh'] is False, {'room': jj['room'], 'mats': [(m['x'], m['z']) for m in jj['mats']], 'tray': jj['trayPos'], 'towel': jj['towelPos'], 'colliders': jj['colliders']})
    await small_on(pg)
    await seed(pg, -18.3, 18.4)
    ok1 = await walk_until(pg, 's', "() => window.__WT.player.pos.z > 21.5", 30000)
    p1 = await pstate(pg)
    chk('jjim-walk 개구부로 걸어 들어가 찜질방 안 도착', ok1 and p1['z'] > 21.5 and abs(p1['x'] + 18.3) < 0.6, p1)
    await hold_walk(pg, 's', 7000)
    p1b = await pstate(pg)
    chk('jjim-walk 평상 콜라이더에 막힘(관통 안 함)', 23.0 <= p1b['z'] <= 23.6, p1b)
    await seed(pg, -23.25, 22.0)
    ok2 = await walk_until(pg, 's', "() => window.__WT.player.pos.z > 27.6", 30000)
    p2 = await pstate(pg)
    chk('jjim-walk 좌측 통로로 뒤쪽까지 걸어감', ok2 and p2['z'] > 27.6, p2)
    await hold_walk(pg, 's', 7000)
    p2b = await pstate(pg)
    chk('jjim-walk 뒤쪽 벤치/뒤벽에 막힘', 27.6 <= p2b['z'] <= 30.36, p2b)
    await seed(pg, -8.0, 18.4)
    await hold_walk(pg, 's', 7000)
    p3 = await pstate(pg)
    chk('jjim-wall 개구부 밖 남쪽 벽 막힘', 18.9 < p3['z'] <= 19.35, p3)
    await seed(pg, -18.3, 22.0)
    ok4 = await walk_until(pg, 'w', "() => window.__WT.player.pos.z < 19.4", 30000)
    p4 = await pstate(pg)
    chk('jjim-walk 안→사무실 걸어 나가기', ok4, p4)
    await seed(pg, -23.0, 24.5)
    await hold_walk(pg, 'a', 6000)
    p5 = await pstate(pg)
    chk('jjim-wall 확장부 왼벽 막힘', -23.99 <= p5['x'] < -23.3, p5)
    await seed(pg, -13.2, 24.5)
    await hold_walk(pg, 'd', 6000)
    p6 = await pstate(pg)
    chk('jjim-wall 확장부 오른벽 막힘', -13.2 < p6['x'] <= -12.6 and abs(p6['z'] - 24.5) < 0.4, p6)
    errchecks('jjim_walk', errs, cerrs, bad)
    print('GL(jjim_walk)', await glstate(pg), flush=True)
    await ctx.close(); await br.close()


# ---------------------------------------------------------------- Part D: #1 눕기·수건·계란 + 확인샷
async def part_jjim_act(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 1280, 'height': 800})
    await enter_attic(pg)
    await seed(pg, -19.3, 27.95)
    okm = await wait_js(pg, "() => { const b = document.getElementById('ctx-pose'); return b.classList.contains('show') && b.querySelector('.lbl').textContent.indexOf('편백 매트') >= 0; }", 8000)
    ctxp2 = await pg.evaluate("() => { const b = document.getElementById('ctx-pose'); return { show: b.classList.contains('show'), lbl: b.querySelector('.lbl').textContent }; }")
    chk('jjim-mat 매트 근처 ctxPose=편백 매트에 눕기', okm, ctxp2)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    oklie = await wait_js(pg, "() => window.__WT.state.roomPose === 'jjimmat' && window.__WT.deer.root.rotation.x < -1.3", 8000)
    await pg.wait_for_timeout(500)   # ctx-pose 자체 디바운스(550ms) 회피
    jm1 = await pg.evaluate("""() => { const W = window.__WT; return { pose: W.state.roomPose, idx: W.state._jjimMatIdx, pos: [+W.player.pos.x.toFixed(2), +W.player.pos.y.toFixed(2), +W.player.pos.z.toFixed(2)], rotX: +W.deer.root.rotation.x.toFixed(2), view: [+W.view.yaw.toFixed(2), +W.view.pitch.toFixed(2), +W.view.dist.toFixed(1)], clicks: Object.assign({}, window.__clicks) }; }""")
    chk('jjim-mat 매트 눕기 포즈', oklie and jm1['pose'] == 'jjimmat' and jm1['idx'] == 1 and abs(jm1['pos'][1] - 220.61) < 0.05 and jm1['rotX'] < -1.35 and jm1['clicks'].get('jjim_mat', 0) >= 1, jm1)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")   # 일어나기
    okst1 = await wait_js(pg, "() => !window.__WT.state.roomPose", 6000)
    chk('jjim-mat 매트에서 일어나기', okst1, await pstate(pg))

    await seed(pg, -22.1, 22.3)
    okctx = await wait_js(pg, "() => document.getElementById('ctx-jjim-towel').classList.contains('show')", 8000)
    ctxs = await pg.evaluate("() => { const t = document.getElementById('ctx-jjim-towel'), s = document.getElementById('ctx-jjim-snack'); return { tw: t.classList.contains('show'), twLbl: t.querySelector('.lbl').textContent, sn: s.classList.contains('show') }; }")
    chk('jjim-ctx 양머리 수건 상황버튼 표시', okctx and '수건' in ctxs['twLbl'] and not ctxs['sn'], ctxs)
    await pg.evaluate("() => document.getElementById('ctx-jjim-towel').click()")
    await wait_js(pg, "() => window.__WT.jjimState().towelMesh === true", 6000)
    tw1 = await pg.evaluate("() => { const W = window.__WT; const j = W.jjimState(); const b = document.getElementById('ctx-jjim-towel'); return { on: j.towelOn, mesh: j.towelMesh, lbl: b.querySelector('.lbl').textContent, bubble: j.bubbles, clicks: Object.assign({}, window.__clicks), bc: (W._bcLog || []).slice(-4).map(x => x.ev) }; }")
    chk('jjim-towel 양머리 수건 착용', tw1['on'] and tw1['mesh'] and tw1['clicks'].get('jjim_towel', 0) >= 1 and 'jjim_towel' in tw1['bc'], tw1)
    chk('jjim-towel 착용 후 버튼 라벨=수건 벗기', '벗기' in tw1['lbl'], tw1['lbl'])
    await pg.evaluate("() => document.getElementById('ctx-jjim-towel').click()")
    await wait_js(pg, "() => window.__WT.jjimState().towelMesh === false", 6000)
    tw2 = await pg.evaluate("() => { const j = window.__WT.jjimState(); return { on: j.towelOn, mesh: j.towelMesh, clicks: Object.assign({}, window.__clicks), lbl: document.getElementById('ctx-jjim-towel').querySelector('.lbl').textContent }; }")
    chk('jjim-towel 양머리 수건 해제', (not tw2['on']) and (not tw2['mesh']) and tw2['clicks'].get('jjim_towel', 0) >= 2 and '쓰기' in tw2['lbl'], tw2)
    # 다시 착용 후 눕기 → 사진
    await pg.evaluate("() => document.getElementById('ctx-jjim-towel').click()")
    await wait_js(pg, "() => window.__WT.jjimState().towelMesh === true", 6000)
    await seed(pg, -19.3, 27.95)
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 1)")
    oklie2 = await wait_js(pg, "() => window.__WT.state.roomPose === 'jjimmat' && window.__WT.deer.root.rotation.x < -1.3", 8000)
    await pg.wait_for_timeout(500)
    await shot(pg, TMP + 'jjim_lie_towel.png', cam(-19.3, 220.75, 25.85, -15.7, 222.6, 30.2), fov=54)
    await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 1)")   # 일어나기
    okst2 = await wait_js(pg, "() => !window.__WT.state.roomPose", 6000)
    chk('jjim-mat 사진 후 일어나기', oklie2 and okst2, await pstate(pg))

    await seed(pg, -14.5, 28.0)
    oksn = await wait_js(pg, "() => document.getElementById('ctx-jjim-snack').classList.contains('show')", 8000)
    ctxs2 = await pg.evaluate("() => { const s = document.getElementById('ctx-jjim-snack'); return { sn: s.classList.contains('show'), lbl: s.querySelector('.lbl').textContent, emo: s.querySelector('.emo').textContent }; }")
    chk('jjim-ctx 계란/식혜 상황버튼 표시', oksn and '계란' in ctxs2['lbl'], ctxs2)
    await pg.evaluate("() => document.getElementById('ctx-jjim-snack').click()")
    await wait_js(pg, "() => window.__WT.jjimState().eatCount >= 1", 5000)
    eg1 = await pg.evaluate("() => { const W = window.__WT; const j = W.jjimState(); return { mode: j.eatMode, count: j.eatCount, bubbles: j.bubbles, clicks: Object.assign({}, window.__clicks), lbl: document.getElementById('ctx-jjim-snack').querySelector('.lbl').textContent, bc: (W._bcLog || []).slice(-3).map(x => x.ev) }; }")
    chk('jjim-egg 계란 까기 멘트', eg1['count'] >= 1 and any('톡톡' in b for b in eg1['bubbles']) and eg1['clicks'].get('jjim_egg', 0) >= 1 and 'jjim_eat' in eg1['bc'], eg1)
    await wait_js(pg, "() => document.getElementById('ctx-jjim-snack').querySelector('.lbl').textContent.indexOf('식혜') >= 0", 5000)
    await pg.evaluate("() => document.getElementById('ctx-jjim-snack').click()")
    await wait_js(pg, "() => window.__WT.jjimState().eatCount >= 2", 5000)
    oklbl = await wait_js(pg, "() => document.getElementById('ctx-jjim-snack').querySelector('.lbl').textContent.indexOf('계란') >= 0", 5000)
    eg2 = await pg.evaluate("() => { const W = window.__WT; const j = W.jjimState(); return { mode: j.eatMode, count: j.eatCount, bubbles: j.bubbles, clicks: Object.assign({}, window.__clicks), lbl: document.getElementById('ctx-jjim-snack').querySelector('.lbl').textContent }; }")
    chk('jjim-sikhye 식혜 마시기 멘트', eg2['count'] >= 2 and any('식혜' in b for b in eg2['bubbles']) and eg2['clicks'].get('jjim_egg', 0) >= 2 and oklbl, eg2)
    await shot(pg, TMP + 'jjim_snack_raw.png', cam(-14.9, 220.6, 29.2, -16.6, 222.4, 25.6), fov=56)

    # 2층 확인샷 3종
    OY = 220
    await seed(pg, -18.3, 20.2)
    await pg.wait_for_timeout(1500)
    await shot(pg, TMP + 'jj_entrance.png', cam(-18.3, OY + 2.0, 23.0, -18.3, OY + 3.6, 6.6), fov=62)
    await shot(pg, TMP + 'jj_inside.png', cam(-18.3, OY + 0.9, 25.8, -13.2, OY + 3.0, 20.7), fov=60)
    await shot(pg, TMP + 'jj_back.png', cam(-17.4, OY + 0.9, 29.4, -18.3, OY + 2.6, 22.4), fov=60)
    errchecks('jjim_act', errs, cerrs, bad)
    print('GL(jjim_act)', await glstate(pg), flush=True)
    await ctx.close(); await br.close()


# ---------------------------------------------------------------- Part E: #4 NPC 충돌 + 트리거 유지
async def part_npc(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 1280, 'height': 800})
    await enter_attic(pg)
    await small_on(pg)
    await pg.evaluate("() => { window.__WT.hongPut(-16.4, 4.4); window.__WT.yoonPut(-13.4, 4.2); }")
    await seed(pg, -16.4, 7.6)
    await pg.wait_for_timeout(400)
    okh = await walk_until(pg, 'w', "() => window.__WT.player.pos.z < 5.6", 25000)
    await hold_walk(pg, 'w', 3500)
    h1 = await pg.evaluate("() => window.__WT.npcCollideState()")
    pz1 = await pstate(pg)
    chk('npc-hong 홍동명 대표에게 걸어가도 겹치지·통과 안 함', okh and h1['hong']['d'] >= 1.02 and pz1['z'] > 4.4 + 1.0, {'after': h1['hong'], 'player': pz1})
    await pg.evaluate("() => { const W = window.__WT; W.player.pos.set(-16.0, 220.04, 4.6); W.deer.root.position.copy(W.player.pos); }")
    okd = await wait_js(pg, "() => window.__WT.npcCollideState().hong.d >= 1.02", 6000)
    h2 = await pg.evaluate("() => window.__WT.npcCollideState()")
    chk('npc-hong 겹쳐 선 경우 자동 분리(≥1.04)', okd and h2['hong']['d'] >= 1.02, h2['hong'])
    await seed(pg, -13.4, 7.4)
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__WT.yoonPut(-13.4, 4.2)")
    oky = await walk_until(pg, 'w', "() => window.__WT.player.pos.z < 5.45", 25000)
    await hold_walk(pg, 'w', 3500)
    y1 = await pg.evaluate("() => window.__WT.npcCollideState()")
    chk('npc-yoon 윤성모 이사에게 걸어가도 겹치지·통과 안 함', oky and y1['yoon']['d'] >= 1.02, y1['yoon'])
    await pg.evaluate("() => { const W = window.__WT; W.player.pos.set(-13.8, 220.04, 4.5); W.deer.root.position.copy(W.player.pos); }")
    okdy = await wait_js(pg, "() => window.__WT.npcCollideState().yoon.d >= 1.02", 6000)
    y2 = await pg.evaluate("() => window.__WT.npcCollideState()")
    chk('npc-yoon 겹쳐 선 경우 자동 분리(≥1.04)', okdy and y2['yoon']['d'] >= 1.02, y2['yoon'])
    await small_off(pg)

    # 기존 상호작용 트리거 유지 (충돌 경계 1.04m에서)
    await pg.evaluate("() => { window.__WT.hongPut(-16.4, 4.4); window.__WT.yoonPut(-13.4, 4.2); }")
    await pg.evaluate("() => { const W = window.__WT; W.player.pos.set(-13.4, 220.04, 5.24); W.deer.root.position.copy(W.player.pos); }")
    await pg.wait_for_timeout(800)
    ctxs3 = await pg.evaluate("() => ['ctx-hong', 'ctx-rps', 'ctx-punch'].map(id => { const b = document.getElementById(id); return { id, show: b ? b.classList.contains('show') : null }; })")
    chk('npc-trigger 충돌 경계에서 ctx-홍/ctx-rps/ctx-punch 노출', all(x['show'] for x in ctxs3), ctxs3)
    pk0 = await pg.evaluate("() => window.__WT.hongState()")
    await pg.evaluate("() => document.getElementById('ctx-punch').click()")
    okpk = await wait_js(pg, "() => (window.__clicks.punch_hong || 0) + (window.__clicks.punch_yoon || 0) >= 1", 6000)
    await pg.wait_for_timeout(600)
    pk1 = await pg.evaluate("() => { const h = window.__WT.hongState(); return { state: h.state, bubbles: h.bubbles, say: h.say, clicks: Object.assign({}, window.__clicks) }; }")
    chk('npc-trigger 펀치(hongPunch) 충돌 경계에서 발동', okpk and (pk1['clicks'].get('punch_hong', 0) + pk1['clicks'].get('punch_yoon', 0) >= 1) and (bool(pk1['bubbles']) or bool(pk1['say']) or pk1['state'] != pk0['state']), {'before': pk0['state'], 'after': pk1})
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { const b = document.getElementById('ctx-rps'); if (b) b.click(); }")
    okrps = await wait_js(pg, "() => window.__WT.rpsState().open && window.__WT.rpsState().armed", 5000)
    rps = await pg.evaluate("() => { const s = window.__WT.rpsState(); return { open: s.open, armed: s.armed, inlineShown: s.inlineShown }; }")
    chk('npc-trigger 가위바위보 충돌 경계에서 열림', okrps, rps)
    await pg.evaluate("() => { try { window.__WT.rpsClose(); } catch (e) {} }")
    await pg.wait_for_timeout(400)

    await pg.evaluate("() => { window.__WT.hongPut(-16.4, 4.4); window.__WT.yoonPut(-13.4, 4.2); const W = window.__WT; W.player.pos.set(-14.9, 220.04, 4.36); W.deer.root.position.copy(W.player.pos); W.state.roomPose = null; }")
    okc1 = await wait_js(pg, "() => window.__WT.npcCollideState().hong.d >= 1.02 && window.__WT.npcCollideState().yoon.d >= 1.02", 6000)
    await pg.wait_for_timeout(600)
    await shot(pg, TMP + 'npc_col_raw.png', cam(-14.9, 221.35, 4.4, -14.9, 223.0, 10.8), fov=52)
    await pg.evaluate("() => { const W = window.__WT; W.player.pos.set(-15.4, 220.04, 5.5); W.deer.root.position.copy(W.player.pos); }")
    await wait_js(pg, "() => window.__WT.npcCollideState().hong.d >= 1.02 && window.__WT.npcCollideState().yoon.d >= 1.02", 6000)
    np2 = await pg.evaluate("() => window.__WT.npcCollideState()")
    await shot(pg, TMP + 'npc_col_raw2.png', cam(-15.0, 221.4, 4.9, -11.2, 223.6, 9.6), fov=54)
    chk('npc-shot 두 NPC와 1.04m 이상 유지', okc1 and np2['hong']['d'] >= 1.02 and np2['yoon']['d'] >= 1.02, {'hongD': np2['hong']['d'], 'yoonD': np2['yoon']['d']})
    errchecks('npc', errs, cerrs, bad)
    print('GL(npc)', await glstate(pg), flush=True)
    await ctx.close(); await br.close()


# ---------------------------------------------------------------- Part G: #5 코타츠 코코아 버튼
async def part_kotatsu(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 960, 'height': 600})
    await enter_attic(pg)
    seats = await pg.evaluate("() => (window.__WT.world.atticKotatsu && window.__WT.world.atticKotatsu.seats) || []")
    geo = await pg.evaluate("() => { const c = window.__WT.world.atticCocoa, k = window.__WT.world.atticKotatsu; return { cocoa: c ? [+c.pos.x.toFixed(2), +c.pos.z.toFixed(2)] : null, kotatsu: k ? [+k.pos.x.toFixed(2), +k.pos.z.toFixed(2)] : null }; }")
    allshow = True; dists = []
    for ix in seats:
        await pg.evaluate("(i) => window.__WT.atticPoseToggle('cushion', i)", ix)
        ok = await wait_js(pg, "() => window.__WT.state.roomPose === 'cushion' && document.getElementById('ctx-cocoa').classList.contains('show')", 6000)
        d = await pg.evaluate("() => { const c = window.__WT.world.atticCocoa; const p = window.__WT.player.pos; return c ? +Math.hypot(p.x - c.pos.x, p.z - c.pos.z).toFixed(2) : null; }")
        dists.append([ix, ok, d])
        if not ok: allshow = False
        await pg.evaluate("() => window.__WT.atticPoseToggle()")
        hid = await wait_js(pg, "() => !window.__WT.state.roomPose", 4000)
        if not hid: allshow = False
    chk('kotatsu-cocoa 코타츠 6자리 모두 앉으면 코코아 버튼 표시', allshow and len(seats) == 6, {'seats': dists, 'geo': geo})
    # 코타츠 자리에서 코코아 마시기 클릭 → 동작
    await pg.evaluate("(i) => window.__WT.atticPoseToggle('cushion', i)", seats[0])
    okp = await wait_js(pg, "() => document.getElementById('ctx-cocoa').classList.contains('show')", 5000)
    await pg.evaluate("() => document.getElementById('ctx-cocoa').click()")
    okd = await wait_js(pg, "() => (window.__clicks.cocoa || 0) >= 1", 5000)
    ck = await pg.evaluate("() => ({ clicks: window.__clicks.cocoa || 0, pose: window.__WT.state.roomPose })")
    chk('kotatsu-cocoa 코타츠 자리에서 누른 버튼이 코코아 마시기 실행', okp and okd, ck)
    await pg.evaluate("() => window.__WT.atticPoseToggle()")
    await wait_js(pg, "() => !window.__WT.state.roomPose", 4000)
    await pg.evaluate("() => { window.__WT.atticSeed(8, 8, 0); }")
    hid2 = await wait_js(pg, "() => !document.getElementById('ctx-cocoa').classList.contains('show')", 6000)
    chk('kotatsu-cocoa 일어나 멀어지면 버튼 사라짐', hid2)
    errchecks('kotatsu', errs, cerrs, bad)
    print('GL(kotatsu)', await glstate(pg), flush=True)
    await ctx.close(); await br.close()


# ---------------------------------------------------------------- Part F: 원격 동기화
async def part_remote(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 1280, 'height': 800})
    await enter_attic(pg)
    await seed(pg, -19.3, 27.95)
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 0)")
    await wait_js(pg, "() => window.__WT.state.roomPose === 'jjimmat'", 5000)
    await pg.wait_for_timeout(400)
    await shot(pg, TMP + 'jjim_lie_raw2.png', cam(-21.3, 220.75, 25.85, -17.7, 222.6, 30.2), fov=54)

    await pg.evaluate("""() => { const W = window.__WT; W.relayInject('pos', { id: 'qaPeerA', nick: '밤비QA', x: -21.3, y: 220.04, z: 22.6, yaw: 0, act: 'idle', inCabin: true, attic: true }); }""")
    okp = await wait_js(pg, "() => !!window.__WT.others.get('qaPeerA')", 6000)
    pa = await pg.evaluate("""() => { const a = window.__WT.others.get('qaPeerA'); return a ? { exists: true, lightstickOn: a.lightstickOn, seat: a.seat, inAttic: a.inAttic, x: +a.root.position.x.toFixed(1) } : { exists: false }; }""")
    chk('remote-peer 상대 아바타 생성(찜질방)', okp and pa['exists'] and pa['lightstickOn'] is False, pa)
    await pg.evaluate("() => window.__WT.relayInject('jjim_towel', { by: 'qaPeerA', on: true })")
    okt1 = await wait_js(pg, "() => { const a = window.__WT.others.get('qaPeerA'); return !!(a.deer._jjimTowel && a.deer._jjimTowel.visible); }", 5000)
    rt1 = await pg.evaluate("() => { const a = window.__WT.others.get('qaPeerA'); return { hat: !!(a.deer._jjimTowel && a.deer._jjimTowel.visible), on: !!a._jjimTowelOn }; }")
    chk('remote-towel 상대 양머리 수건 착용 동기화', okt1 and rt1['hat'] and rt1['on'], rt1)
    await pg.evaluate("() => window.__WT.relayInject('jjim_towel', { by: 'qaPeerA', on: false })")
    okt2 = await wait_js(pg, "() => { const a = window.__WT.others.get('qaPeerA'); return !(a.deer._jjimTowel && a.deer._jjimTowel.visible); }", 5000)
    chk('remote-towel 상대 양머리 수건 해제 동기화', okt2, await pg.evaluate("() => { const a = window.__WT.others.get('qaPeerA'); return !!(a.deer._jjimTowel && a.deer._jjimTowel.visible); }"))
    await pg.evaluate("() => window.__WT.relayInject('jjim_eat', { by: 'qaPeerA', kind: 'egg', text: '톡톡— 맥반석 계란 까먹는 중!' })")
    oke = await wait_js(pg, "() => window.__WT.jjimState().bubbles.some(b => b.indexOf('톡톡') >= 0)", 5000)
    re1 = await pg.evaluate("() => window.__WT.jjimState().bubbles")
    chk('remote-eat 상대 계란 말풍선 동기화', oke and any('톡톡' in b for b in re1), re1)
    await pg.evaluate("() => window.__WT.relayInject('pos', { id: 'qaPeerA', nick: '밤비QA', x: -21.3, y: 220.61, z: 25.88, yaw: 0, act: 'idle', inCabin: true, attic: true, seat: 'jjimmat:0' })")
    okm0 = await wait_js(pg, "() => { const a = window.__WT.others.get('qaPeerA'); return a && a.seat === 'jjimmat:0' && a.root.rotation.x < -1.3; }", 6000)
    seat0 = await pg.evaluate("() => { const W = window.__WT; const a = W.others.get('qaPeerA'); return { takenNick: String(W.atticSeatTakenBy('jjimmat', 0) || ''), seat: a.seat, rotX: +a.root.rotation.x.toFixed(2), inAttic: a.inAttic }; }")
    chk('remote-mat 상대 매트 점유·눈 자세 동기화', okm0 and seat0['takenNick'] == '밤비QA' and seat0['seat'] == 'jjimmat:0' and seat0['rotX'] < -1.3, seat0)
    await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 0)")   # 내가 매트0에 누워있음 → 일어나기
    await wait_js(pg, "() => !window.__WT.state.roomPose", 5000)
    await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 0)")   # 다시 눕기 시도 → 상대가 점유
    await wait_js(pg, "() => { const t = (document.getElementById('toast') || {}).textContent || ''; return t.indexOf('누가') >= 0 || t.indexOf('쉬고') >= 0; }", 4000)
    occ = await pg.evaluate("() => { const W = window.__WT; return { pose: W.state.roomPose || null, toast: (document.getElementById('toast') || {}).textContent || '' }; }")
    chk('remote-mat 상대가 누운 매트엔 눕기 거부', occ['pose'] is None and ('누가' in occ['toast'] or '쉬고' in occ['toast']), occ)

    await pg.evaluate("() => window.__WT.relayInject('pos', { id: 'qaPeerB', nick: '밤비QB', x: 4, y: 0.04, z: 6, yaw: 0, act: 'idle', stick: 1 })")
    okb1 = await wait_js(pg, "() => { const a = window.__WT.others.get('qaPeerB'); return a && a.deer.lightstick && a.deer.lightstick.visible; }", 6000)
    rb1 = await pg.evaluate("() => { const a = window.__WT.others.get('qaPeerB'); return { on: a.lightstickOn, vis: !!(a.deer.lightstick && a.deer.lightstick.visible) }; }")
    chk('remote-stick 상대 응원봉 들고 있음(pos.stick=1) 동기화', okb1 and rb1['on'] is True and rb1['vis'] is True, rb1)
    await pg.evaluate("() => window.__WT.relayInject('pos', { id: 'qaPeerB', nick: '밤비QB', x: 4, y: 0.04, z: 6, yaw: 0, act: 'idle' })")
    okb2 = await wait_js(pg, "() => { const a = window.__WT.others.get('qaPeerB'); return a && !(a.deer.lightstick && a.deer.lightstick.visible); }", 6000)
    rb2 = await pg.evaluate("() => { const a = window.__WT.others.get('qaPeerB'); return { on: a.lightstickOn, vis: !!(a.deer.lightstick && a.deer.lightstick.visible) }; }")
    chk('remote-stick 상대가 내려놓으면 즉시 숨김', okb2 and rb2['on'] is False and rb2['vis'] is False, rb2)
    errchecks('remote', errs, cerrs, bad)
    print('GL(remote)', await glstate(pg), flush=True)
    await ctx.close(); await br.close()


def hcat2(paths, out, pad=14, bg=(22, 24, 34)):
    ims = [Image.open(p).convert('RGB') for p in paths]
    w = max(i.width for i in ims); h = max(i.height for i in ims)
    cols = 2; rows = (len(ims) + 1) // 2
    canvas = Image.new('RGB', (w * cols + pad * (cols + 1), h * rows + pad * (rows + 1)), bg)
    for idx, im in enumerate(ims):
        r, c = divmod(idx, cols)
        canvas.paste(im, (pad + c * (w + pad), pad + r * (h + pad)))
    canvas.save(out); print('composed', out, flush=True)


PART_MAP = {'light': part_light, 'cozy': part_cozy, 'jjim_walk': part_jjim_walk, 'jjim_act': part_jjim_act, 'npc': part_npc, 'kotatsu': part_kotatsu, 'remote': part_remote}


async def main():
    serve()
    parts = sys.argv[1].split(',') if len(sys.argv) > 1 else list(PART_MAP.keys())
    if 'compose' in parts:
        hcat2([TMP + 'jj_entrance.png', TMP + 'jj_inside.png', TMP + 'jjim_lie_towel.png', TMP + 'jj_back.png'], DL + 'am54_jjimjilbang_corner.png')
        hcat([TMP + 'npc_col_raw.png', TMP + 'npc_col_raw2.png'], DL + 'am54_npc_collision.png')
        parts = [x for x in parts if x != 'compose']
    if parts:
        async with async_playwright() as p:
            for name in parts:
                print('=== PART', name, flush=True)
                await PART_MAP[name](p)
        fails = [r for r in RES if not r[1]]
        print('\nSUMMARY[%s] total=%d pass=%d fail=%d' % (','.join(parts), len(RES), len(RES) - len(fails), len(fails)), flush=True)
        for f in fails:
            print('  FAIL:', f[0], f[2], flush=True)
        with open(TMP + 'res_%s.txt' % ('_'.join(parts)), 'w') as fh:
            for r in RES:
                fh.write(('PASS ' if r[1] else 'FAIL ') + r[0] + ' | ' + str(r[2]) + '\n')


asyncio.run(main())

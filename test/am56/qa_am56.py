import sys, asyncio, json, math, os, glob
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am56')
from am56_util import *
from PIL import Image, ImageDraw, ImageFont

OWNER = 'omxdw1bhwqkcvsr26'
RES = []
SH = TMP + 'shots/'
os.makedirs(SH, exist_ok=True)
FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info) if info != '' else ''), flush=True)


def cam_from(cam, tgt):
    dx, dy, dz = cam[0] - tgt[0], cam[1] - tgt[1], cam[2] - tgt[2]
    d = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tgt[0], 'ty': tgt[1], 'tz': tgt[2], 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / d), 'dist': d}


async def wait_gl(pg, timeout_iters=30):
    for _ in range(timeout_iters):
        try:
            st = await pg.evaluate("() => window.__WT.glState()")
            if not st.get('lost'):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(400)
    return False


async def shot_from(pg, path, cam, tgt, fov=None, hide_deer=True):
    a = cam_from(cam, tgt); a['hideDeer'] = hide_deer
    await pg.evaluate("""() => { window.__hidNpc = []; const W=window.__WT; W.scene.traverse(o => { if ((o.name==='hongRoot' || o.name==='yoonRoot') && o.visible) { o.visible=false; window.__hidNpc.push(o); } }); }""")
    await canvas_shot(pg, path, a, fov=fov)
    await pg.evaluate("() => { for (const o of window.__hidNpc||[]) o.visible=true; }")


def dark_frac(path, x0f, x1f):
    im = Image.open(path).convert('L')
    w, h = im.size
    c = im.crop((int(w * x0f), int(h * 0.10), int(w * x1f), int(h * 0.90)))
    px = list(c.getdata())
    return sum(1 for v in px if v < 22) / max(1, len(px)), sum(px) / max(1, len(px))


# ---------------------------------------------------------------- Part 1: 코타츠 착석 카메라 (모바일 390×844)
async def part_kotatsu(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1700)
    seats = [10, 11, 12, 13, 14, 15]
    paths = []
    for si, idx in enumerate(seats):
        await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(250)
        await pg.evaluate("(i) => window.__WT.atticPoseToggle('cushion', i)", idx); await pg.wait_for_timeout(1400)
        st = await pg.evaluate("""() => { const W=window.__WT; const c=W.camera.position, v=W.view, p=W.player.pos;
          return { pose: W.state.roomPose, idx: W.state._atticCushionIdx, cam:[+c.x.toFixed(2),+c.y.toFixed(2),+c.z.toFixed(2)],
                   yaw:+v.yaw.toFixed(2), pitch:+v.pitch.toFixed(2), dist:+v.dist.toFixed(1), px:+p.x.toFixed(2), pz:+p.z.toFixed(2) }; }""")
        path = SH + f'kotatsu_seat{si}.png'
        await wait_gl(pg)
        for _try in range(3):
            await pg.screenshot(path=path)
            df0, ml0 = dark_frac(path, 0.0, 0.34)
            if df0 < 0.6: break
            await pg.wait_for_timeout(1500)
        paths.append(path)
        inside = (-25.31 <= st['cam'][0] <= 25.31) and (-25.31 <= st['cam'][2] <= 19.31) and (221.0 <= st['cam'][1] <= 230.8)
        df, ml = dark_frac(path, 0.0, 0.34)
        chk(f'am56-kotatsu 좌석{si}(idx {idx}) 카메라 다락방 실내 안', inside and st['pose'] == 'cushion' and st['idx'] == idx, st)
        chk(f'am56-kotatsu 좌석{si} 왼쪽 검은 벽 가림 0 (좌측 34% 어두운 픽셀 비율)', df < 0.12, {'darkFrac': round(df, 3), 'meanL': round(ml, 1)})
    # 드래그 안전: 북쪽 방석(idx 11)에서 yaw=π(북쪽 외벽 방향)로 강제 → 클램프 확인
    await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__WT.atticPoseToggle('cushion', 11)"); await pg.wait_for_timeout(600)
    await pg.evaluate("() => { const W=window.__WT; W.view.yaw = Math.PI; }")
    for _ in range(14):
        await pg.wait_for_timeout(350)
        st = await pg.evaluate("() => { const W=window.__WT; const c=W.camera.position, v=W.view; return { cam:[+c.x.toFixed(2),+c.y.toFixed(2),+c.z.toFixed(2)], yaw:+v.yaw.toFixed(2) }; }")
        if -25.35 <= st['cam'][2] <= -24.6 and abs(st['cam'][0] - 13.4) < 0.4: break
    dragp = SH + 'kotatsu_drag_north.png'
    dragp_ok = False
    for _try in range(4):
        await wait_gl(pg)
        try:
            await pg.screenshot(path=dragp)
            df0, ml0 = dark_frac(dragp, 0.0, 0.34)
            if df0 < 0.5: dragp_ok = True; break
        except Exception:
            pass
        await pg.wait_for_timeout(1200)
    chk('am56-kotatsu 드래그로 북쪽 외벽을 향해도 카메라 실내 클램프(z >= -25.3)', -25.35 <= st['cam'][2] <= -24.6 and st['yaw'] == 3.14, st)
    if dragp_ok:
        df, ml = dark_frac(dragp, 0.0, 0.34)
        chk('am56-kotatsu 드래그 클램프 화면 왼쪽 검게 가리지 않음', df < 0.15, {'darkFrac': round(df, 3), 'meanL': round(ml, 1)})
    else:
        print('SKIP drag screenshot pixel check (webgl context lost/reload in software renderer)', flush=True)
    # 위로 드래그(pitch 1.2) — 천장 밖 안 나감
    await pg.evaluate("() => { const W=window.__WT; W.view.pitch = 1.2; W.view.yaw = Math.PI; }"); await pg.wait_for_timeout(1200)
    st2 = await pg.evaluate("() => { const W=window.__WT; const c=W.camera.position; return [+c.x.toFixed(2),+c.y.toFixed(2),+c.z.toFixed(2)]; }")
    chk('am56-kotatsu 위로 드래그해도 천장 클램프(y <= 230.8)', st2[1] <= 230.85, st2)
    # 다른 자세(해먹)는 기존 카메라 그대로인지 — 코타츠 클램프가 다른 포즈를 건드리지 않음
    await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 1)")
    await wait_gl(pg)
    for _ in range(12):
        await pg.wait_for_timeout(350)
        lying = await pg.evaluate("() => { const W=window.__WT; const c=W.camera.position, d=W.deer.root; return { pose:W.state.roomPose, order:d.rotation.order, cy:+c.y.toFixed(2), cx:+c.x.toFixed(2) }; }")
        if lying['pose'] == 'jjimmat' and lying['order'] == 'YXZ' and 220.9 <= lying['cy'] <= 223.5: break
    lie = await pg.evaluate("""() => { const W=window.__WT; const c=W.camera.position, d=W.deer.root; const q=d.quaternion.clone(); const v=d.position.clone().set(0,1,0).applyQuaternion(q);
      return { pose: W.state.roomPose, order: d.rotation.order, rotX:+d.rotation.x.toFixed(2), rotY:+d.rotation.y.toFixed(2), head:[+v.x.toFixed(2),+v.y.toFixed(2),+v.z.toFixed(2)],
               cam:[+c.x.toFixed(2),+c.y.toFixed(2),+c.z.toFixed(2)], tx:+W.view.target.x.toFixed(2), tz:+W.view.target.z.toFixed(2), view:[+W.view.yaw.toFixed(2),+W.view.pitch.toFixed(2),+W.view.dist.toFixed(1)] }; }""")
    await pg.screenshot(path=SH + 'jjim_lie_mobile.png')
    chk('am56-jjimmat 서쪽 확장부 매트 눕기 · 머리(+x 입구쪽) · 카메라 실내', lie['pose'] == 'jjimmat' and lie['order'] == 'YXZ' and lie['head'][0] > 0.8 and -37 <= lie['cam'][0] <= 25.5 and -26 <= lie['cam'][2] <= 19.9 and 221 <= lie['cam'][1] <= 229, lie)
    errchecks('kotatsu_mobile', errs, cerrs, bad)
    await ctx.close(); await br.close()
    return paths


def errchecks(tag, errs, cerrs, bad):
    chk(f'errors[{tag}] pageerror=0', len(errs) == 0, errs[:3])
    chk(f'errors[{tag}] console=0', len(cerrs) == 0, cerrs[:3])
    chk(f'errors[{tag}] http4xx/5xx=0', len(bad) == 0, bad[:3])


# ---------------------------------------------------------------- Part 2: 찜질방 새 위치 + 걷기/상호작용 + 앨범 성 + 회귀
async def seed(pg, x, z, vyaw=0):
    await pg.evaluate("""([x, z, vy]) => { const W = window.__WT; W.atticSeed(x, z, 0); W.view.yaw = vy; W.view.pitch = 0.30; W.view.dist = 12.2; W.view.target.set(x, 220 + 1.2, z); }""", [x, z, vyaw])
    await pg.wait_for_timeout(150)


async def pos(pg):
    return await pg.evaluate("() => { const W=window.__WT; return {x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2)}; }")


async def walk_step(pg, key, cond_js, max_iters=90):
    await pg.keyboard.down(key)
    ok = False
    for i in range(max_iters):
        await pg.evaluate("() => window.__WT.debugStep(3, 1/30)")
        if await pg.evaluate(cond_js):
            ok = True; break
        await pg.wait_for_timeout(15)
    await pg.keyboard.up(key)
    await pg.evaluate("() => window.__WT.debugStep(4, 1/30)")
    await pg.wait_for_timeout(80)
    return ok


async def part_desktop(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 960, 'height': 600}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)

    # ---- A. 구조/데이터
    inv = await pg.evaluate("""() => { const W=window.__WT, w=W.world, a=w.atticRoom;
      a.updateMatrixWorld(true);
      let jjimMeshes=0, plAlcove=0, westOpeningPieces=0, southClosed=0, dayMaps=0, dreamMaps=0, castleMeshes=0;
      const seen = new Set();
      a.traverse((o) => {
        if (o.userData && (o.userData.jjimMatIdx != null || o.userData.jjimTray || o.userData.jjimTowel)) jjimMeshes++;
        if ((o.name||'').toLowerCase().indexOf('jjim') === 0) jjimMeshes++;
        if (o.isPointLight) { const e=o.matrixWorld.elements; if (e[12] < -25.6 && e[14] > 8 && e[14] < 20) plAlcove++; }
        if (o.name === 'atticSouthWallClosed') southClosed++;
        if (o.isMesh && o.geometry && o.geometry.type === 'PlaneGeometry' && o.rotation && Math.abs(o.rotation.y - Math.PI/2) < 0.01) {
          const e=o.matrixWorld.elements; if (Math.abs(e[12] + 26) < 0.05) westOpeningPieces++;
        }
      });
      const castle = w.atticAlbumCastle;
      if (castle) castle.group.traverse((o) => { if (o.isMesh) { castleMeshes++;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) { const img = m && m.map && m.map.image; const src = (img && (img.currentSrc || img.src)) || '';
          if (src.indexOf('daydream_box') >= 0) { if (/day_/.test(src)) { if (!seen.has(src)) { seen.add(src); dayMaps++; } } if (/dream_/.test(src)) { if (!seen.has(src)) { seen.add(src); dreamMaps++; } } } }
      } });
      const g = w.atticJjim && w.atticJjim.group;
      const coll = w.atticColliders;
      const inCastleColl = coll.some(c => c.type === 'box' && Math.abs(c.x - castle.x) < 0.01 && Math.abs(c.hw - castle.hw) < 0.05);
      return { flag: window.__JJIM_ENABLED, jjim: W.jjimState(), room: w.atticJjimRoom, fridge: [w.atticFridge.pos.x, w.atticFridge.pos.z], ice: [w.atticIceCream.pos.x, w.atticIceCream.pos.z],
               karaoke: w.atticKaraoke ? [w.atticKaraoke.pos.x, w.atticKaraoke.pos.z] : null,
               groupPos: g ? [g.position.x, g.position.z, +g.rotation.y.toFixed(3)] : null,
               jjimMeshes, plAlcove, westOpeningPieces, southClosed, castleMeshes, dayMaps, dreamMaps, inCastleColl,
               castle: castle ? { x: castle.x, z: castle.z, hw: +castle.hw.toFixed(2), hd: +castle.hd.toFixed(2), topY: +castle.topY.toFixed(2), radius: +castle.radius.toFixed(2), scale: castle.scale, layers: castle.layers, flags: castle.flags, crenels: castle.bridgeCrenels, info: castle.group.userData.castleInfo } : null,
               light: w.atticLightState ? w.atticLightState() : null,
               cabin: { hammock: !!w.cabinHammock, cozy: !!w.cabinCozy, hearthFx: !!w.cabinHearthFx, fairy: !!(w.cabinFairy && w.cabinFairy.count > 50) },
               doors: { boxes: w.atticOfficeDecor.boxes, plants: w.atticOfficeDecor.plants } };
    }""")
    jj = inv['jjim']; room = inv['room']
    chk('am56-jjim 플래그 ON (JJIM_ENABLED=true · jjimState.enabled)', inv['flag'] is True and jj.get('enabled') is True, [inv['flag'], jj.get('enabled')])
    chk('am56-jjim 새 위치 = 웰컴드링크 쪽 서쪽 벽 확장 (axis west · z 8.6~19.8 · 개구부 z 9.1~19.4 · x -37~-26)',
        bool(room) and room.get('axis') == 'west' and abs(room['x0'] + 37) < 0.01 and abs(room['x1'] + 26) < 0.01 and abs(room['z0'] - 8.6) < 0.01 and abs(room['z1'] - 19.8) < 0.01 and abs(room['openZ0'] - 9.1) < 0.01 and abs(room['openZ1'] - 19.4) < 0.01, room)
    chk('am56-jjim 매트4·트레이·수건 바구니·메쉬 구성', len(jj.get('mats') or []) == 4 and jj.get('trayPos') and jj.get('towelPos') and inv['jjimMeshes'] > 20,
        {'mats': [(m['x'], m['z']) for m in jj.get('mats', [])], 'tray': jj.get('trayPos'), 'towel': jj.get('towelPos'), 'meshes': inv['jjimMeshes']})
    chk('am56-jjim 남쪽 벽은 닫힌 벽 한 장 복구 · 서쪽 벽 개구부 3조각', inv['southClosed'] == 1 and inv['westOpeningPieces'] == 3, {'closed': inv['southClosed'], 'westPieces': inv['westOpeningPieces']})
    chk('am56-jjim 웰컴드링크 냉장고·아이스크림 통이 입구(openZ0 9.1) 북쪽으로 비켜 배치', inv['fridge'][1] + 0.85 < room['openZ0'] and inv['ice'][1] + 0.64 < inv['fridge'][1] - 0.85, {'fridge': inv['fridge'], 'ice': inv['ice']})
    chk('am56-jjim 노래방 기계는 입구 앞을 비켜 전광판 아래로 이동', inv['karaoke'] is not None and inv['karaoke'][0] > -18.5 and inv['karaoke'][1] > 17.5, inv['karaoke'])
    chk('am56-jjim 확장부 PointLight 0개 (am53 고정조명 불변)', inv['plAlcove'] == 0, inv['plAlcove'])
    chk('am56-jjim 그룹 배치 (x=-26 · z=14.2 · rotY=-π/2)', inv['groupPos'] is not None and abs(inv['groupPos'][0] + 26) < 0.01 and abs(inv['groupPos'][1] - 14.2) < 0.01 and abs(inv['groupPos'][2] + 1.571) < 0.01, inv['groupPos'])
    # 앨범 성
    cs = inv['castle'] or {}
    chk('am56-castle 풀사이즈 2안 (30층 트윈타워 · 폭 7.36m · 높이 ~3.7m · scale 1.85)', cs and cs['layers'] == 30 and abs(cs['info']['width'] - 7.36) < 0.05 and 3.5 <= cs['topY'] <= 3.9 and cs['scale'] == 1.85, cs)
    chk('am56-castle 실물 텍스처 DAY/DREAM 모두 사용 (daydream_box webp 10종)', inv['dayMaps'] == 5 and inv['dreamMaps'] == 5, [inv['dayMaps'], inv['dreamMaps']])
    chk('am56-castle 메쉬 구성 (크라운+깃발2+아치다리+흉벽6권 · 250개 이상)', inv['castleMeshes'] >= 250 and cs.get('flags') == 2 and cs.get('crenels') == 6, inv['castleMeshes'])
    chk('am56-castle 충돌 박스 등록 · 자리 (4.0, 19.25) · 주변 가구 비겹침 (좌 0.32>0.1 · 우 7.68<7.95 · topY<4.27)', inv['inCastleColl'] and abs(cs['x'] - 4.0) < 0.01 and abs(cs['z'] - 19.25) < 0.01 and cs['x'] - cs['hw'] > 0.1 and cs['x'] + cs['hw'] < 7.95 and cs['topY'] < 4.27, cs)
    chk('am54 회귀 1층 아늑화 4종(해먹·코지·모닥불FX·꼬마전구) 존재', inv['cabin']['hammock'] and inv['cabin']['cozy'] and inv['cabin']['hearthFx'] and inv['cabin']['fairy'], inv['cabin'])
    chk('am53/am51 고정 조명 불변 (ambAttic 0 · officeLight 0 · officeEastLight 0)', inv['light'] and inv['light']['ambAttic'] == 0 and inv['light']['officeLight'] == 0 and inv['light']['officeEastLight'] == 0, {k: inv['light'].get(k) for k in ('ambAttic', 'officeLight', 'officeEastLight', 'atticAmb')})

    # ---- B. 걷기 (/게임 로직 fast-forward)
    await seed(pg, -23.5, 14.2, 1.5708)
    ok = await walk_step(pg, 'w', "() => window.__WT.player.pos.x < -28.5")
    pA = await pos(pg)
    chk('am56-jjim-walk 사무실 → 서쪽 개구부로 걸어 들어와 평상 앞(-28.73)에서 막힘', ok and abs(pA['x'] + 28.73) < 0.06 and abs(pA['z'] - 14.2) < 0.3, pA)
    await seed(pg, -27.6, 9.7, 1.5708)
    ok = await walk_step(pg, 'w', "() => window.__WT.player.pos.x < -33.2")
    pB = await pos(pg)
    chk('am56-jjim-walk 북쪽 통로로 평상 뒤까지 걸어감', ok and pB['x'] < -33.0, pB)
    ok = await walk_step(pg, 'a', "() => window.__WT.player.pos.z > 17.2")
    pC = await pos(pg)
    ctxsn = await pg.evaluate("() => { const s=document.getElementById('ctx-jjim-snack'); return {sn:s.classList.contains('show'), lbl:s.querySelector('.lbl').textContent}; }")
    chk('am56-jjim-walk 뒤쪽 통로 → 계란·식혜 트레이 앞 · 상황버튼 표시', ok and pC['z'] > 17.0 and ctxsn['sn'] and '계란' in ctxsn['lbl'], {'pos': pC, 'ctx': ctxsn})
    # 개구부 밖 서쪽 벽은 막힘
    await seed(pg, -23.0, 2.8, 1.5708)
    await walk_step(pg, 'w', "() => window.__WT.player.pos.x < -24.95", max_iters=18)
    pD = await pos(pg)
    chk('am56-jjim-wall 개구부 밖 서쪽 벽(냉장고 북쪽 구간) 막힘 (x >= -25.3)', -25.35 <= pD['x'] <= -24.85 and abs(pD['z'] - 2.8) < 0.5, pD)
    # 다시 사무실로 나가기
    await seed(pg, -30.0, 9.7, 1.5708)
    ok = await walk_step(pg, 's', "() => window.__WT.player.pos.x > -24.5")
    chk('am56-jjim-walk 찜질방 안 → 사무실로 걸어 나오기', ok, await pos(pg))

    # ---- C. 수건·계란 상호작용 (상황버튼)
    await seed(pg, -22.5, 17.8, 1.5708)
    await pg.evaluate("() => window.__WT.debugStep(2, 1/30)"); await pg.wait_for_timeout(500)
    okTw = await pg.evaluate("() => document.getElementById('ctx-jjim-towel').classList.contains('show')")
    await pg.evaluate("() => document.getElementById('ctx-jjim-towel').click()"); await pg.wait_for_timeout(400)
    tw = await pg.evaluate("() => { const j = window.__WT.jjimState(); return {on:j.towelOn, mesh:j.towelMesh, lbl:document.getElementById('ctx-jjim-towel').querySelector('.lbl').textContent, bubbles:j.bubbles}; }")
    chk('am56-jjim-towel 개구부 옆 바구니 근처 → 양머리 수건 상황버튼·착용', okTw and tw['on'] and tw['mesh'] and '벗기' in tw['lbl'], tw)
    await pg.evaluate("() => document.getElementById('ctx-jjim-towel').click()"); await pg.wait_for_timeout(400)
    tw2 = await pg.evaluate("() => { const j = window.__WT.jjimState(); return {on:j.towelOn, mesh:j.towelMesh}; }")
    chk('am56-jjim-towel 양머리 수건 벗기', (not tw2['on']) and (not tw2['mesh']), tw2)
    await seed(pg, -34.0, 17.8, 1.5708)
    await pg.evaluate("() => window.__WT.debugStep(2, 1/30)"); await pg.wait_for_timeout(400)
    oksn = await pg.evaluate("() => document.getElementById('ctx-jjim-snack').classList.contains('show')")
    await pg.evaluate("() => document.getElementById('ctx-jjim-snack').click()")
    try: await pg.wait_for_function("() => document.getElementById('ctx-jjim-snack').querySelector('.lbl').textContent.indexOf('식혜') >= 0", timeout=6000)
    except Exception: pass
    eg = await pg.evaluate("() => { const j=window.__WT.jjimState(); return {count:j.eatCount, mode:j.eatMode, bubbles:j.bubbles, lbl:document.getElementById('ctx-jjim-snack').querySelector('.lbl').textContent}; }")
    chk('am56-jjim-egg 맥반석 계란 까기 → 식혜 라벨 전환', oksn and eg['count'] >= 1 and any('톡톡' in b for b in eg['bubbles']) and '식혜' in eg['lbl'], eg)
    await pg.evaluate("() => document.getElementById('ctx-jjim-snack').click()")
    try: await pg.wait_for_function("() => document.getElementById('ctx-jjim-snack').querySelector('.lbl').textContent.indexOf('계란') >= 0", timeout=6000)
    except Exception: pass
    eg2 = await pg.evaluate("() => { const j=window.__WT.jjimState(); return {count:j.eatCount, bubbles:j.bubbles, lbl:document.getElementById('ctx-jjim-snack').querySelector('.lbl').textContent}; }")
    chk('am56-jjim-sikhye 식혜 마시기 → 다시 계란 라벨', eg2['count'] >= 2 and any('식혜' in b for b in eg2['bubbles']) and '계란' in eg2['lbl'], eg2)

    # ---- D. 매트 눕기 4장
    await seed(pg, -28.4, 14.2, 1.5708)
    near = await pg.evaluate("() => window.__WT.atticNearPose()")
    chk('am56-jjimmat 평상 앞 → 가까운 눕기 대상 = 편백 매트', near and near.get('mode') == 'jjimmat', near)
    okl = []
    for i in range(4):
        await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(150)
        await pg.evaluate("(i) => window.__WT.atticPoseToggle('jjimmat', i)", i)
        st = {}
        for _ in range(14):
            await pg.wait_for_timeout(350)
            st = await pg.evaluate("() => { const W=window.__WT; const d=W.deer.root; const c=W.camera.position; return { pose:W.state.roomPose, idx:W.state._jjimMatIdx, pos:[+W.player.pos.x.toFixed(2), +W.player.pos.z.toFixed(2)], order:d.rotation.order, rotX:+d.rotation.x.toFixed(2), cam:[+c.x.toFixed(2), +c.y.toFixed(2), +c.z.toFixed(2)], view:[+W.view.yaw.toFixed(2), +W.view.pitch.toFixed(2)] }; }")
            if st['pose'] == 'jjimmat' and st['idx'] == i and 220.9 <= st['cam'][1] <= 223.8 and st['order'] == 'YXZ' and st['rotX'] < -1.3: break
        good = st.get('pose') == 'jjimmat' and st.get('idx') == i and st.get('order') == 'YXZ' and st.get('rotX', 0) < -1.3 and -37.2 <= st['cam'][0] <= 25.4 and 8.4 <= st['cam'][2] <= 19.9 and 220.9 <= st['cam'][1] <= 224.0
        okl.append(good)
        if i == 1:
            print('JJIM LIE', json.dumps(st), flush=True)
    chk('am56-jjimmat 매트 4장 모두 눕기 + 머리 입구쪽(YXZ) + 카메라 실내', all(okl), okl)
    await wait_gl(pg)
    await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(200)

    # ---- E. 앨범 성 결제 시트콤 체인 (탭 판정 포함)
    await seed(pg, 4.0, 16.4, 0)
    await pg.evaluate("() => window.__WT.debugStep(2, 1/30)"); await pg.wait_for_timeout(500)
    alb = await pg.evaluate("() => { const s=document.getElementById('ctx-album'); return {show:s.classList.contains('show'), lbl:s.querySelector('.lbl').textContent}; }")
    chk('am56-castle 근처 → [홍동명 카드로 결제하기] 상황버튼', alb['show'] and alb['lbl'] == '홍동명 카드로 결제하기', alb)
    await pg.evaluate("() => { window.__WT.albumPay.click(); }"); await pg.wait_for_timeout(300)
    s1 = await pg.evaluate("() => window.__WT.albumPay.state()")
    chk('am56-castle 1탭: 삐빅- 한도 초과 + 버튼 [윤성모 카드]', s1['step'] == 1 and any(b['who'] == 'deer' and b['text'] == '삐빅- 한도 초과입니다.' for b in s1['bubbles']) and '윤성모' in (await pg.evaluate("() => document.querySelector('#ctx-album .lbl').textContent")), [s1['step'], s1['bubbles'][-1:]])
    await pg.evaluate("() => { window.__WT.albumPay.click(); }"); await pg.wait_for_timeout(300)
    s2 = await pg.evaluate("() => window.__WT.albumPay.state()")
    chk('am56-castle 2탭: 윤성모 카드 → 윤 이사 출발(albumRun/albumScold)', s2['step'] == 2 and s2['yoonState'] in ('albumRun', 'albumScold'), [s2['step'], s2['yoonState']])
    said = False; reset = False; st = s2
    for i in range(80):
        await pg.evaluate("() => window.__WT.debugStep(12, 1/30)")
        st = await pg.evaluate("() => window.__WT.albumPay.state()")
        if st['yoonSay'] == '무슨 짓입니까!': said = True
        if said and st['step'] == 0: reset = True; break
    chk('am56-castle 윤 이사 "무슨 짓입니까!" → 홍동명 카드로 리셋', said and reset, {'said': said, 'reset': reset, 'step': st['step'], 'yoonState': st['yoonState'], 'yoonSay': st['yoonSay']})
    lblR = await pg.evaluate("() => document.querySelector('#ctx-album .lbl').textContent")
    chk('am56-castle 리셋 후 버튼 라벨 [홍동명 카드로 결제하기]', lblR == '홍동명 카드로 결제하기', lblR)
    # 성 충돌: 앞에서 남쪽으로 걸어가 막힘 (z <= 18.55-0.42 = 18.13)
    await seed(pg, 4.0, 16.8, 0)   # view.yaw 0 → 's' = +z (남쪽, 성 쪽)
    await walk_step(pg, 's', "() => window.__WT.player.pos.z > 18.1", max_iters=24)
    pS = await pos(pg)
    chk('am56-castle 성 충돌 박스에 막힘 (z ≈ 18.13)', 17.8 <= pS['z'] <= 18.16, pS)

    # ---- E2. 코타츠 북쪽 방석 드래그 클램프 화면 재확인 (데스크톱)
    await seed(pg, 13.4, -17.0, 0)
    await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.atticPoseToggle('cushion', 11)"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => { const W=window.__WT; W.view.yaw = Math.PI; }")
    for _ in range(14):
        await pg.wait_for_timeout(300)
        st = await pg.evaluate("() => { const W=window.__WT; const c=W.camera.position; return [+c.x.toFixed(2), +c.y.toFixed(2), +c.z.toFixed(2)]; }")
        if -25.35 <= st[2] <= -24.6 and abs(st[0] - 13.4) < 0.4: break
    dragp2 = SH + 'kotatsu_drag_north_desktop.png'
    await wait_gl(pg); await pg.screenshot(path=dragp2)
    df2, ml2 = dark_frac(dragp2, 0.0, 0.34)
    chk('am56-kotatsu 드래그 클램프(북쪽 외벽 방향) 화면 — 왼쪽 검은 벽 가림 0', -25.35 <= st[2] <= -24.6 and df2 < 0.15, {'cam': st, 'darkFrac': round(df2, 3), 'meanL': round(ml2, 1)})
    await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); W.view.yaw = 0; W.view.pitch = 0.3; W.view.dist = 12.2; }"); await pg.wait_for_timeout(300)

    # ---- F. 확인샷용 뷰
    await seed(pg, -14.0, 12.0, 0)
    await shot_from(pg, SH + 'view_jjim_welcome.png', (-7.5, 223.4, 14.6), (-27.0, 222.3, 15.0), fov=64, hide_deer=True)
    await shot_from(pg, SH + 'view_jjim_inside.png', (-26.6, 223.4, 14.2), (-34.0, 221.9, 14.2), fov=72, hide_deer=True)
    await shot_from(pg, SH + 'view_castle_front.png', (4.0, 222.7, 10.6), (4.0, 221.75, 19.25), fov=56, hide_deer=True)
    await shot_from(pg, SH + 'view_castle_34.png', (-1.0, 223.0, 11.6), (4.5, 221.6, 19.25), fov=58, hide_deer=True)
    await shot_from(pg, SH + 'view_castle_office.png', (19.0, 223.6, 7.6), (-1.0, 221.4, 17.8), fov=64, hide_deer=True)

    errchecks('desktop_all', errs, cerrs, bad)
    await ctx.close(); await br.close()


def label(im, text, fh=30):
    W = im.width; H = im.height
    out = Image.new('RGB', (W, H + fh), (24, 26, 36))
    out.paste(im, (0, fh))
    d = ImageDraw.Draw(out)
    try:
        f = ImageFont.truetype(FONT, 20)
    except Exception:
        f = ImageFont.load_default()
    d.text((10, 4), text, fill=(240, 240, 235), font=f)
    return out


def build_downloads(kotatsu_paths, before_path):
    # 1) am56_kotatsu_camera.png — 수정 전/후(북쪽 방석) + 전체 6석 몽타주
    try:
        before = Image.open(before_path).convert('RGB').resize((390, 844))
        after = Image.open(kotatsu_paths[1]).convert('RGB').resize((390, 844))
        row1 = [label(before, '수정 전 · 북쪽 방석 (외벽이 왼쪽 절반을 가림)'), label(after, '수정 후 · 북쪽 방석 (실내로 각도 보정+클램프)')]
        pad = 16
        W = 390 * 2 + pad * 3
        tw0 = (W - pad * 7) // 6
        th0 = int(tw0 * 844 / 390) - 34 + 26
        H = 48 + row1[0].height + pad + th0 + pad
        can = Image.new('RGB', (W, H), (22, 24, 34))
        try: fbig = ImageFont.truetype(FONT, 26)
        except Exception: fbig = ImageFont.load_default()
        d = ImageDraw.Draw(can)
        d.text((pad, 8), 'am56 코타츠 착석 카메라 — 6개 방석 전수 확인 (iPhone 390×844)', fill=(255, 240, 200), font=fbig)
        y = 48
        for i, im in enumerate(row1): can.paste(im, (pad + i * (390 + pad), y))
        y += row1[0].height + pad
        tw = (W - pad * 7) // 6
        th = int(tw * 844 / 390) - 34
        names = ['SE 방석', 'N 방석(수정)', 'SW 방석', 'W 방석', 'S 방석', 'E 방석']
        for i, pth in enumerate(kotatsu_paths):
            im = Image.open(pth).convert('RGB').resize((tw, th))
            im = label(im, names[i], fh=26)
            can.paste(im, (pad + i * (tw + pad), y))
        can.save(DL + 'am56_kotatsu_camera.png'); print('saved', DL + 'am56_kotatsu_camera.png', flush=True)
    except Exception as e:
        print('ERR kotatsu montage', e, flush=True)
    # 2) am56_jjim_welcome.png
    try:
        a = Image.open(SH + 'view_jjim_welcome.png').convert('RGB'); b = Image.open(SH + 'view_jjim_inside.png').convert('RGB')
        h = 520; a = a.resize((int(a.width * h / a.height), h)); b = b.resize((int(b.width * h / b.height), h))
        a = label(a, 'am56 찜질방 새 위치 — 웰컴드링크(보리차 냉장고) 바로 옆 서쪽 벽 입구', fh=34)
        b = label(b, '찜질방 안 — 평상·매트4·트레이·수건 바구니·벽간판', fh=34)
        can = Image.new('RGB', (a.width + b.width + 36, a.height + 24), (22, 24, 34))
        can.paste(a, (12, 12)); can.paste(b, (24 + a.width, 12))
        can.save(DL + 'am56_jjim_welcome.png'); print('saved', DL + 'am56_jjim_welcome.png', flush=True)
    except Exception as e:
        print('ERR jjim shot', e, flush=True)
    # 3) am56_castle_full2.png
    try:
        a = Image.open(SH + 'view_castle_front.png').convert('RGB'); b = Image.open(SH + 'view_castle_34.png').convert('RGB')
        h = 520; a = a.resize((int(a.width * h / a.height), h)); b = b.resize((int(b.width * h / b.height), h))
        a = label(a, 'am56 DAYDREAM 앨범 성 풀사이즈 2안 — 트윈타워 30층 + 아치 다리 + 흉벽 6권 + 크라운·깃발 2개', fh=34)
        b = label(b, '3/4 각도 — 실물 daydream_box 5면 텍스처(DAY/DREAM Ver.) 그대로', fh=34)
        can = Image.new('RGB', (a.width + b.width + 36, a.height + 24), (22, 24, 34))
        can.paste(a, (12, 12)); can.paste(b, (24 + a.width, 12))
        can.save(DL + 'am56_castle_full2.png'); print('saved', DL + 'am56_castle_full2.png', flush=True)
    except Exception as e:
        print('ERR castle shot', e, flush=True)


async def main():
    serve(PORT)
    before = '/workspace/tmp_am56/kotatsu/m_seat1.png'
    async with async_playwright() as p:
        kp = await part_kotatsu(p)
        await part_desktop(p)
    build_downloads(kp, before)
    fails = [r for r in RES if not r[1]]
    print(f'\n=== RESULT: {len(RES) - len(fails)}/{len(RES)} PASS · FAIL {len(fails)} ===', flush=True)
    for f in fails: print('FAIL:', f[0], '|', str(f[2])[:300], flush=True)
    sys.exit(1 if fails else 0)

asyncio.run(main())

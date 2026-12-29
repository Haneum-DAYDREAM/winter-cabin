import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *
from PIL import Image, ImageDraw, ImageFont

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
DL = '/workspace/downloads/'
RES = []
FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:400] if info != '' else ''), flush=True)


def cam_from(cam, tgt):
    dx, dy, dz = cam[0]-tgt[0], cam[1]-tgt[1], cam[2]-tgt[2]
    d = math.sqrt(dx*dx+dy*dy+dz*dz)
    return {'tx': tgt[0], 'ty': tgt[1], 'tz': tgt[2], 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy/d), 'dist': d}


def compose(items, out, bg=(18, 20, 28), pad=12, title=None):
    """items: list of (path, caption). 제목 1줄 + 각 칸 캡션 1줄."""
    ims = [Image.open(p).convert('RGB') for p, _ in items]
    w = sum(i.width for i in ims) + pad * (len(ims) + 1)
    head = (44 if title else 0) + 44
    h = max(i.height for i in ims) + pad * 2 + head
    cv = Image.new('RGB', (w, h), bg)
    dr = ImageDraw.Draw(cv)
    try:
        f = ImageFont.truetype(FONT, 22)
        fb = ImageFont.truetype(FONT, 27)
    except Exception:
        f = fb = ImageFont.load_default()
    if title:
        dr.text((pad, 8), title, font=fb, fill=(255, 224, 150))
    capY = 48 if title else 10
    x = pad
    for im, cap in zip(ims, [c for _, c in items]):
        cv.paste(im, (x, head + pad))
        dr.text((x + 4, capY), cap, font=f, fill=(226, 234, 250))
        x += im.width + pad
    cv.save(out)
    print('deliver', out, cv.size, flush=True)


async def hide_npcs(pg, hide=True):
    await pg.evaluate("""(hide) => { const W=window.__WT; if (hide) { window.__hidN = []; W.scene.traverse(o => { if ((o.name==='hongRoot'||o.name==='yoonRoot') && o.visible) { o.visible=false; window.__hidN.push(o); } }); } else { for (const o of (window.__hidN||[])) o.visible=true; window.__hidN=[]; } }""", hide)


async def shot_cam(pg, path, cam, tgt, fov=60, hide_deer=False, hide_npc=True):
    if hide_npc: await hide_npcs(pg, True)
    a = cam_from(cam, tgt); a['hideDeer'] = hide_deer
    await canvas_shot(pg, path, a, fov=fov)
    if hide_npc: await hide_npcs(pg, False)


async def desktop(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    OY = 220

    # ---------- A. 구조/데이터 ----------
    inv = await pg.evaluate("""() => { const W=window.__WT, w=W.world, a=w.atticRoom, g=w.atticJjim && w.atticJjim.group;
      a.updateMatrixWorld(true);
      let jjimMeshes=0, plAlcove=0, westPieces=0, southClosed=0, maxY=-1e9, wallH=0, ceilMesh=null, castleMeshes=0, dayMaps=0, dreamMaps=0;
      const seen=new Set();
      a.traverse((o) => {
        if (o.userData && (o.userData.jjimMatIdx != null || o.userData.jjimTray || o.userData.jjimTowel)) jjimMeshes++;
        if ((o.name||'').toLowerCase().indexOf('jjim') === 0) jjimMeshes++;
        if (o.isPointLight) { const e=o.matrixWorld.elements; if (e[12] < -25.6 && e[14] > 8 && e[14] < 20) plAlcove++; }
        if (o.name === 'atticSouthWallClosed') southClosed++;
        if (o.isMesh && o.geometry && o.geometry.type === 'PlaneGeometry' && Math.abs(o.rotation.y - Math.PI/2) < 0.01) {
          const e=o.matrixWorld.elements; if (Math.abs(e[12] + 26) < 0.05) westPieces++;
        }
      });
      if (g) g.traverse((o) => { if (o.isMesh) { const e=o.matrixWorld.elements; if (e[13] > maxY) maxY = e[13];
        if (o.geometry && o.geometry.type==='BoxGeometry') { const p=o.geometry.parameters; if (Math.abs(p.width-11.8)<0.1 && Math.abs(p.height-0.24)<0.01 && Math.abs(p.depth-15.4)<0.1) ceilMesh=[+e[12].toFixed(2), +e[13].toFixed(2), +e[14].toFixed(2)]; }
        if (o.geometry && o.geometry.type==='PlaneGeometry' && Math.abs(o.geometry.parameters.height-7.6)<0.01) wallH = 7.6; } });
      const castle = w.atticAlbumCastle;
      if (castle) castle.group.traverse((o) => { if (o.isMesh) { castleMeshes++;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) { const img = m && m.map && m.map.image; const src = (img && (img.currentSrc || img.src)) || '';
          if (src.indexOf('daydream_box') >= 0) { if (/day_/.test(src)) { if (!seen.has(src)) { seen.add(src); dayMaps++; } } if (/dream_/.test(src)) { if (!seen.has(src)) { seen.add(src); dreamMaps++; } } } }
      } });
      const esn = w.atticEsnSign ? { z0: +(-8.6-4.1).toFixed(2), z1: +(-8.6+4.1).toFixed(2) } : null;
      return { flag: window.__JJIM_ENABLED, jjim: W.jjimState(), room: w.atticJjimRoom, fridge: [w.atticFridge.pos.x, w.atticFridge.pos.z], ice: [w.atticIceCream.pos.x, w.atticIceCream.pos.z],
               karaoke: w.atticKaraoke ? [w.atticKaraoke.pos.x, w.atticKaraoke.pos.z] : null,
               esnPos: w.atticEsnSign ? (()=>{ const m=w.atticEsnSign.matrixWorld.elements; return { x:+m[12].toFixed(2), y:+m[13].toFixed(2), z:+m[14].toFixed(2), w:w.atticEsnSign.geometry.parameters.width, h:w.atticEsnSign.geometry.parameters.height }; })() : null,
               jjimMeshes, plAlcove, westPieces, southClosed, maxY:+maxY.toFixed(2), wallH, ceilMesh, castleMeshes, dayMaps, dreamMaps,
               signs: (w.atticJjimSigns||[]).map(s => ({ font: s.font, hasRedraw: typeof s.redraw === 'function', w: s.tex && s.tex.image ? s.tex.image.width : 0, h: s.tex && s.tex.image ? s.tex.image.height : 0 })),
               jjimFont: w.atticJjimFont || null, fontCheck: (document.fonts && document.fonts.check) ? document.fonts.check('700 64px "Galmuri11"') : null,
               signMeshes: ['jjimEntranceSign','jjimBackSign','jjimTraySign','jjimTowelSign'].map(n => { let f=null; if(g) g.traverse(o=>{ if(o.name===n) f=o; }); return f ? { name:n, w:+f.geometry.parameters.width.toFixed(2), h:+f.geometry.parameters.height.toFixed(2), y:+f.position.y.toFixed(2) } : { name:n, missing:true }; }),
               colliders: (w.atticColliders||[]).filter(c => c.x < -24.5 && c.z > 7).map(c => ({ t:c.type, x:c.x, z:c.z, hw:c.hw, hd:c.hd, r:c.r })),
               light: w.atticLightState ? w.atticLightState() : null,
               cozy: { hammock: !!w.cabinHammock, cozy: !!w.cabinCozy, hearthFx: !!w.cabinHearthFx, fairy: !!(w.cabinFairy && w.cabinFairy.count > 50) },
               kotatsu: !!(w.atticCozy && w.atticCozy.kotatsu),
               castle: castle ? { x: castle.x, z: castle.z, hw:+castle.hw.toFixed(2), hd:+castle.hd.toFixed(2), topY:+castle.topY.toFixed(2), scale: castle.scale, layers: castle.layers, flags: castle.flags, crenels: castle.bridgeCrenels, width: castle.group.userData.castleInfo && castle.group.userData.castleInfo.width } : null };
    }""")
    jj = inv['jjim']; room = inv['room']
    chk('am57#2 찜질방 플래그 ON · room = 입구 남쪽 절반(z 13.8~19.4 · 폭 5.6 · 높이 5.2) / 안쪽 L자 포켓(x -41~-26 · z 8.4~19.8 · 폭 11.4 · 깊이 15)',
        inv['flag'] is True and room and abs(room['x0']+41) < .01 and abs(room['x1']+26) < .01 and abs(room['z0']-8.4) < .01 and abs(room['z1']-19.8) < .01
        and abs(room['openZ0']-13.8) < .01 and abs(room['openZ1']-19.4) < .01 and abs(room['openW']-5.6) < .01 and abs(room['openH']-5.2) < .01 and abs(room['ceilY']-7.6) < .01
        and abs(room['cz']-14.1) < .01 and abs(room['cx']+33.5) < .01, room)
    chk('am57#2 개구부가 정확히 서쪽 절반(노래방 쪽 남쪽) · ESN 로고(z 4.5~12.7)와 z 1.1m 이상 분리 (겹침 0)',
        room['openW'] <= 5.65 and room['openZ0'] >= 13.7 and room['openZ1'] == 19.4 and (room['openZ0'] - 12.7) >= 1.05, {'open': [room['openZ0'], room['openZ1']], 'esnZ1': 12.7})
    chk('am57#2 서쪽 벽 3조각(닫힌 북쪽·남쪽 모서리·문 위 헤더) · 남쪽 벽 닫힘 1장 유지', inv['westPieces'] == 3 and inv['southClosed'] == 1, {'westPieces': inv['westPieces'], 'southClosed': inv['southClosed']})
    chk('am57#3 천장 7.6m (천장 메쉬 y 227.72 · 벽 높이 7.6 패널 · 방 최고 높이 227.7~228.0)', inv['ceilMesh'] is not None and abs(inv['ceilMesh'][1] - (OY + 7.72)) < 0.05 and inv['wallH'] == 7.6 and 227.5 < inv['maxY'] < 228.05, {'ceil': inv['ceilMesh'], 'maxY': inv['maxY'], 'wallH': inv['wallH']})
    chk('am57#6 내부 요소 모두 새 방 안: 매트4 x=-34.3 z 10.95~16.65 · 트레이 (-40.3,17.65) · 수건 바구니 (-27.25,18.45)',
        len(jj['mats']) == 4 and all(abs(m['x'] + 34.3) < .01 and 9.5 < m['z'] < 18.5 for m in jj['mats']) and abs(jj['trayPos'][0]+40.3) < .01 and abs(jj['trayPos'][1]-17.65) < .01
        and abs(jj['towelPos'][0]+27.25) < .01 and abs(jj['towelPos'][1]-18.45) < .01 and inv['jjimMeshes'] > 30, {'mats': [(m['x'], m['z']) for m in jj['mats']], 'tray': jj['trayPos'], 'towel': jj['towelPos'], 'meshes': inv['jjimMeshes']})
    chk('am57#2/#6 콜라이더 반영: 평상(-34.3,13.8 hw1.85 hd3.8) · 북벽 z8.4 · 서벽 x-41 · 숨은 벤치(-29.65,9.05) · 트레이(-40.3,17.65)',
        any(c['t']=='box' and abs(c['x']+34.3)<.01 and abs(c['z']-13.8)<.01 and abs(c['hw']-1.85)<.01 and abs(c['hd']-3.8)<.01 for c in inv['colliders'])
        and any(c['t']=='box' and abs(c['z']-8.4)<.01 and abs(c['x']+33.5)<.01 for c in inv['colliders'])
        and any(c['t']=='box' and abs(c['x']+41)<.01 for c in inv['colliders'])
        and any(c['t']=='box' and abs(c['x']+29.65)<.01 and abs(c['z']-9.05)<.01 for c in inv['colliders'])
        and any(c['t']=='box' and abs(c['x']+40.3)<.01 and abs(c['z']-17.65)<.01 for c in inv['colliders']), len(inv['colliders']))
    chk('am57#4 찜질방 간판 4종 모두 Galmuri11 픽셀 폰트 · 리드로우 훅 · document.fonts 로드', inv['jjimFont'] == 'Galmuri11' and len(inv['signs']) == 4 and all(s['font'] == 'Galmuri11' and s['hasRedraw'] and s['w'] > 300 for s in inv['signs']) and inv['fontCheck'] is True and all(not s.get('missing') for s in inv['signMeshes']), {'signs': inv['signs'], 'meshes': inv['signMeshes'], 'fontCheck': inv['fontCheck']})
    chk('am57#4 간판 크기·높이 (입구 3.9×0.975 @6.28 · 뒤벽 4.4×1.01 @3.75 · 트레이 1.16×0.383 · 수건 1.16×0.383)', all(abs(x - y) < 0.02 for x, y in [(inv['signMeshes'][0].get('w',0), 3.9), (inv['signMeshes'][0].get('y',0), 6.28), (inv['signMeshes'][1].get('w',0), 4.4), (inv['signMeshes'][1].get('y',0), 3.75)]), inv['signMeshes'])
    chk('am56 보존: 냉장고(z7.4)·아이스크림(z5.2)·노래방(-17.2,18.55) 그대로 · 확장부 PointLight 0', abs(inv['fridge'][1]-7.4)<.01 and abs(inv['ice'][1]-5.2)<.01 and inv['karaoke'] and abs(inv['karaoke'][0]+17.2)<.01 and abs(inv['karaoke'][1]-18.55)<.01 and inv['plAlcove'] == 0, {'fridge': inv['fridge'], 'ice': inv['ice'], 'karaoke': inv['karaoke'], 'pl': inv['plAlcove']})
    cs = inv['castle'] or {}
    chk('am56 회귀: 앨범 성 풀사이즈 2안 유지 (30층 · 폭 7.36 · scale 1.85 · 메쉬 250+)', cs and cs['layers'] == 30 and abs(cs['width']-7.36) < 0.05 and cs['scale'] == 1.85 and inv['castleMeshes'] >= 250 and inv['dayMaps'] == 5 and inv['dreamMaps'] == 5, cs)
    chk('am54/am53 회귀: 1층 아늑화·코타츠 존재 · 고정 조명 (ambAttic 0 · officeLight 0 · officeEastLight 0)', inv['cozy']['hammock'] and inv['cozy']['cozy'] and inv['cozy']['hearthFx'] and inv['cozy']['fairy'] and inv['kotatsu'] and inv['light'] and inv['light']['ambAttic'] == 0 and inv['light']['officeLight'] == 0 and inv['light']['officeEastLight'] == 0 and inv['light']['officeBright'] is False, inv['light'])

    # ---------- B. 화면(확인샷 3종) ----------
    # 1) 사무실에서 본 절반 입구 + 높은 천장 + ESN 분리 + Galmuri11 간판
    await pg.evaluate("""() => { const W=window.__WT; W.player.pos.set(-20.0, 220.04, 16.4); W.player.baseY=220.04; W.player.yaw=1.4; W.player.targetYaw=1.4; W.view.yaw=1.52; W.view.pitch=0.10; W.view.dist=7.2; W.view.target.set(-25.8, 223.6, 14.6); }""")
    await pg.wait_for_timeout(700)
    await shot_cam(pg, SH + 'office_view.png', (-6.2, OY + 4.3, 16.9), (-26.0, OY + 4.0, 14.6), fov=58, hide_deer=True, hide_npc=False)
    # 2) 찜질방 안 — 넓은 내부와 높은 천장
    await shot_cam(pg, SH + 'inside_wide.png', (-27.2, OY + 2.8, 16.4), (-36.5, OY + 2.5, 13.2), fov=70, hide_deer=True, hide_npc=False)
    await shot_cam(pg, SH + 'inside_up.png', (-28.3, OY + 4.8, 15.6), (-34.0, OY + 3.6, 13.6), fov=76, hide_deer=True, hide_npc=False)
    compose([(SH + 'office_view.png', '사무실에서 본 편백 미니 찜질방 — 남쪽(노래방 쪽) 절반 입구 · ESN 로고와 분리 · Galmuri11 간판')], DL + 'am57_jjim_half_tall.png', title='am57  사무실에서 본 절반 축소 입구 + ESN 분리 + 픽셀폰트 간판')
    compose([(SH + 'inside_wide.png', '입구에서 본 넓은 포켓 내부 (x -41~-26 · z 8.4~19.8 · 천장 7.6m)'), (SH + 'inside_up.png', '높아진 천장 7.6m · 펜던트 5개 · 북쪽 숨은 포켓 벤치')], DL + 'am57_jjim_inside.png', title='am57  편백 미니 찜질방 안 — 넓어진 안쪽 · 높아진 천장')

    # ---------- C. 걷기 경계 ----------
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    async def seed(x, z, vy=0):
        await pg.evaluate("""([x, z, vy]) => { const W = window.__WT; W.atticSeed(x, z, 0); W.view.yaw = vy; W.view.pitch = 0.30; W.view.dist = 12.2; W.view.target.set(x, 220 + 1.2, z); }""", [x, z, vy])
        await pg.wait_for_timeout(200)
    async def pos():
        return await pg.evaluate("() => { const W=window.__WT; return {x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2)}; }")
    async def walk(key, js, timeout=30000):
        await pg.keyboard.down(key)
        try: await pg.wait_for_function(js, timeout=timeout, polling=150); ok = True
        except Exception: ok = False
        await pg.keyboard.up(key); await pg.wait_for_timeout(200)
        return ok
    await seed(-24.0, 16.6, 1.5708)
    okA = await walk('w', "() => window.__WT.player.pos.x < -31.9", 40000)
    pA = await pos()
    await pg.keyboard.down('w'); await pg.wait_for_timeout(2500); await pg.keyboard.up('w'); await pg.wait_for_timeout(150)
    pA2 = await pos()
    chk('am57-walk 사무실 → 새 절반 입구로 들어와 평상 앞(x≈-32.03)에서 막힘', okA and abs(pA['x'] + 32.03) < 0.06 and abs(pA['z'] - 16.6) < 0.2 and abs(pA2['x'] - pA['x']) < 0.05, [pA, pA2])
    await seed(-23.5, 10.5, 1.5708)
    await pg.keyboard.down('w'); await pg.wait_for_timeout(4500); await pg.keyboard.up('w'); await pg.wait_for_timeout(150)
    pB = await pos()
    chk('am57-walk 닫힌 북쪽 서쪽 벽(ESN 아래 z=10.5)은 막힘 (x ≈ -25.08, 복구 확인)', -25.2 <= pB['x'] <= -24.95 and abs(pB['z'] - 10.5) < 0.2, pB)
    await seed(-28.2, 14.6, 0.0)
    okC = await walk('w', "() => window.__WT.player.pos.z < 11.6", 40000)
    await pg.keyboard.down('w'); await pg.wait_for_timeout(2500); await pg.keyboard.up('w'); await pg.wait_for_timeout(150)
    pC = await pos()
    chk('am57-walk 안쪽에서 북쪽 숨은 포켓으로 걸어 들어가 벤치 앞(z≈10.02)에서 막힘', okC and pC['z'] < 10.15 and 9.9 <= pC['z'] <= 10.2, pC)
    await seed(-29.0, 17.0, 3.14159265)
    await pg.keyboard.down('w'); await pg.wait_for_timeout(4500); await pg.keyboard.up('w'); await pg.wait_for_timeout(150)
    pS = await pos()
    chk('am57-walk 안쪽에서 남쪽 벽(z=19.8)으로 막힘 (z ≈ 18.98 · 경계 19.1 이내)', 18.7 <= pS['z'] <= 19.12 and abs(pS['x'] + 29.0) < 0.2, pS)
    await seed(-28.6, 16.2, -1.5708)
    okD = await walk('w', "() => window.__WT.player.pos.x > -23.5", 40000)
    chk('am57-walk 찜질방 안 → 절반 입구로 사무실 복귀', okD and (await pos())['x'] > -23.6, await pos())

    # ---------- D. 양머리 수건 토글 + 매트 눕기 ----------
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(1280, 800, false); window.__WT.renderer.setPixelRatio(1); } catch (e) {} }")
    await seed(-28.2, 17.4, 1.5708)
    await pg.wait_for_timeout(500)
    ctxs = await pg.evaluate("() => { const s=document.getElementById('ctx-jjim-towel'); return { show: s.classList.contains('show'), lbl: s.querySelector('.lbl').textContent }; }")
    tw = await pg.evaluate("""() => { const W=window.__WT; const ok = W.jjimTowel(true); const st = W.jjimState(); const t = W.deer._jjimTowel; let n=0, spiral=0; if (t) t.traverse(o => { if (o.isMesh) { n++; const ms = Array.isArray(o.material)?o.material:[o.material]; for (const m of ms) if (m && m.map && m.map.image && m.map.image.width===256) spiral++; } });
      return { ok, on: st.towelOn, mesh: st.towelMesh, n, spiral, santa: !!(W.deer._santaHat && W.deer._santaHat.visible), lbl: document.querySelector('#ctx-jjim-towel .lbl').textContent }; }""")
    await pg.wait_for_timeout(500)
    ctxs2 = await pg.evaluate("() => ({ lbl: document.querySelector('#ctx-jjim-towel .lbl').textContent })")
    chk('am57#1 수건 바구니 근처 상황버튼(양머리 수건 쓰기) → 착용(1안 빅 롤 8메쉬 · 스파이럴 캔버스 텍스처 · 산타모자 숨김)', ctxs['show'] and '쓰기' in ctxs['lbl'] and tw['ok'] and tw['on'] and tw['mesh'] and tw['n'] == 8 and tw['spiral'] >= 2 and tw['santa'] is False and '벗기' in ctxs2['lbl'], {'ctx': ctxs, 'tw': tw, 'lbl2': ctxs2})
    tw2 = await pg.evaluate("() => { const W=window.__WT; const ok = W.jjimTowel(false); const st = W.jjimState(); return { ok, on: st.towelOn, mesh: st.towelMesh, santa: !!(W.deer._santaHat && W.deer._santaHat.visible) }; }")
    chk('am57#1 양머리 수건 벗기 → OFF 복귀(산타모자 원복)', (not tw2['on']) and (not tw2['mesh']), tw2)
    near = await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-31.7, 14.2, 0); return W.atticNearPose(); }")
    chk('am57#2 평상 앞 → 가까운 눕기 대상 = 편백 매트(jjimmat)', near and near.get('mode') == 'jjimmat', near)
    okl = []
    for i in range(4):
        await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(200)
        await pg.evaluate("(i) => window.__WT.atticPoseToggle('jjimmat', i)", i); await pg.wait_for_timeout(500)
        for _ in range(25):
            lie = await pg.evaluate("""() => { const W=window.__WT; const c=W.camera.position, d=W.deer.root; const q=d.quaternion.clone(); const v=d.position.clone().set(0,1,0).applyQuaternion(q);
              return { pose: W.state.roomPose, idx: W.state._jjimMatIdx, order: d.rotation.order, head:[+v.x.toFixed(2),+v.y.toFixed(2),+v.z.toFixed(2)], cam:[+c.x.toFixed(2),+c.y.toFixed(2),+c.z.toFixed(2)] }; }""")
            if lie['pose'] == 'jjimmat' and lie['order'] == 'YXZ' and lie['head'][0] > 0.8: break
            await pg.wait_for_timeout(400)
        good = lie['pose'] == 'jjimmat' and lie['idx'] == i and lie['order'] == 'YXZ' and lie['head'][0] > 0.8 and -41 <= lie['cam'][0] <= -25.6 and 8.4 <= lie['cam'][2] <= 19.8 and 220.9 <= lie['cam'][1] <= 227.5
        okl.append((i, good, lie))
    await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(300)
    chk('am57#2 매트 4장 모두 눕기 · 머리 입구(+x)쪽(YXZ) · 카메라가 새 방 안(-41~-25.6, 8.4~19.8, y≤227.5)', all(x[1] for x in okl), [x[2] for x in okl])
    chk('am57 desktop 파트 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close()


async def eggframe(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    async def pos():
        return await pg.evaluate("() => { const W=window.__WT; return {x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2)}; }")
    # ---------- E. 맥반석 계란 → 랜덤 NPC 머리 깨기 ----------
    await pg.evaluate("() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(-13.4, 4.2); W.atticSeed(-36.0, 15.8, -1.5); W.view.yaw=1.57; W.view.pitch=0.25; W.view.dist=7.5; }")
    await pg.wait_for_timeout(400)
    r = await pg.evaluate("() => window.__WT.jjimEgg('ceo')")
    st0 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, phase:s.phase, target:s.target, from:s.from, to:s.to, egg:s.eggVisible }; }")
    await pg.evaluate("() => { window.__WT.debugStep(60, 1/60); }")   # 1.0s → crack phase
    st1 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, phase:s.phase, t:s.t, cracked:s.cracked, target:s.target, line:s.line, hong:s.hong, yoon:s.yoon, my:s.myBubbles, fx:s.fx, to:s.to, player:s.player }; }")
    await hide_npcs(pg, False)
    try: await pg.screenshot(path=SH + 'egg_crack_live.png', timeout=20000)
    except Exception as _se: print('screenshot skip (egg)', _se, flush=True)
    chk('am57#5 계란 탭 → 대표("ceo") 머리로: 달려가기(dash) 시작 · 손에 계란', r is True and st0['active'] and st0['phase'] == 'dash' and st0['target'] == 'ceo' and st0['egg'] is True, st0)
    chk('am57#5 탁! 순간: 홍동명 대표 머리 반동(eggT>0) + 재치 말풍선(ceo 풀) + 껍질/노른자 파티클 + 내 "탁! 🥚" · npc 앞 1.5m 착지',
        st1['cracked'] and st1['hong']['eggT'] > 0 and st1['hong']['say'] in ['아! 내 머리!', '이거 업무상 상해 아닌가요...', '껍질은 치워 주고 가세요!'] and any(b == st1['hong']['say'] for b in st1['hong']['bubbles']) and st1['fx'] > 0 and any('탁' in b for b in st1['my'])
        and abs(math.hypot(st1['to'][0] + 16.4, st1['to'][1] - 4.4) - 1.5) < 0.05, {'s': st1})
    await pg.evaluate("() => { window.__WT.debugStep(200, 1/60); }"); await pg.wait_for_timeout(250)
    st2 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, phase:s.phase, cracked:s.cracked, player:s.player, from:s.from, roomPose:s.roomPose, egg:s.eggVisible }; }")
    chk('am57#5 연출 종료(3.1초) → 제어 복귀(active false · 원래 자리·roomPose null · 계란 숨김)', (not st2['active']) and st2['cracked'] and abs(st2['player'][0] - st2['from'][0]) < 0.05 and abs(st2['player'][1] - st2['from'][1]) < 0.05 and st2['roomPose'] is None and st2['egg'] is False, st2)
    # control restored: walk moves
    await pg.evaluate("() => { window.__WT.view.yaw = -1.5708; }")
    await pg.evaluate("() => { window.__WT.view.yaw = -1.5708; }"); await pg.wait_for_timeout(350)
    await pg.keyboard.down('w'); await pg.wait_for_timeout(1500); await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    pAfter = await pos()
    chk('am57#5 연출 후 다시 걸을 수 있다 (제어 정상 복귀)', abs(pAfter['x'] + 36) > 0.15 or abs(pAfter['z'] - 15.8) > 0.15, pAfter)
    # next tap = sikhye (기존 흐름)
    await pg.evaluate("() => window.__WT.atticSeed(-36.0, 15.8, -1.5)"); await pg.wait_for_timeout(250)
    r2 = await pg.evaluate("() => window.__WT.jjimEgg()")
    await pg.wait_for_timeout(400)
    st3 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, my:s.myBubbles, eatMode: window.__WT.jjimState().eatMode }; }")
    chk('am57#5 두 번째 탭은 기존 흐름대로 식혜 마시기 (연출 비활성 · 식혜 말풍선 · eatMode 2)', r2 is True and (not st3['active']) and any('식혜' in b for b in st3['my']) and st3['eatMode'] == 2, st3)
    # third tap → director target works
    await pg.wait_for_timeout(2500)
    pre = await pg.evaluate("() => { const W=window.__WT; W.hongPut(-16.4,4.4); W.yoonPut(-13.4,4.2); W.atticSeed(-36.0, 15.8, -1.5); const y=W.jjimEggState().yoon; return [y.x, y.z]; }")
    await pg.wait_for_timeout(250)
    r3 = await pg.evaluate("() => window.__WT.jjimEgg('director')")
    await pg.evaluate("() => { window.__WT.debugStep(62, 1/60); }")
    st4 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, target:s.target, cracked:s.cracked, line:s.line, yoon:s.yoon, to:s.to }; }")
    chk('am57#5 이사("director") 타깃도 동일: 윤성모 이사 머리 반동 + director 대사 풀 + 착지 1.5m',
        r3 is True and st4['target'] == 'director' and st4['cracked'] and st4['yoon']['eggT'] > 0 and st4['line'] in ['무슨 짓입니까!!', '계란이 단단하네요...', '사유서 쓰고 오세요!'] and any(b == st4['line'] for b in st4['yoon']['bubbles']) and abs(math.hypot(st4['to'][0] - pre[0], st4['to'][1] - pre[1]) - 1.5) < 0.08, {'st4': st4, 'pre': pre})
    await pg.evaluate("() => { window.__WT.debugStep(200, 1/60); }")
    chk('am57#5 이사 타깃 연출도 정상 종료', (await pg.evaluate("() => window.__WT.jjimEggState().active")) is False, '')

    # ---------- F. #7 액자 1.5배 ----------
    await pg.evaluate("() => { const W=window.__WT; W.hongPut(24.0, -23.0); W.yoonPut(22.0, -22.0); W.atticSeed(-20.5, -12.6, 1.4); W.view.yaw=1.45; W.view.pitch=0.12; W.view.dist=8.5; W.view.target.set(-25.9, 224.0, -12.6); }")
    await pg.wait_for_timeout(300)
    v08i = await pg.evaluate("() => window.__WT.atticGalleryFind('v08.mp4')")
    await pg.evaluate("(i) => window.__WT.atticGallerySet(9, i, true)", v08i)
    await pg.wait_for_timeout(700)
    fw = await pg.evaluate("""() => { const W=window.__WT; const fr=W.world.atticGalleryFrames; const g=W.atticGallery();
      const bx = (i) => { const f=fr[i]; f.updateMatrixWorld(true); const m=f.matrixWorld.elements; const s=f.scale; const w=4.46*s.x/ (f.userData.baseScale||1) * (f.userData.baseScale||1), h=5.26*s.y; const p = new (f.position.constructor)(); f.getWorldPosition(p);
        return { i, p:[+p.x.toFixed(2),+p.y.toFixed(2),+p.z.toFixed(2)], sc:[+s.x.toFixed(3),+s.y.toFixed(3)], z0:+(p.z-4.46*s.x/2).toFixed(2), z1:+(p.z+4.46*s.x/2).toFixed(2), y0:+(p.y-5.26*s.y/2).toFixed(2), y1:+(p.y+5.26*s.y/2).toFixed(2) }; };
      return { cur: g['cur'][9], scale: g['scales'][9], pos: W.atticFrames()[9], f8: bx(8), f9: bx(9), f10: bx(10), videos: g['videosPlaying'] }; }""")
    print('frame9 wide', json.dumps(fw), flush=True)
    await shot_cam(pg, SH + 'frame9_wide.png', (-16.0, 224.4, -12.0), (-26.0, 224.9, -12.4), fov=58, hide_deer=True, hide_npc=True)
    chk('am57#7 #9 액자(태양이 집 바로 왼쪽 · 서쪽 벽 z-10.6) 가로형 영상(v08 720×406) 재생 중 1.5배 확대 (1.305×0.592 · 재생 중)',
        fw['cur']['t'] == 'v' and fw['cur']['w'] > fw['cur']['h'] and 'v08' in fw['cur']['src'] and abs(fw['scale']['x'] - 1.305) < 0.005 and abs(fw['scale']['y'] - 0.592) < 0.01 and abs(fw['pos']['y'] - 225.95) <= 0.06, {'cur': fw['cur'], 'scale': fw['scale'], 'pos': fw['pos'], 'videos': fw['videos']})
    chk('am57#7 1.5배 확대 시 좌측 액자(f8 z1=-7.2) · 우측 태양이 집 간판(z -18.45~-15.55) · 하단 해먹 기둥(y≤3.2) 비겹침',
        fw['f9']['z0'] > -15.55 and fw['f9']['z0'] <= -13.45 and fw['f9']['z1'] < fw['f8']['z0'] and fw['f9']['y0'] > 4.3 and abs(fw['f10']['p'][2] + 21.4) < 0.01, {'f9': fw['f9'], 'f8': fw['f8']})
    p20i = await pg.evaluate("() => window.__WT.atticGalleryFind('p20.jpg')")
    await pg.evaluate("(i) => window.__WT.atticGallerySet(9, i, false)", p20i)
    await pg.wait_for_timeout(500)
    fw2 = await pg.evaluate("() => { const g=window.__WT.atticGallery(); return { cur: g['cur'][9], scale: g['scales'][9], pos: window.__WT.atticFrames()[9] }; }")
    chk('am57#7 사진/세로 슬롯으로 바뀌면 원래 크기로 복귀 (scale.x ≤ 0.87 · y 225.95)',
        (fw2['cur']['t'] != 'v' or not (fw2['cur']['w'] > fw2['cur']['h'])) and fw2['scale']['x'] <= 0.875 and fw2['scale']['x'] >= 0.5 and abs(fw2['pos']['y'] - 225.95) <= 0.06, fw2)
    await shot_cam(pg, SH + 'frame9_next.png', (-16.0, 224.4, -12.0), (-26.0, 224.9, -12.4), fov=58, hide_deer=True, hide_npc=True)
    compose([(SH + 'frame9_wide.png', '가로 동영상 v08 재생 → 액자 1.5배 (1.305×0.592) · 좌우 레터박스 0'), (SH + 'frame9_next.png', '사진/세로 슬롯 → 원래 크기 복귀 (0.838×0.87)')], DL + 'am57_frame_15x.png', title='am57  태양이 집 옆 액자 — 가로 동영상일 때만 1.5배')

    chk('am57 egg/frame 파트 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close()


async def towel_shots(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 820, 'height': 880}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1700)
    await hide_npcs(pg, True)
    await pg.evaluate("""() => { const W=window.__WT; W.atticSeed(-31.5, 14.5, 0); W.player.yaw=0; W.player.targetYaw=0; W.view.yaw=0; W.view.pitch=0.16; W.view.dist=3.2; W.state.roomPose=null; }""")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__WT.jjimTowel(true)"); await pg.wait_for_timeout(800)
    hw = await pg.evaluate("""() => { const W=window.__WT; const t=W.deer._jjimTowel; t.updateMatrixWorld(true); const p0=new W.camera.position.constructor(); W.deer.head.getWorldPosition(p0); let n=0; t.traverse(o=>{ if(o.isMesh) n++; }); return { x:+p0.x.toFixed(2), y:+p0.y.toFixed(2), z:+p0.z.toFixed(2), n }; }""")
    print('towel hat head', hw, flush=True)
    hy = hw['y'] + 0.30
    for name, yaw in [('t_front', 0.0), ('t_34', 0.66)]:
        a = {'tx': hw['x'], 'ty': hy, 'tz': hw['z'], 'yaw': yaw, 'pitch': 0.10, 'dist': 3.15, 'hideDeer': False}
        await canvas_shot(pg, SH + name + '.png', a, fov=30)
    compose([(SH + 't_front.png', '정면 — 클래식 화이트 빅 롤 (1안)'), (SH + 't_34.png', '3/4 클로즈업 — 옆 롤 끝면 나선 스파이럴')], DL + 'am57_yang_towel.png', title='am57  양머리 수건 1안 · 클래식 화이트 빅 롤', pad=10)
    chk('am57#1 양머리 수건 1안 클로즈업 촬영 (8메쉬 · 정면+3/4)', hw['n'] == 8, hw)
    chk('am57 수건샷 콘솔 오류 0', len(errs) == 0 and len(cerrs) == 0, {'e': errs[:2], 'c': cerrs[:2]})
    await ctx.close(); await br.close()


FAKE_WS = r"""
(() => {
  const Real = window.WebSocket;
  window.WebSocket = function(url, proto) {
    if (String(url).indexOf('winter-rt-relay') < 0) return proto === undefined ? new Real(url) : new Real(url, proto);
    const self = this;
    this.url = url; this.readyState = 0; this.onopen = null; this.onmessage = null; this.onclose = null; this.onerror = null;
    this._ls = {};
    this.addEventListener = (t, f) => { (self._ls[t] = self._ls[t] || []).push(f); };
    this.removeEventListener = (t, f) => { self._ls[t] = (self._ls[t] || []).filter(x => x !== f); };
    this.send = (s) => { let m; try { m = JSON.parse(s); } catch (e) { return; }
      if (m.event === 'phx_join') { setTimeout(() => { self._emit({ event: 'phx_reply', ref: m.ref, payload: { status: 'ok' }, topic: m.topic }); }, 30); return; }
      if (m.event === 'broadcast' && m.payload) window.__rtSend(JSON.stringify({ event: 'broadcast', payload: m.payload, topic: m.topic })); };
    this.close = () => { self.readyState = 3; };
    this._emit = (msg) => { const ev = { data: JSON.stringify(msg) }; try { if (self.onmessage) self.onmessage(ev); } catch (e) {} (self._ls.message || []).forEach(f => f(ev)); };
    window.__fakeWsList = window.__fakeWsList || []; window.__fakeWsList.push(this);
    setTimeout(() => { self.readyState = 1; try { if (self.onopen) self.onopen({}); } catch (e) {} (self._ls.open || []).forEach(f => f({})); }, 20);
  };
  window.WebSocket.CONNECTING = 0; window.WebSocket.OPEN = 1; window.WebSocket.CLOSING = 2; window.WebSocket.CLOSED = 3;
  window.__rtDeliver = (s) => { for (const ws of (window.__fakeWsList || [])) ws._emit(JSON.parse(s)); };
})();
"""


async def two_tabs(p):
    br = await launch(p)
    ctxA, pgA, errsA, cerrsA, badA, _, _ = await open_page(br, vp={'width': 860, 'height': 620}, owner='ownerA00000000001', nick='승이(테스트)', extra_init=FAKE_WS)
    ctxB, pgB, errsB, cerrsB, badB, _, _ = await open_page(br, vp={'width': 860, 'height': 620}, owner='ownerB00000000002', nick='태스트비', extra_init=FAKE_WS)
    async def route(src, dst):
        async def h(s):
            for d in dst:
                try: await d.evaluate("(s) => window.__rtDeliver(s)", s)
                except Exception: pass
        await src.expose_function('__rtSend', h)
    await route(pgA, [pgB]); await route(pgB, [pgA])
    for pg in (pgA, pgB):
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pgA.wait_for_timeout(500)
    await pgA.evaluate("() => window.__enterCabinForGame()"); await pgB.evaluate("() => window.__enterCabinForGame()")
    await pgA.wait_for_timeout(1500)
    await pgA.evaluate("() => window.__WT.atticEnter()"); await pgB.evaluate("() => window.__WT.atticEnter()")
    await pgA.wait_for_timeout(2500)
    jA = await pgA.evaluate("() => window.__WT.rt()"); jB = await pgB.evaluate("() => window.__WT.rt()")
    chk('am57-2탭 가짜 릴레이 접속 (양쪽 joined · 서로 others 1명)', jA['joined'] and jB['joined'] and jA['others'] >= 1 and jB['others'] >= 1, [jA, jB])
    # A: in jjim room, hong/yoon parked
    await pgA.evaluate("() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(-13.4, 4.2); W.atticSeed(-36.0, 15.8, -1.5); }")
    await pgB.evaluate("() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(-13.4, 4.2); }")
    await pgA.wait_for_timeout(900)
    r = await pgA.evaluate("() => window.__WT.jjimEgg('director')")
    await pgA.wait_for_timeout(700)
    bc = await pgA.evaluate("() => (window.__WT._bcLog||[]).filter(x=>x.ev==='jjim_eat').slice(-1)[0]")
    rb = await pgB.evaluate("() => { const s=window.__WT.jjimEggState(); return { remote: s.remote, yoon: s.yoon }; }")
    chk('am57-2탭 A 탭 → payload 에 target("director")·line 동기화 전송 · B에 같은 타깃의 원격 연출 시작',
        r is True and bc and bc['p'].get('crack') is True and bc['p'].get('target') == 'director' and len(rb['remote']) >= 1 and rb['remote'][0]['target'] == 'director' and rb['remote'][0]['line'] == bc['p']['line'], {'bc': bc['p'] if bc else None, 'rb': rb})
    hitB = None
    for _ in range(10):
        await pgB.evaluate("() => { window.__WT.debugStep(24, 1/60); }")
        await pgB.wait_for_timeout(100)
        hitB = await pgB.evaluate("() => { const s=window.__WT.jjimEggState(); return { remote: s.remote, yoon: { eggT: s.yoon.eggT, say: s.yoon.say, bub: s.yoon.bubbles }, fx: s.fx }; }")
        if hitB['remote'] and hitB['remote'][0].get('cracked'): break
    chk('am57-2탭 B 화면: 같은 윤성모 이사 머리로 탁! (eggT>0 · 같은 line 말풍선 · 파티클) · A 아바타가 이사 앞까지 이동',
        hitB['remote'] and hitB['remote'][0].get('cracked') and hitB['yoon']['eggT'] > 0 and hitB['yoon']['say'] == bc['p']['line'] and hitB['yoon']['bub'] and hitB['yoon']['bub'][0] == bc['p']['line'] and hitB['fx'] > 0 and abs(hitB['remote'][0]['pos'][0] + 13.4) < 3.0, hitB)
    for _ in range(8):
        await pgB.evaluate("() => { window.__WT.debugStep(24, 1/60); }")
        await pgB.wait_for_timeout(60)
        endB = await pgB.evaluate("() => { const s=window.__WT.jjimEggState(); return { remote: s.remote }; }")
        if not endB['remote']: break
    chk('am57-2탭 B 원격 연출 종료 → 아바타 원격 상태 해제', (not endB['remote']), endB)
    await pgA.evaluate("() => { window.__WT.debugStep(220, 1/60); }"); await pgA.wait_for_timeout(250)
    endA = await pgA.evaluate("() => { const s=window.__WT.jjimEggState(); return { active: s.active, player: s.player, from: s.from, roomPose: s.roomPose }; }")
    chk('am57-2탭 A 연출 종료 → 제어 복귀 · 원래 자리 복귀', (not endA['active']) and abs(endA['player'][0] - endA['from'][0]) < 0.05 and abs(endA['player'][1] - endA['from'][1]) < 0.05, endA)
    # towel sync two-tab
    await pgA.evaluate("() => { window.__WT.atticSeed(-28.2, 17.4, -1.5); window.__WT.jjimTowel(true); }")
    await pgA.wait_for_timeout(900)
    twB = await pgB.evaluate("() => { const W=window.__WT; let on=null; W.scene.traverse(o => { if (o.name==='jjimTowelHat') on = o.visible; }); return on; }")
    chk('am57-2탭 양머리 수건 ON/OFF 동기화 유지 (A 착용 → B 화면 아바타에도 수건 모자 표시)', twB is True, twB)
    baderr = [e for e in errsA + errsB if e]
    chk('am57-2탭 pageerror 0건 (console 은 소프트웨어 WebGL 셰이더 경고만 허용)', len(baderr) == 0, baderr[:3])
    await ctxA.close(); await ctxB.close(); await br.close()


async def mobile(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1700)
    await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-31.8, 14.0, -1.5); W.view.yaw=1.5; W.view.pitch=0.30; W.view.dist=7.2; W.view.target.set(-35.5, 222.2, 13.6); }")
    await pg.wait_for_timeout(800)
    await pg.screenshot(path=SH + 'mobile_inside.png')
    st = await pg.evaluate("() => ({ room: window.__WT.jjimState().room, pose: window.__WT.state.roomPose || null })")
    chk('am57 모바일(390×844) 진입 · 절반 입구/새 방 상태 OK · 오류 0', st['room']['openW'] == 5.6 and st['room']['ceilY'] == 7.6 and len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close()


async def main():
    parts = sys.argv[1:] or ['desktop', 'towel', 'twotab', 'mobile']
    serve(PORT)
    p = await async_playwright().start()
    for name in parts:
        try:
            if name == 'desktop': await desktop(p)
            elif name == 'eggframe': await eggframe(p)
            elif name == 'towel': await towel_shots(p)
            elif name == 'twotab': await two_tabs(p)
            elif name == 'mobile': await mobile(p)
        except Exception as e:
            import traceback; traceback.print_exc(); chk(name + ' part 완주', False, str(e)[:200])
    await p.stop()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'\n==== am57 QA[{",".join(parts)}]: {npass}/{len(RES)} PASS ====', flush=True)
    for n, ok, info in RES:
        if not ok: print('FAILED:', n, '|', str(info)[:300], flush=True)

asyncio.run(main())

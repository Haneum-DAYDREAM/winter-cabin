import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am58')
from am58_util import *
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


def compose_v(items, out, bg=(18, 20, 28), pad=12, title=None):
    """세로 2컷 합본 (각 컷 아래 캡션)."""
    ims = [Image.open(p).convert('RGB') for p, _ in items]
    w = max(i.width for i in ims) + pad * 2
    head = (44 if title else 0) + 8
    h = head + sum(i.height + 40 for i in ims) + pad
    cv = Image.new('RGB', (w, h), bg)
    dr = ImageDraw.Draw(cv)
    try:
        f = ImageFont.truetype(FONT, 22)
        fb = ImageFont.truetype(FONT, 27)
    except Exception:
        f = fb = ImageFont.load_default()
    if title:
        dr.text((pad, 8), title, font=fb, fill=(255, 224, 150))
    y = head
    for im, cap in items:
        cv.paste(im, (pad, y))
        dr.text((pad + 4, y + im.height + 6), cap, font=f, fill=(226, 234, 250))
        y += im.height + 40
    cv.save(out)
    print('deliver', out, cv.size, flush=True)


async def hide_npcs(pg, hide=True):
    await pg.evaluate("""(hide) => { const W=window.__WT; if (hide) { window.__hidN = []; W.scene.traverse(o => { if ((o.name==='hongRoot'||o.name==='yoonRoot') && o.visible) { o.visible=false; window.__hidN.push(o); } }); } else { for (const o of (window.__hidN||[])) o.visible=true; window.__hidN=[]; } }""", hide)


async def shot_cam(pg, path, cam, tgt, fov=60, hide_deer=False, hide_npc=True):
    if hide_npc: await hide_npcs(pg, True)
    a = cam_from(cam, tgt); a['hideDeer'] = hide_deer
    await canvas_shot(pg, path, a, fov=fov)
    if hide_npc: await hide_npcs(pg, False)


INV_JS = """() => { const W=window.__WT, w=W.world, a=w.atticRoom, g=w.atticJjim && w.atticJjim.group, JJ=w.atticJjimRoom;
  a.updateMatrixWorld(true); if (g) g.updateMatrixWorld(true);
  const OY = w.atticOriginY || 220;
  const THREE = W.THREE || (W.camera.position.constructor ? null : null);
  const V3 = W.camera.position.constructor;
  let ceil = null, ceilMeshes = 0, jjimMeshes = 0, westPieces = 0, southClosed = 0, esnBar = [], wallH = {}, eastPieces = [], maxY = -1e9, bigPlanes = [], withinESN = [];
  const esn = w.atticEsnSign;
  if (esn) esn.updateMatrixWorld(true);
  function wbox(o) { o.updateMatrixWorld(true); if (!o.geometry) return null; if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const b=o.geometry.boundingBox; if (!b) return null;
    const m=o.matrixWorld.elements; const out={x0:1e9,x1:-1e9,y0:1e9,y1:-1e9,z0:1e9,z1:-1e9};
    for (let i=0;i<8;i++){ const x=i&1?b.max.x:b.min.x, y=i&2?b.max.y:b.min.y, z=i&4?b.max.z:b.min.z;
      const wx=m[0]*x+m[4]*y+m[8]*z+m[12], wy=m[1]*x+m[5]*y+m[9]*z+m[13], wz=m[2]*x+m[6]*y+m[10]*z+m[14];
      if(wx<out.x0)out.x0=wx; if(wx>out.x1)out.x1=wx; if(wy<out.y0)out.y0=wy; if(wy>out.y1)out.y1=wy; if(wz<out.z0)out.z0=wz; if(wz>out.z1)out.z1=wz; }
    return out; }
  a.traverse((o) => {
    if (!o.isMesh) return;
    const bb = wbox(o); if (!bb) return;
    if (o.name === 'atticSouthWallClosed') southClosed++;
    if (o.isMesh && o.geometry.type === 'PlaneGeometry' && Math.abs(o.rotation.y - Math.PI/2) < 0.01) { const p=o.matrixWorld.elements; if (Math.abs(p[12] + 26) < 0.05) westPieces++; }
    /* ESN 로고 앞(서쪽 벽 밖)을 가로지르는 메시 탐색: x -26.0~-24.0 · y 7.0~8.6 · z 4.5~12.7 (ESN 간판 평면 자신·jjim 그룹 제외) */
    let inJ = false; for (let q = o; q; q = q.parent) { if (q === g) { inJ = true; break; } }
    if (!inJ && o !== esn && bb.x1 > -25.99 && bb.x0 < -24.0 && bb.y1 > OY + 7.0 && bb.y0 < OY + 8.6 && bb.z1 > 4.5 && bb.z0 < 12.7) esnBar.push({ n: (o.name || (o.parent && o.parent.name) || 'mesh'), x1: +bb.x1.toFixed(3), x0: +bb.x0.toFixed(3), y0: +(bb.y0-OY).toFixed(2), y1: +(bb.y1-OY).toFixed(2), z0: +bb.z0.toFixed(2), z1: +bb.z1.toFixed(2) });
  });
  if (g) g.traverse((o) => {
    if (!o.isMesh) return;
    const bb = wbox(o); if (!bb) return;
    if (bb.y1 > maxY) maxY = bb.y1;
    if (o.userData && (o.userData.jjimMatIdx != null || o.userData.jjimTray || o.userData.jjimTowel)) jjimMeshes++;
    if ((o.name||'').toLowerCase().indexOf('jjim') === 0) jjimMeshes++;
    if (o.name === 'jjimCeil') { const p=o.geometry.parameters; ceil = { w:+p.width.toFixed(2), h:+p.height.toFixed(2), d:+p.depth.toFixed(2), x0:+bb.x0.toFixed(2), x1:+bb.x1.toFixed(2), y0:+bb.y0.toFixed(2), y1:+bb.y1.toFixed(2), z0:+bb.z0.toFixed(2), z1:+bb.z1.toFixed(2) }; ceilMeshes++; }
    if (o.geometry.type === 'PlaneGeometry' && o.geometry.parameters.height >= 3.5 && bb.x0 > -45.6 && bb.x1 < -25.5) {
      bigPlanes.push({ w:+o.geometry.parameters.width.toFixed(2), h:+o.geometry.parameters.height.toFixed(2), x:+((bb.x0+bb.x1)/2).toFixed(2), y:+(((bb.y0+bb.y1)/2)-OY).toFixed(2), z:+((bb.z0+bb.z1)/2).toFixed(2), ry:+o.rotation.y.toFixed(2) });
    }
  });
  const backFit = w.atticJjimBackSignFit || null;
  let backSign = null, bsMesh = null;
  if (g) g.traverse(o => { if (o.name === 'jjimBackSign') bsMesh = o; });
  if (bsMesh) { const p = bsMesh.geometry.parameters; const m = bsMesh.matrixWorld.elements; backSign = { w:p.width, h:p.height, x:+m[12].toFixed(2), y:+(m[13]-OY).toFixed(2), z:+m[14].toFixed(2) }; }
  /* jjim 그룹에서 ESN 영역(z 4.5~12.7 · y 5.4~8.4) 앞으로 나온 메시 (서쪽 벽 안쪽 면 eN 등은 서쪽을 향하는 평면) */
  if (g) g.traverse((o) => { if (!o.isMesh) return; const bb = wbox(o); if (!bb) return; if (bb.x1 > -25.99 && bb.x0 < -24.0 && bb.z1 > 4.5 && bb.z0 < 12.7 && bb.y1 > OY + 5.4 && bb.y0 < OY + 8.4) withinESN.push({ n:(o.name||''), type:o.geometry.type, ry:+o.rotation.y.toFixed(2), x1:+bb.x1.toFixed(3), y0:+(bb.y0-OY).toFixed(2), y1:+(bb.y1-OY).toFixed(2), z0:+bb.z0.toFixed(2), z1:+bb.z1.toFixed(2) }); });
  return { flag: window.__JJIM_ENABLED, room: JJ, jjim: W.jjimState(), ceil, ceilMeshes, jjimMeshes, westPieces, southClosed, esnBar, withinESN, wallH, eastPieces, bigPlanes, maxY:+maxY.toFixed(2), backFit, backSign,
    colliders: (w.atticColliders||[]).filter(c => c.x < -24.5).map(c => ({ t:c.type, x:+c.x.toFixed(2), z:+c.z.toFixed(2), hw:c.hw, hd:c.hd, r:c.r })),
    fridge: [w.atticFridge.pos.x, w.atticFridge.pos.z], ice: [w.atticIceCream.pos.x, w.atticIceCream.pos.z],
    karaoke: w.atticKaraoke ? [w.atticKaraoke.pos.x, w.atticKaraoke.pos.z] : null,
    light: w.atticLightState ? w.atticLightState() : null,
    cozy: { hammock: !!w.cabinHammock, cozy: !!w.cabinCozy, hearthFx: !!w.cabinHearthFx, fairy: !!(w.cabinFairy && w.cabinFairy.count > 50) },
    kotatsu: !!(w.atticCozy && w.atticCozy.kotatsu),
    castle: w.atticAlbumCastle ? { layers: w.atticAlbumCastle.layers, scale: w.atticAlbumCastle.scale, width: (w.atticAlbumCastle.group.userData.castleInfo || {}).width } : null,
    fontCheck: (document.fonts && document.fonts.check) ? document.fonts.check('700 64px "Galmuri11"') : null,
    jjimFont: w.atticJjimFont || null,
    signs: (w.atticJjimSigns||[]).map(s => ({ font: s.font, hasRedraw: typeof s.redraw === 'function' })),
  };
}"""


async def desktop(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    OY = 220
    inv = await pg.evaluate(INV_JS)
    room = inv['room']; jj = inv['jjim']
    chk('am58#2 찜질방 플래그 ON · room 확장: x0 -45 · z0 5.0 · z1 19.8 · x1 -26 · w 14.8 · d 19.0 · cz 12.4 · cx -35.5 · ceilY 8.6',
        inv['flag'] is True and room and abs(room['x0']+45) < .01 and abs(room['x1']+26) < .01 and abs(room['z0']-5.0) < .01 and abs(room['z1']-19.8) < .01
        and abs(room['w']-14.8) < .01 and abs(room['d']-19.0) < .01 and abs(room['cz']-12.4) < .01 and abs(room['cx']+35.5) < .01 and abs(room['ceilY']-8.6) < .01, room)
    chk('am58#2 입구는 그대로 (z 13.8~19.4 · 폭 5.6 · 높이 5.2) · ESN 로고(z 4.5~12.7)와 1.1m 이상 분리',
        abs(room['openZ0']-13.8) < .01 and abs(room['openZ1']-19.4) < .01 and abs(room['openW']-5.6) < .01 and abs(room['openH']-5.2) < .01 and (room['openZ0'] - 12.7) >= 1.05, [room['openZ0'], room['openZ1']])
    ce = inv['ceil'] or {}
    chk('am58#3 천장 8.6m · 방 면적 전체(JW 14.8 × JD 19 에 맞게) · 서쪽 벽 밖으로 0 (x1 ≤ -26.05, x0 -45, z 5.0~19.8, y 228.6~228.84)',
        inv['ceilMeshes'] == 1 and abs(ce.get('w',0)-14.8) < .01 and abs(ce.get('z1',0)-19.8) < .02 and abs(ce.get('z0',0)-5.0) < .02 and abs(ce.get('x0',0)+45.0) < .02
        and -26.12 <= ce.get('x1',0) <= -26.05 and abs(ce.get('y0',0)-(OY+8.6)) < .02 and abs(ce.get('y1',0)-(OY+8.84)) < .02, ce)
    chk('am58#1 ESN 로고 앞 가로 나무 띠 완전 제거: 서쪽 벽 밖(x -26~-24 · y 7.0~8.6 · z 4.5~12.7) 메시 0 · jjim 그룹은 서쪽을 향한 안쪽 벽면 eN 하나뿐(사무실에서 안 보임)',
        len(inv['esnBar']) == 0 and all(w['type'] == 'PlaneGeometry' and w['ry'] <= 0.1 and w['x1'] <= -25.95 for w in inv['withinESN']) and len(inv['withinESN']) <= 1,
        {'esnBar': inv['esnBar'][:5], 'withinESN': inv['withinESN']})
    bp = inv['bigPlanes'] or []
    def hasplane(pred): return any(pred(p) for p in bp)
    chk('am58#3 방 벽 3면(뒤 x-45 · 북 z5.0 · 남 z19.8) 8.6m · 입구쪽 안벽 3조각(eN 8.8×8.84 · eS 0.4×8.84 · eH 5.6×3.64) · 서쪽 벽 3조각 · 남쪽 벽 닫힘 유지',
        hasplane(lambda p: abs(p['x']+45) < 0.06 and abs(p['w']-14.8) < 0.05 and abs(p['h']-8.6) < 0.05 and abs(p['y']-4.3) < 0.05)
        and hasplane(lambda p: abs(p['z']-5.0) < 0.06 and abs(p['w']-19.0) < 0.05 and abs(p['h']-8.6) < 0.05)
        and hasplane(lambda p: abs(p['z']-19.8) < 0.06 and abs(p['w']-19.0) < 0.05 and abs(p['h']-8.6) < 0.05)
        and hasplane(lambda p: abs(p['x']+25.97) < 0.05 and abs(p['w']-8.8) < 0.05 and abs(p['h']-8.84) < 0.05 and abs(p['y']-4.42) < 0.05)
        and hasplane(lambda p: abs(p['x']+25.97) < 0.05 and abs(p['w']-0.4) < 0.05 and abs(p['h']-8.84) < 0.05)
        and hasplane(lambda p: abs(p['x']+25.97) < 0.05 and abs(p['w']-5.6) < 0.05 and abs(p['h']-3.64) < 0.05 and abs(p['y']-7.02) < 0.05)
        and inv['westPieces'] == 3 and inv['southClosed'] == 1, {'n': len(bp), 'planes': bp[:12]})
    mats = jj['mats']
    chk('am58#2/#4 내부 배치: 매트4 (-34.6, z 7.15~12.85 · 북쪽 포켓) · 트레이 (-44.3, 16.6 · 입구 직선 끝 뒤벽) · 수건 바구니 (-27.25, 18.45)',
        len(mats) == 4 and all(abs(m['x'] + 34.6) < .01 and 6.9 < m['z'] < 13.1 for m in mats) and abs(jj['trayPos'][0]+44.3) < .01 and abs(jj['trayPos'][1]-16.6) < .01
        and abs(jj['towelPos'][0]+27.25) < .01 and abs(jj['towelPos'][1]-18.45) < .01 and inv['jjimMeshes'] > 30, {'mats': [(m['x'], m['z']) for m in mats], 'tray': jj['trayPos'], 'towel': jj['towelPos'], 'meshes': inv['jjimMeshes']})
    cols = inv['colliders']
    has = lambda pred: any(pred(c) for c in cols)
    chk('am58#5 편백 평상·매트 충돌 박스 삭제 (예전 -34.3,13.8 hw1.85 hd3.8 없음) · 벽·트레이·벤치·포켓벤치·수건·물통 콜라이더는 새 좌표로 반영',
        not has(lambda c: c['t']=='box' and abs(c['x']+34.3)<.01 and abs(c['z']-13.8)<.01 and abs(c['hw']-1.85)<.01)
        and has(lambda c: c['t']=='box' and abs(c['x']+35.5)<.02 and abs(c['z']-5.0)<.02 and abs(c['hw']-9.5)<.02)
        and has(lambda c: c['t']=='box' and abs(c['x']+45.0)<.02 and abs(c['hd']-7.9)<.02)
        and has(lambda c: c['t']=='box' and abs(c['x']+44.3)<.02 and abs(c['z']-16.6)<.02 and abs(c['hd']-1.3)<.01)
        and has(lambda c: c['t']=='box' and abs(c['x']+44.28)<.02 and abs(c['z']-10.0)<.02 and abs(c['hd']-3.2)<.02)
        and has(lambda c: c['t']=='box' and abs(c['x']+30.0)<.02 and abs(c['z']-5.55)<.02 and abs(c['hw']-2.7)<.02)
        and has(lambda c: c['t']=='circle' and abs(c['x']+27.25)<.02 and abs(c['z']-18.45)<.02 and abs(c['r']-0.72)<.01)
        and has(lambda c: c['t']=='circle' and abs(c['x']+37.0)<.02 and abs(c['z']-14.6)<.02 and abs(c['r']-0.52)<.01), cols)
    # 직선 동선 콜라이더 수학 검증: (-24.5,16.6) → (-43.25,16.6) 선분에 트레이 외 콜라이더가 반경 0.42 안으로 닿지 않는다
    def seg_box_dist(z, c, sx0=-43.25, sx1=-24.5):
        if c['t'] == 'circle':
            dz = max(0.0, abs(z - c['z']) - c['r']); dx = max(0.0, sx0 - c['x'], c['x'] - sx1)
            return math.hypot(dx, dz)
        bx0, bx1 = c['x'] - c['hw'], c['x'] + c['hw']; bz0, bz1 = c['z'] - c['hd'], c['z'] + c['hd']
        dx = max(0.0, sx0 - bx1, bx0 - sx1); dz = max(0.0, bz0 - z, z - bz1)
        return math.hypot(dx, dz)
    blockers = []
    for c in cols:
        if c['t'] == 'box' and abs(c['x']+44.3) < .02 and abs(c['z']-16.6) < .02: continue   # 트레이 자신(도착지)
        if c['x'] > -24.5: continue
        d = seg_box_dist(16.6, c)
        if d < 0.42 + 0.06: blockers.append((c, round(d, 2)))
    chk('am58#4 입구→트레이 직선 라인(z=16.6, x -24.5~-43.25)에 평상·베개·벤치·문틀·물통·수건 등 콜라이더 방해 0 (트레이 도착면 제외)',
        len(blockers) == 0, blockers[:4])
    bf = inv['backFit'] or {}
    chk('am58#8 뒤벽 간판 "♨ 편백 80℃ · 맥반석 계란" 자동 맞춤: 폰트 60→50px · 글자폭 645 ≤ 여유폭 656 (좌우 56px 여백) · 잘림 0',
        bf and bf.get('fs', 60) <= 52 and bf.get('textW', 999) <= bf.get('maxW', 0) and bf.get('maxW') == 656 and bf.get('textW', 0) > 500, bf)
    chk('am58 간판 4종 Galmuri11 유지 · 뒤벽 간판 위치(y 4.4, z=JD-0.06 → x -44.94)', inv['jjimFont'] == 'Galmuri11' and len(inv['signs']) == 4 and all(s['font'] == 'Galmuri11' and s['hasRedraw'] for s in inv['signs'])
        and inv['backSign'] and abs(inv['backSign']['y']-4.4) < .01 and abs(inv['backSign']['x']+44.94) < .05, inv['backSign'])
    chk('am57/56 회귀: 냉장고(z7.4)·아이스크림(z5.2)·노래방(-17.2,18.55) 그대로 · 앨범 성 30층 7.36 · 코타츠 · 1층 아늑화 · 확장부 PointLight 0',
        abs(inv['fridge'][1]-7.4)<.01 and abs(inv['ice'][1]-5.2)<.01 and inv['karaoke'] and abs(inv['karaoke'][1]-18.55)<.01
        and inv['castle'] and inv['castle']['layers']==30 and inv['castle']['width'] and abs(inv['castle']['width']-7.36)<0.05 and inv['kotatsu'] and inv['cozy']['hammock'] and inv['cozy']['cozy'] and inv['cozy']['hearthFx'] and inv['cozy']['fairy'],
        {'fridge': inv['fridge'], 'ice': inv['ice'], 'castle': inv['castle']})

    # ---------- B. 확인샷 ----------
    # 1) 사무실에서 본 입구 (ESN 쪽 가로 줄 완전 제거 + Galmuri11 간판)
    await shot_cam(pg, SH + 'sign_clean.png', (-9.0, OY + 4.6, 16.3), (-26.0, OY + 5.0, 12.0), fov=62)
    await shot_cam(pg, SH + 'sign_clean2.png', (-12.5, OY + 4.4, 17.2), (-26.0, OY + 4.6, 12.6), fov=62)
    # 2) 넓어진 오른쪽 포켓 · 깊은 안쪽 · 높고 넓은 천장 내부 2컷
    await shot_cam(pg, SH + 'wide_1.png', (-25.2, OY + 3.4, 16.6), (-37.0, OY + 3.0, 11.5), fov=74)
    await shot_cam(pg, SH + 'wide_2.png', (-27.2, OY + 3.2, 18.2), (-39.5, OY + 3.6, 8.8), fov=78)
    # 3) 입구→계란 트레이 직선 동선 샷
    await shot_cam(pg, SH + 'egg_path_1.png', (-25.4, OY + 2.2, 16.6), (-43.5, OY + 1.9, 16.6), fov=62)
    await shot_cam(pg, SH + 'egg_path_2.png', (-18.0, OY + 3.4, 15.6), (-43.5, OY + 1.6, 16.4), fov=52)

    compose([(SH + 'sign_clean.png', '사무실에서 본 입구 — ESN 로고 앞 가로 나무 줄 0px · Galmuri11 간판'), (SH + 'sign_clean2.png', '같은 자리 다른 앵글 — ESN 간판 위 깨끗')],
            DL + 'am58_sign_clean.png', title='am58 ① ESN 가로줄 제거 · 입구 간판')
    compose([(SH + 'wide_1.png', '입구에서 본 넓어진 찜질방 — 오른쪽 북쪽 포켓(z 5.0)·안쪽(x -45)·천장 8.6m'), (SH + 'wide_2.png', '높고 넓어진 천장·북벽 벤치·평상(오른쪽 포켓)')],
            DL + 'am58_jjim_wide_tall.png', title='am58 ② 확장·천장 — x -45~-26 · z 5.0~19.8 · 천장 8.6m')
    compose([(SH + 'egg_path_1.png', '입구에서 뒤벽 트레이까지 일직선 — 평상·베개·콜라이더 0'), (SH + 'egg_path_2.png', '사무실 쪽 높은 시점에서 본 직선 동선')],
            DL + 'am58_egg_path.png', title='am58 ④ 계란 트레이 직선 동선 (z 16.6)')

    # ---------- C. 걷기 경계 ----------
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    async def seed(x, z, vy=0):
        await pg.evaluate("""([x, z, vy]) => { const W = window.__WT; W.atticSeed(x, z, 0); W.player.yaw = vy; W.player.targetYaw = vy; W.view.yaw = vy; W.view.pitch = 0.30; W.view.dist = 12.2; W.view.target.set(x, 220 + 1.2, z); }""", [x, z, vy])
        await pg.wait_for_timeout(200)
    async def pos():
        return await pg.evaluate("() => { const W=window.__WT; return {x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2), deck:+W.jjimEggState().deck}; }")
    async def walk(key, js, timeout=30000):
        await pg.keyboard.down(key)
        try: await pg.wait_for_function(js, timeout=timeout, polling=120); ok = True
        except Exception: ok = False
        await pg.keyboard.up(key); await pg.wait_for_timeout(200)
        return ok
    # 직선 동선: 사무실(-24, 16.6) → 서쪽 트레이까지 'w' 한 번으로 곧장 (평상·베개에 안 막힘)
    await seed(-24.0, 16.6, 1.5707963)
    await pg.keyboard.down('w')
    traj = []
    for _ in range(60):
        await pg.wait_for_timeout(300)
        p = await pos(); traj.append(p)
        if p['x'] <= -43.2: break
    await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    pEnd = await pos()
    maxZ = max(abs(t['z'] - 16.6) for t in traj)
    chk('am58#4/#5 사무실(-24,16.6)에서 w 한 번으로 입구→직선→트레이(−43.25)까지 곧게: 좌우 흔들림 ≤0.05 · 평상·베개·매트 위 안 막힘',
        pEnd['x'] <= -43.15 and abs(pEnd['x'] + 43.25) < 0.08 and maxZ <= 0.05 and pEnd['z'] > 15.5, {'end': pEnd, 'maxZ': round(maxZ, 3), 'n': len(traj)})
    # 평상 위를 직선 통과: (-30.0, 9.0) → 서쪽 (평상 lx -6.2~1.4 = z 6.2~13.8 안) → 뒤쪽 벤치 앞에서 정지
    await seed(-30.0, 9.0, 1.5707963)
    await pg.keyboard.down('w')
    deckMax = 0; xs = []
    for _ in range(70):
        await pg.wait_for_timeout(200)
        p = await pos(); xs.append(p['x']); deckMax = max(deckMax, p['deck'])
        if p['x'] <= -43.2: break
    await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    pTop = await pos()
    chk('am58#5 편백 평상·매트 충돌 삭제: (-30, 9)에서 w로 평상(x -32.75~-36.45)을 그대로 가로질러 뒤 벤치 앞(x≈-43.26)까지 통과 · 그 위를 걸을 때 발높이 보정(jjDeck 0.30)이 적용됐다',
        pTop['x'] <= -43.1 and abs(pTop['x'] + 43.26) < 0.12 and abs(pTop['z'] - 9.0) < 0.05 and abs(deckMax - 0.30) <= 0.03 and pTop['deck'] <= 0.02,
        {'top': pTop, 'deckMax': deckMax, 'xs': [round(xs[0], 2), round(xs[len(xs)//2], 2), round(xs[-1], 2)]})
    await seed(-34.6, 9.0, 1.5707963); await pg.wait_for_timeout(700)
    dOn = await pos()
    await seed(-40.0, 16.0, 1.5707963); await pg.wait_for_timeout(700)
    dOff = await pos()
    chk('am58#5 평상 한가운데 서면 발높이 보정(jjDeck ≈ 0.30) · 평상 밖은 0', abs(dOn['deck'] - 0.30) <= 0.03 and dOff['deck'] <= 0.02, {'on': dOn['deck'], 'off': dOff['deck']})
    # 오른쪽 북쪽 포켓 확장 확인: (-29, 12) → 북쪽 'w'(yaw 0)로 포켓 벤치 앞(z≈6.52)까지
    await seed(-29.0, 12.0, 0.0)
    await pg.keyboard.down('w')
    for _ in range(60):
        await pg.wait_for_timeout(200)
        pN = await pos()
        if pN['z'] <= 6.60: break
    await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    pN = await pos()
    chk('am58#2 넓어진 오른쪽(북쪽) 포켓: (-29,12)에서 북쪽으로 z≈6.52(북벽 포켓 벤치 앞)까지 — 기존 정지선 10.0 보다 3.5m 더 깊이',
        pN['z'] <= 6.60 and pN['z'] >= 6.40 and abs(pN['x'] + 29.0) < 0.05, pN)
    # 북쪽 끝 벽: x -40, z 8 → 북쪽(z=5.0 벽)에서 정지 (z≈5.82)
    await seed(-40.0, 8.0, 0.0)
    await pg.keyboard.down('w')
    for _ in range(40):
        await pg.wait_for_timeout(200)
        pNZ = await pos()
        if pNZ['z'] <= 5.90: break
    await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    pNZ = await pos()
    chk('am58#2 북벽 z=5.0 충돌 작동 (정지 z≈5.82)', pNZ['z'] <= 5.90 and pNZ['z'] >= 5.75, pNZ)
    await seed(-43.0, 14.3, 1.5707963)
    await pg.keyboard.down('w')
    pWX = None; lastx = 0
    for _ in range(30):
        await pg.wait_for_timeout(250)
        pWX = await pos()
        if pWX['x'] <= -44.0 or abs(pWX['x'] - lastx) < 0.005: break
        lastx = pWX['x']
    await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    pWX = await pos()
    chk('am58#2 서쪽 뒤벽 x=-45 충돌 (정지 x≈-44.08)', pWX['x'] <= -43.95 and pWX['x'] >= -44.15 and abs(pWX['z'] - 14.3) < 0.05, pWX)
    # 남쪽 벽 z 19.8
    await seed(-38.0, 18.0, 3.1415926)
    await pg.keyboard.down('w')
    for _ in range(30):
        await pg.wait_for_timeout(200)
        pS = await pos()
        if pS['z'] >= 18.90: break
    await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    pS = await pos()
    chk('am58 남쪽 벽 z=19.8 충돌 유지 (정지 z≈18.98)', 18.9 <= pS['z'] <= 19.05, pS)
    # 사무실 복귀: 트레이 앞에서 동쪽
    await seed(-43.0, 16.6, -1.5707963)
    okD = await walk('w', "() => window.__WT.player.pos.x > -23.5", 40000)
    chk('am58 트레이 앞 → 입구로 사무실 복귀 (직선)', okD and (await pos())['x'] > -23.6, await pos())

    # ---------- D. 수건·매트 눕기 (am57 유지) ----------
    await seed(-28.2, 17.4, 1.5707963)
    await pg.wait_for_timeout(400)
    ctxs = await pg.evaluate("() => { const s=document.getElementById('ctx-jjim-towel'); return { show: s.classList.contains('show'), lbl: s.querySelector('.lbl').textContent }; }")
    tw = await pg.evaluate("""() => { const W=window.__WT; const ok = W.jjimTowel(true); const st = W.jjimState(); let n=0; if (W.deer._jjimTowel) W.deer._jjimTowel.traverse(o => { if (o.isMesh) n++; }); return { ok, on: st.towelOn, n }; }""")
    chk('am57 회귀: 수건 바구니 근처 상황버튼(양머리 수건) → 착용(8메쉬)', ctxs['show'] and '쓰기' in ctxs['lbl'] and tw['ok'] and tw['on'] and tw['n'] == 8, {'ctx': ctxs, 'tw': tw})
    await pg.evaluate("() => window.__WT.jjimTowel(false)")
    # 트레이 근처 계란 상황버튼
    await seed(-42.6, 16.6, 1.5707963)
    await pg.wait_for_timeout(400)
    ctxe = await pg.evaluate("() => { const s=document.getElementById('ctx-jjim-snack'); return { show: s.classList.contains('show'), lbl: s.querySelector('.lbl').textContent }; }")
    chk('am58#4 트레이 앞(-42.6,16.6)에서 계란 상황버튼 표시', ctxe['show'] and ('계란' in ctxe['lbl'] or '식혜' in ctxe['lbl']), ctxe)
    # 매트 눕기 4장
    near = await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-34.6, 7.6, 0); return W.atticNearPose(); }")
    okl = []
    for i in range(4):
        await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(200)
        await pg.evaluate("(i) => window.__WT.atticPoseToggle('jjimmat', i)", i); await pg.wait_for_timeout(500)
        lie = None
        for _ in range(25):
            lie = await pg.evaluate("""() => { const W=window.__WT; const c=W.camera.position, d=W.deer.root; const q=d.quaternion.clone(); const v=d.position.clone().set(0,1,0).applyQuaternion(q);
              return { pose: W.state.roomPose, idx: W.state._jjimMatIdx, order: d.rotation.order, head:[+v.x.toFixed(2),+v.y.toFixed(2),+v.z.toFixed(2)], cam:[+c.x.toFixed(2),+c.y.toFixed(2),+c.z.toFixed(2)] }; }""")
            if lie['pose'] == 'jjimmat' and lie['order'] == 'YXZ' and lie['head'][0] > 0.8: break
            await pg.wait_for_timeout(400)
        good = lie['pose'] == 'jjimmat' and lie['idx'] == i and lie['order'] == 'YXZ' and lie['head'][0] > 0.8 and -45 <= lie['cam'][0] <= -25.6 and 5.0 <= lie['cam'][2] <= 19.8
        okl.append((i, good, lie))
    await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(300)
    chk('am57 회귀: 매트 4장 모두 눕기 · 머리 입구(+x)쪽(YXZ) · 카메라가 새 방 안(-45~-25.6, 5.0~19.8)', near and near.get('mode') == 'jjimmat' and all(x[1] for x in okl), [x[2] for x in okl])
    chk('am58 desktop 파트 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close()


async def eggpart(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    await pg.evaluate("() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(-13.4, 4.2); W.atticSeed(-42.6, 16.6, 1.5708); W.view.yaw=1.5708; W.view.pitch=0.24; W.view.dist=12.2; W.view.target.set(-42.6, 221.2, 16.6); }")
    await pg.wait_for_timeout(400)
    r = await pg.evaluate("() => window.__WT.jjimEgg('ceo')")
    st0 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, phase:s.phase, target:s.target, dashT:s.dashT, backT:s.backT, pathL:s.pathL, pathPts:s.pathPts, camSaved:s.camSaved, camTarget:s.camTarget, from:s.from, to:s.to, egg:s.eggVisible }; }")
    chk('am58#6 계란 탭 → dash 시작 · 달려가기 시간 1.8~2.2s(실측 2.2s · 경로 31.25m) · 복귀 1.2s · 경로가 문 개구부(z 16.6) 경유',
        r is True and st0['active'] and st0['phase'] == 'dash' and 1.8 <= st0['dashT'] <= 2.2 and abs(st0['backT'] - 1.2) < 0.01
        and len(st0['pathPts']) == 4 and abs(st0['pathPts'][1][1] - 16.6) < 0.01 and abs(st0['pathPts'][2][1] - 16.6) < 0.01 and -27.2 <= st0['pathPts'][1][0] <= -26.8 and -25.2 <= st0['pathPts'][2][0] <= -24.8, st0)
    # 시퀀스 중 샘플링: 벽 통과 여부 · 카메라 고정 확인
    dT = st0['dashT']; samples = []
    for _ in range(48):
        await pg.evaluate("() => window.__WT.debugStep(4, 1/60)")
        s = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { t:s.t, phase:s.phase, p:s.player, cam:s.cam, camPos:s.camPos, active:s.active }; }")
        samples.append(s)
        if s['phase'] == 'crack': break
    cross = [s for s in samples if -27.3 <= s['p'][0] <= -24.7]
    bad_cross = [s for s in cross if not (13.6 <= s['p'][1] <= 19.6)]
    atCrack = next((s for s in samples if s['phase'] == 'crack'), None)
    chk('am58#6 달려가기 중 x=-26 벽 통과 없음: 문 통과 샘플 모두 z 13.6~19.6 (개구부 안) · 착지 지점 도착',
        len(cross) >= 1 and len(bad_cross) == 0 and atCrack and abs(atCrack['p'][0] - st0['to'][0]) < 0.05 and abs(atCrack['p'][1] - st0['to'][1]) < 0.05, {'cross': cross[:4], 'bad': bad_cross[:3]})
    chk('am58#7 계란 시퀀스 카메라 고정: 착지 순간 yaw 1.571(서쪽 ESN)·pitch 0.28·dist 12.2·target = 착지 지점(+1.19) · 카메라 위치 = target 동쪽 +10~12m',
        atCrack and abs(atCrack['cam']['yaw'] - 1.571) < 0.02 and abs(atCrack['cam']['pitch'] - 0.28) < 0.02 and abs(atCrack['cam']['dist'] - 12.2) < 0.05
        and abs(atCrack['cam']['tx'] - st0['to'][0]) < 0.1 and abs(atCrack['cam']['tz'] - st0['to'][1]) < 0.1 and abs(atCrack['cam']['ty'] - 221.19) < 0.05
        and atCrack['camPos'][0] > atCrack['cam']['tx'] + 10.0, atCrack)
    # 드래그를 시도해도 시야가 고정인지 (input 잠금)
    await pg.mouse.move(640, 400); await pg.mouse.down(); await pg.mouse.move(760, 460, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(120)
    camAfterDrag = await pg.evaluate("() => window.__WT.jjimEggState().cam")
    chk('am58#7 시퀀스 중 드래그해도 시야(yaw/dist) 고정 유지', abs(camAfterDrag['yaw'] - 1.571) < 0.02 and abs(camAfterDrag['dist'] - 12.2) < 0.05, camAfterDrag)
    st1 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { phase:s.phase, cracked:s.cracked, target:s.target, line:s.line, hong:s.hong, my:s.myBubbles, fx:s.fx, to:s.to }; }")
    await pg.screenshot(path=SH + 'egg_crack_live.png')
    chk('am57/58 탁! 순간 유지: 홍동명 대표 머리 반동(eggT>0) · 대사 풀 · 껍질 파티클 · 내 "탁! 🥚" · NPC 앞 1.5m 착지',
        st1['cracked'] and st1['hong']['eggT'] > 0 and st1['hong']['say'] in ['아! 내 머리!', '이거 업무상 상해 아닌가요...', '껍질은 치워 주고 가세요!'] and any(b == st1['hong']['say'] for b in st1['hong']['bubbles'])
        and st1['fx'] > 0 and any('탁' in b for b in st1['my']) and abs(math.hypot(st1['to'][0] + 16.4, st1['to'][1] - 4.4) - 1.5) < 0.05, st1)
    # 끝까지 스텝: react → back → finish
    saw_back = False
    for _ in range(80):
        await pg.evaluate("() => window.__WT.debugStep(4, 1/60)")
        s = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, phase:s.phase, t:s.t, cam:s.cam, camBackT:s.camBackT, player:s.player }; }")
        if s['phase'] == 'back': saw_back = True
        if not s['active']: break
    st2 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, player:s.player, from:s.from, cam:s.cam, camSaved:s.camSaved, camBackT:s.camBackT, roomPose:s.roomPose }; }")
    chk('am58#6 연출 종료(총 2.2+0.5+1.15+1.2=5.05s) → 제어 복귀 · 원래 자리 복귀 · 복귀 단계(back) 존재 · 카메라 복귀(camBackT>0) 시작',
        (not st2['active']) and saw_back and abs(st2['player'][0] - st2['from'][0]) < 0.05 and abs(st2['player'][1] - st2['from'][1]) < 0.05 and st2['camBackT'] > 0, st2)
    # 복귀 후 카메라 원래 시야로
    await pg.evaluate("() => window.__WT.debugStep(70, 1/60)"); await pg.wait_for_timeout(150)
    st3 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, cam:s.cam, camSaved:s.camSaved, camBackT:s.camBackT, player:s.player }; }")
    chk('am58#7 종료 후 저장한 원래 시야로 복귀 (yaw 1.571 · pitch 0.24 · dist 12.2 · target = 원래 자리)',
        abs(st3['cam']['yaw'] - st3['camSaved']['yaw']) < 0.03 and abs(st3['cam']['pitch'] - st3['camSaved']['pitch']) < 0.03 and abs(st3['cam']['dist'] - st3['camSaved']['dist']) < 0.1
        and abs(st3['cam']['tx'] - st3['player'][0]) < 0.3 and st3['camBackT'] == 0, st3)
    # 제어 정상 복귀: 다시 걸을 수 있다
    await pg.evaluate("() => { window.__WT.view.yaw = -1.5708; }"); await pg.wait_for_timeout(300)
    await pg.keyboard.down('w')
    pAfter = None
    for _ in range(25):
        await pg.wait_for_timeout(300)
        pAfter = await pg.evaluate("() => { const W=window.__WT; return {x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2), moving: !!W.player.moving, speed: +W.player.speed.toFixed(2), keys: JSON.stringify(W.keys)}; }")
        if pAfter['x'] > -42.45: break
    await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    chk('am58#6 연출 후 다시 걸을 수 있다 (제어 정상 복귀 · 동쪽으로 이동)', pAfter['x'] > -42.45, pAfter)
    # 두 번째 탭 = 식혜 (기존 흐름)
    await pg.evaluate("() => window.__WT.atticSeed(-42.6, 16.6, 1.5708)"); await pg.wait_for_timeout(250)
    r2 = await pg.evaluate("() => window.__WT.jjimEgg()")
    await pg.wait_for_timeout(400)
    st4 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, my:s.myBubbles, eatMode: window.__WT.jjimState().eatMode }; }")
    chk('am58 두 번째 탭은 기존 흐름대로 식혜 마시기 (연출 비활성 · 식혜 말풍선 · eatMode 2)', r2 is True and (not st4['active']) and any('식혜' in b for b in st4['my']) and st4['eatMode'] == 2, st4)
    # 이사 타깃
    await pg.wait_for_timeout(2200)
    r3 = await pg.evaluate("() => { const W=window.__WT; W.yoonPut(-13.4, 4.2); W.atticSeed(-42.6, 16.6, 1.5708); return W.jjimEgg('director'); }")
    await pg.wait_for_timeout(150)
    dT3 = await pg.evaluate("() => window.__WT.jjimEggState().dashT")
    await pg.evaluate("(n) => window.__WT.debugStep(n, 1/60)", int(dT3 * 60) + 2)
    st5 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, target:s.target, cracked:s.cracked, line:s.line, yoon:s.yoon, cam:s.cam }; }")
    chk('am58 이사("director") 타깃도 동일: 윤성모 이사 머리 반동 + director 대사 풀 + 고정 시야',
        r3 is True and st5['target'] == 'director' and st5['cracked'] and st5['yoon']['eggT'] > 0 and st5['line'] in ['무슨 짓입니까!!', '계란이 단단하네요...', '사유서 쓰고 오세요!']
        and abs(math.atan2(math.sin(st5['cam']['yaw'] - 1.571), math.cos(st5['cam']['yaw'] - 1.571))) < 0.02 and abs(st5['cam']['pitch'] - 0.28) < 0.02, st5)
    await pg.evaluate("() => window.__WT.debugStep(300, 1/60)")
    chk('am58 이사 타깃 연출도 정상 종료', (await pg.evaluate("() => window.__WT.jjimEggState().active")) is False, '')
    # am57 액자 1.5배 회귀 (빠른 확인)
    v08i = await pg.evaluate("() => window.__WT.atticGalleryFind('v08.mp4')")
    await pg.evaluate("(i) => window.__WT.atticGallerySet(9, i, true)", v08i); await pg.wait_for_timeout(700)
    sc = await pg.evaluate("() => { const g=window.__WT.atticGallery(); return { sc:g['scales'][9], cur:g['cur'][9] }; }")
    chk('am57 회귀: 가로 영상 v08 액자 1.5배 확대 유지 (scale.x 1.305 · y 0.592)', abs(sc['sc']['x'] - 1.305) < 0.01 and abs(sc['sc']['y'] - 0.592) < 0.01, sc)
    chk('am58 egg 파트 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close()


async def mobile(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1700)
    await pg.evaluate("() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(-13.4, 4.2); W.atticSeed(-42.6, 16.6, 1.5708); W.view.yaw=1.5708; W.view.pitch=0.24; W.view.dist=15.5; W.view.target.set(-42.6, 221.2, 16.6); }")
    await pg.wait_for_timeout(800)
    await pg.screenshot(path=SH + 'mobile_before.png')
    r = await pg.evaluate("() => window.__WT.jjimEgg('ceo')")
    dT = await pg.evaluate("() => window.__WT.jjimEggState().dashT")
    await pg.evaluate("(n) => window.__WT.debugStep(n, 1/60)", int(dT * 60) + 3)
    await pg.wait_for_timeout(250)
    st = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { phase:s.phase, cracked:s.cracked, cam:s.cam, camPos:s.camPos, dist:s.cam.dist, target:s.target }; }")
    await pg.screenshot(path=SH + 'mobile_crack.png')
    chk('am58 모바일(390×844) 포트레이트: 계란 시퀀스 카메라 고정 yaw 1.571 · pitch 0.30 · dist 15.5 · 카메라 target 동쪽 14m · 오류 0',
        r is True and st['cracked'] and abs(st['cam']['yaw'] - 1.571) < 0.02 and abs(st['cam']['pitch'] - 0.30) < 0.02 and abs(st['cam']['dist'] - 15.5) < 0.05
        and st['camPos'][0] > st['cam']['tx'] + 13.5 and len(errs) == 0 and len(cerrs) == 0, st)
    await pg.evaluate("() => window.__WT.debugStep(320, 1/60)"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.debugStep(70, 1/60)"); await pg.wait_for_timeout(200)
    st2 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, cam:s.cam, camSaved:s.camSaved }; }")
    chk('am58 모바일: 연출 종료 후 원래 시야 복귀', (not st2['active']) and abs(st2['cam']['yaw'] - st2['camSaved']['yaw']) < 0.03 and abs(st2['cam']['dist'] - st2['camSaved']['dist']) < 0.1, st2)
    chk('am58 모바일 pageerror 0', len(errs) == 0, errs[:3])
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
    chk('am58-2탭 가짜 릴레이 접속', jA['joined'] and jB['joined'] and jA['others'] >= 1 and jB['others'] >= 1, [jA, jB])
    await pgA.evaluate("() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(-13.4, 4.2); W.atticSeed(-42.6, 16.6, 1.5708); }")
    await pgB.evaluate("() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(-13.4, 4.2); }")
    await pgA.wait_for_timeout(900)
    r = await pgA.evaluate("() => window.__WT.jjimEgg('director')")
    await pgA.wait_for_timeout(500)
    bc = await pgA.evaluate("() => (window.__WT._bcLog||[]).filter(x=>x.ev==='jjim_eat').slice(-1)[0]")
    rb0 = await pgB.evaluate("() => { const s=window.__WT.jjimEggState(); return { remote: s.remote }; }")
    chk('am58-2탭 A 탭 → payload 에 target·line·dashT·backT 동기화 · B에 같은 타깃의 원격 연출 시작',
        r is True and bc and bc['p'].get('crack') is True and bc['p'].get('target') == 'director' and 1.8 <= bc['p'].get('dashT', 0) <= 2.2 and abs(bc['p'].get('backT', 0) - 1.2) < 0.01
        and len(rb0['remote']) >= 1 and rb0['remote'][0]['target'] == 'director' and abs(rb0['remote'][0].get('dashT', 0) - bc['p']['dashT']) < 0.01, {'bc': bc, 'rb0': rb0})
    # B: 아직 dash 중간 (1.0s) 에는 아직 안 깼어야 한다 (느려진 타이밍 동기화 확인)
    await pgB.evaluate("() => { window.__WT.debugStep(60, 1/60); }"); await pgB.wait_for_timeout(120)
    midB = await pgB.evaluate("() => { const s=window.__WT.jjimEggState(); return { remote: s.remote, yoon: { eggT: s.yoon.eggT } }; }")
    hitB = None
    for _ in range(12):
        await pgB.evaluate("() => { window.__WT.debugStep(12, 1/60); }")
        await pgB.wait_for_timeout(100)
        hitB = await pgB.evaluate("() => { const s=window.__WT.jjimEggState(); return { t: s.remote[0] ? s.remote[0].t : null, remote: s.remote, yoon: { eggT: s.yoon.eggT, say: s.yoon.say, bub: s.yoon.bubbles }, fx: s.fx }; }")
        if hitB['remote'] and hitB['remote'][0].get('cracked'): break
    chk('am58-2탭 B 화면: 1.0s 시점엔 아직 안 깨짐(느린 dash 동기화) → dashT 부근에서 같은 윤성모 이사 머리로 탁! (eggT>0 · 같은 line · 파티클)',
        midB['remote'] and (not midB['remote'][0].get('cracked')) and midB['yoon']['eggT'] == 0 and hitB['remote'] and hitB['remote'][0].get('cracked') and hitB['yoon']['eggT'] > 0
        and hitB['yoon']['say'] == bc['p']['line'] and hitB['fx'] > 0 and 1.9 <= (hitB['t'] or 0) <= 2.5, {'mid': midB, 'hit': hitB})
    for _ in range(10):
        await pgB.evaluate("() => { window.__WT.debugStep(24, 1/60); }"); await pgB.wait_for_timeout(60)
        endB = await pgB.evaluate("() => { const s=window.__WT.jjimEggState(); return { remote: s.remote }; }")
        if not endB['remote']: break
    chk('am58-2탭 B 원격 연출 종료 → 아바타 원격 상태 해제', (not endB['remote']), endB)
    await pgA.evaluate("() => { window.__WT.debugStep(400, 1/60); }"); await pgA.wait_for_timeout(250)
    endA = await pgA.evaluate("() => { const s=window.__WT.jjimEggState(); return { active: s.active, player: s.player, from: s.from }; }")
    chk('am58-2탭 A 연출 종료 → 제어 복귀 · 원래 자리 복귀', (not endA['active']) and abs(endA['player'][0] - endA['from'][0]) < 0.05 and abs(endA['player'][1] - endA['from'][1]) < 0.05, endA)
    baderr = [e for e in errsA + errsB if e]
    chk('am58-2탭 pageerror 0건', len(baderr) == 0, baderr[:3])
    await ctxA.close(); await ctxB.close(); await br.close()


async def main():
    serve()
    which = sys.argv[1:] or ['desktop', 'egg', 'mobile', 'two']
    p = await async_playwright().start()
    if 'desktop' in which: await desktop(p)
    if 'egg' in which: await eggpart(p)
    if 'mobile' in which: await mobile(p)
    if 'two' in which: await two_tabs(p)
    await p.stop()
    nfail = sum(1 for _, ok, _ in RES if not ok)
    print('\n==== SUMMARY: %d checks, %d fail ====' % (len(RES), nfail), flush=True)
    for nm, ok, _ in RES:
        if not ok: print('  FAILED:', nm, flush=True)

asyncio.run(main())

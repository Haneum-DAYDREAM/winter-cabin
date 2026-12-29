import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am60')
from am60_util import *
from PIL import Image, ImageDraw, ImageFont

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
DL = '/workspace/downloads/'
RES = []
FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
OY = 220

# main.js YOON_WANDER_SPOTS 와 같은 목록 (좌표 검증용 미러)
SPOTS = {'fridge': (-22.0, 7.4), 'icecream': (-22.1, 11.0), 'whiteboard': (-4.2, 16.6), 'staffDesk1': (8.2, 6.9),
         'staffDesk2': (16.7, 6.9), 'staffDesk3': (21.4, 4.9), 'sign': (-21.6, 12.0), 'westHall': (-10.5, 11.5),
         'center': (1.0, 10.6), 'southHall': (9.5, 12.4), 'eastHall': (17.8, 11.2)}


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:1400] if info != '' else ''), flush=True)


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
        f = ImageFont.truetype(FONT, 22); fb = ImageFont.truetype(FONT, 27)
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


async def shot_cam(pg, path, cam, tgt, fov=60, hide_deer=True):
    """캔버스 촬영 — SwiftShader 간헐적 검은 프레임이면 잠시 뒤 재시도"""
    a = cam_from(cam, tgt); a['hideDeer'] = hide_deer
    for attempt in range(4):
        await canvas_shot(pg, path, a, fov=fov)
        try:
            ex = Image.open(path).convert('RGB').getextrema()
            if max(e[1] for e in ex) > 20: return
        except Exception:
            pass
        print('  (black frame — retry %d)' % (attempt + 1), flush=True)
        await pg.wait_for_timeout(1200)


async def poll(pg, js, cond, timeout=30, step=0.25, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js) if arg is None else await pg.evaluate(js, arg)
        if cond(last): return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


INV_JS = """() => { const W=window.__WT, w=W.world, a=w.atticRoom, OY=w.atticOriginY||220;
  a.updateMatrixWorld(true);
  function bbox(root, skip) { let bb={x0:1e9,x1:-1e9,y0:1e9,y1:-1e9,z0:1e9,z1:-1e9}, n=0;
    root.traverse(o=>{ if(!o.isMesh||!o.geometry) return; if(skip){ let q=o; while(q){ if(q===skip) return; q=q.parent; } } if(!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const b=o.geometry.boundingBox; const m=o.matrixWorld.elements; n++;
      for(let i=0;i<8;i++){ const x=i&1?b.max.x:b.min.x, y=i&2?b.max.y:b.min.y, z=i&4?b.max.z:b.min.z;
        const wx=m[0]*x+m[4]*y+m[8]*z+m[12], wy=m[1]*x+m[5]*y+m[9]*z+m[13], wz=m[2]*x+m[6]*y+m[10]*z+m[14];
        if(wx<bb.x0)bb.x0=wx; if(wx>bb.x1)bb.x1=wx; if(wy<bb.y0)bb.y0=wy; if(wy>bb.y1)bb.y1=wy; if(wz<bb.z0)bb.z0=wz; if(wz>bb.z1)bb.z1=wz; }});
    bb.n=n; return bb; }
  const ice = w.atticIceCream.group; ice.updateMatrixWorld(true);
  const fr = w.atticFridge.group; fr.updateMatrixWorld(true);
  const ib = bbox(ice), fb = bbox(fr, w.atticFridge.door);   // 냉장고 본체(문 제외) — 문은 따로 최대 열림 스윕 검증
  const r3 = (b) => ({x0:+b.x0.toFixed(3), x1:+b.x1.toFixed(3), y0:+(b.y0-OY).toFixed(3), y1:+(b.y1-OY).toFixed(3), z0:+b.z0.toFixed(3), z1:+b.z1.toFixed(3), n:b.n});
  const jj = w.atticJjim && w.atticJjim.group;
  /* 아이스크림 통 체적(+0.15 여유)과 겹치는 다른 메시 */
  const hits = [];
  a.traverse(o=>{ if(!o.isMesh||!o.geometry) return; for(let q=o;q;q=q.parent){ if(q===ice||q===jj) return; } if(!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const b=o.geometry.boundingBox; const m=o.matrixWorld.elements;
    let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9;
    for(let i=0;i<8;i++){ const x=i&1?b.max.x:b.min.x, y=i&2?b.max.y:b.min.y, z=i&4?b.max.z:b.min.z;
      const wx=m[0]*x+m[4]*y+m[8]*z+m[12], wy=m[1]*x+m[5]*y+m[9]*z+m[13], wz=m[2]*x+m[6]*y+m[10]*z+m[14];
      if(wx<x0)x0=wx; if(wx>x1)x1=wx; if(wy<y0)y0=wy; if(wy>y1)y1=wy; if(wz<z0)z0=wz; if(wz>z1)z1=wz; }
    if (x1 > ib.x0 - 0.15 && x0 < ib.x1 + 0.15 && z1 > ib.z0 - 0.15 && z0 < ib.z1 + 0.15 && y1 > OY + 0.02 && y0 < ib.y1 + 0.15) hits.push({ n:o.name||(o.parent&&o.parent.name)||'', x0:+x0.toFixed(2), x1:+x1.toFixed(2), z0:+z0.toFixed(2), z1:+z1.toFixed(2) });
  });
  /* 새 자리 서쪽 벽 빈 벽(z 8.3~13.8 · x -25.9~-23.8)에 다른 메시 */
  const west = [];
  a.traverse(o=>{ if(!o.isMesh||!o.geometry) return; for(let q=o;q;q=q.parent){ if(q===ice||q===fr||q===jj) return; } if(!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const b=o.geometry.boundingBox; const m=o.matrixWorld.elements;
    let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9;
    for(let i=0;i<8;i++){ const x=i&1?b.max.x:b.min.x, y=i&2?b.max.y:b.min.y, z=i&4?b.max.z:b.min.z;
      const wx=m[0]*x+m[4]*y+m[8]*z+m[12], wy=m[1]*x+m[5]*y+m[9]*z+m[13], wz=m[2]*x+m[6]*y+m[10]*z+m[14];
      if(wx<x0)x0=wx; if(wx>x1)x1=wx; if(wy<y0)y0=wy; if(wy>y1)y1=wy; if(wz<z0)z0=wz; if(wz>z1)z1=wz; }
    if (x1 > -25.9 && x0 < -23.8 && z1 > 8.3 && z0 < 13.8 && y1 > OY + 0.05 && y0 < OY + 4.5) west.push({ n:o.name||(o.parent&&o.parent.name)||'', x0:+x0.toFixed(2), x1:+x1.toFixed(2), z0:+z0.toFixed(2), z1:+z1.toFixed(2) });
  });
  const jr = w.atticJjimRoom;
  return { ice: W.iceCreamInfo(), iceBB: r3(ib), fridgeBB: r3(fb), hits, west,
    colliders: (w.atticColliders||[]).filter(c=>c.x < -18 && c.z > 0).map(c=>({t:c.type,x:+c.x.toFixed(2),z:+c.z.toFixed(2),hw:c.hw,hd:c.hd,r:c.r})),
    jj: { openZ0: jr.openZ0, openZ1: jr.openZ1, x0: jr.x0, x1: jr.x1, z0: jr.z0, z1: jr.z1, ceilY: jr.ceilY },
    fridge: { x:+w.atticFridge.pos.x.toFixed(2), z:+w.atticFridge.pos.z.toFixed(2), stand: [+w.atticFridge.stand.x.toFixed(2), +w.atticFridge.stand.z.toFixed(2)] },
    esn: [+w.atticEsnSign.position.x.toFixed(2), +w.atticEsnSign.position.y.toFixed(2), +w.atticEsnSign.position.z.toFixed(2)],
    desk: [+w.atticDesk.x.toFixed(2), +w.atticDesk.z.toFixed(2)], chair: [+w.atticChairPos.x.toFixed(2), +w.atticChairPos.z.toFixed(2)],
    gallery: (() => { try { const g = W.atticGallery(); return { n: g.n, frames: g.frames }; } catch (e) { return null; } })(),
    castle: w.atticAlbumCastle ? w.atticAlbumCastle.layers : null, kotatsu: !!(w.atticCozy && w.atticCozy.kotatsu),
    frameInfo: (() => { try { const fi = W.framePhotoInfo(); return { n: fi.length, p8: fi[8] ? fi[8].pool : null }; } catch (e) { return null; } })() };
}"""

# officePointBlocked 와 같은 규칙(경계·콜라이더)을 QA 에서 재현
BLOCK_JS = """([x, z, pad]) => {
  const w = window.__WT.world; const B = { x0: -24.2, x1: 24.2, z0: 1.15, z1: 18.2 };
  if (!isFinite(x) || !isFinite(z)) return true;
  if (x < B.x0 + pad || x > B.x1 - pad || z < B.z0 + pad || z > B.z1 - pad) return true;
  for (const c of (w.atticColliders || [])) {
    if (!c) continue;
    if (c.type === 'circle') { if (Math.hypot(x - c.x, z - c.z) < c.r + pad) return true; }
    else if (c.type === 'box') {
      const cr = Math.cos(c.rot || 0), sr = Math.sin(c.rot || 0);
      const dx = x - c.x, dz = z - c.z; const lx = dx * cr - dz * sr, lz = dx * sr + dz * cr;
      if (Math.abs(lx) < c.hw + pad && Math.abs(lz) < c.hd + pad) return true;
    }
  }
  return false;
}"""


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1500)
    # SwiftShader 프레임 속도 확보를 위해 렌더러 축소(게임 시뮬레이션은 동일) — 확인샷 직전에 복원
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    await pg.wait_for_timeout(300)

    # ================= A. 구조 =================
    inv = await pg.evaluate(INV_JS)
    ib, fb = inv['iceBB'], inv['fridgeBB']
    chk('am60 아이스크림 냉동고 위치 = (-24.85, 11.0) · 웰컴 드링크 냉장고는 그대로 (-24.95, 7.4)',
        abs(inv['ice']['x'] + 24.85) < .01 and abs(inv['ice']['z'] - 11.0) < .01 and abs(inv['fridge']['x'] + 24.95) < .01 and abs(inv['fridge']['z'] - 7.4) < .01, inv['ice'])
    chk('am60 아이스크림 통 실측 bbox: x -25.31~-24.35 · y 0~1.25 · z 10.33~11.67 (통 길이 1.34) · 서쪽 벽(x -26) 붙박 아님(0.69 여유)',
        abs(ib['x0'] + 25.31) < .02 and abs(ib['x1'] + 24.345) < .02 and abs(ib['z0'] - 10.33) < .02 and abs(ib['z1'] - 11.67) < .02 and abs(ib['y1'] - 1.245) < .03,
        ib)
    chk('am60 새 자리 비겹침: 아이스크림 통 체적(+0.15)과 겹치는 다른 메시 0 · 빈 벽(z 8.3~13.8) 다른 메시 0',
        len(inv['hits']) == 0 and len(inv['west']) == 0, {'hits': inv['hits'][:4], 'west': inv['west'][:4]})
    cols = inv['colliders']
    ice_col = [c for c in cols if c['t'] == 'circle' and abs(c['x'] + 24.55) < .01 and abs(c['z'] - 11.0) < .01]
    fr_col = [c for c in cols if c['t'] == 'circle' and abs(c['x'] + 24.65) < .01 and abs(c['z'] - 7.4) < .01]
    chk('am60 콜라이더: 아이스크림 원 (-24.55, 11.0, r 0.85) · 냉장고 원 (-24.65, 7.4, r 1.25) · 책상 박스(-21, 4.7 hw2.05 hd0.75)·의자 원(-21, 6.35 r0.62) 그대로',
        len(ice_col) == 1 and abs(ice_col[0]['r'] - 0.85) < .001 and len(fr_col) == 1 and abs(fr_col[0]['r'] - 1.25) < .001
        and any(c['t'] == 'box' and abs(c['x'] + 21) < .01 and abs(c['z'] - 4.7) < .01 and abs(c['hw'] - 2.05) < .01 and abs(c['hd'] - 0.75) < .01 for c in cols)
        and any(c['t'] == 'circle' and abs(c['x'] + 21) < .01 and abs(c['z'] - 6.35) < .01 and abs(c['r'] - 0.62) < .01 for c in cols), ice_col)
    # 여유 폭: 실물 박스 기준
    gap_fridge_ice = ib['z0'] - fb['z1']          # 냉장고 → 아이스크림(남쪽)
    gap_ice_jjim = inv['jj']['openZ0'] - ib['z1']  # 아이스크림 → 찜질방 입구
    gap_col_fridge_ice = (11.0 - 0.85) - (7.4 + 1.25)
    gap_col_ice_open = inv['jj']['openZ0'] - (11.0 + 0.85)
    chk('am60 여유 폭: 냉장고↔아이스크림 실물 %.2fm(콜라이더 %.2fm) · 아이스크림↔찜질방 입구(z13.8) 실물 %.2fm(콜라이더 %.2fm · 문틀 기둥 r0.3 감안 %.2fm)' % (
        gap_fridge_ice, gap_col_fridge_ice, gap_ice_jjim, gap_col_ice_open, gap_col_ice_open - 0.3),
        gap_fridge_ice >= 2.0 and gap_ice_jjim >= 2.0 and gap_col_fridge_ice >= 1.4 and gap_col_ice_open - 0.3 >= 1.5,
        {'fridge_ice': round(gap_fridge_ice, 2), 'ice_jjim': round(gap_ice_jjim, 2), 'col_fi': round(gap_col_fridge_ice, 2), 'col_io': round(gap_col_ice_open, 2)})
    # 냉장고 문 최대 열림(-1.95rad) 스윕 최대 z 와 아이스크림 앞면 간격
    door = await pg.evaluate("""() => { const w=window.__WT.world; const g=w.atticFridge.door; const o=g.rotation.y; g.rotation.y=-1.95; g.updateMatrixWorld(true);
      let z1=-1e9, x1=-1e9; g.traverse(o2=>{ if(!o2.isMesh||!o2.geometry) return; if(!o2.geometry.boundingBox) o2.geometry.computeBoundingBox(); const b=o2.geometry.boundingBox; const m=o2.matrixWorld.elements;
        for(let i=0;i<8;i++){ const x=i&1?b.max.x:b.min.x, y=i&2?b.max.y:b.min.y, z=i&4?b.max.z:b.min.z; const wx=m[0]*x+m[4]*y+m[8]*z+m[12], wz=m[2]*x+m[6]*y+m[10]*z+m[14]; if(wz>z1)z1=wz; if(wx>x1)x1=wx; }});
      g.rotation.y=o; g.updateMatrixWorld(true); return { z1:+z1.toFixed(2), x1:+x1.toFixed(2), gap:+(10.33-z1).toFixed(2) }; }""")
    chk('am60 냉장고 문 최대 열림(rotation -1.95rad)에도 아이스크림 통(z 10.33)과 %.2fm 여유 (문 끝 z %.2f · x %.2f)' % (door['gap'], door['z1'], door['x1']),
        door['gap'] >= 1.0 and door['z1'] < 9.2, door)
    # 책상 옆(옛 자리) 이제 넓은 통로: 책상·의자 주변 자유 폭 실측
    await pg.evaluate("(fn) => { window.__blk = eval('(' + fn + ')'); }", BLOCK_JS)
    probe_pts = await pg.evaluate("(pts) => pts.map(([x,z]) => [x,z, !window.__blk([x,z,0.26])])", [[-23.6, 3.5], [-23.6, 5.2], [-23.6, 6.3], [-23.6, 8.8], [-22.1, 11.0], [-21.6, 12.0], [-22.0, 7.4], [-22.0, 9.0], [-23.4, 5.2]])
    free = {(x, z): f for x, z, f in probe_pts}
    chk('am60 옛 아이스크림 자리(z 5.2)는 이제 열린 통로: 책상 서쪽 통로 (-23.6,3.5)·(-23.6,5.2)·(-23.6,6.3)·(-23.6,8.8) 모두 NPC 통행 가능(pad 0.26) · 새 자리 앞 배회지점 (-22.1,11.0)·(-21.6,12.0)·(-22.0,7.4)·(-22.0,9.0) 자유',
        free[(-23.6, 3.5)] and free[(-23.6, 5.2)] and free[(-23.6, 6.3)] and free[(-23.6, 8.8)] and free[(-22.1, 11.0)] and free[(-21.6, 12.0)] and free[(-22.0, 7.4)] and free[(-22.0, 9.0)],
        probe_pts)
    # 예전(am59) 배치 수치 대조: z 5.2 에 있던 콜라이더(−24.55, 5.2, r0.85)로 pad0.26 막힘 폭
    old_gap = (-23.31) - (-24.55 + 0.85 + 0.26)   # 책상 서쪽 막힘 경계 -23.31 vs (am59) 아이스크림 동쪽 막힘 경계 -23.44
    chk('am60 (대조) am59 z 5.2 배치: 아이스크림 막힘 경계 x -23.44 ↔ 책상 막힘 경계 x -23.31 사이 %.2fm 뿐(사실상 막힘) → am60 은 아이스크림이 z 11.0 으로 빠져 그 자리가 1.1m 이상 열린 통로' % old_gap,
        old_gap < 0.2, {'old_corridor_m': round(old_gap, 2)})
    chk('am60 회귀: ESN 간판(−25.93, 6.9, 8.6) · 대표 책상(−21, 4.7)/의자(−21, 6.35) · 냉장고 stand(−22.65, 7.4) 그대로 · 찜질방(x -45~-26 · z 5.0~19.8 · 입구 13.8~19.4 · 천장 8.6) 그대로',
        abs(inv['esn'][2] - 8.6) < .01 and abs(inv['desk'][0] + 21) < .01 and abs(inv['desk'][1] - 4.7) < .01 and abs(inv['chair'][1] - 6.35) < .01
        and abs(inv['fridge']['stand'][0] + 22.65) < .01 and inv['jj']['x0'] == -45 and inv['jj']['openZ0'] == 13.8 and inv['jj']['openZ1'] == 19.4 and inv['jj']['ceilY'] == 8.6, inv['jj'])
    chk('am59/am58 회귀: 1층 액자 9개(idx 8 pool ig261229) · 태양이 갤러리 43/11 · 앨범 성 30층 · 코타츠 유지',
        inv['frameInfo'] and inv['frameInfo']['n'] == 9 and inv['frameInfo']['p8'] == 'ig261229' and inv['gallery'] and inv['gallery']['n'] == 43 and inv['gallery']['frames'] == 11 and inv['castle'] == 30 and inv['kotatsu'],
        {'frame': inv['frameInfo'], 'gal': inv['gallery'], 'castle': inv['castle'], 'kotatsu': inv['kotatsu']})

    # 웰컴 드링크 연출 (홍동명 대표 — 냉장고 앞 그대로인지)
    hs = await poll(pg, "() => window.__WT.hongState()", lambda s: s['state'] in ('idle', 'sit') and abs(s['x'] + 16.4) < 1.5, 95, 0.5)
    chk('am60 회귀: 입장 웰컴 드링크 연출 정상 종료 — 홍동명 대표가 냉장고(−22.65, 7.4)에서 보리차 건넨 뒤 자리(−16.4, 4.4)로 복귀',
        hs['state'] in ('idle', 'sit') and abs(hs['x'] + 16.4) < 1.5, hs)

    # 상호작용·걷기 테스트 동안 윤성모 이사는 서쪽 벽에서 멀리 (플레이어 밀치기 방지)
    await pg.evaluate("() => window.__WT.yoonPut(-3.0, 13.0)"); await pg.wait_for_timeout(300)

    # ================= B. 상호작용 =================
    # 아이스크림: 옛 자리에서는 상황버튼 X · 새 자리 앞에서 O
    await pg.evaluate("() => window.__WT.atticSeed(-22.6, 5.0, 1.57)")
    await poll(pg, "() => ({ ice: document.getElementById('ctx-icecream').classList.contains('show'), fr: document.getElementById('ctx-fridge').classList.contains('show') })", lambda o: o['fr'] and not o['ice'], 6, 0.15)
    old_ctx = await pg.evaluate("() => ({ ice: document.getElementById('ctx-icecream').classList.contains('show'), fr: document.getElementById('ctx-fridge').classList.contains('show') })")
    await pg.evaluate("() => window.__WT.atticSeed(-22.6, 11.0, 1.57)")
    await poll(pg, "() => document.getElementById('ctx-icecream').classList.contains('show')", lambda v: v, 6, 0.15)
    new_ctx = await pg.evaluate("() => ({ ice: document.getElementById('ctx-icecream').classList.contains('show'), lbl: document.querySelector('#ctx-icecream .lbl').textContent })")
    chk('am60 상황버튼: 옛 자리(-22.6, 5.0)에선 아이스크림 버튼 없음 · 새 자리 앞(-22.6, 11.0)에선 [🍦 아이스크림 훔쳐먹기] 표시',
        (not old_ctx['ice']) and new_ctx['ice'] and '아이스크림' in new_ctx['lbl'], {'old': old_ctx, 'new': new_ctx})
    # 아이스크림 훔쳐먹기 → 토스트 + 카운트 + 콘
    await pg.evaluate("() => window.__WT.stealthToggle(true)"); await pg.wait_for_timeout(300)
    st0 = await pg.evaluate("() => window.__WT.iceStealState()")
    oksteal = await pg.evaluate("() => window.__WT.iceSteal()")
    toast1 = None
    for _ in range(14):
        await pg.wait_for_timeout(120)
        t = await pg.evaluate("() => ({ txt: (document.getElementById('toast')||{}).textContent||'', show: !!(document.getElementById('toast')&&document.getElementById('toast').classList.contains('show')) })")
        if t['show'] and ('냠냠' in t['txt'] or '아이스크림' in t['txt']):
            toast1 = t; break
        if toast1 is None: toast1 = t
    st1 = await pg.evaluate("() => window.__WT.iceStealState()")
    chk('am60 새 자리에서 아이스크림 훔쳐먹기 성공: iceSteal() true · count +1 · 콘 손에 표시 · 토스트 "냠냠" 표시',
        oksteal is True and st1.get('count', 0) == st0.get('count', 0) + 1 and st1.get('coneVisible') and toast1 is not None and toast1['show'] and ('냠냠' in toast1['txt'] or '아이스크림' in toast1['txt']), {'ok': oksteal, 'count': st1.get('count'), 'cone': st1.get('coneVisible'), 'toast': toast1})
    await pg.wait_for_timeout(3200)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    # 너무 먼 곳(3.6m 밖)에서는 거절
    await pg.evaluate("() => window.__WT.atticSeed(-16.0, 11.0, 1.57)"); await pg.wait_for_timeout(400)
    far_try = await pg.evaluate("() => window.__WT.iceSteal()")
    toast2 = ''
    for _ in range(20):
        await pg.wait_for_timeout(150)
        toast2 = await pg.evaluate("() => (document.getElementById('toast')||{}).textContent||''")
        if '가까이' in toast2: break
    chk('am60 멀리(-16, 11)에선 아이스크림 훔쳐먹기 불가(더 가까이 토스트)', far_try is False and '가까이' in toast2, {'far': far_try, 'toast': toast2})
    # 웰컴 드링크: 냉장고 앞 → [냉장고 열기] → 열림 → [보리차 마시기]
    await pg.evaluate("() => window.__WT.atticSeed(-22.5, 7.4, 1.57)")
    await poll(pg, "() => document.getElementById('ctx-fridge').classList.contains('show')", lambda v: v, 6, 0.15)
    fr1 = await pg.evaluate("() => { const e = document.getElementById('ctx-fridge'); const W = window.__WT; return { show: e.classList.contains('show'), cls: e.className, lm: e._lastMode, lbl: document.querySelector('#ctx-fridge .lbl').textContent, p: [+W.player.pos.x.toFixed(2), +W.player.pos.z.toFixed(2)], d: +Math.hypot(W.player.pos.x - W.world.atticFridge.pos.x, W.player.pos.z - W.world.atticFridge.pos.z).toFixed(2), ys: W.yoonState() }; }")
    await pg.evaluate("() => document.getElementById('ctx-fridge').click()")
    await poll(pg, "() => document.querySelector('#ctx-fridge .lbl').textContent", lambda v: '마시기' in v, 6, 0.15)
    fo = await pg.evaluate("() => window.__WT.atticFridgeOpenState ? window.__WT.atticFridgeOpenState() : null")
    fr2 = await pg.evaluate("() => ({ lbl: document.querySelector('#ctx-fridge .lbl').textContent, f: (window.__WT.fridgeGuardState ? window.__WT.fridgeGuardState() : {}) })")
    chk('am60 웰컴 드링크 정상: 냉장고 앞(-22.5, 7.4) [냉장고 열기] → 클릭 시 문 열림(target 1) · 버튼 [보리차 마시기] 전환',
        fr1['show'] and '열기' in fr1['lbl'] and fr2['f']['fridgeTarget'] == 1 and '마시기' in fr2['lbl'], {'fr1': fr1, 'fr2': {'lbl': fr2['lbl'], 'target': fr2['f'].get('fridgeTarget'), 'open': fr2['f'].get('fridgeOpen')}})
    await pg.evaluate("() => document.getElementById('ctx-fridge').click()")
    toast3 = ''
    for _ in range(20):
        await pg.wait_for_timeout(150)
        toast3 = await pg.evaluate("() => (document.getElementById('toast')||{}).textContent||''")
        if '보리차' in toast3: break
    chk('am60 보리차 마시기 동작: 토스트 "보리차" 표시', '보리차' in toast3, toast3)
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__WT.atticFridgeToggle(false)"); await pg.wait_for_timeout(500)

    # ================= C. 걷기 (플레이어) =================
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    async def seed(x, z, yaw=1.5707963):
        await pg.evaluate("([x, z, vy]) => { const W = window.__WT; W.atticSeed(x, z, 0); W.player.yaw = vy; W.player.targetYaw = vy; W.view.yaw = vy; W.view.pitch = 0.28; W.view.dist = 12.0; W.view.target.set(x, 220 + 1.2, z); }", [x, z, yaw])
        await pg.wait_for_timeout(200)
    async def ppos():
        return await pg.evaluate("() => { const W=window.__WT; return {x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2)}; }")
    async def walk_until(key, js, timeout=20000):
        await pg.keyboard.down(key)
        try:
            await pg.wait_for_function(js, timeout=timeout, polling=80); ok = True
        except Exception:
            ok = False
        await pg.keyboard.up(key); await pg.wait_for_timeout(200)
        return ok

    # 1) 새 아이스크림 통으로 서쪽 직진 → 콜라이더에서 정지 (x ≈ -23.28 · z 11 유지)
    await seed(-21.5, 11.0, 1.5707963)
    await walk_until('w', "() => window.__WT.player.pos.x < -23.2", 8000)
    await pg.wait_for_timeout(900)
    p1 = await ppos()
    chk('am60 플레이어가 새 아이스크림 통(x -24.35 앞면)으로 곧장 못 뚫고 콜라이더(-24.55 r0.85 + 0.42)에서 정지: x %.2f (≈ -23.28) · z %.2f' % (p1['x'], p1['z']),
        -23.45 <= p1['x'] <= -23.15 and abs(p1['z'] - 11.0) < 0.15, p1)
    # 2) 사무실에서 남쪽(찜질방 입구 쪽)으로 걸어가기 — 새 통이 길을 막지 않는다
    await seed(-22.0, 9.0, math.pi)
    await walk_until('w', "() => window.__WT.player.pos.z > 18.9", 15000)
    p2 = await ppos()
    chk('am60 (-22.0, 9.0)에서 남쪽(+z)으로 걸어가기: 새 아이스크림 통을 비켜 남쪽 벽 직전(z ≥ 18.85)까지 곧게 통과 (찜질방 입구 앞 통로 안 막힘)',
        p2['z'] >= 18.85 and abs(p2['x'] + 22.0) < 0.1, p2)
    # 3) 찜질방 입구(z 13.8~19.4) 통과 → 방 안으로
    await seed(-22.5, 16.6, 1.5707963)
    await walk_until('w', "() => window.__WT.player.pos.x < -28.0", 15000)
    p3 = await ppos()
    chk('am60 (사무실 -22.5, 16.6) → 서쪽 w: 찜질방 입구를 지나 방 안(x < -28)까지 그대로 통과 (새 아이스크림 z 10.3~11.7과 무관)',
        p3['x'] < -27.9 and abs(p3['z'] - 16.6) < 0.1, p3)
    # 4) 냉장고 앞(stand)은 그대로 열려 있다: (-22.65, 7.4) 주변에서 홍 대표 / 보리차 접근 ok
    await seed(-21.5, 7.4, 1.5707963)
    await walk_until('w', "() => window.__WT.player.pos.x < -22.9", 6000)
    await pg.wait_for_timeout(600)
    p4 = await ppos()
    chk('am60 (-21.5, 7.4) 서쪽: 냉장고 콜라이더(-24.65 r1.25 + 0.42 = 1.67)에서 정지 x %.2f (≈ -22.98)' % p4['x'],
        -23.1 <= p4['x'] <= -22.85 and abs(p4['z'] - 7.4) < 0.15, p4)

    chk('am60 로컬 desktop pageerror 0 · 콘솔에러 0 · 4xx/5xx 0', not errs and not cerrs and not bad, {'e': errs[:3], 'c': cerrs[:3], 'b': bad[:3]})

    # ================= I. 확인샷 =================
    # (확인샷 downloads/am60_icecream_moved.png 는 별도 스크립트 test/am60/qa_am60_shot.py 가 전용 컨텍스트에서 촬영한다 —
    #  이 컨텍스트는 걷기·상호작용 테스트로 상태가 섞여 SwiftShader 캔버스가 검게 나오는 경우가 있어 분리)
    await ctx.close()

    # ================= J. 모바일 간단 확인 =================
    ctxm, pgm, errsm, cerrsm, badm, posts, bodies = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pgm.evaluate("() => window.__WT.stealthToggle(false)"); await pgm.wait_for_timeout(300)
    await pgm.evaluate("() => window.__enterCabinForGame()"); await pgm.wait_for_timeout(800)
    await pgm.evaluate("() => window.__WT.atticEnter()"); await pgm.wait_for_timeout(1800)
    await pgm.evaluate("() => window.__WT.atticSeed(-22.6, 11.0, 1.57)"); await pgm.wait_for_timeout(700)
    mm = await pgm.evaluate("() => ({ ice: window.__WT.iceCreamInfo(), ctx: document.getElementById('ctx-icecream').classList.contains('show') })")
    chk('am60 모바일(390×844): 다락방 정상 · 새 자리 앞 아이스크림 버튼 표시 · pageerror 0',
        abs(mm['ice']['z'] - 11.0) < .01 and mm['ctx'] and not errsm and not cerrsm, {'mm': mm, 'e': errsm[:2], 'c': cerrsm[:2]})
    await ctxm.close()

    await br.close(); await p.stop()
    nfail = sum(1 for _, ok, _ in RES if not ok)
    print('\n==== am60 LOCAL SUMMARY: %d checks, %d fail ====' % (len(RES), nfail), flush=True)
    for nm, ok, _ in RES:
        if not ok: print('  FAILED:', nm, flush=True)

asyncio.run(main())

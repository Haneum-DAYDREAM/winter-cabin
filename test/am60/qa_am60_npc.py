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
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:500] if info != '' else ''), flush=True)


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
    a = cam_from(cam, tgt); a['hideDeer'] = hide_deer
    await canvas_shot(pg, path, a, fov=fov)


async def poll(pg, js, cond, timeout=30, step=0.25, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js) if arg is None else await pg.evaluate(js, arg)
        if cond(last): return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


INV_JS = """() => { const W=window.__WT, w=W.world, a=w.atticRoom, OY=w.atticOriginY||220;
  a.updateMatrixWorld(true);
  function bbox(root) { let bb={x0:1e9,x1:-1e9,y0:1e9,y1:-1e9,z0:1e9,z1:-1e9}, n=0;
    root.traverse(o=>{ if(!o.isMesh||!o.geometry) return; if(!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const b=o.geometry.boundingBox; const m=o.matrixWorld.elements; n++;
      for(let i=0;i<8;i++){ const x=i&1?b.max.x:b.min.x, y=i&2?b.max.y:b.min.y, z=i&4?b.max.z:b.min.z;
        const wx=m[0]*x+m[4]*y+m[8]*z+m[12], wy=m[1]*x+m[5]*y+m[9]*z+m[13], wz=m[2]*x+m[6]*y+m[10]*z+m[14];
        if(wx<bb.x0)bb.x0=wx; if(wx>bb.x1)bb.x1=wx; if(wy<bb.y0)bb.y0=wy; if(wy>bb.y1)bb.y1=wy; if(wz<bb.z0)bb.z0=wz; if(wz>bb.z1)bb.z1=wz; }});
    bb.n=n; return bb; }
  const ice = w.atticIceCream.group; ice.updateMatrixWorld(true);
  const fr = w.atticFridge.group; fr.updateMatrixWorld(true);
  const ib = bbox(ice), fb = bbox(fr);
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
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1200)
    inv = await pg.evaluate(INV_JS)
    await pg.evaluate("(fn) => { window.__blk = eval('(' + fn + ')'); }", BLOCK_JS)
    # 시뮬레이션 속도를 위해 렌더러 축소 (am58 방식)
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    await pg.wait_for_timeout(500)

    # ================= D. 윤성모 이사 — 배회 끼임 스트레스 =================
    await pg.evaluate("() => window.__WT.atticSeed(0.0, 7.5, 0.0)"); await pg.wait_for_timeout(300)
    await poll(pg, "() => window.__WT.yoonState().state", lambda v: v == 'idle', 30, 0.3)

    async def run_cycle(label, rv=None):
        """윤 이사 배회 1사이클: wander 시작→wanderLook→idle 관찰. rv(0..1) 지정 시 Math.random 고정으로 후보 순번 선택"""
        for _try in range(80):
            r = await pg.evaluate("(rv) => { const W = window.__WT; const b = W.officeBanterState(); const y = W.yoonState(); const w = W.yoonWanderState(); if (b.active) return { ok: false, why: 'banter' }; if (y.state !== 'idle') return { ok: false, why: y.state }; if (w.state === 'wander') return { ok: true, spot: w.spot, why: 'natural' }; const R = Math.random; if (rv != null) Math.random = () => rv; const ok = W.yoonWanderNow(); Math.random = R; return { ok, spot: W.yoonWanderState().spot, why: ok ? 'forced' : 'null' }; }", rv)
            if r['ok'] and r.get('spot'):
                ws = {'spot': r['spot'], 'state': 'wander'}; break
            await pg.wait_for_timeout(500)
        else:
            return None
        spot = ws['spot']; visited[spot] = visited.get(spot, 0) + 1
        t0 = time.time(); look = None; ended = None
        while time.time() - t0 < 62:
            st = await pg.evaluate("() => { const y = window.__WT.yoonWanderState(); const b = window.__blk([y.x, y.z, 0.20]); return { ...y, blocked20: b }; }")
            if st['blocked20']: viol.append((spot, st['x'], st['z']))
            if st['state'] == 'wanderLook' and look is None: look = (st['x'], st['z'], round(time.time() - t0, 2))
            if st['state'] == 'idle': ended = round(time.time() - t0, 2); break
            await pg.wait_for_timeout(200)
        tx, tz = SPOTS.get(spot, (None, None))
        reach = round(math.hypot(look[0] - tx, look[1] - tz), 2) if (look and tx is not None) else None
        c = {'spot': spot, 'look': look, 'ended': ended, 'reach_err': reach}
        print('  wander cycle %s spot=%s look=%s ended=%s reach_err=%s' % (label, spot, look, ended, reach), flush=True)
        return c

    cycles = []; stuck = 0; timeouts = 0; viol = []; visited = {}
    # (a) 집(−13.4, 4.2)에서 Math.random=0 → 후보 1순위 'icecream'(-22.1, 11.0) 강제 선택: 새 자리 배회 지점 도달 검증
    await pg.evaluate("() => window.__WT.yoonPut(-13.4, 4.2)"); await pg.wait_for_timeout(300)
    c0 = await run_cycle('icecream-forced', rv=0.0)
    if c0 is None: stuck += 1
    else:
        cycles.append(c0)
        if c0['ended'] is None: stuck += 1
    # (a2) 집에서 Math.random=0.44 → 후보 4번째 'sign'(-21.6, 12.0 · 새 아이스크림 통 바로 앞 배회 지점) 강제 선택
    await pg.evaluate("() => window.__WT.yoonPut(-13.4, 4.2)"); await pg.wait_for_timeout(300)
    cs = await run_cycle('sign-forced', rv=0.44)
    if cs is None: stuck += 1
    else:
        cycles.append(cs)
        if cs['ended'] is None: stuck += 1
    # (b) 무작위 배회 5사이클
    t_start = time.time()
    while len(cycles) < 5 and time.time() - t_start < 150:
        c = await run_cycle(str(len(cycles) + 1))
        if c is None: continue
        cycles.append(c)
        if c['ended'] is None: stuck += 1
        elif c['look'] is None: timeouts += 1
    print('SOAK cycles', len(cycles), 'visited', visited, 'stuck', stuck, 'timeouts', timeouts, 'viol', viol[:5], flush=True)
    reached = [c for c in cycles if c['reach_err'] is not None and c['reach_err'] <= 0.45]
    ok_forced = (c0 is not None and c0['spot'] == 'icecream' and c0['reach_err'] is not None and c0['reach_err'] <= 0.35
                 and cs is not None and cs['spot'] == 'sign' and cs['reach_err'] is not None and cs['reach_err'] <= 0.35)
    chk('am60 윤성모 이사 배회 %d사이클: stuck(62초 내 미복귀) 0 · 콜라이더 침범 0 · 서쪽 벽 배회지점 icecream(−22.1,11.0)·sign(−21.6,12.0) 모두 목표 오차 ≤0.35m 로 정상 도착 (난수 사이클은 먼 곳이면 기존 yoon.t>15 상한으로 중도 wanderLook)' % len(cycles),
        len(cycles) >= 4 and stuck == 0 and ok_forced and len(reached) >= 2,
        {'cycles': len(cycles), 'stuck': stuck, 'visited': visited, 'reached': len(reached), 'c0': c0, 'cs': cs, 'reach_max': max([c['reach_err'] for c in cycles if c['reach_err'] is not None] or [9])})
    chk('am60 배회 중 콜라이더 침범(center 침범 pad0.20) 0건 — 아이스크림 통(−24.55, 11.0 r0.85)·냉장고·책상·의자에 박히지 않음', len(viol) == 0, viol[:5])
    chk('am60 배회 지점 중 아이스크림(새 자리 −22.1, 11.0)·간판(−21.6, 12.0) 도착: wanderLook 진입 · 아이스크림 통(−24.55, 11.0 r0.85)과 거리 ≥1.1m 유지',
        visited.get('icecream', 0) >= 1 and visited.get('sign', 0) >= 1 and c0 is not None and cs is not None
        and math.hypot(c0['look'][0] + 24.55, c0['look'][1] - 11.0) >= 1.1 and math.hypot(cs['look'][0] + 24.55, cs['look'][1] - 11.0) >= 1.1,
        {'ice': c0['look'] if c0 else None, 'sign': cs['look'] if cs else None})

    chk('am60 NPC(배회) pageerror 0 · 콘솔에러 0 · 4xx/5xx 0', not errs and not cerrs and not bad, {'e': errs[:3], 'c': cerrs[:3], 'b': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    nfail = sum(1 for _, ok, _ in RES if not ok)
    print('\n==== am60 NPC SOAK SUMMARY: %d checks, %d fail ====' % (len(RES), nfail), flush=True)
    for nm, ok, _ in RES:
        if not ok: print('  FAILED:', nm, flush=True)

asyncio.run(main())

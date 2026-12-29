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
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    await poll(pg, "() => window.__WT.hongState()", lambda s: s['state'] in ('idle', 'sit'), 60, 0.4)
    await poll(pg, "() => window.__WT.yoonState().state", lambda v: v == 'idle', 20, 0.3)

    # ================= E. RPS 승리 → 아이스크림 통으로 → 건네기 =================
    await poll(pg, "() => window.__WT.yoonState().state", lambda v: v == 'idle', 30, 0.3)
    await pg.evaluate("() => window.__WT.yoonPut(-20.0, 11.0)")
    await pg.evaluate("() => window.__WT.atticSeed(-19.0, 11.2, -1.5707963)")
    await poll(pg, "() => document.getElementById('ctx-rps').classList.contains('show')", lambda v: v, 8, 0.2)
    await pg.evaluate("() => document.getElementById('ctx-rps').click()")
    await poll(pg, "() => window.__WT.rpsState().inlineShown", lambda v: v, 8, 0.2)
    await pg.wait_for_timeout(300)
    await pg.evaluate("""() => { window.__rec2 = []; window.__recT2 = setInterval(() => { const s = window.__WT.rpsState(); const y = window.__WT.yoonState(); window.__rec2.push([Math.round(performance.now()), s.yoonState, y.x, y.z, s.coneOnYoon]); }, 60); }""")
    await pg.evaluate("() => { window.__t0b = performance.now(); const R = Math.random; Math.random = () => 0.0; window.__WT.rpsPlay('r'); Math.random = R; }")
    fin = await poll(pg, "() => window.__WT.rpsState()", lambda s: (not s['busy']) and s['rounds'] >= 1 and (s['seq'] is None), 40, 0.2)
    await pg.evaluate("() => clearInterval(window.__recT2)")
    rec = await pg.evaluate("() => ({ t0: window.__t0b, rec: window.__rec2 })")
    rr = rec['rec']; t0b = rec['t0']
    states = []
    for e in rr:
        if not states or states[-1][0] != e[1]: states.append((e[1], round((e[0] - t0b) / 1000.0, 2), e[2], e[3]))
    ice_xz = (inv['ice']['x'], inv['ice']['z'])
    min_ice = min([math.hypot(e[2] - ice_xz[0], e[3] - ice_xz[1]) for e in rr if e[1] in ('rpsToIce', 'rpsTakeIce')] or [99])
    took = [x for x in states if x[0] == 'rpsTakeIce']
    chk('am60 가위바위보 승리 → 윤성모 이사가 새 아이스크림 통(-24.85, 11.0)으로 달려가 콘 꺼내 건네기: rpsToIce → rpsTakeIce 도달(통과 거리 %.2fm · 목표 ±1.3m) → 복귀' % min_ice,
        fin.get('result') == 'win' and any(x[0] == 'rpsToIce' for x in states) and len(took) >= 1 and abs(min_ice - 1.3) < 0.5 and any(e[4] for e in rr), {'result': fin.get('result'), 'states': states, 'min_ice': round(min_ice, 2)})
    yidle = await poll(pg, "() => window.__WT.rpsState()", lambda s: s['yoonState'] == 'idle' and not s['coneOnYoon'], 20, 0.25)
    chk('am60 RPS 복귀 후 idle · 콘 사라짐', yidle.get('yoonState') == 'idle' and not yidle.get('coneOnYoon'), {'yoonState': yidle.get('yoonState'), 'cone': yidle.get('coneOnYoon')})

    # ================= F. 냉장고 문 10초 방치 → 윤성모 이사가 닫기 =================
    await poll(pg, "() => window.__WT.yoonState().state", lambda v: v == 'idle', 30, 0.3)
    await pg.evaluate("() => { const W = window.__WT; W.atticFridgeToggle(true); }"); await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__WT.fridgeGuardBackdate(9800)")
    st_close = await poll(pg, "() => window.__WT.yoonState().state", lambda v: v in ('toFridgeClose', 'closeFridge', 'return'), 30, 0.25)
    fg = await poll(pg, "() => window.__WT.fridgeGuardState()", lambda s: s['fridgeTarget'] == 0 and s['closes'] >= 1, 20, 0.3)
    ys_after = await poll(pg, "() => window.__WT.yoonState().state", lambda v: v == 'idle', 30, 0.4)
    chk('am60 회귀: 냉장고 문 10초 방치 → 윤성모 이사가 냉장고 앞(-22.55, 7.4)까지 걸어가 닫고 복귀 (끼임 없음)',
        st_close in ('toFridgeClose', 'closeFridge', 'return') and fg['closes'] >= 1 and fg['fridgeTarget'] == 0 and ys_after == 'idle', {'state': st_close, 'fg': fg, 'after': ys_after})

    # ================= G. NPC ↔ 플레이어 충돌 분리 =================
    ys_now = await pg.evaluate("() => window.__WT.yoonState()")
    await pg.evaluate("([x, z]) => { window.__WT.atticSeed(x + 0.3, z + 0.1, 0); }", [ys_now['x'], ys_now['z']])
    await pg.wait_for_timeout(600)
    sep = await pg.evaluate("""() => { const W = window.__WT; const y = W.yoonState(); const p = W.player.pos; return { d: +Math.hypot(p.x - y.x, p.z - y.z).toFixed(3), y: [y.x, y.z], p: [+p.x.toFixed(2), +p.z.toFixed(2)] }; }""")
    chk('am60 윤성모 이사 ↔ 플레이어 충돌 분리 유지: 0.32m 겹쳐 놓으면 밀려나 중심거리 ≥ 1.04m (실측 %.3f)' % sep['d'], sep['d'] >= 1.03, sep)

    chk('am60 NPC 로컬 pageerror 0 · 콘솔에러 0 · 4xx/5xx 0', not errs and not cerrs and not bad, {'e': errs[:3], 'c': cerrs[:3], 'b': bad[:3]})
    chk('am60 NPC(RPS·냉장고·충돌) pageerror 0 · 콘솔에러 0 · 4xx/5xx 0', not errs and not cerrs and not bad, {'e': errs[:3], 'c': cerrs[:3], 'b': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    nfail = sum(1 for _, ok, _ in RES if not ok)
    print('\n==== am60 NPC2 SUMMARY: %d checks, %d fail ====' % (len(RES), nfail), flush=True)
    for nm, ok, _ in RES:
        if not ok: print('  FAILED:', nm, flush=True)

asyncio.run(main())

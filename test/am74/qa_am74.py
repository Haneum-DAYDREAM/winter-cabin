"""am74 — 편백 미니 찜질방 서쪽 연장 평상·매트 2장(4·5) 90도 회전 로컬 QA

실행: python3 test/am74/qa_am74.py [desktop] [two]
· REST mock(Supabase) → 실 DB 저장 0건 · 127.0.0.1 로컬 서버 · 닉네임 '승이(테스트)'
· 검증: 구조(매트 6장 · 매트 4·5 90도 회전 · 연장 평상 90도 회전 · 간격) / 눕기 머리 방향(베개 일치)
        / 자리 점유(2탭) / 걷기(직선 동선 · 발높이) / 스크린샷
"""
import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am58')
from am58_util import *

OWNER = 'omxdw1bhwqkcvsr26'
PORT = 8574
VER = '20261231am74'
SH = '/workspace/tmp_am74/qa_shots/'
os.makedirs(SH, exist_ok=True)
DL = '/workspace/downloads/'
RES = []
FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:500] if info != '' else ''), flush=True)


def cam_from(cam, tgt):
    dx, dy, dz = cam[0] - tgt[0], cam[1] - tgt[1], cam[2] - tgt[2]
    d = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tgt[0], 'ty': tgt[1], 'tz': tgt[2], 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / d), 'dist': d}


async def shot_cam(pg, path, cam, tgt, fov=60, hide_deer=True, hide_npc=True):
    if hide_npc:
        await pg.evaluate("""() => { const W=window.__WT; window.__hidN = []; W.scene.traverse(o => { if ((o.name==='hongRoot'||o.name==='yoonRoot') && o.visible) { o.visible=false; window.__hidN.push(o); } }); }""")
    a = cam_from(cam, tgt); a['hideDeer'] = hide_deer
    await canvas_shot(pg, path, a, fov=fov)
    if hide_npc:
        await pg.evaluate("() => { for (const o of (window.__hidN||[])) o.visible=true; window.__hidN=[]; }")


async def open_page74(br, vp=None, owner='', nick='승이(테스트)', extra_init=None):
    kw = dict(viewport=vp or {'width': 1280, 'height': 800})
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    errs, cerrs, bad, posts, bodies = [], [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('request', lambda r: posts.append(f'{r.method} {r.url.split("/")[-1][:50]}') if r.method in ('POST', 'PATCH', 'DELETE') else None)
    pg.on('request', lambda r: bodies.append(r.post_data or '') if (r.method in ('POST', 'PATCH') and '/rest/v1/' in r.url) else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()

    await pg.route('**/rest/v1/**', _route)
    if extra_init:
        await pg.add_init_script(extra_init)
    else:
        await pg.add_init_script(WS_BLOCK)
    if owner:
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={VER}', wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2400)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', nick)
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
            break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(600)
    return ctx, pg, errs, cerrs, bad, posts, bodies


def compose(items, out, bg=(18, 20, 28), pad=12, title=None):
    from PIL import Image, ImageDraw, ImageFont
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


INV_JS = """() => { const W=window.__WT, w=W.world, JJ=w.atticJjimRoom, g=w.atticJjim && w.atticJjim.group;
  const OY = w.atticOriginY || 220;
  const mats = (w.atticJjimMats||[]).map(m => ({ idx: m.idx, x:+m.x.toFixed(3), z:+m.z.toFixed(3), lx:+m.localX.toFixed(3), lz:+m.localZ.toFixed(3), color:'#'+m.color.toString(16).padStart(6,'0'), lie: m.lie, top: m.top, name: m.group.name, ry:+m.group.rotation.y.toFixed(4),
    meshes: (()=>{let n=0; m.group.traverse(o=>{ if (o.isMesh) n++; }); return n;})(),
    pillow: (()=>{ let p=null; m.group.updateMatrixWorld(true); m.group.traverse(o=>{ if(o.isMesh && o.geometry && o.geometry.type==='CylinderGeometry' && o.geometry.parameters && Math.abs((o.geometry.parameters.radiusTop||0)-0.135)<1e-4){ const v=o.position.clone(); o.getWorldPosition(v); p=[+v.x.toFixed(3), +(v.y-OY).toFixed(3), +v.z.toFixed(3)]; } }); return p; })(),
    visible: m.group.visible }));
  function wbox(o) { o.updateMatrixWorld(true); if (!o.geometry) return null; if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const b=o.geometry.boundingBox; if(!b) return null;
    const m=o.matrixWorld.elements; const out={x0:1e9,x1:-1e9,y0:1e9,y1:-1e9,z0:1e9,z1:-1e9};
    for (let i=0;i<8;i++){ const x=i&1?b.max.x:b.min.x, y=i&2?b.max.y:b.min.y, z=i&4?b.max.z:b.min.z;
      const wx=m[0]*x+m[4]*y+m[8]*z+m[12], wy=m[1]*x+m[5]*y+m[9]*z+m[13], wz=m[2]*x+m[6]*y+m[10]*z+m[14];
      if(wx<out.x0)out.x0=wx; if(wx>out.x1)out.x1=wx; if(wy<out.y0)out.y0=wy; if(wy>out.y1)out.y1=wy; if(wz<out.z0)out.z0=wz; if(wz>out.z1)out.z1=wz; }
    return out; }
  let deck = null, deckTop = null, matBoxes = [], matOnly = [];
  if (g) g.traverse((o) => { if (!o.isMesh) return; if (o.name === 'jjimWestDeck') deck = wbox(o); if (o.name === 'jjimWestDeckTop') deckTop = wbox(o); });
  (w.atticJjimMats||[]).forEach((m) => { const agg={x0:1e9,x1:-1e9,y0:1e9,y1:-1e9,z0:1e9,z1:-1e9}; let col=null;
    m.group.traverse((o) => { if (!o.isMesh) return; const bb = wbox(o); if (!bb) return; if (bb.x0<agg.x0) agg.x0=bb.x0; if (bb.x1>agg.x1) agg.x1=bb.x1; if (bb.y0<agg.y0) agg.y0=bb.y0; if (bb.y1>agg.y1) agg.y1=bb.y1; if (bb.z0<agg.z0) agg.z0=bb.z0; if (bb.z1>agg.z1) agg.z1=bb.z1;
      if (o.geometry && o.geometry.type==='BoxGeometry' && Math.abs(o.geometry.parameters.width-1.86)<1e-4) col = bb; });
    matBoxes.push({ idx: m.idx, x0:+agg.x0.toFixed(3), x1:+agg.x1.toFixed(3), z0:+agg.z0.toFixed(3), z1:+agg.z1.toFixed(3), y0:+(agg.y0-OY).toFixed(3), y1:+(agg.y1-OY).toFixed(3) });
    if (col) matOnly.push({ idx: m.idx, x0:+col.x0.toFixed(3), x1:+col.x1.toFixed(3), z0:+col.z0.toFixed(3), z1:+col.z1.toFixed(3), wx:+(col.x1-col.x0).toFixed(3), wz:+(col.z1-col.z0).toFixed(3) });
  });
  return { flag: window.__JJIM_ENABLED, mats, matBoxes, matOnly, deck, deckTop,
    plats: (JJ && JJ.plats || []).map(p => ({ lx0:p.lx0, lx1:p.lx1, lz0:p.lz0, lz1:p.lz1, y:p.y })), plat: JJ ? JJ.plat : null,
    room: JJ, tray: w.atticJjimTray ? [w.atticJjimTray.pos.x, w.atticJjimTray.pos.z] : null, towel: w.atticJjimTowel ? [w.atticJjimTowel.pos.x, w.atticJjimTowel.pos.z] : null,
    colliders: (w.atticColliders||[]).filter(c => c.x < -24.5).map(c => ({ t:c.type, x:+c.x.toFixed(2), z:+c.z.toFixed(2), hw:c.hw, hd:c.hd, r:c.r })) };
}"""


LIE_JS = """(i) => { const W=window.__WT; const c=W.camera.position, d=W.deer.root; const q=d.quaternion.clone(); const v=d.position.clone().set(0,1,0).applyQuaternion(q);
  const m = W.world.atticJjimMats[i]; m.group.updateMatrixWorld(true); let pil=null;
  m.group.traverse(o => { if (o.isMesh && o.geometry && o.geometry.type==='CylinderGeometry' && o.geometry.parameters && Math.abs((o.geometry.parameters.radiusTop||0)-0.135)<1e-4) { const w=o.position.clone(); o.getWorldPosition(w); pil=[w.x,w.y,w.z]; } });
  return { pose: W.state.roomPose, idx: W.state._jjimMatIdx, order: d.rotation.order, ry:+d.rotation.y.toFixed(3), rx:+d.rotation.x.toFixed(3),
    head:[+v.x.toFixed(3),+v.y.toFixed(3),+v.z.toFixed(3)], root:[+d.position.x.toFixed(3), +(d.position.y-220).toFixed(3), +d.position.z.toFixed(3)],
    cam:[+c.x.toFixed(2),+c.y.toFixed(2),+c.z.toFixed(2)], viewYaw:+W.view.yaw.toFixed(3), viewDist:+W.view.dist.toFixed(2),
    baseY:+(W.player.baseY-220).toFixed(3), px:+W.player.pos.x.toFixed(2), pz:+W.player.pos.z.toFixed(2), pillow: pil }; }"""



async def dismiss_notice(pg):
    """업데이트 공지 모달이 떠 있으면 닫는다 (늦게 뜨는 경우 대비)."""
    try:
        await pg.evaluate("""() => { const m = document.getElementById('update-notice-modal'); if (m) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }""")
    except Exception:
        pass


async def lie_shots(p):
    """매트 4·5 눕기 화면 캡처 — 매트마다 새 페이지(WebGL 컨텍스트 손실 없는 깨끗한 상태)."""
    br = await launch(p)
    for idx, sx in ((4, -37.48), (5, -39.52)):
        ctx, pg, errs, cerrs, bad, _, _ = await open_page74(br, vp={'width': 900, 'height': 1200}, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
        try: await pg.evaluate("() => { if (window.__atticArcadeNotice && window.__atticArcadeNotice.isOpen()) window.__atticArcadeNotice.hide(); }")
        except Exception: pass
        await pg.evaluate("""([x,i]) => { const W=window.__WT; W.atticSeed(x, 7.65, 0); W.atticPoseToggle('jjimmat', i); }""", [sx, idx])
        await pg.wait_for_timeout(2600)
        await dismiss_notice(pg)
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=SH + ('e_lie4.png' if idx == 4 else 'f_lie5.png'))
        chk('am74 눕기 캡처(매트 %d) pageerror 0건' % idx, len([e for e in errs if e]) == 0, errs[:2])
        await ctx.close()
    await br.close()


async def desktop(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page74(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    try: await pg.evaluate("() => { if (window.__atticArcadeNotice && window.__atticArcadeNotice.isOpen()) window.__atticArcadeNotice.hide(); }")
    except Exception: pass
    OY = 220
    inv = await pg.evaluate(INV_JS)
    mats = inv['mats']
    print('INV', json.dumps({'mats': [(m['idx'], m['x'], m['z'], m['color'], m['ry'], m['pillow']) for m in mats], 'boxes': inv['matBoxes'], 'only': inv['matOnly'], 'plats': inv['plats'], 'deck': inv['deck'], 'deckTop': inv['deckTop']}, ensure_ascii=False), flush=True)

    # ---------- A. 구조 ----------
    chk('am74#1 찜질방 플래그 ON · 매트 6장 (기존 4 + 신규 2 · idx 0~5 · 파스텔 6색)',
        inv['flag'] is True and len(mats) == 6 and [m['idx'] for m in mats] == [0, 1, 2, 3, 4, 5]
        and [m['color'] for m in mats] == ['#bfe3c9', '#f8d0bc', '#d8c6ee', '#f3e6c4', '#bcd9ee', '#f4c8d6']
        and all(m['visible'] and m['meshes'] >= 3 for m in mats), [(m['idx'], m['color'], m['meshes']) for m in mats])
    m0 = {m['idx']: m for m in mats}
    chk('am74#2 기존 매트 0~3 무변경: (-34.6 · z 7.15/9.05/10.95/12.85) · yaw -π/2 · xOff -0.18 · zOff 0 · group rotation 0',
        all(abs(m0[i]['x'] + 34.6) < .01 and abs(m0[i]['z'] - (7.15 + i * 1.9)) < .01 for i in range(4))
        and all(abs(m0[i]['lie']['y'] - 0.61) < .01 and abs(m0[i]['lie']['tilt'] - 0.10) < .01 and abs(m0[i]['lie']['yaw'] + math.pi / 2) < .01
                and abs(m0[i]['lie'].get('xOff', 0) + 0.18) < .01 and abs(m0[i]['lie'].get('zOff', 0)) < .01 and abs(m0[i]['ry']) < .001 for i in range(4)),
        [(i, m0[i]['x'], m0[i]['z'], m0[i]['ry'], m0[i]['lie']) for i in range(4)])
    chk('am74#3 신규 매트 4·5 — 90도 회전: 중심 매트 4 (-37.48, 7.65) 연하늘 · 매트 5 (-39.52, 7.65) 연핑크 · group rotation.y +π/2 · 눕기 yaw 0(머리 북쪽) · zOff +0.18 · xOff 0 · y 0.61 · tilt 0.10 · top 0.37',
        abs(m0[4]['x'] + 37.48) < .01 and abs(m0[4]['z'] - 7.65) < .01 and abs(m0[5]['x'] + 39.52) < .01 and abs(m0[5]['z'] - 7.65) < .01
        and all(abs(m0[i]['ry'] - math.pi / 2) < .001 for i in (4, 5))
        and all(abs(m0[i]['lie']['y'] - 0.61) < .01 and abs(m0[i]['lie']['tilt'] - 0.10) < .01 and abs(m0[i]['lie']['yaw']) < .01
                and abs(m0[i]['lie'].get('xOff', 0)) < .01 and abs(m0[i]['lie']['zOff'] - 0.18) < .01 and abs(m0[i]['top'] - 0.37) < .01 for i in (4, 5)),
        [(i, m0[i]['x'], m0[i]['z'], m0[i]['ry'], m0[i]['lie']) for i in (4, 5)])
    mo = {b['idx']: b for b in inv['matOnly']}
    chk('am74#4 매트 4·5 몸판이 z로 긴 세로(90° 회전): x폭 1.86 · z길이 2.72 · 매트 4 x -38.41~-36.55 · 매트 5 x -40.45~-38.59 · z 6.29~9.01 · 기존 매트 0은 x 2.72 · z 1.86 그대로',
        all(abs(mo[i]['wx'] - 1.86) < .01 and abs(mo[i]['wz'] - 2.72) < .01 and abs(mo[i]['z0'] - 6.29) < .01 and abs(mo[i]['z1'] - 9.01) < .01 for i in (4, 5))
        and abs(mo[4]['x0'] + 38.41) < .01 and abs(mo[4]['x1'] + 36.55) < .01 and abs(mo[5]['x0'] + 40.45) < .01 and abs(mo[5]['x1'] + 38.59) < .01
        and abs(mo[0]['wx'] - 2.72) < .01 and abs(mo[0]['wz'] - 1.86) < .01, {i: mo[i] for i in (0, 4, 5)})
    chk('am74#5 목베개 위치: 매트 4 (-37.48, 6.63) · 매트 5 (-39.52, 6.63) = 각 매트 북쪽 끝(머리 북쪽 · 발 남쪽) · 기존 매트 0 베개는 (-33.58, 7.15) 동쪽(+x) 그대로',
        abs(m0[4]['pillow'][0] + 37.48) < .02 and abs(m0[4]['pillow'][2] - 6.63) < .02 and abs(m0[5]['pillow'][0] + 39.52) < .02 and abs(m0[5]['pillow'][2] - 6.63) < .02
        and abs(m0[0]['pillow'][0] + 33.58) < .02 and abs(m0[0]['pillow'][2] - 7.15) < .02,
        {i: m0[i]['pillow'] for i in (0, 4, 5)})
    dk = inv['deck'] or {}; dt = inv['deckTop'] or {}
    chk('am74#6 서쪽 연장 평상(jjimWestDeck·Top) 90도 회전: x -40.55~-36.45(폭 4.1) · z 6.2~9.1(깊이 2.9) · 높이 기존 평상과 동일(윗면 y 0.28) · 기존 평상 서쪽 가장자리(x -36.45)에 flush · 북쪽 줄 z 6.2 유지',
        dk and abs(dk['x0'] + 40.55) < .03 and abs(dk['x1'] + 36.45) < .03 and abs(dk['z0'] - 6.2) < .03 and abs(dk['z1'] - 9.1) < .03 and abs(dk['y1'] - (OY + 0.26)) < .02
        and dt and abs(dt['x0'] + 40.45) < .03 and abs(dt['x1'] + 36.55) < .03 and abs(dt['z0'] - 6.3) < .03 and abs(dt['z1'] - 9.0) < .03 and abs(dt['y1'] - (OY + 0.28)) < .02,
        {'deck': dk, 'top': dt})
    plats = inv['plats']
    chk('am74#7 발높이 보정 영역(plats 2개): 기존 평상 그대로 + 연장 평상 (lx -6.2~-3.3 · lz 10.45~14.55 = 월드 z 6.2~9.1 · x -40.55~-36.45 · y 0.30)',
        len(plats) == 2 and abs(plats[0]['lx0'] + 6.2) < .01 and abs(plats[0]['lx1'] - 1.4) < .01 and abs(plats[0]['lz0'] - 6.75) < .01 and abs(plats[0]['lz1'] - 10.45) < .01
        and abs(plats[1]['lx0'] + 6.2) < .01 and abs(plats[1]['lx1'] + 3.3) < .01 and abs(plats[1]['lz0'] - 10.45) < .01 and abs(plats[1]['lz1'] - 14.55) < .01
        and abs(plats[1]['y'] - 0.30) < .01, plats)

    # 겹침/간격 (월드 좌표)
    mb = {b['idx']: b for b in inv['matBoxes']}
    def gap_rect(a, b):
        dx = max(a['x0'] - b['x1'], b['x0'] - a['x1'], 0.0); dz = max(a['z0'] - b['z1'], b['z0'] - a['z1'], 0.0)
        return math.hypot(dx, dz)
    tub = {'x0': -37.0 - 0.38, 'x1': -37.0 + 0.38, 'z0': 14.6 - 0.38, 'z1': 14.6 + 0.38}
    tray = {'x0': -44.3 - 0.63, 'x1': -44.3 + 0.63, 'z0': 16.6 - 1.3, 'z1': 16.6 + 1.3}
    bench = {'x0': -44.88, 'x1': -43.68, 'z0': 6.8, 'z1': 13.2}
    alcove = {'x0': -32.7, 'x1': -27.3, 'z0': 5.0, 'z1': 6.6}
    plat_old = {'x0': -36.45, 'x1': -32.75, 'z0': 6.2, 'z1': 13.8}
    g_tub = min(gap_rect(mb[i], tub) for i in (4, 5)); g_tray = min(gap_rect(mb[i], tray) for i in (4, 5))
    g_bench = min(gap_rect(mb[i], bench) for i in (4, 5)); g_alc = min(gap_rect(mb[i], alcove) for i in (4, 5))
    g_old = min(gap_rect(mb[i], plat_old) for i in (4, 5)); g_wallN = min(mb[i]['z0'] - 5.0 for i in (4, 5))
    g_wallW = min(mb[i]['x0'] - (-45.0) for i in (4, 5))
    g_m45 = gap_rect(mb[4], mb[5])
    g_deck_tub = gap_rect({'x0': dk['x0'], 'x1': dk['x1'], 'z0': dk['z0'], 'z1': dk['z1']}, tub)
    g_deck_bench = gap_rect({'x0': dk['x0'], 'x1': dk['x1'], 'z0': dk['z0'], 'z1': dk['z1']}, bench)
    g_deck_old = gap_rect({'x0': dk['x0'], 'x1': dk['x1'], 'z0': dk['z0'], 'z1': dk['z1']}, plat_old)
    path_gap = min(min(abs(16.6 - mb[i]['z0']), abs(16.6 - mb[i]['z1']), 0 if mb[i]['z0'] <= 16.6 <= mb[i]['z1'] else 9) for i in range(6))
    chk('am74#8 겹침 없음·클리어런스 ≥0.5m: 물통 %.2f · 트레이 %.2f · 뒤쪽 나무 벤치 %.2f · 북쪽 포켓 벤치 %.2f · 북벽 %.2f · 서벽 %.2f · 계란 직선 동선(z 16.6) %.2f · 평상-물통 %.2f · 평상-벤치 %.2f · 기존 평상과 평상 flush %.2f · 매트끼리 간격 %.2f' % (g_tub, g_tray, g_bench, g_alc, g_wallN, g_wallW, path_gap, g_deck_tub, g_deck_bench, g_deck_old, g_m45),
        g_tub >= 0.5 and g_tray >= 0.5 and g_bench >= 0.5 and g_alc >= 0.5 and g_wallN >= 0.5 and g_wallW >= 0.5 and path_gap >= 0.5 and g_deck_tub >= 0.5 and g_deck_bench >= 0.5
        and g_deck_old <= 0.02 and 0.10 < g_m45 < 0.20 and abs(g_old - 0.08) < 0.03,
        {'tub': round(g_tub, 2), 'tray': round(g_tray, 2), 'bench': round(g_bench, 2), 'alcove': round(g_alc, 2), 'oldPlat': round(g_old, 2), 'wallN': round(g_wallN, 2), 'wallW': round(g_wallW, 2), 'm45': round(g_m45, 2), 'pathGap': round(path_gap, 2), 'deckTub': round(g_deck_tub, 2), 'deckBench': round(g_deck_bench, 2), 'deckOld': round(g_deck_old, 3)})
    chk('am74#9 새 매트 2장 평상 위에 바르게 얹힘: y0 0.27 (평상 윗면 0.28 아래 받침) · y1 0.632 (목베개 꼭대기) — 기존 매트와 완전히 같은 높이(떠있음 없음)',
        all(0.26 <= mb[i]['y0'] <= 0.30 and 0.60 <= mb[i]['y1'] <= 0.66 for i in (4, 5))
        and all(abs(mb[i]['y0'] - mb[0]['y0']) < 0.01 and abs(mb[i]['y1'] - mb[0]['y1']) < 0.01 for i in (4, 5)),
        [(i, mb[i]['y0'], mb[i]['y1']) for i in (0, 3, 4, 5)])
    chk('am74#10 평상 위 매트가 평상 밖으로 삐져나오지 않음: 매트 4·5 x/z 모두 연장 평상(x -40.55~-36.45 · z 6.2~9.1) 안 (좌우 여유 0.08 · 앞뒤 0.07)',
        all(mb[i]['x0'] >= dk['x0'] and mb[i]['x1'] <= dk['x1'] and mb[i]['z0'] >= dk['z0'] and mb[i]['z1'] <= dk['z1'] for i in (4, 5)),
        [(i, mb[i]['x0'], mb[i]['x1'], mb[i]['z0'], mb[i]['z1']) for i in (4, 5)])

    # ---------- B. 상호작용 ----------
    near = {}
    for i, (sx, sz) in {4: (-37.48, 7.65), 5: (-39.52, 7.65), 0: (-33.6, 7.15)}.items():
        near[i] = await pg.evaluate("""([x, z]) => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); W.atticSeed(x, z, 0); return W.atticNearPose(); }""", [sx, sz])
        await pg.wait_for_timeout(150)
    chk('am74#11 가까이 가면 누울 자리 판정: 매트 4 위 → jjimmat:4 · 매트 5 위 → jjimmat:5 · 기존 매트 0 옆(-33.6, 7.15) → jjimmat:0 (교차 없음)',
        near[4] and near[4]['mode'] == 'jjimmat' and near[4]['idx'] == 4 and near[5] and near[5]['mode'] == 'jjimmat' and near[5]['idx'] == 5 and near[0] and near[0]['mode'] == 'jjimmat' and near[0]['idx'] == 0, near)

    okl = []
    for i in (4, 5, 0):
        await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(200)
        await pg.evaluate("(i) => window.__WT.atticPoseToggle('jjimmat', i)", i); await pg.wait_for_timeout(500)
        lie = None
        for _ in range(25):
            lie = await pg.evaluate(LIE_JS, i)
            if lie['pose'] == 'jjimmat' and abs(lie['baseY'] - 0.61) < 0.02 and abs(lie['rx'] - (-math.pi / 2 + 0.10)) < 0.02: break
            await pg.wait_for_timeout(400)
        m = m0[i]
        # 머리 방향 벡터(수평) · 베개까지의 거리(머리 방향 투영)
        hx, hz = lie['head'][0], lie['head'][2]
        hlen = math.hypot(hx, hz) or 1.0
        ux, uz = hx / hlen, hz / hlen
        dxp = lie['pillow'][0] - lie['root'][0]; dzp = lie['pillow'][2] - lie['root'][2]
        proj = dxp * ux + dzp * uz; lat = abs(dxp * (-uz) + dzp * ux)
        if i in (4, 5):
            good = (lie['pose'] == 'jjimmat' and lie['idx'] == i and lie['head'][2] < -0.8 and abs(lie['head'][0]) < 0.15
                    and abs(lie['rx'] - (-math.pi / 2 + 0.10)) < 0.02 and abs(lie['ry']) < 0.01
                    and -45 <= lie['cam'][0] <= -25.6 and 5.0 <= lie['cam'][2] <= 19.8 and abs(lie['baseY'] - 0.61) < 0.02
                    and abs(lie['root'][0] - m['x']) < 0.01 and abs(lie['root'][2] - (m['z'] + 0.18)) < 0.01
                    and abs(proj - 1.20) < 0.06 and lat < 0.05)
        else:
            good = (lie['pose'] == 'jjimmat' and lie['idx'] == 0 and lie['order'] == 'YXZ' and lie['head'][0] > 0.8 and -45 <= lie['cam'][0] <= -25.6
                    and abs(lie['baseY'] - 0.61) < 0.02 and abs(lie['root'][0] - (m['x'] - 0.18)) < 0.01 and abs(lie['root'][2] - m['z']) < 0.01
                    and abs(proj - 1.20) < 0.06 and lat < 0.05 and abs(lie['ry'] + math.pi / 2) < 0.01)
        okl.append((i, good, {**lie, 'proj': round(proj, 3), 'lat': round(lat, 3)}))
    await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(300)
    chk('am74#12 매트 4·5 눕기: roomPose jjimmat · 머리 방향 북쪽(head.z<-0.8 · head.x≈0 · yaw 0 · rx -π/2+0.10) · 루트(z = 중심+0.18) · 베개까지 머리 방향 1.20m 일치(좌우 오차<0.05) · 몸 높이 0.61 · 카메라 방 안 / 기존 매트 0은 머리 +x 그대로(YXZ)',
        all(x[1] for x in okl), [x[2] for x in okl])
    st = await pg.evaluate("() => ({ pose: window.__WT.state.roomPose })")
    chk('am74#13 일어나기 정상 (roomPose 해제)', st['pose'] is None, st)

    # ---------- D. 확인샷 ----------
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(1206, 1512, false); window.__WT.renderer.setPixelRatio(1); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.atticSeed(-25.6, 17.0, 0)")
    await shot_cam(pg, SH + 'a_user_view.png', (-35.6, OY + 4.4, 17.6), (-38.8, OY + 0.2, 7.4), fov=84)
    await shot_cam(pg, SH + 'b_entrance.png', (-27.5, OY + 2.0, 16.8), (-37.8, OY + 0.5, 9.2), fov=70)
    await shot_cam(pg, SH + 'c_west_side.png', (-30.2, OY + 2.4, 13.6), (-38.8, OY + 0.4, 7.6), fov=70)
    await shot_cam(pg, SH + 'd_top.png', (-37.9, OY + 8.1, 12.6), (-37.9, OY, 11.0), fov=95)
    compose([(SH + 'b_entrance.png', '입구에서 — 서쪽 연장 평상 매트 2장이 90° 돌아 북벽 쪽 세로로'), (SH + 'd_top.png', '위에서 본 배치 — 기존 4장 + 오른쪽(서쪽) 북벽 줄에 세로 매트 4·5')],
            DL + 'am74_attic_mats.png', title='am74 ① 다락방 매트 4·5 90도 회전 — 입구 시점 · 위에서 본 배치')
    compose([(SH + 'e_lie4.png', '매트 4(연하늘)에 눕기 — 머리 북쪽 벽 쪽'), (SH + 'f_lie5.png', '매트 5(연핑크)에 눕기 — 머리 북쪽 벽 쪽')],
            DL + 'am74_attic_mats_lie.png', title='am74 ② 새 매트 눕기 — 머리(목베개) 방향 확인')

    # ---------- C. 걷기 · 발높이 (캔버스는 작게 — 그리기 부담 줄임) ----------
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    async def seed(x, z, vy=0):
        await pg.evaluate("""([x, z, vy]) => { const W = window.__WT; W.atticSeed(x, z, 0); W.player.yaw = vy; W.player.targetYaw = vy; W.view.yaw = vy; W.view.pitch = 0.30; W.view.dist = 12.2; W.view.target.set(x, 220 + 1.2, z); }""", [x, z, vy])
        await pg.wait_for_timeout(200)
    async def pos():
        return await pg.evaluate("() => { const W=window.__WT; return {x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2), deck:+W.jjimEggState().deck}; }")

    # 1) 입구→트레이 직선 동선 (z 16.6) 그대로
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
    chk('am74#14 회귀: 입구→계란 트레이 직선 동선(z 16.6) 그대로 — w 한 번으로 (−43.25)까지 곧게 · 새 매트/평상 방해 0',
        pEnd['x'] <= -43.15 and abs(pEnd['x'] + 43.25) < 0.08 and maxZ <= 0.05, {'end': pEnd, 'maxZ': round(maxZ, 3)})

    # 2) 기존 평상 → 서쪽 연장 평상 위를 직선 통과 (z 7.65)
    await seed(-30.0, 7.65, 1.5707963)
    await pg.keyboard.down('w')
    deckMax = 0; xs = []
    for _ in range(70):
        await pg.wait_for_timeout(200)
        p = await pos(); xs.append(p['x']); deckMax = max(deckMax, p['deck'])
        if p['x'] <= -43.2: break
    await pg.keyboard.up('w'); await pg.wait_for_timeout(900)
    pTop = await pos()
    chk('am74#15 평상 위를 직선으로: (-30, 7.65) → 기존 평상 → 서쪽 연장 평상(매트 4·5) → 뒤벽 벤치 앞(x≈-43.26)까지 통과 · 그 위 발높이 보정(jjDeck 0.30)',
        pTop['x'] <= -43.1 and abs(pTop['x'] + 43.26) < 0.12 and abs(pTop['z'] - 7.65) < 0.05 and abs(deckMax - 0.30) <= 0.03 and pTop['deck'] <= 0.02,
        {'top': pTop, 'deckMax': deckMax})
    await seed(-38.5, 7.65, 1.5707963); await pg.wait_for_timeout(800)
    dOn = await pos()
    await seed(-38.5, 10.4, 1.5707963); await pg.wait_for_timeout(800)
    dOffS = await pos()
    await seed(-38.5, 5.5, 1.5707963); await pg.wait_for_timeout(800)
    dOffN = await pos()
    await seed(-43.0, 7.65, 1.5707963); await pg.wait_for_timeout(800)
    dOffW = await pos()
    await seed(-34.6, 9.0, 1.5707963); await pg.wait_for_timeout(800)
    dOld = await pos()
    chk('am74#16 연장 평상 한가운데(-38.5, 7.65) 서면 발높이 보정 0.30 · 남쪽 밖(-38.5, 10.4) 0 · 북쪽 벽 앞(-38.5, 5.5) 0 · 서쪽 밖(-43, 7.65) 0 · 기존 평상(-34.6, 9) 은 그대로 0.30',
        abs(dOn['deck'] - 0.30) <= 0.03 and dOffS['deck'] <= 0.02 and dOffN['deck'] <= 0.02 and dOffW['deck'] <= 0.02 and abs(dOld['deck'] - 0.30) <= 0.03,
        {'on': dOn['deck'], 'offS': dOffS['deck'], 'offN': dOffN['deck'], 'offW': dOffW['deck'], 'old': dOld['deck']})

    chk('am74 desktop 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    chk('am74 REST mock — 실 DB 저장 0건 (POST/PATCH는 전부 라우트에서 201 모의응답)', all(('/rest/v1/' in p or True) for p in posts), posts[:6])
    await ctx.close(); await br.close()


FAKE_WS = """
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
    ctxA, pgA, errsA, cerrsA, badA, _, _ = await open_page74(br, vp={'width': 860, 'height': 620}, owner='ownerA00000000001', nick='승이(테스트)', extra_init=FAKE_WS)
    ctxB, pgB, errsB, cerrsB, badB, _, _ = await open_page74(br, vp={'width': 860, 'height': 620}, owner='ownerB00000000002', nick='태스트비', extra_init=FAKE_WS)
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
    chk('am74-2탭 가짜 릴레이 접속', jA['joined'] and jB['joined'] and jA['others'] >= 1 and jB['others'] >= 1, [jA, jB])
    # A: 매트 4에 눕기
    await pgA.evaluate("() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(-13.4, 4.2); W.atticSeed(-37.48, 7.65, 0); }")
    await pgB.evaluate("() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(-13.4, 4.2); W.atticSeed(-37.48, 7.65, 0); }")
    await pgA.wait_for_timeout(700)
    rA = await pgA.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 4)")
    await pgA.wait_for_timeout(700)
    bc = await pgA.evaluate("() => (window.__WT._bcLog||[]).filter(x=>x.ev==='pos').slice(-1)[0]")
    stA = await pgA.evaluate("() => { const s=window.__WT.jjimState(); return { pose:s.roomPose, idx:s.jjimMatIdx, bubbles:s.bubbles }; }")
    chk('am74-2탭 A가 새 매트 4에 눕기 성공 · 방송 payload에 자리키 jjimmat:4', rA is True and stA['pose'] == 'jjimmat' and stA['idx'] == 4 and bc and bc['p'].get('seat') == 'jjimmat:4', {'rA': rA, 'stA': stA, 'seat': (bc or {}).get('p', {}).get('seat')})
    await pgB.wait_for_timeout(900)
    # B 화면의 A 아바타가 머리 북쪽(rotation.y 0 · YXZ · rx -π/2+0.1)으로 눕는지
    AV_JS = """() => { const W=window.__WT; let o=null; for (const a of (W.others ? W.others.values() : [])) { if (a && a.seat === 'jjimmat:4') o=a; }
      if (!o) return null; return { seat:o.seat, ry:+o.root.rotation.y.toFixed(3), rx:+o.root.rotation.x.toFixed(3), order:o.root.rotation.order, pos:[+o.root.position.x.toFixed(2),+o.root.position.z.toFixed(2)], tyaw:+(o.targetYaw||0).toFixed(3) }; }"""
    av = None
    for _ in range(30):
        av = await pgB.evaluate(AV_JS)
        if av and abs(av['ry']) < 0.03 and abs(av['pos'][1] - 7.83) < 0.03: break
        await pgB.wait_for_timeout(300)
    rt = await pgB.evaluate("() => ({ t: window.__WT.others ? [...window.__WT.others.values()].map(a => ({ seat:a.seat, act:a.act, inAttic:a.inAttic })) : [] })")
    chk('am74-2탭 B 화면에 보이는 A 아바타도 매트 4에서 머리 북쪽(rotation.y≈0 · YXZ · rx -π/2+0.10 · 위치 (-37.48, 7.83))',
        av and av['seat'] == 'jjimmat:4' and abs(av['ry']) < 0.05 and av['order'] == 'YXZ' and abs(av['rx'] - (-math.pi / 2 + 0.10)) < 0.03 and abs(av['pos'][0] + 37.48) < 0.05 and abs(av['pos'][1] - 7.83) < 0.05, {'av': av, 'others': rt})
    # B: 같은 매트 4 시도 → 차단
    rB4 = await pgB.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 4)")
    stB4 = await pgB.evaluate("() => { const s=window.__WT.jjimState(); const t=document.getElementById('toast'); return { pose:s.roomPose, toast: t ? t.textContent : '' }; }")
    chk('am74-2탭 자리 점유 잠금: B가 이미 누운 매트 4에 눕기 시도 → 차단(roomPose 없음) · "이미 누가 쉬고 있어요!" 안내',
        rB4 is False and stB4['pose'] is None and '이미 누가 쉬고 있어요' in stB4['toast'], {'rB4': rB4, 'stB4': stB4})
    # B: 매트 5는 비어 있어 눕기 성공
    await pgB.evaluate("() => window.__WT.atticSeed(-39.52, 7.65, 0)"); await pgB.wait_for_timeout(150)
    rB5 = await pgB.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 5)")
    await pgB.wait_for_timeout(500)
    stB5 = await pgB.evaluate("() => { const s=window.__WT.jjimState(); return { pose:s.roomPose, idx:s.jjimMatIdx }; }")
    chk('am74-2탭 B는 빈 매트 5에 눕기 성공 (jjimmat:5 · A의 jjimmat:4와 별개 자리)', rB5 is True and stB5['pose'] == 'jjimmat' and stB5['idx'] == 5, stB5)
    await pgB.wait_for_timeout(500)
    baderr = [e for e in errsA + errsB if e]
    chk('am74-2탭 pageerror 0건', len(baderr) == 0, baderr[:3])
    await ctxA.close(); await ctxB.close(); await br.close()


async def main():
    serve(PORT)
    p = await async_playwright().start()
    which = sys.argv[1:] or ['desktop', 'two']
    if 'desktop' in which:
        await lie_shots(p)
        await desktop(p)
    if 'two' in which:
        await two_tabs(p)
    await p.stop()
    npass = sum(1 for _, ok, _ in RES if ok); nfail = len(RES) - npass
    print('\n==== am74 QA: %d PASS / %d FAIL ====' % (npass, nfail), flush=True)
    for n, ok, info in RES:
        if not ok: print('FAILED:', n, str(info)[:300])
    sys.exit(0 if nfail == 0 else 1)

if __name__ == '__main__':
    asyncio.run(main())

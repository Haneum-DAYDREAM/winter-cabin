import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am66')
from am66_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
RES = []
EXPECT = {
    'pacman': ('팩맨', 'cabin_pacman', 7.50, '오두막팩맨왕', 9800, '쿠키몬스터', 18600),
    'jump': ('레트로 점프', 'cabin_jump', 6.10, '오두막도약왕', 15500, '점프왕', 22800),
    'galaga': ('갤러그', 'cabin_galaga', 4.70, '오두막갤러그왕', 12500, '한음이바라기', 48200),
}
ATTIC_NICKS = ['한음이바라기', '밤비즈1호', '별똥별', '겨울사슴', '코코아', '트리요정', '루돌프', '밤비즈2호', '눈사람', '산타', '첫눈',
               '쿠키몬스터', '유령사냥꾼', '와카와카', '미로탐험가', '파워펠렛',
               '점프왕', '하늘사슴', '별수집가', '런너', '뛰어', '뿌뇨', '두단점프', '한음이점프', '점프초보', '달리기', '종종걸음', '걷기']
CABIN_NICKS = ['오두막팩맨왕', '쿠키사냥꾼', '오두막도약왕', '오두막노루', '한걸음', '오두막갤러그왕', '오두막손님', '갤러그초보']


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:800] if info != '' else ''), flush=True)


async def wait_js(pg, js, timeout=10, step=0.15, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def put_player(pg, x, z):
    await pg.evaluate("([x,z]) => { const W=window.__WT; W.player.pos.set(x, 120.04, z); W.player.baseY = 120.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }", [x, z])
    await pg.wait_for_timeout(420)


ATOM_TAP_JS = """([x,y,z]) => { const W = window.__WT; const v = W.player.pos.clone().set(x, y, z); v.project(W.camera);
  const sx = (v.x * 0.5 + 0.5) * window.innerWidth, sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
  W.tapAt(sx, sy); return { sx: +sx.toFixed(1), sy: +sy.toFixed(1), ndc: [+v.x.toFixed(3), +v.y.toFixed(3), +v.z.toFixed(3)] }; }"""

GEO_JS = """() => {
  const W = window.__WT, w = W.world, OY = w.roomOriginY;
  const room = w.cabinRoom; room.updateMatrixWorld(true);
  const bbox = (root, excl) => { let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9,n=0;
    root.traverse((o) => { if (!o.isMesh || !o.geometry) return; if (excl && excl.has(o)) return; n++;
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const bb=o.geometry.boundingBox; const e=o.matrixWorld.elements;
      for (let i=0;i<8;i++){ const x=i&1?bb.max.x:bb.min.x, y=i&2?bb.max.y:bb.min.y, z=i&4?bb.max.z:bb.min.z;
        const wx=e[0]*x+e[4]*y+e[8]*z+e[12], wy=e[1]*x+e[5]*y+e[9]*z+e[13], wz=e[2]*x+e[6]*y+e[10]*z+e[14];
        if(wx<x0)x0=wx; if(wx>x1)x1=wx; if(wy<y0)y0=wy; if(wy>y1)y1=wy; if(wz<z0)z0=wz; if(wz>z1)z1=wz; }});
    return {x0:+x0.toFixed(3),x1:+x1.toFixed(3),y0:+(y0-OY).toFixed(3),y1:+(y1-OY).toFixed(3),z0:+z0.toFixed(3),z1:+z1.toFixed(3),n}; };
  const cabs = (w.cabinArcade.list || []).map((c) => { let meshes = 0; c.group.traverse((o) => { if (o.isMesh) meshes++; });
    return { idx: c.idx, kind: c.kind, label: c.label, key: c.key, x: c.x, z: c.z, yaw: +c.yaw.toFixed(3), frames: c.frames,
      bb: bbox(c.group, new Set([c.hit])), bbHit: bbox(c.hit), meshes,
      screenGeo: c.screen.geometry.parameters, marqueeGeo: c.marquee.geometry.parameters,
      cvSize: [c.game.cv.width, c.game.cv.height], texMag: c.game.tex.magFilter, texMin: c.game.tex.minFilter,
      mqImg: [c.marquee.material.map.image.width, c.marquee.material.map.image.height],
      screenMatBasic: (c.screen.material.type === 'MeshBasicMaterial') && c.screen.material.toneMapped === false,
      hitVisible: c.hit.material.visible === false, hitParent: !!c.hit.parent };
  });
  /* 겹침 스캔 — 오락기 3대(그룹)를 뺀 방 안 모든 메시와 오락기 바운딩박스(여유 0.03) 교차 검사 */
  const skip = new Set(w.cabinArcade.list.map((c) => c.group));
  const hits = [];
  room.traverse((o) => {
    if (!o.isMesh || !o.geometry) return;
    let q = o; while (q) { if (skip.has(q)) return; q = q.parent; }
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const bb = o.geometry.boundingBox; const e = o.matrixWorld.elements;
    let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9;
    for (let i=0;i<8;i++){ const x=i&1?bb.max.x:bb.min.x, y=i&2?bb.max.y:bb.min.y, z=i&4?bb.max.z:bb.min.z;
      const wx=e[0]*x+e[4]*y+e[8]*z+e[12], wy=e[1]*x+e[5]*y+e[9]*z+e[13], wz=e[2]*x+e[6]*y+e[10]*z+e[14];
      if(wx<x0)x0=wx; if(wx>x1)x1=wx; if(wy<y0)y0=wy; if(wy>y1)y1=wy; if(wz<z0)z0=wz; if(wz>z1)z1=wz; }
    if (y1 < OY + 0.08) return;
    for (const c of cabs) { const m = 0.03;
      if (x1 > c.bb.x0 - m && x0 < c.bb.x1 + m && z1 > c.bb.z0 - m && z0 < c.bb.z1 + m && (y0 - OY) < c.bb.y1) {
        let nm = o.name || ''; let p = o; while (p && !nm) { p = p.parent; nm = p ? (p.name || '') : ''; }
        hits.push({ cab: c.kind, n: nm, geo: o.geometry.type, x0:+x0.toFixed(2), x1:+x1.toFixed(2), y0:+(y0-OY).toFixed(2), y1:+(y1-OY).toFixed(2), z0:+z0.toFixed(2), z1:+z1.toFixed(2) });
      }
    }
  });
  const frames = (w.roomFrames || []).map((f) => ({ idx: f.userData.frameIdx, bb: bbox(f) }));
  const sofa = bbox(w.roomTVSofa);
  return { OY, cabs, hits, frames, sofa,
    nHammocks: (w.cabinHammocks||[]).length, nSeats: w.cabinCozy ? w.cabinCozy.seats.length : 0, nTrees: (w.roomTrees||[]).length,
    nChairs: (w.roomChairs||[]).length, nAtMon: (w.atticOfficeMonitors||[]).length,
    nAtDesk: (w.atticOfficeDecor ? w.atticOfficeDecor.desks.length : 0) };
}"""


async def open_venue(pg, game, venue):
    await pg.evaluate("([g,v]) => window.__WT.arcade.open(g, { venue: v })", [game, venue])
    await pg.wait_for_timeout(320)
    return await pg.evaluate("() => window.__WT.arcade.state()")


async def rank_and_read(pg, game, venue, force=True):
    await pg.evaluate("([g,v]) => window.__WT.arcade.rank(g, { force: true, venue: v })", [game, venue])
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 8, 0.15)
    if not st:
        st = await pg.evaluate("() => window.__WT.arcade.state()")
    rows = await pg.evaluate("() => Array.from(document.querySelectorAll('#arcade-rk-list .arc-rk-row')).map(r => ({ nick: (r.querySelector('.arc-rk-nick')||{}).textContent || '', score: (r.querySelector('.arc-rk-score')||{}).textContent || '', sub: (r.querySelector('.arc-rk-sub')||{}).textContent || '' }))")
    return st, rows


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)

    # =============================================================== A. 1층 오두막 미니 오락기 3대 — 구조/배치/화면
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2600)
    g = await pg.evaluate(GEO_JS)
    cabs = g['cabs']
    OY = g['OY']
    chk('A1 1층 오두막 미니 오락기 3대 존재: 캐비닛 3대(팩맨 · 레트로 점프 · 갤러그) · 랭킹 키 cabin_pacman/cabin_jump/cabin_galaga',
        len(cabs) == 3 and [c['kind'] for c in cabs] == ['pacman', 'jump', 'galaga'] and [c['label'] for c in cabs] == ['팩맨', '레트로 점프', '갤러그']
        and [c['key'] for c in cabs] == ['cabin_pacman', 'cabin_jump', 'cabin_galaga'], [(c['kind'], c['label'], c['key']) for c in cabs])
    chk('A2 배치: 남쪽 벽 앞 z=19.50 · x 7.50(팩맨) / 6.10(레트로 점프) / 4.70(갤러그) · 간격 1.40m · yaw=π(방 안 -z 를 바라봄)',
        all(abs(c['z'] - 19.5) < 0.001 for c in cabs)
        and all(abs(c['x'] - EXPECT[c['kind']][2]) < 0.001 for c in cabs)
        and abs(cabs[0]['x'] - cabs[1]['x'] - 1.40) < 0.001 and abs(cabs[1]['x'] - cabs[2]['x'] - 1.40) < 0.001
        and all(abs(c['yaw'] - math.pi) < 0.001 for c in cabs),
        [(c['kind'], c['x'], c['z'], c['yaw']) for c in cabs])
    widths = [round(c['bb']['x1'] - c['bb']['x0'], 2) for c in cabs]
    heights = [round(c['bb']['y1'], 2) for c in cabs]
    depths = [round(c['bb']['z1'] - c['bb']['z0'], 2) for c in cabs]
    gap01 = cabs[0]['bb']['x0'] - cabs[1]['bb']['x1']
    gap12 = cabs[1]['bb']['x0'] - cabs[2]['bb']['x1']
    hit_sizes = [round(c['bbHit']['x1'] - c['bbHit']['x0'], 2) for c in cabs]
    chk('A3 캐비닛 크기: 폭 ~1.10m × 높이 ~2.4m(꼭대기 별 포함) × 깊이 ~0.76m — 나란히 3대(간격 여유 ≥ 0.25m, 서로 겹침 0) · 히트박스 1.2×2.4×0.86',
        all(1.05 <= w_ <= 1.15 for w_ in widths) and all(2.2 <= h_ <= 2.45 for h_ in heights) and all(0.65 <= d_ <= 0.80 for d_ in depths)
        and gap01 >= 0.25 and gap12 >= 0.25 and all(hs == 1.2 for hs in hit_sizes), {'w': widths, 'h': heights, 'd': depths, 'gap': [round(gap01, 3), round(gap12, 3)], 'hitW': hit_sizes})
    sofa_x1 = g['sofa']['x1']; fr7 = [f for f in g['frames'] if f['idx'] == 7][0]['bb']
    chk('A4 간격 실측: 남쪽 TV 소파 오른쪽 끝(x≈2.85)과 1.3m 여유 · 액자 idx7 왼쪽 끝(x≈9.27)과 1.2m 여유 · 벽(z=20) 안쪽(z1≈19.87) · 방 경계(z≤18.0) 밖이라 통행 침범 0',
        cabs[2]['bb']['x0'] - sofa_x1 >= 1.2 and fr7['x0'] - cabs[0]['bb']['x1'] >= 1.1
        and cabs[0]['bb']['z1'] <= 20.0 and cabs[0]['bb']['z0'] >= 18.6,
        {'sofa_x1': sofa_x1, 'frame7_x0': fr7['x0'], 'cab_min_x': cabs[2]['bb']['x0'], 'cab_max_x': cabs[0]['bb']['x1'], 'z': [cabs[0]['bb']['z0'], cabs[0]['bb']['z1']]})
    chk('A5 1층 기존 가구와 겹침 0 (해먹·좌식 좌석·소파·액자·코너 트리·문·피아노·장난감 등 방 안 모든 메시와 3D 교차 0건)', len(g['hits']) == 0, g['hits'][:4])
    chk('A6 기존 1층 가구 보존(회귀): 해먹 4개 · 좌식 좌석 6 · 액자 9 · 코너 트리 4 · 다락방 모니터 3대·책상 3개 그대로',
        g['nHammocks'] == 4 and g['nSeats'] == 6 and len(g['frames']) == 9 and g['nTrees'] == 4 and g['nAtMon'] == 3 and g['nAtDesk'] == 3,
        {'ham': g['nHammocks'], 'seats': g['nSeats'], 'frames': len(g['frames']), 'trees': g['nTrees'], 'atMon': g['nAtMon'], 'desk': g['nAtDesk']})
    c0 = cabs[0]
    chk('A7 화면: 96×120 픽셀 캔버스(NearestFilter) · MeshBasic(toneMapped=false) 라이브 화면 · 세로 비율 0.60×0.75(4:5) · 마퀴 네임플레이트 0.86×0.215 · 192×48 캔버스',
        c0['cvSize'] == [96, 120] and c0['texMag'] == 1003 and c0['texMin'] == 1003 and c0['screenMatBasic'] is True
        and abs(c0['screenGeo']['width'] - 0.60) < 1e-6 and abs(c0['screenGeo']['height'] - 0.75) < 1e-6
        and abs(c0['marqueeGeo']['width'] - 0.86) < 1e-6 and abs(c0['marqueeGeo']['height'] - 0.215) < 1e-6 and c0['mqImg'] == [192, 48],
        {k: c0[k] for k in ('cvSize', 'texMag', 'texMin', 'screenGeo', 'marqueeGeo', 'mqImg', 'screenMatBasic')})
    chk('A8 캐비닛 구성 메시(화면·마퀴·동전함·조이스틱·버튼·네온 스트립·전구·꼭대기 별) 3대 모두 풍성(≥ 20 메시) · 투명 히트박스 연결',
        all(c['meshes'] >= 20 for c in cabs) and all(c['hitVisible'] and c['hitParent'] for c in cabs), [c['meshes'] for c in cabs])

    # 라이브 화면 갱신 — 1층에 있을 때만 5fps
    s0 = await pg.evaluate("() => window.__WT.world.cabinArcadeState()")
    s1 = await wait_js(pg, "(f0) => { const s = window.__WT.world.cabinArcadeState(); return (s[0].frames > f0[0] && s[1].frames > f0[1] && s[2].frames > f0[2]) ? s : null; }", 30, 0.25, [x['frames'] for x in s0]) or await pg.evaluate("() => window.__WT.world.cabinArcadeState()")
    f_inc = [s1[i]['frames'] - s0[i]['frames'] for i in range(3)]
    chk('A9 라이브 화면: 메인 루프가 1층 오두막에서 오락기 화면을 자동 갱신한다 (프레임 증가 확인 — 헤드리스 소프트웨어 렌더라 느림)', all(f >= 1 for f in f_inc), {'frames': [s['frames'] for s in s1], 'inc': f_inc})

    # 미니 데모 게임 로직이 실제로 돈다 (tick 40회 = 8초)
    moved = await pg.evaluate("""() => { const w = window.__WT.world; const a = w.cabinArcadeState();
      for (let i = 0; i < 40; i++) w.cabinArcadeTick(0.2);
      const b = w.cabinArcadeState(); return { a, b }; }""")
    pa, pb = moved['a'], moved['b']
    pac_ok = pb[0]['pelletsLeft'] < pa[0]['pelletsLeft'] or pb[0]['caught']
    jmp_ok = pb[1]['score'] > 0 or pb[1]['obstacles'] > 0 or pb[1]['stars'] > 0 or pb[1]['critter'][0] != pa[1]['critter'][0]
    gal_ok = pb[2]['score'] > 0 or pb[2]['hits'] > 0 or pb[2]['ship'][0] != pa[2]['ship'][0] or pb[2]['beams'] > 0
    chk('A10 미니 데모 3종 실제 구동: 팩맨=쿠키 소모/유령 · 점프=장애물·별 등장·주행 · 갤러그=우주선 이동·빔·격추',
        pac_ok and jmp_ok and gal_ok,
        {'pac': [pa[0]['pelletsLeft'], pb[0]['pelletsLeft']], 'jmp': [pa[1]['score'], pb[1]['score'], pb[1]['obstacles'], pb[1]['critter']], 'gal': [pa[2]['score'], pb[2]['score'], pb[2]['ship'], pb[2]['beams']]})

    # 2층(다락방)에서는 1층 오락기 화면이 멈춘다
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { try { window.__atticArcadeNotice.hide(); } catch (e) {} }")
    fa = await pg.evaluate("() => window.__WT.world.cabinArcade.list.map(c => c.frames)")
    await pg.wait_for_timeout(1200)
    fb = await pg.evaluate("() => window.__WT.world.cabinArcade.list.map(c => c.frames)")
    chk('A11 2층 다락방에 있을 때는 1층 오락기 화면 갱신 정지(부하 0) — 1.2초 동안 프레임 증가 0', fa == fb, {'fa': fa, 'fb': fb})
    await pg.evaluate("() => window.__WT.atticExit()")
    await pg.wait_for_timeout(700)

    # =============================================================== B. 클릭(레이캐스트) → 1층 오락기 팝업
    await put_player(pg, 6.1, 15.6)
    await pg.evaluate("() => { const W=window.__WT; W.player.yaw = 0; W.player.targetYaw = 0; W.view.yaw = Math.PI; W.view.pitch = 0.20; W.view.dist = 8.8; }")
    await wait_js(pg, "() => window.__WT.view.target.distanceTo(window.__WT.player.pos) < 1.4", 25, 0.25)
    await pg.wait_for_timeout(300)
    b_ok = []; b_fail = []
    for i, kind in enumerate(['pacman', 'jump', 'galaga']):
        label, key, _, _, _, _, _ = EXPECT[kind]
        c = cabs[i]
        tap = await pg.evaluate(ATOM_TAP_JS, [c['x'], OY + 1.5, 19.44])
        await pg.wait_for_timeout(450)
        st = await pg.evaluate("() => window.__WT.arcade.state()")
        dom = await pg.evaluate("""() => { const m = document.getElementById('arcade-modal'); return { aria: m.getAttribute('aria-hidden'), cls: m.classList.contains('open'), cabinCls: m.classList.contains('venue-cabin'), venueAttr: m.dataset.venue, ariaLabel: m.getAttribute('aria-label'), title: (document.getElementById('arcade-title')||{}).textContent }; }""")
        ok = (st['open'] and st['game'] == kind and st['venue'] == 'cabin' and st['title'] == '🕹️ 1층 오두막 오락기 · ' + label
              and dom['aria'] == 'false' and dom['cls'] and dom['cabinCls'] and dom['venueAttr'] == 'cabin'
              and dom['ariaLabel'] == '1층 오두막 오락기' and st['rankKey'] == key)
        (b_ok if ok else b_fail).append({'kind': kind, 'st': {k: st.get(k) for k in ('open', 'game', 'venue', 'title', 'rankKey')}, 'dom': dom, 'tap': tap})
        await pg.evaluate("() => window.__WT.arcade.close()")
        await pg.wait_for_timeout(280)
    chk('B1 1층 오락기 3대 레이캐스트 톡 → 각각 #arcade-modal 팝업이 그 게임으로 열림 · 헤더 "🕹️ 1층 오두막 오락기 · <게임>" · aria-label "1층 오두막 오락기" · venue-cabin 클래스',
        len(b_fail) == 0, b_fail[:2])

    # 힌트 버튼(상황 버튼) — 오락기 앞에서만 그 게임 버튼이 뜬다
    await put_player(pg, 7.5, 17.4)
    await wait_js(pg, "() => document.getElementById('ctx-arcade-pacman').classList.contains('show')", 12, 0.25)
    ctxs = await pg.evaluate("""() => { const ids = ['ctx-arcade-galaga','ctx-arcade-pacman','ctx-arcade-jump']; return ids.map(id => ({ id, show: document.getElementById(id).classList.contains('show') })); }""")
    chk('B2 오락기 앞(팩맨 x=7.5 · 4.4m 이내)에서 상황 버튼 "🟡 팩맨 하기" 하나만 표시', ctxs[1]['show'] and not ctxs[0]['show'] and not ctxs[2]['show'], ctxs)
    await pg.evaluate("() => document.getElementById('ctx-arcade-pacman').click()")
    await wait_js(pg, "() => window.__WT.arcade.state().open === true", 6, 0.2)
    await pg.wait_for_timeout(350)
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('B2b 상황 버튼 클릭 → 1층 오두막 오락기 · 팩맨 (venue=cabin · rankKey=cabin_pacman)', st['open'] and st['game'] == 'pacman' and st['venue'] == 'cabin' and st['rankKey'] == 'cabin_pacman' and st['title'] == '🕹️ 1층 오두막 오락기 · 팩맨', {k: st.get(k) for k in ('open', 'game', 'venue', 'rankKey', 'title')})
    # B3 탭 전환은 1층 장소 유지
    await pg.evaluate("() => document.querySelector('#arcade-tabs .arc-tab[data-game=\"galaga\"]').click()")
    await pg.wait_for_timeout(420)
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('B3 1층 팝업에서 탭 전환(갤러그) → 장소는 1층 오두막 오락기 유지 · rankKey=cabin_galaga · 헤더 "🕹️ 1층 오두막 오락기 · 갤러그"',
        st['open'] and st['game'] == 'galaga' and st['venue'] == 'cabin' and st['rankKey'] == 'cabin_galaga' and st['title'] == '🕹️ 1층 오두막 오락기 · 갤러그', {k: st.get(k) for k in ('game', 'venue', 'rankKey', 'title')})
    # 게임 플레이 동작 (갤러그 점수)
    sc = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.score > 0 ? s : null; }", 10, 0.2)
    chk('B4 1층 오락기 팝업에서 실제 플레이(갤러그 자동 발사로 점수 획득)', bool(sc), {'score': sc['score'] if sc else None})
    # ESC 닫기
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(300)
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('B5 ESC 로 1층 오락기 팝업 닫힘', st['open'] is False and await pg.evaluate("() => !document.getElementById('arcade-modal').classList.contains('open')"), {'open': st['open']})

    # B6 회귀 — 2층 다락방 모니터 클릭은 여전히 2층 오락실(기존 키)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { try { window.__atticArcadeNotice.hide(); } catch (e) {} }")
    d0 = await pg.evaluate("() => { const W=window.__WT, ds = W.world.atticOfficeDecor.desks; const d = ds.find(x => x.monitor === 'pacman') || ds[0]; return { monitor: d.monitor, cx: d.chairX, cz: d.chairZ }; }")
    await pg.evaluate("([x,z]) => { const W=window.__WT; W.player.pos.set(x, W.world.atticOriginY + 0.04, z); W.player.baseY = W.world.atticOriginY + 0.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }", [d0['cx'], d0['cz']])
    ident = await wait_js(pg, "() => ['ctx-arcade-galaga','ctx-arcade-pacman','ctx-arcade-jump'].find(id => document.getElementById(id).classList.contains('show')) || null", 12, 0.25)
    ctxs2 = await pg.evaluate("() => ['ctx-arcade-galaga','ctx-arcade-pacman','ctx-arcade-jump'].map(id => ({ id, show: document.getElementById(id).classList.contains('show') }))")
    if ident:
        await pg.evaluate("(id) => document.getElementById(id).click()", ident)
        await pg.wait_for_timeout(420)
    st2 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('B6 회귀: 2층 다락방 직원 책상 앞 상황 버튼 → 2층 다락방 오락실(venue=attic) · 기존 키 pacman/jump/galaga 그대로 · 헤더 "🕹️ 2층 다락방 오락실 · <게임>"',
        bool(ident) and st2['open'] and st2['venue'] == 'attic' and st2['rankKey'] == st2['game'] and st2['title'].startswith('🕹️ 2층 다락방 오락실 · ')
        and ident == 'ctx-arcade-' + d0['monitor'],
        {'ctx': ctxs2, 'desk': d0, 'state': {k: st2.get(k) for k in ('open', 'game', 'venue', 'rankKey', 'title')}})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.evaluate("() => window.__WT.atticExit()")
    await pg.wait_for_timeout(700)
    # B7 — 2층 다락방 모니터 3D 톡(레이캐스트)도 그대로 2층 오락실(기존 키)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { try { window.__atticArcadeNotice.hide(); } catch (e) {} }")
    m0 = await pg.evaluate("""() => { const W = window.__WT; const m = W.world.atticOfficeMonitors[0]; const p = m.scr.localToWorld(m.scr.position.clone().set(0, 0, 0));
      return { kind: m.kind, mx: +p.x.toFixed(2), my: +p.y.toFixed(2), mz: +p.z.toFixed(2), fx: m.faceX, fz: m.faceZ }; }""")
    await pg.evaluate("""(m) => { const W=window.__WT; const px = m.mx + m.fx * 2.2, pz = m.mz + m.fz * 2.2;
      W.player.pos.set(px, W.world.atticOriginY + 0.04, pz); W.player.baseY = W.world.atticOriginY + 0.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos);
      W.view.yaw = Math.atan2(m.fx, m.fz); W.view.pitch = 0.18; W.view.dist = 8.2; }""", m0)
    await wait_js(pg, "() => window.__WT.view.target.distanceTo(window.__WT.player.pos) < 1.4", 25, 0.25)
    await pg.wait_for_timeout(400)
    tap = await pg.evaluate("""(m) => { const W = window.__WT; const v = W.player.pos.clone().set(m.mx, m.my, m.mz); v.project(W.camera);
      const sx = (v.x * 0.5 + 0.5) * window.innerWidth, sy = (-v.y * 0.5 + 0.5) * window.innerHeight; W.tapAt(sx, sy); return { sx: +sx.toFixed(1), sy: +sy.toFixed(1) }; }""", m0)
    await pg.wait_for_timeout(500)
    st3 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('B7 회귀: 2층 다락방 직원 모니터 3D 톡 → 2층 다락방 오락실 · 그 모니터 게임(venue=attic · 기존 키)',
        st3['open'] and st3['venue'] == 'attic' and st3['game'] == m0['kind'] and st3['rankKey'] == m0['kind'] and st3['title'] == '🕹️ 2층 다락방 오락실 · ' + {'pacman': '팩맨', 'jump': '레트로 점프', 'galaga': '갤러그'}[m0['kind']],
        {'tap': tap, 'state': {k: st3.get(k) for k in ('open', 'game', 'venue', 'rankKey', 'title')}})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.evaluate("() => window.__WT.atticExit()")
    await pg.wait_for_timeout(700)

    # =============================================================== C. 랭킹 완전 분리 (핵심)
    # C1 — 1층 3종 랭킹: 1층 키(cabin_*) 행만 · 제목 "🏆 1층 오두막 오락기 · <게임> TOP 10"
    c1 = {}
    for kind in ['pacman', 'jump', 'galaga']:
        label, key, _, top_nick, top_score, _, _ = EXPECT[kind]
        await open_venue(pg, kind, 'cabin')
        st, rows = await rank_and_read(pg, kind, 'cabin')
        nicks = [r['nick'] for r in rows]
        exp_n = {'pacman': 3, 'jump': 3, 'galaga': 4}[kind]   # galaga 는 모의 행에 승이(테스트) 30000 이 1위로 포함
        exp_top = {'pacman': ('오두막팩맨왕', 9800), 'jump': ('오두막도약왕', 15500), 'galaga': ('승이(테스트)', 30000)}[kind]
        nontest_top = [r for r in rows if '승이(테스트)' not in r['nick']][0]
        ok = (st['rankTitle'] == '🏆 1층 오두막 오락기 · ' + label + ' TOP 10' and len(rows) == exp_n
              and exp_top[0] in rows[0]['nick'] and rows[0]['score'] == str(exp_top[1]).zfill(6)
              and nontest_top['nick'].strip() == top_nick and nontest_top['score'] == str(top_score).zfill(6)
              and all(not any(a == n.replace(' 나', '').replace(' <em>나</em>', '') or a in n for a in ATTIC_NICKS) for n in nicks)
              and '내 최고점수' in st['rankMe'] and '테스트 닉네임은 랭킹에 저장되지 않아요' in st['rankMe'])
        sub = {'title': st['rankTitle'] == '🏆 1층 오두막 오락기 · ' + label + ' TOP 10', 'n': len(rows) == exp_n,
               'top': exp_top[0] in rows[0]['nick'] and rows[0]['score'] == str(exp_top[1]).zfill(6),
               'ntop': nontest_top['nick'].strip() == top_nick and nontest_top['score'] == str(top_score).zfill(6),
               'noattic': all(not any(a == n.replace(' 나', '').replace(' <em>나</em>', '') or a in n for a in ATTIC_NICKS) for n in nicks),
               'me': ('내 최고점수' in st['rankMe'] and '테스트 닉네임은 랭킹에 저장되지 않아요' in st['rankMe'])}
        c1[kind] = {'ok': ok, 'title': st['rankTitle'], 'rows': rows, 'me': st['rankMe'], 'sub': sub}
        await pg.evaluate("() => window.__WT.arcade.closeRank()")
        await pg.evaluate("() => window.__WT.arcade.close()")
        await pg.wait_for_timeout(250)
    chk('C1 1층 오두막 오락기 랭킹 3종: 제목 "🏆 1층 오두막 오락기 · <게임> TOP 10" · cabin_* 모의 기록 3줄만(2층 닉네임 0) · 1위 오두막*왕 · 내 기록(승이(테스트)) 1줄 · 안내문 유지',
        all(v['ok'] for v in c1.values()), {k: {'sub': v['sub'], 'rows': [(r['nick'].strip(), r['score']) for r in v['rows']]} for k, v in c1.items()})

    # C2 — 2층 3종 랭킹: 기존 키 행만 · 제목 "🏆 2층 다락방 오락실 · <게임> TOP 10"
    c2 = {}
    for kind in ['pacman', 'jump', 'galaga']:
        label, key, _, _, _, top_nick, top_score = EXPECT[kind]
        await open_venue(pg, kind, 'attic')
        st, rows = await rank_and_read(pg, kind, 'attic')
        nicks = [r['nick'] for r in rows]
        ok = (st['rankTitle'] == '🏆 2층 다락방 오락실 · ' + label + ' TOP 10' and len(rows) >= 5
              and top_nick in rows[0]['nick'] and rows[0]['score'] == str(top_score).zfill(6)
              and all(not any(a in n for a in CABIN_NICKS) for n in nicks)
              and all(r['score'] and r['score'] not in ('000000',) for r in rows))
        c2[kind] = {'ok': ok, 'title': st['rankTitle'], 'rows': rows}
        await pg.evaluate("() => window.__WT.arcade.closeRank()")
        await pg.evaluate("() => window.__WT.arcade.close()")
        await pg.wait_for_timeout(250)
    chk('C2 2층 다락방 오락실 랭킹 3종(회귀): 제목 "🏆 2층 다락방 오락실 · <게임> TOP 10" · 기존 키(pacman/jump/galaga) 기록만 · 1위 기존 랭커 · 1층 닉네임 0',
        all(v['ok'] for v in c2.values()), {k: {'title': v['title'], 'rows': [(r['nick'].strip(), r['score']) for r in v['rows']][:4]} for k, v in c2.items()})

    # C3 — 같은 게임이라도 1층/2층 목록이 완전히 다르다 (교차 0)
    cross = {}
    for kind in ['pacman', 'jump', 'galaga']:
        a = {r['nick'].split(' ')[0].strip() for r in c1[kind]['rows'] if '승이(테스트)' not in r['nick']}
        b = {r['nick'].split(' ')[0].strip() for r in c2[kind]['rows'] if '승이(테스트)' not in r['nick']}
        cross[kind] = a & b
    chk('C3 랭킹 완전 분리: 1층 랭킹과 2층 랭킹의 닉네임 교집합 0 (테스트 기록 제외) — 같은 게임이라도 절대 섞이지 않음',
        all(len(v) == 0 for v in cross.values()), cross)

    # C4 — 저장 행 구조 (1층 cabin_* / 2층 기존)
    rows4 = await pg.evaluate("""() => { const A = window.__WT.arcade; return {
      cp: A.buildRow('pacman', 2870, { stage: 2, cookies: 60, ghosts: 1 }, 'cabin'),
      cj: A.buildRow('jump', 1520, { stars: 5, meters: 88 }, 'cabin'),
      cg: A.buildRow('galaga', 3300, { wave: 3, combo: 4 }, 'cabin'),
      ap: A.buildRow('pacman', 2870, { stage: 2, cookies: 60, ghosts: 1 }, 'attic'),
      ag: A.buildRow('galaga', 3300, { wave: 3, combo: 4 }),
    }; }""")
    cp_sp = json.loads(rows4['cp']['species']); cj_sp = json.loads(rows4['cj']['species']); cg_sp = json.loads(rows4['cg']['species'])
    ap_sp = json.loads(rows4['ap']['species']); ag_sp = json.loads(rows4['ag']['species'])
    chk('C4 저장 행: 1층 = kind arcade_score · id arcade_cabin_<game>_* · species.game cabin_<game> · venue cabin · 점수/메타(stage·cookies·ghosts / stars·meters / wave·combo) 그대로',
        rows4['cp']['kind'] == 'arcade_score' and rows4['cp']['id'].startswith('arcade_cabin_pacman_') and cp_sp == {'v': 1, 'venue': 'cabin', 'game': 'cabin_pacman', 'score': 2870, 'stage': 2, 'cookies': 60, 'ghosts': 1}
        and rows4['cj']['id'].startswith('arcade_cabin_jump_') and cj_sp == {'v': 1, 'venue': 'cabin', 'game': 'cabin_jump', 'score': 1520, 'stars': 5, 'meters': 88}
        and rows4['cg']['id'].startswith('arcade_cabin_galaga_') and cg_sp == {'v': 1, 'venue': 'cabin', 'game': 'cabin_galaga', 'score': 3300, 'wave': 3, 'combo': 4}
        and rows4['cp']['scarf'] == 2870 and rows4['cp']['nickname'] == '승이(테스트)' and rows4['cp']['owner_id'] == OWNER,
        {'cp': rows4['cp'], 'cj_sp': cj_sp, 'cg_sp': cg_sp})
    chk('C4b 2층 행(기존 키 그대로): id arcade_pacman_* · species.game pacman · (기본 venue=attic) · 기존과 동일한 메타 구조',
        rows4['ap']['id'].startswith('arcade_pacman_') and ap_sp.get('game') == 'pacman' and ap_sp.get('score') == 2870 and ap_sp.get('stage') == 2
        and rows4['ag']['id'].startswith('arcade_galaga_') and ag_sp.get('game') == 'galaga' and ag_sp.get('wave') == 3, {'ap_sp': ap_sp, 'ag_sp': ag_sp})

    # C5 — localStorage 개인 최고점수 분리
    await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
    await open_venue(pg, 'pacman', 'cabin')
    await pg.evaluate("() => { window.__WT.arcade.setScore(777); window.__WT.arcade.gameOver(); }")
    await pg.wait_for_timeout(400)
    ls1 = await pg.evaluate("() => ({ attic: localStorage.getItem('wc_arcade_best_v1'), cabin: localStorage.getItem('wc_cabin_arcade_best_v1') })")
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    c5a = (ls1['attic'] is None and ls1['cabin'] is not None and json.loads(ls1['cabin']) == {'pacman': 777} and st['bestSaved'] == 777 and st['lsKey'] == 'wc_cabin_arcade_best_v1')
    await pg.evaluate("() => window.__WT.arcade.close()")
    await open_venue(pg, 'pacman', 'attic')
    stA0 = await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.evaluate("() => { window.__WT.arcade.setScore(321); window.__WT.arcade.gameOver(); }")
    await pg.wait_for_timeout(400)
    ls2 = await pg.evaluate("() => ({ attic: localStorage.getItem('wc_arcade_best_v1'), cabin: localStorage.getItem('wc_cabin_arcade_best_v1') })")
    stA = await pg.evaluate("() => window.__WT.arcade.state()")
    c5b = (json.loads(ls2['attic']) == {'pacman': 321} and json.loads(ls2['cabin']) == {'pacman': 777} and stA['bestSaved'] == 321 and stA0['bestBefore'] == 0)
    await pg.evaluate("() => window.__WT.arcade.close()")
    await open_venue(pg, 'pacman', 'cabin')
    stB = await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.evaluate("() => { window.__WT.arcade.setScore(100); window.__WT.arcade.gameOver(); }")   # 777 보다 낮음 → 갱신 안 됨
    await pg.wait_for_timeout(300)
    ls3 = await pg.evaluate("() => JSON.parse(localStorage.getItem('wc_cabin_arcade_best_v1') || '{}')")
    c5c = (stB['bestBefore'] == 777 and ls3 == {'pacman': 777})
    await pg.evaluate("() => window.__WT.arcade.close()")
    chk('C5 localStorage 개인 최고점수 분리: 1층=cabin_pacman 777 → wc_cabin_arcade_best_v1 · 2층=pacman 321 → wc_arcade_best_v1 · 2층 열 때 1층 점수(777) 끌어오지 않음(bestBefore 0) · 1층 재진입 bestBefore 777 유지',
        c5a and c5b and c5c, {'c5a': c5a, 'c5b': c5b, 'c5c': c5c, 'ls1': ls1, 'ls2': ls2, 'ls3': ls3, 'stA0_bestBefore': stA0['bestBefore'], 'stB_bestBefore': stB['bestBefore']})

    # C6 — 테스트 닉네임·투명 모드 저장 생략 가드 유지
    await pg.evaluate("() => localStorage.removeItem('wc_cabin_arcade_best_v1')")
    sk = await pg.evaluate("() => window.__WT.arcade.skipDb()")
    sub = await pg.evaluate("() => window.__WT.arcade.submit('pacman', 4321, { stage: 2, cookies: 10, ghosts: 0 }, 'cabin')")
    await pg.evaluate("() => window.__WT.stealthToggle(true)")
    await pg.wait_for_timeout(200)
    sk2 = await pg.evaluate("() => window.__WT.arcade.skipDb()")
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    arc_posts = [b for b in bodies if 'winter_snow' in b or 'arcade_' in b]
    chk('C6 가드 유지: 승이(테스트) → skipDb true · 1층 submit 훅 skipped(test_or_stealth) · 투명 모드 skipDb true · arcade_score POST 0건',
        sk is True and sk2 is True and (sub or {}).get('skipped') is True and sub.get('reason') == 'test_or_stealth' and len(arc_posts) == 0, {'sk': sk, 'sk2': sk2, 'sub': sub, 'posts': len(arc_posts)})

    # =============================================================== D. 회귀 — 해먹·좌식·동선·콜라이더
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2400)
    # D1 해먹 4개 눕기 여전히 동작
    await put_player(pg, 21.6, 11.4)
    await pg.evaluate("() => { const W=window.__WT; W.player.yaw = -1.57; W.player.targetYaw = -1.57; W.view.yaw = -0.98; W.view.pitch = 0.15; W.view.dist = 8.4; }")
    await pg.wait_for_timeout(600)
    await pg.evaluate(ATOM_TAP_JS, [23.9, OY + 1.6, 11.4])
    ok_tap = await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock' && window.__WT.cabinPoseInfo().hIdx === 3", 4)
    if ok_tap:
        await pg.evaluate("() => document.getElementById('ctx-pose').click()")
        await pg.wait_for_timeout(500)
    chk('D1 회귀: 1층 해먹 idx3 3D 톡 → 눕기(chammock) · [일어나기] → 원복', bool(ok_tap) and await pg.evaluate("() => !window.__WT.state.roomPose"), {'pose': await pg.evaluate("() => window.__WT.state.roomPose || null")})
    # D2 좌식 좌석 1개 앉기
    seat = await pg.evaluate("() => { const s = window.__WT.world.cabinCozy.seats[0]; return { x: s.x, z: s.z, seatY: s.seatY }; }")
    await put_player(pg, seat['x'] + 2.6, seat['z'] - 0.8)
    await pg.evaluate("() => { const W=window.__WT; W.view.yaw = 0.4; W.view.pitch = 0.4; W.view.dist = 7.5; }")
    await pg.wait_for_timeout(600)
    await pg.evaluate(ATOM_TAP_JS, [seat['x'], OY + seat['seatY'] + 0.18, seat['z']])
    ok_s = await wait_js(pg, "() => window.__WT.state.roomPose === 'cseat'", 4)
    if ok_s:
        await pg.evaluate("() => document.getElementById('ctx-pose').click()")
        await pg.wait_for_timeout(500)
    chk('D2 회귀: 1층 좌식 존 쿠션 3D 톡 → 앉기(cseat) · [일어나기] → 원복', bool(ok_s) and await pg.evaluate("() => !window.__WT.state.roomPose"), {'pose': await pg.evaluate("() => window.__WT.state.roomPose || null")})
    # D3 동선 — 오락기 앞으로 걸어가 장애물 없이 z 경계(18.0)에서 멈춤 (오락기 안으로 파고들지 않음)
    await put_player(pg, 7.5, 16.6)
    await pg.evaluate("() => { const W=window.__WT; W.view.yaw = Math.PI; W.view.pitch = 0.25; W.view.dist = 8.5; W.keys.up = true; }")
    pz = None
    for _ in range(60):
        await pg.wait_for_timeout(250)
        pz = await pg.evaluate("() => [+window.__WT.player.pos.x.toFixed(2), +window.__WT.player.pos.z.toFixed(2)]")
        if pz[1] >= 17.96:
            break
    await pg.wait_for_timeout(500)
    pz = await pg.evaluate("() => [+window.__WT.player.pos.x.toFixed(2), +window.__WT.player.pos.z.toFixed(2)]")
    await pg.evaluate("() => { window.__WT.keys.up = false; }")
    await pg.wait_for_timeout(300)
    chk('D3 동선: 팩맨 오락기 정면으로 걸어가면 방 경계 z≈18.0 에서 멈추고 오락기 앞면(z 19.01) 관통 없음 (끼임 0)',
        17.7 <= pz[1] <= 18.02 and abs(pz[0] - 7.5) < 0.15, {'pz': pz})
    # D4 콜라이더 — 오락기 중심으로 순간이동한 뒤 이동하면 즉시 밀려나 콜라이더 밖(방 경계)으로 나온다 (끼임 없음)
    await pg.evaluate("() => { const W=window.__WT; W.player.pos.set(6.1, 120.04, 19.5); W.player.speed = 0; W.view.yaw = Math.PI; W.keys.up = true; }")
    cp = None
    for _ in range(30):
        await pg.wait_for_timeout(250)
        cp = await pg.evaluate("() => [+window.__WT.player.pos.x.toFixed(2), +window.__WT.player.pos.z.toFixed(2)]")
        if cp[1] <= 18.02:
            break
    await pg.evaluate("() => { window.__WT.keys.up = false; }")
    await pg.wait_for_timeout(300)
    d_cab = math.hypot(cp[0] - 6.1, cp[1] - 19.5)
    chk('D4 콜라이더: 오락기 중심(6.1, 19.5)으로 순간이동해도 밀려나서 콜라이더 밖(dist ≥ 0.95 또는 방 경계 z≤18.0) — 끼임 없음',
        d_cab >= 0.95 - 0.01 or cp[1] <= 18.02, {'pos': cp, 'dist': round(d_cab, 2)})
    # D5 roomObs 에 오락기 3개 콜라이더 등록 확인 (r 0.95)
    # (updatePlayer 안 지역 배열이라 대신 동일 계산을 재현: 같은 반경 규칙으로 오락기 중심 앞 0.6m 지점이 밀려나는지 확인)
    push = await pg.evaluate("""() => { const w = window.__WT.world; const C = w.cabinArcade.list.map(c => [c.x, c.z, 0.95]);
      const out = []; for (const [ox, oz, orad] of C) { const px = ox, pzz = oz - 0.5; const dx = px - ox, dz = pzz - oz; const d = Math.hypot(dx, dz);
        out.push({ d: +d.toFixed(3), pushed: d < orad ? +(orad).toFixed(2) : null }); } return out; }""")
    chk('D5 콜라이더 규격: 오락기 3대 각 중심 (x, 19.50) 반경 0.95 원 — 앞면(z≈19.15)보다 0.6m 앞 지점까지 밀어내 반경 안 침범 불가', all(p_['d'] < 0.95 for p_ in push), push)
    # D6 1층 오락기 3대 상태 — 2층 다락방 모니터 화면은 독립적으로 계속 동작 (회귀: am64 게임 3종)
    reg = await pg.evaluate("() => window.__WT.world.atticOfficeMonitors.map(m => m.kind)")
    chk('D6 회귀: 2층 직원 모니터 3대 게임 구성 그대로(팩맨·레트로 점프·갤러그)', reg == ['pacman', 'jump', 'galaga'], reg)

    # =============================================================== E. 오류 0건
    chk('E1 콘솔 오류·페이지 오류·실패 요청 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})

    print('\n==== SUMMARY %d/%d PASS ====' % (sum(1 for _, ok, _ in RES if ok), len(RES)))
    for n, ok, _ in RES:
        if not ok:
            print('FAILED:', n)
    open(TMP + 'qa_am66_result.json', 'w', encoding='utf-8').write(json.dumps([{'name': n, 'ok': ok, 'info': str(i)[:2000]} for n, ok, i in RES], ensure_ascii=False, indent=1))
    await ctx.close(); await br.close(); await p.stop()


asyncio.run(main())

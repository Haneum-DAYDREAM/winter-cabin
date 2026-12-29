import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am62')
from am62_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
RES = []
CCX, CCZ = 13.6, 12.0     # 좌식 존 중심


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:900] if info != '' else ''), flush=True)


async def wait_js(pg, js, timeout=8, step=0.2, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def put_player(pg, x, z):
    await pg.evaluate("([x,z]) => { const W=window.__WT; W.player.pos.set(x, 120.04, z); W.player.baseY = 120.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }", [x, z])
    await pg.wait_for_timeout(450)


async def click_pose(pg):
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await pg.wait_for_timeout(650)


# 카메라가 아직 날아가는 중이어도 한 evaluate 안에서 현재 카메라로 투영 → 즉시 tap (원자적)
ATOM_TAP_JS = """([x,y,z]) => { const W = window.__WT; const v = W.player.pos.clone().set(x, y, z); v.project(W.camera);
  const sx = (v.x * 0.5 + 0.5) * window.innerWidth, sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
  W.tapAt(sx, sy); return { sx: +sx.toFixed(1), sy: +sy.toFixed(1) }; }"""

GEO_JS = """() => {
  const W = window.__WT, w = W.world, OY = w.roomOriginY;
  const room = w.cabinRoom;
  const bbox = (root, skip) => { let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9,n=0;
    root.traverse((o) => { if (!o.isMesh || !o.geometry) return; if (skip) { let q=o; while(q){ if(q===skip) return; q=q.parent; } }
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const bb=o.geometry.boundingBox; const e=o.matrixWorld.elements; n++;
      for (let i=0;i<8;i++){ const x=i&1?bb.max.x:bb.min.x, y=i&2?bb.max.y:bb.min.y, z=i&4?bb.max.z:bb.min.z;
        const wx=e[0]*x+e[4]*y+e[8]*z+e[12], wy=e[1]*x+e[5]*y+e[9]*z+e[13], wz=e[2]*x+e[6]*y+e[10]*z+e[14];
        if(wx<x0)x0=wx; if(wx>x1)x1=wx; if(wy<y0)y0=wy; if(wy>y1)y1=wy; if(wz<z0)z0=wz; if(wz>z1)z1=wz; }});
    return {x0:+x0.toFixed(2),x1:+x1.toFixed(2),y0:+(y0-OY).toFixed(2),y1:+(y1-OY).toFixed(2),z0:+z0.toFixed(2),z1:+z1.toFixed(2),n}; };
  const saved = (w.cabinHammocks||[]).map(h => h.swing ? h.swing.rotation.z : 0);
  (w.cabinHammocks||[]).forEach(h => { if (h.swing) h.swing.rotation.z = 0; });
  room.updateMatrixWorld(true);
  const hs = (w.cabinHammocks||[]).map(h => ({ idx: h.idx, side: h.side, grp: h.group.name, net: h.net ? h.net.geometry.type : null, bb: bbox(h.group), hit: bbox(h.hit) }));
  (w.cabinHammocks||[]).forEach((h,i) => { if (h.swing) h.swing.rotation.z = saved[i]; });
  const hits = hs.map(() => []);
  const excl = new Set();
  (w.cabinHammocks||[]).forEach(h => { excl.add(h.group); excl.add(h.hit); });
  room.traverse((o) => {
    if (!o.isMesh || !o.geometry) return;
    let q = o; while (q) { if (excl.has(q)) return; q = q.parent; }
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const bb = o.geometry.boundingBox; const e = o.matrixWorld.elements;
    let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9;
    for (let i=0;i<8;i++){ const x=i&1?bb.max.x:bb.min.x, y=i&2?bb.max.y:bb.min.y, z=i&4?bb.max.z:bb.min.z;
      const wx=e[0]*x+e[4]*y+e[8]*z+e[12], wy=e[1]*x+e[5]*y+e[9]*z+e[13], wz=e[2]*x+e[6]*y+e[10]*z+e[14];
      if(wx<x0)x0=wx; if(wx>x1)x1=wx; if(wy<y0)y0=wy; if(wy>y1)y1=wy; if(wz<z0)z0=wz; if(wz>z1)z1=wz; }
    if (y1 < OY + 0.08) return;
    hs.forEach((h, i) => { const m = 0.04;
      if (x1 > h.bb.x0 - m && x0 < h.bb.x1 + m && z1 > h.bb.z0 - m && z0 < h.bb.z1 + m && (y0 - OY) < h.bb.y1) {
        let nm = o.name || ''; let p = o; while (p && !nm) { p = p.parent; nm = p ? (p.name || '') : ''; }
        hits[i].push({ n: nm, geo: o.geometry.type, x0:+x0.toFixed(2), x1:+x1.toFixed(2), y0:+(y0-OY).toFixed(2), y1:+(y1-OY).toFixed(2), z0:+z0.toFixed(2), z1:+z1.toFixed(2) });
      }
    });
  });
  const frames = (w.roomFrames||[]).map(f => ({ idx: f.userData.frameIdx, bb: bbox(f) }));
  const trees = (w.roomTrees||[]).map((t, i) => ({ i, bb: bbox(t) }));
  const seats = w.cabinCozy.seats.map((s, i) => { const b = bbox(s.group); return { idx: s.idx, kind: s.kind, x:+s.x.toFixed(2), z:+s.z.toFixed(2), seatY: s.seatY, yaw:+s.yaw.toFixed(3), bbox: b }; });
  return { OY, hs, hits, frames, trees, seats,
    backCompat: w.cabinHammock === w.cabinHammocks[0], nHammocks: w.cabinHammocks.length, nFrames: (w.roomFrames||[]).length };
}"""


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2600)

    # ------------------------------------------------------------------ 구조
    g = await pg.evaluate(GEO_JS)
    hs = g['hs']
    coords = [(h['idx'], h['bb']['x0'] + (h['bb']['x1'] - h['bb']['x0']) / 2, h['bb']['z0'] + (h['bb']['z1'] - h['bb']['z0']) / 2) for h in hs]
    chk('am62 1층 해먹 4개 (기존 idx0 + 신규 3개) · world.cabinHammock === [0] 하위 호환', g['nHammocks'] == 4 and g['backCompat'], {'n': g['nHammocks'], 'back': g['backCompat']})
    exp_xy = [(-23.9, -9.8), (-23.9, 11.4), (23.9, -11.4), (23.9, 11.4)]
    ok_xy = all(abs(c[1] - e[0]) < 0.35 and abs(c[2] - e[1]) < 0.35 for c, e in zip(coords, exp_xy))
    chk('am62 4개 해먹 중심 = 기존(-23.9,-9.8) + 서쪽 남(-23.9,11.4) · 동쪽 북(23.9,-11.4) · 동쪽 남(23.9,11.4)',
        ok_xy and [h['side'] for h in hs] == ['west', 'west', 'east', 'east'], [(c[1], c[2]) for c in coords])
    info = await pg.evaluate("() => window.__WT.cabinHammocksInfo()")
    chk('am62 4개 해먹 눕는 자리 liePos.y = 121.81 (표면 121.50 + 0.31) · swingY 2.55 · 기둥 z ±2.15',
        all(abs(i['lie'][1] - 121.81) < 0.01 and i['swingY'] == 2.55 for i in info)
        and all(abs(abs(i['posts'][0][1] - i['pos'][1]) - 2.15) < 0.01 and abs(abs(i['posts'][1][1] - i['pos'][1]) - 2.15) < 0.01 for i in info),
        [(i['lie'], [p[1] for p in i['posts']]) for i in info])
    chk('am62 신규 해먹 = 기존과 같은 규격(HL 4.1·HY 2.55·HSAG 1.05): bbox z 폭 5.30 · 높이 3.18 · x 폭 1.40',
        all(abs((h['bb']['z1'] - h['bb']['z0']) - 5.30) < 0.05 and abs(h['bb']['y1'] - 3.18) < 0.05 and abs((h['bb']['x1'] - h['bb']['x0']) - 1.40) < 0.05 for h in hs),
        [(round(h['bb']['z1'] - h['bb']['z0'], 2), h['bb']['y1'], round(h['bb']['x1'] - h['bb']['x0'], 2)) for h in hs])
    chk('am62 해먹 4개 비겹침: 방 안 다른 메시와 3D 교차 0 (0.04m 여유) · 방 경계 안(|x|≤24.6 · |z|≤18)', all(len(x) == 0 for x in g['hits']) and all(abs(h['bb']['x1']) <= 24.7 and abs(h['bb']['z1']) <= 19.5 for h in hs), g['hits'])
    fx = [f for f in g['frames'] if f['idx'] in (2, 3, 4, 5)]
    xgap = min(abs(24.6 - (f['bb']['x0'] if f['bb']['x0'] > 0 else f['bb']['x1'])) for f in fx)
    chk('am62 해먹이 벽면 액자 idx2~5를 가리지 않음(수평 간격 ≥ 0.9m · 액자 y 2.09~8.51)', xgap >= 0.9, round(xgap, 3))
    treedist = min(math.hypot(c[1] - tx, c[2] - tz) for c in coords for tx, tz in [(-22.5, -16.5), (22.5, -16.5), (-22.5, 16.5), (22.5, 16.5)])
    chk('am62 해먹이 모서리 트리 4개와 겹치지 않음(중심 거리 ≥ 5.1m)', treedist >= 5.1, round(treedist, 2))
    chk('am62 해먹이 피아노(-18.5,12.5)·침대(-24.45,-1)·추가 원탁(-14,-9.5)·좌식 테이블(13.6,12)과 겹치지 않음(중심 거리 ≥ 4.2m)',
        min(math.hypot(c[1] - (-18.5), c[2] - 12.5) for c in coords) >= 4.2
        and min(math.hypot(c[1] - (-24.45), c[2] - (-1.0)) for c in coords) >= 4.2
        and min(math.hypot(c[1] - (-14.0), c[2] - (-9.5)) for c in coords) >= 5.0
        and min(math.hypot(c[1] - 13.6, c[2] - 12.0) for c in coords) >= 4.5,
        {'piano': round(min(math.hypot(c[1] + 18.5, c[2] - 12.5) for c in coords), 2), 'bed': round(min(math.hypot(c[1] + 24.45, c[2] + 1.0) for c in coords), 2),
         'xtable': round(min(math.hypot(c[1] + 14, c[2] + 9.5) for c in coords), 2), 'cozy': round(min(math.hypot(c[1] - 13.6, c[2] - 12.0) for c in coords), 2)})
    chk('am62 기존 액자 9개(idx 0~8) 그대로', g['nFrames'] == 9 and [f['idx'] for f in g['frames']] == list(range(9)), g['nFrames'])

    # ---------------------------------------------------------------- 좌석 구조
    seats = g['seats']
    chk('am62 좌식 존 1인 좌석 6개 = 쿠션 4 + 빈백 2 · world.cabinCozy.seats 등록', len(seats) == 6 and [s['kind'] for s in seats] == ['cushion'] * 4 + ['beanbag'] * 2, [(s['idx'], s['kind'], s['x'], s['z']) for s in seats])

    def dot_ok(s):
        fx, fz = math.sin(s['yaw']), math.cos(s['yaw'])
        dx, dz = CCX - s['x'], CCZ - s['z']; L = math.hypot(dx, dz)
        return (fx * dx + fz * dz) / L
    chk('am62 6석 모두 테이블 중앙(13.6,12.0)을 바라보게 yaw 정렬(내적 ≥ 0.99)', all(dot_ok(s) >= 0.99 for s in seats), [round(dot_ok(s), 3) for s in seats])
    chk('am62 쿠션 4석 = 테이블 둘레 2.0~2.6m · 빈백 2석 = 바깥쪽 (13.6±3.9, 12.0+1.7~2.2) · 착석 높이 쿠션 0.34 / 빈백 0.72',
        all(2.0 <= math.hypot(s['x'] - CCX, s['z'] - CCZ) <= 2.6 for s in seats[:4]) and abs(seats[4]['x'] - 17.5) < 0.01 and abs(seats[4]['z'] - 14.2) < 0.01 and abs(seats[5]['x'] - 9.7) < 0.01 and abs(seats[5]['z'] - 13.7) < 0.01
        and all(s['seatY'] == 0.34 for s in seats[:4]) and all(s['seatY'] == 0.72 for s in seats[4:]),
        [s['seatY'] for s in seats])
    chk('am62 6석 모두 좌식 러그(13.6·12.0 중심 8.3×5.0) 안 · 방 경계 안', all(abs(s['x'] - CCX) <= 4.15 and abs(s['z'] - CCZ) <= 2.5 for s in seats), [(s['x'], s['z']) for s in seats])

    # -------------------------------------------------------- 해먹별 눕기·흔들기·일어나기
    ham_fail = []
    for i, hinfo in enumerate(info):
        hx, hz = hinfo['pos']; side = hinfo['side']
        px = hx + (2.3 if side == 'west' else -2.3)
        await put_player(pg, px, hz)
        st = await wait_js(pg, "() => { const p = window.__WT.cabinPoseInfo(); return (p.ctxShow && p.ctxLbl === '해먹에 눕기') ? p : null; }", 6) or await pg.evaluate("() => window.__WT.cabinPoseInfo()")
        lbl_ok = st['ctxShow'] and st['ctxLbl'] == '해먹에 눕기'
        await click_pose(pg)
        a = await pg.evaluate("() => window.__WT.cabinPoseInfo()")
        exp_vy = 0.98 if side == 'west' else -0.98
        pose_ok = (a['pose'] == 'chammock' and a['hIdx'] == i and abs(a['pos'][0] - hx) < 0.05 and abs(a['pos'][1] - 121.81) < 0.05
                   and abs(a['pos'][2] - hz) < 0.05 and abs(a['rotX'] + 1.431) < 0.03 and abs(a['viewYaw'] - exp_vy) < 0.02
                   and a['ctxLbl'] == '일어나기' and a['swingShow'] and a['swingLbl'] == '흔들기')
        # 흔들기 — SwiftShader 는 프레임이 느려서 고정 대기가 아니라 폴링
        await pg.evaluate("() => document.getElementById('ctx-hammock-swing').click()")
        s1 = await wait_js(pg, "(i) => { const H = window.__WT.cabinHammocksInfo()[i]; return (H.active && Math.abs(H.theta) > 0.02) ? { h: window.__WT.cabinHammocksInfo(), p: window.__WT.cabinPoseInfo(), bc: window.__WT.bcLog(40).filter(x => x.ev === 'hammock_swing').slice(-1) } : null; }", 6, 0.2, i) or {'h': await pg.evaluate("() => window.__WT.cabinHammocksInfo()"), 'p': await pg.evaluate("() => window.__WT.cabinPoseInfo()"), 'bc': []}
        th1 = s1['h'][i]['theta']
        # 두 번째 샘플: 각도가 바뀌는지(진자 운동) + 아바타가 진자각 따라가는지
        s2 = await wait_js(pg, "([i, t1]) => { const H = window.__WT.cabinHammocksInfo()[i]; return (Math.abs(H.theta - t1) > 0.02) ? { h: window.__WT.cabinHammocksInfo(), p: window.__WT.cabinPoseInfo() } : null; }", 5, 0.2, [i, th1]) or {'h': await pg.evaluate("() => window.__WT.cabinHammocksInfo()"), 'p': await pg.evaluate("() => window.__WT.cabinPoseInfo()")}
        th2 = s2['h'][i]['theta']; hh2 = s2['h'][i]; p2 = s2['p']
        py_off = 121.81 - (120 + 2.55)
        exp_x2 = hx - py_off * math.sin(th2); exp_y2 = (120 + 2.55) + py_off * math.cos(th2)
        av_ok = abs(p2['rootPos'][0] - exp_x2) < 0.06 and abs(p2['rootPos'][1] - exp_y2) < 0.06 and abs(p2['rotZ'] - th2) < 0.09
        bc_ok = len(s1['bc']) == 1 and s1['bc'][0]['p'].get('floor') == 'cabin' and s1['bc'][0]['p'].get('idx') == i and not s1['bc'][0]['blocked']
        other_quiet = all(not s2['h'][k]['active'] for k in range(4) if k != i)
        swing_ok = (hh2['active'] and abs(th1) > 0.02 and abs(th2) > 0.02 and abs(th1 - th2) > 0.02 and abs(hh2['swingRotZ'] - th2) < 0.08 and av_ok and bc_ok and other_quiet)
        # 일어나기
        await click_pose(pg)
        b = await pg.evaluate("() => ({ p: window.__WT.cabinPoseInfo(), h: window.__WT.cabinHammocksInfo(), clicks: Object.assign({}, window.__clicks) })")
        stand_ok = (b['p']['pose'] is None and abs(b['p']['pos'][0] - px) < 0.05 and abs(b['p']['pos'][2] - hz) < 0.05 and abs(b['p']['pos'][1] - 120.04) < 0.05
                    and abs(b['p']['rotX']) < 0.01 and not b['h'][i]['active'] and abs(b['h'][i]['theta']) < 1e-3 and not b['p']['swingShow']
                    and b['clicks'].get('cabin_hammock_swing', 0) >= 1)
        ok = lbl_ok and pose_ok and swing_ok and stand_ok
        if not ok:
            ham_fail.append({'i': i, 'lbl_ok': lbl_ok, 'pose_ok': pose_ok, 'swing_ok': swing_ok, 'stand_ok': stand_ok, 'av_ok': av_ok, 'bc_ok': bc_ok, 'other_quiet': other_quiet, 'th1': th1, 'th2': th2, 'a': a, 'p2': p2, 'b': b})
    chk('am62 해먹 4개 각각: [해먹에 눕기] → 눕기 포즈·카메라(서 0.98/동 -0.98) → [흔들기] 진자 스윙(아바타 동반·floor cabin 브로드캐스트) → [일어나기] 원위치', len(ham_fail) == 0, ham_fail[:1])

    # 3D 탭 (신규 동쪽 남 해먹 idx3) — 톡 → 눕기, 버튼 → 일어나기
    await put_player(pg, 21.6, 11.4)
    await pg.evaluate("() => { const W=window.__WT; W.view.yaw = -0.98; W.view.pitch = 0.15; W.view.dist = 8.4; }")
    await pg.wait_for_timeout(700)
    await pg.evaluate(ATOM_TAP_JS, [23.9, 121.6, 11.4])
    ok_tap = await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock' && window.__WT.cabinPoseInfo().hIdx === 3", 4)
    if ok_tap:
        await click_pose(pg)
    chk('am62 신규 해먹(idx3) 3D 톡 → 눕기 (idx3) · 버튼 [일어나기] → 정상 일어나기', bool(ok_tap) and await pg.evaluate("() => !window.__WT.state.roomPose"), await pg.evaluate("() => window.__WT.cabinPoseInfo()"))

    # ------------------------------------------------------ 멀티플레이 점유·동기화 (relayInject)
    await pg.evaluate("""() => { const W = window.__WT; W.relayInject('pos', { id: 'qaPeerA', nick: '밤비QA', x: 23.9, y: 121.81, z: -11.4, yaw: 0, act: 'idle', inCabin: true, seat: 'chammock:2' }); }""")
    await pg.wait_for_timeout(900)
    tk = await pg.evaluate("() => window.__WT.cabinHammockTaken(2)")
    chk('am62 멀티: 다른 밤비가 해먹 idx2 점유(pos.seat chammock:2) → cabinHammockTaken(2) = 밤비QA', tk and tk.get('nick') == '밤비QA', tk)
    await put_player(pg, 21.6, -11.4)
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await pg.wait_for_timeout(600)
    blocked = await pg.evaluate("() => ({ pose: window.__WT.state.roomPose || null, h: window.__WT.cabinHammocksInfo()[2].active })")
    chk('am62 멀티: 점유 중인 idx2 앞에서 눕기 시도 → 차단(포즈 진입 0 · "이미 누가 쉬고 있어요!"), 해먹은 그대로', blocked['pose'] is None and not blocked['h'], blocked)
    # 내가 idx0 눕고 · 동시에 원격 idx2 점유 + 원격 흔들기
    await put_player(pg, -21.6, -9.8)
    await pg.wait_for_timeout(300)
    await click_pose(pg)
    s = await pg.evaluate("() => ({ p: window.__WT.cabinPoseInfo(), o: (() => { const a = window.__WT.others.get('qaPeerA'); return a ? { seat: a.seat, rx: +a.root.rotation.x.toFixed(3), pos: [+a.root.position.x.toFixed(2), +a.root.position.y.toFixed(2), +a.root.position.z.toFixed(2)] } : null; })() })")
    chk('am62 멀티 동시: 내가 해먹 idx0 · 다른 밤비가 idx2 에 동시에 눕기 (자리 독립)', s['p']['pose'] == 'chammock' and s['p']['hIdx'] == 0 and s['o'] and s['o']['seat'] == 'chammock:2' and abs(s['o']['rx'] + 1.431) < 0.03 and abs(s['o']['pos'][2] + 11.4) < 0.05, s)
    await pg.evaluate("() => window.__WT.relayInject('hammock_swing', { idx: 2, floor: 'cabin', amp: 0.62, w: 2.7 })")
    rsw = await wait_js(pg, "() => { const H = window.__WT.cabinHammocksInfo()[2]; return (H.active && Math.abs(H.theta) > 0.02) ? { h: window.__WT.cabinHammocksInfo(), o: (() => { const a = window.__WT.others.get('qaPeerA'); return { rx: +a.root.rotation.x.toFixed(3), rz: +a.root.rotation.z.toFixed(3), y: +a.root.position.y.toFixed(2), x: +a.root.position.x.toFixed(2), z: +a.root.position.z.toFixed(2) }; })() } : null; }", 5, 0.2)
    if rsw:
        th2 = rsw['h'][2]['theta']
        sw_ok = abs(th2) > 0.02 and abs(rsw['o']['rz'] - th2) < 0.09 and rsw['o']['z'] == -11.4 and not rsw['h'][0]['active']
    else:
        th2 = 0; sw_ok = False
    chk('am62 멀티 흔들기 동기화: relayInject(hammock_swing floor cabin idx2) → idx2 해먹 스윙 + 원격 아바타도 같은 진자각(rotZ·위치)', sw_ok, {'th2': th2, 'rsw': rsw})
    # 원격 좌석(cseat:2) 점유
    await pg.evaluate("() => { const W = window.__WT; W.relayInject('pos', { id: 'qaPeerB', nick: '밤비QB', x: 11.6, y: 120.34, z: 13.35, yaw: 2.165, act: 'idle', inCabin: true, seat: 'cseat:2' }); }")
    await pg.wait_for_timeout(900)
    cs = await pg.evaluate("() => ({ tk: window.__WT.cabinSeatTaken(2), o: (() => { const a = window.__WT.others.get('qaPeerB'); return a ? { seat: a.seat, x: +a.root.position.x.toFixed(2), y: +a.root.position.y.toFixed(2), z: +a.root.position.z.toFixed(2), rx: +a.root.rotation.x.toFixed(2), ry: +a.root.rotation.y.toFixed(2) } : null; })() })")
    chk('am62 멀티 좌석: 다른 밤비가 쿠션 idx2 점유(pos.seat cseat:2) → 아바타가 쿠션 위(11.6,120.34,13.35)·착석 자세 · cabinSeatTaken(2)=밤비QB', cs['tk'] and cs['tk'].get('nick') == '밤비QB' and cs['o'] and abs(cs['o']['x'] - 11.6) < 0.05 and abs(cs['o']['y'] - 120.34) < 0.05 and abs(cs['o']['z'] - 13.35) < 0.05 and abs(cs['o']['rx']) < 0.01, cs)
    await click_pose(pg)   # 일어나기 from idx0
    await pg.wait_for_timeout(300)
    s2 = seats[2]
    dx, dz = CCX - s2['x'], CCZ - s2['z']; L = math.hypot(dx, dz)
    await put_player(pg, s2['x'] + dx / L * 0.9, s2['z'] + dz / L * 0.9)
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await pg.wait_for_timeout(600)
    blk2 = await pg.evaluate("() => window.__WT.state.roomPose || null")
    chk('am62 멀티 좌석 점유 잠금: 다른 밤비가 앉은 쿠션 idx2 에 앉기 시도 → 차단(포즈 진입 0)', blk2 is None, blk2)
    # 점유 해제(다른 밤비가 자리에서 나감)
    await pg.evaluate("() => { const W = window.__WT; W.relayInject('pos', { id: 'qaPeerB', nick: '밤비QB', x: 8.0, y: 120.04, z: 6.0, yaw: 0, act: 'idle', inCabin: true }); }")
    await pg.wait_for_timeout(600)
    chk('am62 멀티 좌석 점유 해제 확인: qaPeerB seat 비움 → cabinSeatTaken(2) null', await pg.evaluate("() => window.__WT.cabinSeatTaken(2)") is None, await pg.evaluate("() => window.__WT.cabinSeatTaken(2)"))

    # ------------------------------------------------------ 좌석 6개 앉기·일어나기
    seat_fail = []
    for si in range(6):
        s = seats[si]
        dx, dz = s['x'] - CCX, s['z'] - CCZ; L = math.hypot(dx, dz)
        px, pz = s['x'] + dx / L * 0.85, s['z'] + dz / L * 0.85   # 바깥쪽에서 접근
        await put_player(pg, px, pz)
        exp_lbl = '빈백에 앉기' if s['kind'] == 'beanbag' else '쿠션에 앉기'
        st = await wait_js(pg, "(want) => { const p = window.__WT.cabinPoseInfo(); return (p.ctxShow && p.ctxLbl === want) ? p : null; }", 6, 0.2, exp_lbl) or await pg.evaluate("() => window.__WT.cabinPoseInfo()")
        lbl_ok = st['ctxShow'] and st['ctxLbl'] == exp_lbl
        await click_pose(pg)
        a = await pg.evaluate("() => window.__WT.cabinPoseInfo()")
        camY = s['yaw'] + 0.50
        if camY > math.pi: camY -= 2 * math.pi
        pose_ok = (a['pose'] == 'cseat' and a['sIdx'] == si and abs(a['pos'][0] - s['x']) < 0.05 and abs(a['pos'][1] - (120 + s['seatY'])) < 0.05
                   and abs(a['pos'][2] - s['z']) < 0.05 and abs(a['yaw'] - s['yaw']) < 0.02 and abs(a['rotX']) < 0.01
                   and abs(a['viewYaw'] - camY) < 0.02 and a['ctxLbl'] == '일어나기' and not a['swingShow'])
        await click_pose(pg)
        b = await pg.evaluate("() => ({ p: window.__WT.cabinPoseInfo(), clicks: Object.assign({}, window.__clicks) })")
        key = 'cabin_beanbag' if s['kind'] == 'beanbag' else 'cabin_cushion'
        stand_ok = (b['p']['pose'] is None and abs(b['p']['pos'][0] - px) < 0.05 and abs(b['p']['pos'][2] - pz) < 0.05 and abs(b['p']['pos'][1] - 120.04) < 0.05 and b['clicks'].get(key, 0) >= 1)
        if not (lbl_ok and pose_ok and stand_ok):
            seat_fail.append({'si': si, 'lbl_ok': lbl_ok, 'pose_ok': pose_ok, 'stand_ok': stand_ok, 'st': st, 'a': a, 'b': b})
    chk('am62 쿠션 4·빈백 2 각각: [쿠션/빈백에 앉기] → 착석(y=seatY·테이블 방향 yaw·3/4 카메라) → [일어나기] 원위치', len(seat_fail) == 0, seat_fail[:1])

    # 3D 탭: 쿠션 idx1 · 빈백 idx4
    tap_ok = []
    for si in [1, 4]:
        s = seats[si]
        dx, dz = s['x'] - CCX, s['z'] - CCZ; L = math.hypot(dx, dz)
        await put_player(pg, s['x'] + dx / L * 0.85, s['z'] + dz / L * 0.85)
        await pg.evaluate("(cy) => { const W=window.__WT; W.view.yaw = cy; W.view.pitch = 0.42; W.view.dist = 7.5; }", s['yaw'] + 0.50)
        await pg.wait_for_timeout(900)
        await pg.evaluate(ATOM_TAP_JS, [s['x'], 120 + s['seatY'] + 0.18, s['z']])
        ok = None
        for _ in range(25):
            ok = await pg.evaluate("(i) => window.__WT.state.roomPose === 'cseat' && window.__WT.cabinPoseInfo().sIdx === i", si)
            if ok: break
            await pg.wait_for_timeout(200)
        tap_ok.append(bool(ok))
        if ok: await click_pose(pg)
    chk('am62 쿠션(idx1)·빈백(idx4) 3D 톡 → 그 좌석에 앉기', all(tap_ok), tap_ok)

    # ------------------------------------------------------ 기존 기능 회귀
    await put_player(pg, -21.6, -9.8)
    await pg.evaluate("() => { try { window.__WT.cabinHammockPose(); } catch (e) {} }")
    okc = await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock' && window.__WT.cabinPoseInfo().hIdx === 0", 4)
    if okc: await click_pose(pg)
    chk('am62 회귀: 기존 훅 cabinHammockPose() (인자 없음) → 가장 가까운 해먹 idx0 눕기 (am54 QA 호환)', bool(okc), await pg.evaluate("() => window.__WT.cabinPoseInfo()"))
    await put_player(pg, 22.0, 0.6)
    await pg.wait_for_timeout(300)
    await click_pose(pg)
    so = await pg.evaluate("() => window.__WT.state.roomPose || null")
    if so: await click_pose(pg)
    chk('am62 회귀: 기존 동쪽 소파 → sofa 앉기 그대로 (좌식 존 좌석과 충돌 없음)', so == 'sofa', so)
    # 해먹 콜라이더: 해먹 idx0 중심으로 걸어 들어가면 r 1.0에서 막힘 (프레임 느려서 여러 프레임 폴링)
    await put_player(pg, -23.9, -8.0)
    await pg.evaluate("() => { const W=window.__WT; W.view.yaw = 0; W.keys.up = true; }")
    wp = None
    for _ in range(60):
        await pg.wait_for_timeout(250)
        wp = await pg.evaluate("() => ({ x: +window.__WT.player.pos.x.toFixed(2), z: +window.__WT.player.pos.z.toFixed(2) })")
        if wp['z'] <= -8.75: break
    await pg.evaluate("() => { window.__WT.keys.up = false; }")
    await pg.wait_for_timeout(300)
    wp = await pg.evaluate("() => ({ x: +window.__WT.player.pos.x.toFixed(2), z: +window.__WT.player.pos.z.toFixed(2) })")
    distc = math.hypot(wp['x'] + 23.9, wp['z'] + 9.8)
    chk('am62 회귀: 해먹 콜라이더 — 해먹 idx0 중심으로 걸어 들어가면 r 1.0에서 막힘 (z≈-8.8)', 0.97 <= distc <= 1.12 and -8.92 < wp['z'] < -8.45, {'pos': wp, 'd': round(distc, 2)})
    # 2층 해먹 흔들기 회귀
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1600)
    await pg.evaluate("() => { const W=window.__WT; W.player.pos.set(-21.5, 220.04, -5.4); W.player.baseY=220.04; W.deer.root.position.copy(W.player.pos); }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await pg.wait_for_timeout(700)
    ia = await pg.evaluate("() => ({ p: window.__WT.cabinPoseInfo(), pose: window.__WT.state.roomPose })")
    await pg.evaluate("() => document.getElementById('ctx-hammock-swing').click()")
    at = await wait_js(pg, "() => { const h = window.__WT.hammockState()[0]; return (h.active && Math.abs(h.theta) > 0.02) ? { hs: window.__WT.hammockState(), sw: window.__WT.hammockSwingState(), bc: window.__WT.bcLog(40).filter(x => x.ev === 'hammock_swing').slice(-1) } : null; }", 5, 0.2) or {}
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await pg.wait_for_timeout(500)
    chk('am62 회귀: 2층 해먹(idx0) 눕기 → 흔들기(floor attic·hammockState theta) → 일어나기 정상',
        ia['pose'] == 'hammock' and ia['p']['swingShow'] and at.get('hs') and at['hs'][0]['active'] and abs(at['hs'][0]['theta']) > 0.02 and at.get('bc') and at['bc'][0]['p'].get('floor') == 'attic',
        {'ia_pose': ia['pose'], 'hs0': (at.get('hs') or [{}])[0], 'bc': at.get('bc')})
    await pg.evaluate("() => window.__WT.atticExit()")
    await pg.wait_for_timeout(1200)
    legacy = await pg.evaluate("""() => { const W = window.__WT, w = W.world;
      const cz = W.cabinCozyState();
      return { amb: cz.ambient, fairy: cz.fairy ? cz.fairy.count : 0, hearth: !!w.cabinHearthFx, frames: (w.roomFrames||[]).length,
        tv: !!(w.roomTVGroups && w.roomTVGroups.length === 2), ice: w.atticIceCream ? [+w.atticIceCream.pos.x.toFixed(2), +w.atticIceCream.pos.z.toFixed(2)] : null,
        cozyHammock: !!cz.hammock, cozySeats: cz.seats ? cz.seats.length : 0, hammocks: cz.hammocks ? cz.hammocks.length : 0 }; }""")
    chk('am62 회귀: 기존 1층 아늑화(조명 ffc98c·페어리라이트·잔불)·액자 9개·세로TV 2대·아이스크림 냉동고 유지',
        legacy['amb'] and legacy['amb']['hex'] == 'ffc98c' and legacy['fairy'] > 50 and legacy['hearth'] and legacy['frames'] == 9 and legacy['tv'] and legacy['ice'] is not None
        and legacy['cozyHammock'] and legacy['cozySeats'] == 6 and legacy['hammocks'] == 4, legacy)
    chk('am62 데스크톱 세션 pageerror·console error·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:5], 'cerrs': cerrs[:5], 'bad': bad[:5]})
    await ctx.close()   # 모바일은 새 브라우저로 단독 실행 (SwiftShader 동시/연속 WebGL 컨텍스트 = 셰이더 검증 오류 방지)
    await br.close()
    br = await launch(p)

    # ------------------------------------------------------ 모바일 390×844
    cm, pm, em, cem, badm, _, _ = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pm.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pm.wait_for_timeout(300)
    await pm.evaluate("() => window.__enterCabinForGame()")
    await pm.wait_for_timeout(2600)
    await put_player(pm, 21.6, 11.4)
    await pm.wait_for_timeout(400)
    await pm.evaluate("() => document.getElementById('ctx-pose').click()")
    await pm.wait_for_timeout(800)
    ma = await pm.evaluate("() => window.__WT.cabinPoseInfo()")
    rect = await pm.evaluate("() => { const b = document.getElementById('ctx-hammock-swing').getBoundingClientRect(); return { x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1), vw: innerWidth, vh: innerHeight }; }")
    await pm.evaluate("() => document.getElementById('ctx-hammock-swing').click()")
    mh = await wait_js(pm, "() => { const H = window.__WT.cabinHammocksInfo()[3]; return (H.active && Math.abs(H.theta) > 0.01) ? H : null; }", 5, 0.2) or await pm.evaluate("() => window.__WT.cabinHammocksInfo()[3]")
    await pm.evaluate("() => document.getElementById('ctx-pose').click()")
    await pm.wait_for_timeout(600)
    s4 = seats[4]
    dx, dz = s4['x'] - CCX, s4['z'] - CCZ; L = math.hypot(dx, dz)
    await put_player(pm, s4['x'] + dx / L * 0.85, s4['z'] + dz / L * 0.85)
    await pm.wait_for_timeout(400)
    ml = await pm.evaluate("() => window.__WT.cabinPoseInfo().ctxLbl")
    await pm.evaluate("() => document.getElementById('ctx-pose').click()")
    await pm.wait_for_timeout(700)
    ms = await pm.evaluate("() => window.__WT.cabinPoseInfo()")
    chk('am62 모바일 390×844: 동쪽 해먹 idx3 눕기 + [흔들기] 버튼 화면 안(뷰포트 내) · 흔들기 동작',
        ma['pose'] == 'chammock' and ma['hIdx'] == 3 and ma['swingShow'] and 0 <= rect['x'] and rect['x'] + rect['w'] <= rect['vw'] and 0 <= rect['y'] and rect['y'] + rect['h'] <= rect['vh'] and mh['active'] and abs(mh['theta']) > 0.01,
        {'ma_pose': ma['pose'], 'ma_hIdx': ma['hIdx'], 'swingShow': ma['swingShow'], 'rect': rect, 'theta': mh['theta']})
    chk('am62 모바일 390×844: 빈백 idx4 [빈백에 앉기] → 착석(y=120.72) · 일어나기 버튼', ml == '빈백에 앉기' and ms['pose'] == 'cseat' and ms['sIdx'] == 4 and abs(ms['pos'][1] - 120.72) < 0.05 and ms['ctxLbl'] == '일어나기', {'lbl': ml, 'pose': ms['pose'], 'sIdx': ms['sIdx'], 'y': ms['pos'][1]})
    chk('am62 모바일 콘솔/pageerror/4xx/5xx 0건', len(em) == 0 and len(cem) == 0 and len(badm) == 0, {'errs': em[:3], 'cerrs': cem[:3], 'bad': badm[:3]})
    await cm.close()

    fails = [r for r in RES if not r[1]]
    print('\n==== SUMMARY: %d/%d PASS, %d FAIL ====' % (len(RES) - len(fails), len(RES), len(fails)), flush=True)
    for f in fails: print('FAILED:', f[0], '|', str(f[2])[:600], flush=True)
    await br.close(); await p.stop()
    sys.exit(0 if not fails else 1)


asyncio.run(main())

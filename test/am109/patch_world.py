# -*- coding: utf-8 -*-
# am109 world.js 패치
p = '/workspace/work/haneum-winter-cabin-git/world.js'
s = open(p, encoding='utf-8').read()

def rep(old, new, cnt=1):
    global s
    c = s.count(old)
    assert c == cnt, ('COUNT %d != %d :: %s' % (c, cnt, old[:90]))
    s = s.replace(old, new)

# ---------- W1. groundHeight: 얼음 낚시터 패드 높이 반영 (#13)
rep("""export function groundHeight(x, z) {
  let h = 0;""",
"""/* ♨ am109 #13 — 얼음 낚시터 연못 패드(얼음 윗면) 높이. world.iceFishing 을 만들 때 채워진다.
   연못 타원 안에서는 지형 대신 이 얼음면 높이를 돌려줘 눈오리·캐릭터·의자 다리가 얼음에 파묻히지 않는다. */
let _iceFishPad = null;
export function groundHeight(x, z) {
  let h = 0;""")

rep("""  for (const f of FLATS) {
    const d = Math.hypot(x - f.x, z - f.z);
    const w = 1 - smoothstep(f.r * 0.45, f.r, d);
    h = lerp(h, f.y, w * 0.96);
  }
  return h;
}""",
"""  for (const f of FLATS) {
    const d = Math.hypot(x - f.x, z - f.z);
    const w = 1 - smoothstep(f.r * 0.45, f.r, d);
    h = lerp(h, f.y, w * 0.96);
  }
  if (_iceFishPad) {
    const q = Math.hypot((x - _iceFishPad.x) / _iceFishPad.rx, (z - _iceFishPad.z) / _iceFishPad.rz);
    if (q < 1.0) { const w = 1 - smoothstep(0.92, 1.0, q); h = lerp(h, _iceFishPad.y, w); }
  }
  return h;
}""")

# ---------- W16a. 진주 아이보리 황금 눈사람 머티리얼 (#18)
rep("""/* 금빛 메탈릭 머티리얼 3종 — 눈사람·눈오리가 같은 것을 나눠 쓴다 */
const _goldSnowMats = (() => {""",
"""/* 🐚 am109 #18 — 황금 눈사람 확정 색: 1안 '진주 아이보리' (#F7F1E1 몸통 · #E8DCC0 비니) */
const _pearlSnowMats = (() => {
  let cache = null;
  return () => {
    if (cache) return cache;
    cache = {
      body: ornGeoMat('pearlSnowBody', () => new THREE.MeshStandardMaterial({
        color: 0xf7f1e1, roughness: 0.52, metalness: 0.26,
        emissive: new THREE.Color(0x4a4538), emissiveIntensity: 0.16,
      })),
      cool: ornGeoMat('pearlSnowCool', () => new THREE.MeshStandardMaterial({
        color: 0xefe8d6, roughness: 0.58, metalness: 0.22,
        emissive: new THREE.Color(0x4a4538), emissiveIntensity: 0.15,
      })),
      drift: ornGeoMat('pearlSnowDrift', () => new THREE.MeshStandardMaterial({
        color: 0xe8dcc0, roughness: 0.62, metalness: 0.18,
        emissive: new THREE.Color(0x3a3428), emissiveIntensity: 0.16,
      })),
    };
    return cache;
  };
})();
/* 금빛 메탈릭 머티리얼 3종 — 눈사람·눈오리가 같은 것을 나눠 쓴다 */
const _goldSnowMats = (() => {""")

rep("""  if (opt.gold) {
    const gm = _goldSnowMats();
    const goldA = gm.goldA, goldB = gm.goldB, goldDrift = gm.goldDrift;
    out.traverse((o) => {""",
"""  if (opt.gold) {
    const gm = _pearlSnowMats();   // 🐚 am109 #18 — 진주 아이보리 (#F7F1E1)
    const goldA = gm.body, goldB = gm.cool, goldDrift = gm.drift;
    out.traverse((o) => {""")

# ---------- W2. 별관 확장 (#20·#21)
rep("""      const CJ = {
        x0: -3.5, x1: 27.5, z0: 20.0, z1: 44.0, ceilY: 9.0,     // ♨ am104 #80 — 사방으로 더 넓게 (x -3.5~27.5 · z 20~44)
        openX0: 16.0, openX1: 20.6, openH: 3.9, openCx: 18.3,
        cx: 12.0, cz: 32.0, w: 31.0, d: 24.0,
      };""",
"""      const CJ = {
        // ♨ am109 #20·#21 — 별관을 사방으로 더 크게(가로 34m · 깊이 32m) · 천장 16.5m 로 대폭 상향: 카메라가 벽·천장에 닿지 않게
        x0: -3.5, x1: 30.5, z0: 20.0, z1: 52.0, ceilY: 16.5,
        openX0: 16.0, openX1: 20.6, openH: 3.9, openCx: 18.3,
        cx: 13.5, cz: 36.0, w: 34.0, d: 32.0,
      };""")

rep("""        const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
        t.repeat.set(5, 3);
        return t;
      })();
      const cjWallMat = new THREE.MeshStandardMaterial({ map: cjWallTex, roughness: 0.86, emissive: 0x4a3014, emissiveIntensity: 0.30 });""",
"""        const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
        t.repeat.set(CJ.w / 6.2, CJ.ceilY / 3.0);   // am109 #21 — 확장한 벽 높이에 맞춰 세로 타일 반복
        return t;
      })();
      const cjWallMat = new THREE.MeshStandardMaterial({ map: cjWallTex, roughness: 0.86, emissive: 0x4a3014, emissiveIntensity: 0.30 });""")

rep("""      const cjCeil = cjBox(CJW + 0.32, 0.24, CJD + 0.32, CJ.cx, CJC + 0.16, CJ.cz, new THREE.MeshStandardMaterial({ color: 0xd9b47c, roughness: 0.85, emissive: 0x4a3014, emissiveIntensity: 0.28 }));
      cjCeil.name = 'cabinJjimCeil';""",
"""      /* am109 #10 — 천장 상자가 본홀 쪽(z=20)으로 0.2m 튀어나와 남벽 위 가로 막대처럼 보이던 것 제거: z 20.24 안쪽에서 시작 */
      const cjCeil = cjBox(CJW, 0.24, CJD - 0.24, CJ.cx, CJC + 0.16, CJ.cz + 0.12, new THREE.MeshStandardMaterial({ color: 0xd9b47c, roughness: 0.85, emissive: 0x4a3014, emissiveIntensity: 0.28 }));
      cjCeil.name = 'cabinJjimCeil';""")

rep("""        const LAMPS = [[1.5, 24.0, 6.4], [12.0, 23.2, 6.8], [22.5, 24.0, 6.4], [1.5, 34.0, 6.4], [12.0, 34.0, 7.0], [22.5, 34.0, 6.4], [6.5, 40.5, 6.8], [17.5, 40.5, 6.8], [7.0, 29.0, 7.0]];
        const lanternGeo = new THREE.SphereGeometry(0.34, 12, 8);
        const lanternMat = new THREE.MeshBasicMaterial({ color: 0xffe7bd, toneMapped: false });
        const inst = new THREE.InstancedMesh(lanternGeo, lanternMat, LAMPS.length);
        inst.name = 'cabinJjimLanterns'; inst.frustumCulled = false;
        const dm = new THREE.Object3D();
        LAMPS.forEach(([lx, lz, ly], i) => { dm.position.set(lx, ly, lz); dm.scale.set(1, 1.15, 1); dm.updateMatrix(); inst.setMatrixAt(i, dm.matrix); });
        inst.instanceMatrix.needsUpdate = true; cjG.add(inst);
        const cl = new THREE.PointLight(0xffcf8f, 18, 42, 1.4);
        cl.position.set(CJ.cx, 6.0, 32.0); cjG.add(cl);
        cj.light = cl;""",
"""        // am109 #21 — 천장 16.5m 에 맞춰 등롱을 높이 매달고 위에서 줄(cord)을 내린다
        const LAMPS = [[1.5, 24.0, 10.8], [13.5, 23.2, 11.4], [27.0, 24.0, 10.8], [1.5, 36.0, 11.0], [13.5, 36.0, 11.8], [27.0, 36.0, 11.0], [7.0, 46.5, 11.4], [20.0, 46.5, 11.4], [8.0, 30.0, 11.6]];
        const lanternGeo = new THREE.SphereGeometry(0.34, 12, 8);
        const lanternMat = new THREE.MeshBasicMaterial({ color: 0xffe7bd, toneMapped: false });
        const inst = new THREE.InstancedMesh(lanternGeo, lanternMat, LAMPS.length);
        inst.name = 'cabinJjimLanterns'; inst.frustumCulled = false;
        const dm = new THREE.Object3D();
        LAMPS.forEach(([lx, lz, ly], i) => { dm.position.set(lx, ly, lz); dm.scale.set(1, 1.15, 1); dm.updateMatrix(); inst.setMatrixAt(i, dm.matrix); });
        inst.instanceMatrix.needsUpdate = true; cjG.add(inst);
        {
          const cordGeo = new THREE.CylinderGeometry(0.018, 0.018, 1, 4);
          const cordMat = new THREE.MeshStandardMaterial({ color: 0x8a6a44, roughness: 0.9 });
          const cInst = new THREE.InstancedMesh(cordGeo, cordMat, LAMPS.length); cInst.name = 'cabinJjimLanternCords'; cInst.frustumCulled = false;
          LAMPS.forEach(([lx, lz, ly], i) => { const h = Math.max(0.2, CJC - ly); dm.position.set(lx, ly + h / 2, lz); dm.scale.set(1, h, 1); dm.rotation.set(0, 0, 0); dm.updateMatrix(); cInst.setMatrixAt(i, dm.matrix); });
          cInst.instanceMatrix.needsUpdate = true; cjG.add(cInst);
        }
        const cl = new THREE.PointLight(0xffcf8f, 24, 56, 1.4);
        cl.position.set(CJ.cx, 9.5, CJ.cz); cjG.add(cl);
        cj.light = cl;""")

rep("""      matSpots.push({ x: 26.1, z: 24.6, rot: -Math.PI / 2 });
      matSpots.push({ x: 26.1, z: 27.0, rot: -Math.PI / 2 });""",
"""      matSpots.push({ x: 29.1, z: 24.6, rot: -Math.PI / 2 });   // am109 #20 — 동쪽 벽 확장(30.5)에 맞춰 같이 이동
      matSpots.push({ x: 29.1, z: 27.0, rot: -Math.PI / 2 });""")

rep("""        const bx = 8.5, bz = 43.3, bw = 5.2;   // am104 #80 — 남쪽 벽 쪽으로""",
"""        const bx = 13.5, bz = 50.85, bw = 5.2;   // am109 #20 — 확장된 남쪽 벽(52) 아래 · 벽걸이 TV 정면 중앙""")

rep("""        const S = '♨ 밤비즈 찜질방';
        const t = cjTextTex(768, 176, (c) => {""",
"""        const S = '♨ 밤비즈 찜질방';
        const t = cjTextTex(768, 176, (c) => {""")

rep("""        const bs = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 1.01), new THREE.MeshBasicMaterial({ map: t, toneMapped: false }));
        bs.name = 'cabinJjimBackSign';
        bs.position.set(CJ.cx, 5.4, CJ.z1 - 0.11); bs.rotation.y = Math.PI; cjG.add(bs);
        cj.backSign = bs;""",
"""        const bs = new THREE.Mesh(new THREE.PlaneGeometry(4.8, 1.1), new THREE.MeshBasicMaterial({ map: t, toneMapped: false }));
        bs.name = 'cabinJjimBackSign';
        bs.position.set(CJ.cx, 9.6, CJ.z1 - 0.11); bs.rotation.y = Math.PI; cjG.add(bs);   // am109 #1 — 벽걸이 TV 위로 올림
        cj.backSign = bs;""")

rep("""          { x: 8.5, z: 43.3, hw: 2.65, hd: 0.48 },                                   // 남쪽 벤치 (am104 #80)""",
"""          { x: 13.5, z: 50.85, hw: 2.65, hd: 0.48 },                                 // 남쪽 벤치 (am109 #20 — 확장 남벽 아래)""")

rep("""            const bx2 = 1.0 + SR() * 22.0, bz2 = 23.0 + SR() * 17.0, sc2 = 2.3 + SR() * 1.7;""",
"""            const bx2 = 1.0 + SR() * 27.0, bz2 = 23.0 + SR() * 27.0, sc2 = 2.3 + SR() * 1.7;   // am109 #20 — 확장 별관 전체""")

# ---------- W12. 안마의자 2대 (#3) — notepad: insert before "/* ---- 충돌(1층 roomObs ...)" marker in cj block
rep("""      /* ---- 충돌(1층 roomObs: 원 · world.cabinJjim.colliders 사각형) ---- */
      cj.colliders = {""",
"""      /* =========================================================================================
         💆 am109 #3 — 1층 찜질방 별관 안마의자 2대 (베이지/브라운 전신 안마의자)
         · 남쪽 벽걸이 TV 를 바라보며(+z) 나란히 · 콜라이더 원 · 착석/진동 모션 · world.cabinCozy.seats 에 합류해 기존 착석·멀티 동기화(cseat:idx)를 그대로 재사용
         · ⚠ 윤승 님 "안마의자멘트는 빼주고" — 착석 시 자동 말풍선 멘트 없음 (진동/흔들림 모션만) */
      {
        const mChairs = [];
        const mBeige = new THREE.MeshStandardMaterial({ color: 0xe3d2b4, roughness: 0.86, emissive: 0x4a3a22, emissiveIntensity: 0.20 });
        const mBeigeDk = new THREE.MeshStandardMaterial({ color: 0xcdb48e, roughness: 0.88, emissive: 0x3a2c18, emissiveIntensity: 0.18 });
        const mBrown = new THREE.MeshStandardMaterial({ color: 0x6b4a2e, roughness: 0.78, emissive: 0x2a1a0c, emissiveIntensity: 0.22 });
        const mBrownDk = new THREE.MeshStandardMaterial({ color: 0x4c3320, roughness: 0.8 });
        const mGold2 = new THREE.MeshStandardMaterial({ color: 0xd9b06a, roughness: 0.42, metalness: 0.45, emissive: 0x4a3612, emissiveIntensity: 0.3 });
        const CHAIR_SPOTS = [[10.2, 45.4], [16.8, 45.4]];
        CHAIR_SPOTS.forEach(([cxs, czs], ci) => {
          const g2 = new THREE.Group(); g2.name = 'cabinJjimMassage' + ci; g2.position.set(cxs, 0, czs); cjG.add(g2);
          const mk = (geo, mat, x, y, z) => { const me = new THREE.Mesh(geo, mat); me.position.set(x, y, z); me.castShadow = false; me.receiveShadow = false; g2.add(me); return me; };
          /* 받침 베이스 + 좌판 */
          mk(new THREE.BoxGeometry(0.98, 0.16, 1.16), mBrownDk, 0, 0.13, 0.04);
          mk(new THREE.BoxGeometry(0.84, 0.30, 0.86), mBrown, 0, 0.32, 0.04);
          const seatPad = mk(new THREE.BoxGeometry(0.78, 0.20, 0.80), mBeige, 0, 0.50, 0.06);   // 윗면 0.60
          /* 등받이(기대는 부분) — pivot 그룹으로 살짝 젖힘 + 진동 회전 */
          const back = new THREE.Group(); back.name = 'cabinJjimMassageBack' + ci; back.position.set(0, 0.56, -0.36); g2.add(back);
          const bShell = new THREE.Mesh(new THREE.BoxGeometry(0.82, 1.30, 0.22), mBrown); bShell.position.set(0, 0.62, -0.02); back.add(bShell);
          const bPad = new THREE.Mesh(new THREE.BoxGeometry(0.72, 1.12, 0.14), mBeige); bPad.position.set(0, 0.60, 0.08); back.add(bPad);
          const bPad2 = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.30, 0.10), mBeigeDk); bPad2.position.set(0, 0.98, 0.16); back.add(bPad2);   // 목/어깨 베개
          const bHead = new THREE.Mesh(new THREE.BoxGeometry(0.60, 0.26, 0.16), mBeige); bHead.position.set(0, 1.42, 0.02); back.add(bHead);
          const bTrim = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.06, 0.24), mGold2); bTrim.position.set(0, 1.30, 0.0); back.add(bTrim);
          back.rotation.x = -0.14;
          /* 팔걸이 2개 (베이지 패드 + 브라운 바디) */
          for (const sx of [-0.54, 0.54]) {
            mk(new THREE.BoxGeometry(0.18, 0.34, 0.98), mBrown, sx, 0.60, 0.02);
            mk(new THREE.BoxGeometry(0.20, 0.10, 0.86), mBeigeDk, sx, 0.81, 0.04);
          }
          /* 다리받침 + 발 안마 롤러 */
          const leg = mk(new THREE.BoxGeometry(0.62, 0.30, 0.62), mBrown, 0, 0.34, 0.68); leg.rotation.x = 0.22;
          const legPad = mk(new THREE.BoxGeometry(0.54, 0.14, 0.56), mBeigeDk, 0, 0.50, 0.70); legPad.rotation.x = 0.22;
          const roller = mk(new THREE.CylinderGeometry(0.11, 0.11, 0.44, 12), mBrownDk, 0, 0.50, 0.98); roller.rotation.z = Math.PI / 2;
          /* 작은 컨트롤러 패널 (팔걸이 바깥) */
          mk(new THREE.BoxGeometry(0.06, 0.16, 0.22), mBrownDk, 0.65, 0.72, 0.22);
          g2.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
          mChairs.push({ idx: ci, group: g2, back, seat: seatPad, x: cxs, z: czs, vib: 0, on: false });
          /* 착석 좌석 등록 — 기존 cseat 시스템 재사용 (kind 'massage') */
          const seatIdx = world.cabinCozy.seats.length;
          world.cabinCozy.seats.push({ idx: seatIdx, kind: 'massage', group: g2, x: cxs, z: czs, pos: new THREE.Vector3(cxs, ROOM_Y, czs), seatY: 0.42, yaw: 0, camYaw: Math.PI, camDist: 9.2 });
        });
        cj.massage = mChairs;
        cj.colliders.circles.push({ x: CHAIR_SPOTS[0][0], z: CHAIR_SPOTS[0][1], r: 0.74 }, { x: CHAIR_SPOTS[1][0], z: CHAIR_SPOTS[1][1], r: 0.74 });
      }

      /* ---- 충돌(1층 roomObs: 원 · world.cabinJjim.colliders 사각형) ---- */
      cj.colliders = {""")

# massage tick — add into world.cabinJjimWallTick (after wallFan block) : find the end of wallFan block
rep("""          const wf = world.cabinJjim && world.cabinJjim.wallFan;
          if (wf) {
            if (wf.blades) wf.blades.rotation.x += (dt || 0.016) * 26;                  // am106 #17 — 진짜 선풍기처럼 빠르게
            if (wf.head) wf.head.rotation.y = Math.sin(_jjTickT * 0.9) * 0.5;          // 좌우 오실레이션 ±28.6°""",
"""          /* 💆 am109 #3 — 안마의자 진동/흔들림 모션 (점유 중인 의자만). 점유 여부는 main.js 가 _mOcc[ci] 로 넘긴다 */
          const mc = world.cabinJjim && world.cabinJjim.massage;
          if (mc) {
            for (const c of mc) {
              const want = c.on ? 1 : 0;
              c.vib += (want - c.vib) * Math.min(1, (dt || 0.016) * 6);
              const v = c.vib;
              if (c.back) c.back.rotation.x = -0.14 + Math.sin(_jjTickT * 34 + c.idx * 1.7) * 0.014 * v;
              if (c.seat) c.seat.position.y = 0.50 + Math.sin(_jjTickT * 42 + c.idx) * 0.008 * v;
              if (c.group) c.group.position.x = c.x + Math.sin(_jjTickT * 38 + c.idx * 2.1) * 0.006 * v;
            }
          }
          const wf = world.cabinJjim && world.cabinJjim.wallFan;
          if (wf) {
            if (wf.blades) wf.blades.rotation.x += (dt || 0.016) * 26;                  // am106 #17 — 진짜 선풍기처럼 빠르게
            if (wf.head) wf.head.rotation.y = Math.sin(_jjTickT * 0.9) * 0.5;          // 좌우 오실레이션 ±28.6°""")

# world.cabinJjimState: add massage info
rep("""        boxes: cj.colliders.boxes.length, circles: cj.colliders.circles.length, meshes: cjG.children.length, passage: cj.passage ? [cj.passage.x, cj.passage.z] : null,
      });""",
"""        boxes: cj.colliders.boxes.length, circles: cj.colliders.circles.length, meshes: cjG.children.length, passage: cj.passage ? [cj.passage.x, cj.passage.z] : null,
        massage: (cj.massage || []).map((m) => ({ idx: m.idx, x: m.x, z: m.z })),
      });""")

# ---------- W13. 흰 러그 왼쪽 위 쿠션 1개 삭제 (#19)
rep("""        const cushPos = [[CX - 2.1, CZ - 1.35], [CX + 2.2, CZ - 1.25], [CX - 2.0, CZ + 1.35], [CX + 2.25, CZ + 1.3]];
        cushPos.forEach(([px2, pz2], i) => {""",
"""        /* am109 #19 — 흰 러그 왼쪽 위(찜질방 아치 문 앞) 아이보리 쿠션 1개 삭제: [CX + 2.25, CZ + 1.3] 제거 */
        const cushPos = [[CX - 2.1, CZ - 1.35], [CX + 2.2, CZ - 1.25], [CX - 2.0, CZ + 1.35]];
        cushPos.forEach(([px2, pz2], i) => {""")

# ---------- W15. 전시대 확장 + W14 복주머니 + W18 보드
rep("""      const BOARD = { x: -22.5, z: -95.5, s: 1.35 };    // 왼쪽: 🏆 오늘의 기록 (최신순) · 전시대와 2.9m 여유 (am108 #15)
      const HALLB = { x: -3.5, z: -95.5, s: 1.35 };     // 오른쪽: 👑 명예의 전당 (희귀도 → 크기 순 TOP 6) · 전시대와 2.9m 여유""",
"""      const BOARD = { x: -21.7, z: -95.5, s: 1.35 };    // 왼쪽: 🏆 최근 기록 (최신순) · am109 #18 전시대 확장에 맞춰 바깥으로 이동
      const HALLB = { x: -4.3, z: -95.5, s: 1.35 };     // 오른쪽: 👑 명예의 전당 (희귀도 → 크기 순 TOP 6) · am109 #18 바깥으로 이동""")

rep("""          c.fillText('🏆 오늘의 기록', 24, 46);""",
"""          c.fillText('🏆 최근 기록', 24, 46);   // am109 #16 — '오늘의 기록' → '최근 기록'""")

rep("""            rows.slice(0, 6).forEach((r, i) => {
              const y = 100 + i * 36;
              c.fillStyle = i === 0 ? '#ffe28a' : '#e8f4ff';
              c.font = '700 24px Jua, \"Apple SD Gothic Neo\", \"Malgun Gothic\", sans-serif';
              const nm = String(r.nick || '밤비즈').slice(0, 8);
              c.fillText(`${i + 1}. ${nm} ${String(r.name || '').slice(0, 7)} ${Number(r.cm || 0).toFixed(1)}cm`, 20, y);
            });""",
"""            rows.slice(0, 6).forEach((r, i) => {
              const y = 100 + i * 36;
              c.fillStyle = i === 0 ? '#ffe28a' : '#e8f4ff';
              const nm = String(r.nick || '밤비즈').slice(0, 8);
              const line = `${i + 1}. ${nm} ${String(r.name || '')} ${Number(r.cm || 0).toFixed(1)}cm`;
              let fs = 24; c.font = '700 ' + fs + 'px Jua, \"Apple SD Gothic Neo\", \"Malgun Gothic\", sans-serif';
              while (fs > 13 && c.measureText(line).width > W - 40) { fs -= 1; c.font = '700 ' + fs + 'px Jua, \"Apple SD Gothic Neo\", \"Malgun Gothic\", sans-serif'; }   // am109 #16 — 긴 이름도 자동 축소로 끝까지
              c.fillText(line, 20, y, W - 36);
            });""")

rep("""            rows.forEach((r, i) => {
              const y = 112 + i * 34;
              const rc = i === 0 ? '#ffe066' : (i === 1 ? '#e6eef7' : (i === 2 ? '#f0b978' : '#f6ecff'));
              c.fillStyle = rc;
              c.font = '700 24px Jua, \"Apple SD Gothic Neo\", \"Malgun Gothic\", sans-serif';
              const nm = String(r.nick || '밤비즈').slice(0, 8);
              const rr = Number(r.rare) || 0;
              const rarTxt = rr >= 2 ? '전설' : (rr === 1 ? '희귀' : '일반');
              c.fillText(`${i + 1}. ${nm} ${String(r.name || '').slice(0, 6)} ${rarTxt} ${Number(r.cm || 0).toFixed(1)}cm`, 22, y);
            });""",
"""            rows.forEach((r, i) => {
              const y = 112 + i * 34;
              const rc = i === 0 ? '#ffe066' : (i === 1 ? '#e6eef7' : (i === 2 ? '#f0b978' : '#f6ecff'));
              c.fillStyle = rc;
              const nm = String(r.nick || '밤비즈').slice(0, 8);
              const rr = Number(r.rare) || 0;
              const rarTxt = rr >= 2 ? '전설' : (rr === 1 ? '희귀' : '일반');
              /* am109 #16 — '행운의 복주'처럼 잘리지 않게 전체 이름 + 자동 폰트 축소 */
              const line = `${i + 1}. ${nm} ${String(r.name || '')} ${rarTxt} ${Number(r.cm || 0).toFixed(1)}cm`;
              let fs = 24; c.font = '700 ' + fs + 'px Jua, \"Apple SD Gothic Neo\", \"Malgun Gothic\", sans-serif';
              while (fs > 13 && c.measureText(line).width > W - 44) { fs -= 1; c.font = '700 ' + fs + 'px Jua, \"Apple SD Gothic Neo\", \"Malgun Gothic\", sans-serif'; }
              c.fillText(line, 22, y, W - 40);
            });""")

rep("""          document.fonts.load('700 32px Jua', '🏆 오늘의 기록 👑 명예의 전당 전설 희귀 일반 1위 밤비즈').then(() => {""",
"""          document.fonts.load('700 32px Jua', '🏆 최근 기록 👑 명예의 전당 전설 희귀 일반 1위 밤비즈 행운의 복주머니').then(() => {""")

# display stand widening
rep("""        const base = new THREE.Mesh(new THREE.BoxGeometry(6.2, 0.5, 1.5), shelfMat); base.position.set(0, 0.25, 0); g.add(base);
        const top1 = new THREE.Mesh(new THREE.BoxGeometry(6.4, 0.1, 1.6), shelfDk); top1.position.set(0, 0.55, 0); g.add(top1);
        const backP = new THREE.Mesh(new THREE.BoxGeometry(6.2, 1.02, 0.12), shelfCream); backP.position.set(0, 1.11, -0.70); g.add(backP);
        const up = new THREE.Mesh(new THREE.BoxGeometry(6.2, 0.1, 0.68), shelfDk); up.position.set(0, 1.62, 0.10); g.add(up);
        for (const sx of [-3.12, 3.12]) { const sdP = new THREE.Mesh(new THREE.BoxGeometry(0.08, 1.04, 0.68), shelfCream); sdP.position.set(sx, 1.13, 0.10); g.add(sdP); }
        for (const sx of [-3.06, 3.06]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, 3.85, 6), shelfDk); p.position.set(sx, 1.925, -0.62); g.add(p); }
        /* 칸 구분 칸막이 (얇은 나무 조각 9×2 = 18개 · 아랫줄 y0.60 / 윗줄 y1.67) */
        { const dvG = new THREE.BoxGeometry(0.05, 0.09, 0.5), dvM = shelfDk;
          for (let i = 0; i <= 8; i++) {
            const dx = -3.04 + i * 0.76;
            const a = new THREE.Mesh(dvG, dvM); a.position.set(dx, 0.645, 0.14); g.add(a);
            const b = new THREE.Mesh(dvG, dvM); b.position.set(dx, 1.715, 0.14); g.add(b);
          } }""",
"""        /* am109 #18 — 양옆으로 확장: 칸 간격 0.76 → 0.92 · 선반 폭 6.2 → 7.2 */
        const base = new THREE.Mesh(new THREE.BoxGeometry(7.2, 0.5, 1.5), shelfMat); base.position.set(0, 0.25, 0); g.add(base);
        const top1 = new THREE.Mesh(new THREE.BoxGeometry(7.4, 0.1, 1.6), shelfDk); top1.position.set(0, 0.55, 0); g.add(top1);
        const backP = new THREE.Mesh(new THREE.BoxGeometry(7.2, 1.02, 0.12), shelfCream); backP.position.set(0, 1.11, -0.70); g.add(backP);
        const up = new THREE.Mesh(new THREE.BoxGeometry(7.2, 0.1, 0.68), shelfDk); up.position.set(0, 1.62, 0.10); g.add(up);
        for (const sx of [-3.62, 3.62]) { const sdP = new THREE.Mesh(new THREE.BoxGeometry(0.08, 1.04, 0.68), shelfCream); sdP.position.set(sx, 1.13, 0.10); g.add(sdP); }
        for (const sx of [-3.56, 3.56]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, 3.85, 6), shelfDk); p.position.set(sx, 1.925, -0.62); g.add(p); }
        /* 칸 구분 칸막이 (얇은 나무 조각 9×2 = 18개 · 아랫줄 y0.60 / 윗줄 y1.67) */
        { const dvG = new THREE.BoxGeometry(0.05, 0.09, 0.5), dvM = shelfDk;
          for (let i = 0; i <= 8; i++) {
            const dx = -3.54 + i * 0.92;
            const a = new THREE.Mesh(dvG, dvM); a.position.set(dx, 0.645, 0.14); g.add(a);
            const b = new THREE.Mesh(dvG, dvM); b.position.set(dx, 1.715, 0.14); g.add(b);
          } }""")

rep("""        const SLOT_POS = [];
        for (let i = 0; i < 8; i++) SLOT_POS.push([+(-2.66 + i * 0.76).toFixed(3), 0.60, 0.16]);
        for (let i = 0; i < 8; i++) SLOT_POS.push([+(-2.66 + i * 0.76).toFixed(3), 1.67, 0.16]);""",
"""        const SLOT_POS = [];
        for (let i = 0; i < 8; i++) SLOT_POS.push([+(-3.16 + i * 0.92).toFixed(3), 0.60, 0.16]);
        for (let i = 0; i < 8; i++) SLOT_POS.push([+(-3.16 + i * 0.92).toFixed(3), 1.67, 0.16]);""")

rep("""          const sp = new THREE.Sprite(m); sp.position.set(SLOT_POS[i][0], SLOT_POS[i][1] + 0.76, SLOT_POS[i][2] + 0.04); sp.scale.set(0.70, 0.19, 1); sp.visible = false; g.add(sp); slotLabels.push(sp);""",
"""          const sp = new THREE.Sprite(m); sp.position.set(SLOT_POS[i][0], SLOT_POS[i][1] + 0.80, SLOT_POS[i][2] + 0.04); sp.scale.set(0.82, 0.215, 1); sp.visible = false; g.add(sp); slotLabels.push(sp);""")

# gold snowman in display (#18)
rep("""        const goldMat = new THREE.MeshStandardMaterial({ color: 0xf5e5a8, metalness: 0.42, roughness: 0.42, emissive: 0x6a5a2a, emissiveIntensity: 0.3 });""",
"""        const goldMat = new THREE.MeshStandardMaterial({ color: 0xf5e5a8, metalness: 0.42, roughness: 0.42, emissive: 0x6a5a2a, emissiveIntensity: 0.3 });
        /* 🐚 am109 #18 — 황금 눈사람 확정 색 1안 '진주 아이보리' */
        const pearlMat = new THREE.MeshStandardMaterial({ color: 0xf7f1e1, roughness: 0.52, metalness: 0.26, emissive: 0x4a4538, emissiveIntensity: 0.16 });
        const pearlCool = new THREE.MeshStandardMaterial({ color: 0xefe8d6, roughness: 0.58, metalness: 0.22, emissive: 0x4a4538, emissiveIntensity: 0.15 });""")

rep("""          const bodyM = gold ? goldMat : snowMat;
          const bm = new THREE.Mesh(new THREE.SphereGeometry(0.17, 10, 8), bodyM); bm.position.y = 0.17; bm.scale.set(1, 0.92, 1); sg.add(bm);""",
"""          const bodyM = gold ? pearlMat : snowMat;
          const bm = new THREE.Mesh(new THREE.SphereGeometry(0.17, 10, 8), bodyM); bm.position.y = 0.17; bm.scale.set(1, 0.92, 1); sg.add(bm);""")

rep("""          const nose = new THREE.Mesh(new THREE.ConeGeometry(0.022, 0.085, 6), gold ? goldMat : noseM); nose.rotation.x = Math.PI / 2; nose.position.set(0, 0.395, 0.125); sg.add(nose);""",
"""          const nose = new THREE.Mesh(new THREE.ConeGeometry(0.022, 0.085, 6), gold ? pearlCool : noseM); nose.rotation.x = Math.PI / 2; nose.position.set(0, 0.395, 0.125); sg.add(nose);""")

rep("""          const antM = gold ? goldMat : new THREE.MeshStandardMaterial({ color: 0x7a4a26, roughness: 0.85, emissive: 0x2a1808, emissiveIntensity: 0.3 });""",
"""          const antM = gold ? pearlCool : new THREE.MeshStandardMaterial({ color: 0x7a4a26, roughness: 0.85, emissive: 0x2a1808, emissiveIntensity: 0.3 });""")

rep("""          const hatM = gold ? new THREE.MeshStandardMaterial({ color: 0xffd75e, roughness: 0.4, emissive: 0x6a4a06, emissiveIntensity: 0.5 }) : new THREE.MeshStandardMaterial({ color: 0xc8483c, roughness: 0.8, emissive: 0x3a0e0a, emissiveIntensity: 0.3 });""",
"""          const hatM = gold ? new THREE.MeshStandardMaterial({ color: 0xe8dcc0, roughness: 0.5, metalness: 0.15, emissive: 0x3a3428, emissiveIntensity: 0.17 }) : new THREE.MeshStandardMaterial({ color: 0xc8483c, roughness: 0.8, emissive: 0x3a0e0a, emissiveIntensity: 0.3 });""")

# W14 — makePouch: 빵빵한 복주머니
rep("""        const makePouch = () => {
          const sg = new THREE.Group();
          const red = new THREE.MeshStandardMaterial({ color: 0xd83a45, roughness: 0.55, emissive: 0x3a0a0e, emissiveIntensity: 0.4 });
          const bm = new THREE.Mesh(new THREE.SphereGeometry(0.17, 12, 10), red); bm.position.y = 0.18; bm.scale.set(1, 1.1, 0.9); sg.add(bm);
          const band = new THREE.Mesh(new THREE.TorusGeometry(0.075, 0.022, 6, 12), goldMat); band.rotation.x = Math.PI / 2; band.position.y = 0.35; sg.add(band);
          const top = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.1, 8), red); top.position.y = 0.42; sg.add(top);
          return sg;
        };""",
"""        /* 🧧 am109 #4·#18 — 통통 빵빵한 복주머니: 부푼 몸통(Lathe) + 오므라든 목 + 주름 프릴 + 금빛 끈·매듭·술 + 福 문양 · 1.42배 */
        const makePouch = () => {
          const sg = new THREE.Group();
          const red = new THREE.MeshStandardMaterial({ color: 0xdc3b4c, roughness: 0.42, metalness: 0.04, emissive: 0x4a0a14, emissiveIntensity: 0.42, side: THREE.DoubleSide });
          const redLt = new THREE.MeshStandardMaterial({ color: 0xf0576a, roughness: 0.5, metalness: 0.03, emissive: 0x4a0c18, emissiveIntensity: 0.36, side: THREE.DoubleSide });
          const redDk = new THREE.MeshStandardMaterial({ color: 0x9a1f32, roughness: 0.6, emissive: 0x2a060c, emissiveIntensity: 0.3, side: THREE.DoubleSide });
          const gMat = new THREE.MeshStandardMaterial({ color: 0xf2c14e, roughness: 0.34, metalness: 0.6, emissive: 0x5a3c08, emissiveIntensity: 0.4 });
          /* 몸통: 바닥 동글 → 아랫배 통통(반지름 0.26) → 어깨 → 목(0.075)로 오므라듦 */
          const prof = [[0.0, 0.0], [0.12, 0.012], [0.205, 0.055], [0.252, 0.13], [0.262, 0.205], [0.238, 0.275], [0.175, 0.335], [0.108, 0.372], [0.082, 0.392], [0.078, 0.412]].map(([r, y]) => new THREE.Vector2(r, y));
          const body = new THREE.Mesh(new THREE.LatheGeometry(prof, 22), red); sg.add(body);
          /* 위쪽만 오므라든 주름 프릴 2겹 (밖으로 살짝 부푼 잔물결) */
          const fr1 = new THREE.Mesh(new THREE.CylinderGeometry(0.165, 0.085, 0.085, 16, 1, true), redLt); fr1.position.y = 0.425; sg.add(fr1);
          const fr2 = new THREE.Mesh(new THREE.CylinderGeometry(0.125, 0.07, 0.07, 16, 1, true), red); fr2.position.y = 0.455; sg.add(fr2);
          const mouth = new THREE.Mesh(new THREE.CircleGeometry(0.068, 14), redDk); mouth.rotation.x = -Math.PI / 2; mouth.position.y = 0.435; sg.add(mouth);
          /* 금빛 끈(목 둘레) + 매듭 + 늘어진 끈 + 술 */
          const cord = new THREE.Mesh(new THREE.TorusGeometry(0.088, 0.022, 7, 16), gMat); cord.rotation.x = Math.PI / 2; cord.position.y = 0.398; sg.add(cord);
          const knot2 = new THREE.Mesh(new THREE.SphereGeometry(0.042, 8, 6), gMat); knot2.position.set(0.095, 0.392, 0.10); sg.add(knot2);
          for (const [sx2, len, tilt] of [[0.075, 0.115, 0.32], [0.115, 0.095, 0.5]]) {
            const c2 = new THREE.Mesh(new THREE.CylinderGeometry(0.013, 0.013, len, 6), gMat);
            c2.position.set(sx2 + 0.012, 0.392 - len * 0.45, 0.155 + 0.012); c2.rotation.z = -tilt; c2.rotation.x = 0.15; sg.add(c2);
            const ts = new THREE.Mesh(new THREE.ConeGeometry(0.03, 0.085, 8), gMat); ts.position.set(sx2 + 0.012 + Math.sin(tilt) * len * 0.6, 0.392 - len * 0.92, 0.165); ts.rotation.z = -tilt; sg.add(ts);
          }
          /* 福 원형 금빛 문양 (앞면) */
          const fcv = document.createElement('canvas'); fcv.width = 128; fcv.height = 128;
          const fc = fcv.getContext('2d');
          if (fc) {
            fc.clearRect(0, 0, 128, 128);
            fc.fillStyle = '#f7d067'; fc.beginPath(); fc.arc(64, 64, 58, 0, Math.PI * 2); fc.fill();
            fc.lineWidth = 8; fc.strokeStyle = '#b8862a'; fc.beginPath(); fc.arc(64, 64, 54, 0, Math.PI * 2); fc.stroke();
            fc.fillStyle = '#8a1425'; fc.textAlign = 'center'; fc.textBaseline = 'middle';
            fc.font = '900 80px "Noto Serif CJK KR", "Noto Serif KR", "Nanum Myeongjo", Batang, serif';
            fc.fillText('福', 64, 68);
          }
          const ftex = new THREE.CanvasTexture(fcv); ftex.colorSpace = THREE.SRGBColorSpace; ftex.anisotropy = 4;
          const emblem = new THREE.Mesh(new THREE.CircleGeometry(0.082, 20), new THREE.MeshBasicMaterial({ map: ftex, transparent: true, toneMapped: false }));
          emblem.position.set(0, 0.195, 0.252); emblem.rotation.x = -0.10; sg.add(emblem);
          /* 작은 금빛 장식 구슬 2 (몸통 양옆 어깨쪽) */
          for (const sx of [-1, 1]) { const b2 = new THREE.Mesh(new THREE.SphereGeometry(0.018, 6, 5), gMat); b2.position.set(sx * 0.20, 0.31, 0.10); sg.add(b2); }
          sg.scale.setScalar(1.42);
          return sg;
        };""")

# hit box / collider
rep("""          const hit = new THREE.Mesh(new THREE.BoxGeometry(6.9, 4.3, 2.6), new THREE.MeshBasicMaterial({ visible: false }));
          hit.name = 'iceDisplayHit'; hit.position.set(0, 1.95, -0.1); hit.frustumCulled = false; g.add(hit);""",
"""          const hit = new THREE.Mesh(new THREE.BoxGeometry(7.9, 4.3, 2.6), new THREE.MeshBasicMaterial({ visible: false }));
          hit.name = 'iceDisplayHit'; hit.position.set(0, 1.95, -0.1); hit.frustumCulled = false; g.add(hit);""")

rep("""        world.colliders.push({ type: 'box', x: STAND.x, z: STAND.z, hw: 4.55, hd: 1.2, rot: 0 });   // ⛄ am108 #35 — 넓어진 2단 선반(9.3×2.4m) 앞뒤 충돌""",
"""        world.colliders.push({ type: 'box', x: STAND.x, z: STAND.z, hw: 5.35, hd: 1.2, rot: 0 });   // ⛄ am109 #18 — 확장된 2단 선반(10.4×2.4m) 앞뒤 충돌""")

# ---------- W17. dome sign — _jjTextTex (font redraw + POT) 로 교체
rep("""            /* ⑤ 문 위 간판 (방 안을 향해 동쪽 +x 를 바라봄 · 가운데 정렬 유지 #21) */
            const signTxt = warm ? '🔥 황토 불가마' : '❄️ 아이스방';
            const signCv = document.createElement('canvas'); signCv.width = 640; signCv.height = 160;
            const sc2 = signCv.getContext('2d');
            if (sc2) {
              sc2.fillStyle = warm ? '#7a2e12' : '#174a6a'; sc2.fillRect(0, 0, 640, 160);
              sc2.strokeStyle = warm ? '#ffd9a0' : '#d8f4ff'; sc2.lineWidth = 9; sc2.strokeRect(7, 7, 626, 146);
              /* ♨ am106 #21 — 글자 폭을 재서 정확히 가운데 정렬 (이모지 폭 편차 흡수 · 넘치면 자동 축소) */
              sc2.fillStyle = warm ? '#fff0d0' : '#f2fbff'; sc2.textAlign = 'left'; sc2.textBaseline = 'middle';
              let sfs = 66; sc2.font = '700 ' + sfs + 'px \"Galmuri11\", \"Apple SD Gothic Neo\", \"Malgun Gothic\", system-ui, sans-serif';
              while (sfs > 26 && sc2.measureText(signTxt).width > 640 - 64) { sfs -= 2; sc2.font = '700 ' + sfs + 'px \"Galmuri11\", \"Apple SD Gothic Neo\", \"Malgun Gothic\", system-ui, sans-serif'; }
              sc2.fillText(signTxt, (640 - sc2.measureText(signTxt).width) / 2, 84);
            }
            const signTex = new THREE.CanvasTexture(signCv); signTex.colorSpace = THREE.SRGBColorSpace; signTex.anisotropy = 4;
            const sign = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 0.55), new THREE.MeshBasicMaterial({ map: signTex, toneMapped: false }));
            sign.position.set(R.x1 + 0.16, ATOP + 0.62, R.doorZ); sign.rotation.y = Math.PI / 2; add(sign);""",
"""            /* ⑤ 문 위 간판 (방 안을 향해 동쪽 +x 를 바라봄 · 가운데 정렬 유지)
               am109 #7 — 검정 네모 버그 수정: _jjTextTex(폰트 로드 후 자동 redraw · POT 512×128 캔버스) 로 통일 */
            const signTxt = warm ? '🔥 황토 불가마' : '❄️ 아이스방';
            const signTex = _jjTextTex(512, 128, (c, w, h) => {
              c.fillStyle = warm ? '#7a2e12' : '#174a6a'; c.fillRect(0, 0, w, h);
              c.strokeStyle = warm ? '#ffd9a0' : '#d8f4ff'; c.lineWidth = 8; c.strokeRect(5, 5, w - 10, h - 10);
              c.fillStyle = warm ? '#fff0d0' : '#f2fbff'; c.textAlign = 'left'; c.textBaseline = 'middle';
              let sfs = 56; c.font = '700 ' + sfs + 'px \"Galmuri11\", \"Apple SD Gothic Neo\", \"Malgun Gothic\", system-ui, sans-serif';
              while (sfs > 22 && c.measureText(signTxt).width > w - 48) { sfs -= 2; c.font = '700 ' + sfs + 'px \"Galmuri11\", \"Apple SD Gothic Neo\", \"Malgun Gothic\", system-ui, sans-serif'; }
              c.fillText(signTxt, (w - c.measureText(signTxt).width) / 2, h / 2 + 4);
            });
            const sign = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 0.55), new THREE.MeshBasicMaterial({ map: signTex, toneMapped: false }));
            sign.name = warm ? 'atticKilnSign' : 'atticIceSign';
            sign.position.set(R.x1 + 0.16, ATOP + 0.62, R.doorZ); sign.rotation.y = Math.PI / 2; sign.renderOrder = 2; add(sign);""")

# ---------- W20. 낚시터: 패드 높이 hook + 의자 + 낚시통 + 포장마차 테이블
rep("""      const fg = new THREE.Group(); fg.name = 'iceFishing'; fg.position.set(FP.x, fhY, FP.z);
      scene.add(fg);""",
"""      const fg = new THREE.Group(); fg.name = 'iceFishing'; fg.position.set(FP.x, fhY, FP.z);
      scene.add(fg);
      /* ♨ am109 #13 — 연못 얼음면(local y 0.05)과 groundHeight 를 일치시킨다 (눈오리·캐릭터 하반신·의자 다리 제자리) */
      _iceFishPad = { x: FP.x, z: FP.z, rx: FP.rx + 0.04, rz: FP.rz + 0.04, y: fhY + 0.052 };""")

rep("""        const seatGeo = new THREE.CylinderGeometry(0.42, 0.38, 0.08, 12), backGeo = new THREE.BoxGeometry(0.72, 0.54, 0.07), legGeo = new THREE.CylinderGeometry(0.05, 0.06, 0.42, 6);
        const sInst = new THREE.InstancedMesh(seatGeo, mFabric, seats.length); sInst.name = 'iceFishSeatTops'; sInst.frustumCulled = false;
        const bInst = new THREE.InstancedMesh(backGeo, mFabric, seats.length); bInst.name = 'iceFishSeatBacks'; bInst.frustumCulled = false;
        const lInst = new THREE.InstancedMesh(legGeo, mWoodB, seats.length); lInst.name = 'iceFishSeatLegs'; lInst.frustumCulled = false;
        const base = new THREE.Object3D(), part = new THREE.Object3D(), M = new THREE.Matrix4();
        seats.forEach((s, i) => {
          base.position.set(s.x, 0, s.z); base.rotation.set(0, s.yaw, 0); base.updateMatrix();
          part.rotation.set(0, 0, 0);
          part.position.set(0, 0.42, 0); part.scale.set(1, 1, 1); part.updateMatrix(); M.multiplyMatrices(base.matrix, part.matrix); sInst.setMatrixAt(i, M);
          part.position.set(0, 0.96, -0.64); part.rotation.set(-0.20, 0, 0); part.updateMatrix(); M.multiplyMatrices(base.matrix, part.matrix); bInst.setMatrixAt(i, M);   // 🎣 am108 #9 — 등받이를 뒤로·위로 살짝 띄워 캐릭터 등이 파묻히지 않게
          part.rotation.set(0, 0, 0); part.position.set(0, 0.21, 0); part.updateMatrix(); M.multiplyMatrices(base.matrix, part.matrix); lInst.setMatrixAt(i, M);
        });
        sInst.instanceMatrix.needsUpdate = true; bInst.instanceMatrix.needsUpdate = true; lInst.instanceMatrix.needsUpdate = true;
        fg.add(sInst); fg.add(bInst); fg.add(lInst);""",
"""        /* 🎣 am109 #12 — 등받이를 시트 뒤 끝에 딱 붙게 내리고(z −0.40 · y 0.76 · 기울기 −0.10) 양쪽 세로 지지대 2개로 시트와 연결 */
        const seatGeo = new THREE.CylinderGeometry(0.42, 0.38, 0.08, 12), backGeo = new THREE.BoxGeometry(0.72, 0.54, 0.07), legGeo = new THREE.CylinderGeometry(0.05, 0.06, 0.46, 6);
        const postGeo = new THREE.BoxGeometry(0.07, 0.26, 0.08);
        const sInst = new THREE.InstancedMesh(seatGeo, mFabric, seats.length); sInst.name = 'iceFishSeatTops'; sInst.frustumCulled = false;
        const bInst = new THREE.InstancedMesh(backGeo, mFabric, seats.length); bInst.name = 'iceFishSeatBacks'; bInst.frustumCulled = false;
        const lInst = new THREE.InstancedMesh(legGeo, mWoodB, seats.length); lInst.name = 'iceFishSeatLegs'; lInst.frustumCulled = false;
        const pInst = new THREE.InstancedMesh(postGeo, mWoodB, seats.length * 2); pInst.name = 'iceFishSeatBackPosts'; pInst.frustumCulled = false;
        const base = new THREE.Object3D(), part = new THREE.Object3D(), M = new THREE.Matrix4();
        seats.forEach((s, i) => {
          base.position.set(s.x, 0, s.z); base.rotation.set(0, s.yaw, 0); base.updateMatrix();
          part.rotation.set(0, 0, 0);
          part.position.set(0, 0.42, 0); part.scale.set(1, 1, 1); part.updateMatrix(); M.multiplyMatrices(base.matrix, part.matrix); sInst.setMatrixAt(i, M);
          part.position.set(0, 0.76, -0.40); part.rotation.set(-0.10, 0, 0); part.updateMatrix(); M.multiplyMatrices(base.matrix, part.matrix); bInst.setMatrixAt(i, M);
          part.rotation.set(0, 0, 0); part.position.set(0, 0.23, 0); part.updateMatrix(); M.multiplyMatrices(base.matrix, part.matrix); lInst.setMatrixAt(i, M);
          for (let k = 0; k < 2; k++) { part.position.set(k ? 0.27 : -0.27, 0.575, -0.36); part.rotation.set(-0.10, 0, 0); part.updateMatrix(); M.multiplyMatrices(base.matrix, part.matrix); pInst.setMatrixAt(i * 2 + k, M); }
        });
        sInst.instanceMatrix.needsUpdate = true; bInst.instanceMatrix.needsUpdate = true; lInst.instanceMatrix.needsUpdate = true; pInst.instanceMatrix.needsUpdate = true;
        fg.add(sInst); fg.add(bInst); fg.add(lInst); fg.add(pInst);""")

rep("""          const CH = { x: -33.0, z: -86.4 };   // 🪣 am108 #11 — 전시대 앞을 가리지 않게 2배 연못 왼쪽 빈 공간(-x, +z)으로 이동 (포차·전시대와 여유)""",
"""          const CH = { x: -7.6, z: -85.2 };   // 🪣 am109 #12·#18 — 연못 남쪽 안쪽 가장자리 · 첫 빨간 낚시의자(-9.7,-84.37) 바로 옆 오른쪽 앞""")

rep("""          const TBL = [{ x: -27.6, z: -64.8 }, { x: 12.6, z: -80.4 }, { x: 5.4, z: -68.6 }];""",
"""          const TBL = [{ x: -25.9, z: -66.7 }, { x: 10.8, z: -80.1 }, { x: 4.0, z: -69.6 }];   // ♨ am109 #17 — 연못 안쪽으로 당김""")

# 포장마차 의자 등받이 지지대 (#12) — seats loop: add posts instanced
rep("""          const backGeo = new THREE.BoxGeometry(0.62, 0.42, 0.08);
          const bInst = new THREE.InstancedMesh(backGeo, woodM, seats.length); bInst.frustumCulled = false;
          const dm = new THREE.Object3D();
          seats.forEach((st, i) => {
            const gy = groundHeight(st.x, st.z);
            dm.position.set(st.x, gy + 0.48, st.z); dm.rotation.set(0, 0, 0); dm.scale.set(1, 1, 1); dm.updateMatrix(); sInst.setMatrixAt(i, dm.matrix);
            /* 🧺 am108 #9 — 등받이를 좌석 중심이 아니라 '테이블 반대쪽(등 뒤)' 0.36m 뒤·조금 높게 뒤로 기울여 세운다 */
            dm.position.set(st.x - Math.sin(st.yaw) * 0.37, gy + 0.84, st.z - Math.cos(st.yaw) * 0.37); dm.rotation.order = 'YXZ'; dm.rotation.set(-0.12, st.yaw, 0); dm.updateMatrix(); bInst.setMatrixAt(i, dm.matrix);
            for (let k = 0; k < 4; k++) { const ang = k * Math.PI / 2 + Math.PI / 4; dm.position.set(st.x + Math.cos(ang) * 0.2, gy + 0.23, st.z + Math.sin(ang) * 0.2); dm.rotation.set(0, 0, 0); dm.updateMatrix(); lInst.setMatrixAt(i * 4 + k, dm.matrix); }
            st.gy = gy;
          });
          sInst.instanceMatrix.needsUpdate = true; lInst.instanceMatrix.needsUpdate = true; bInst.instanceMatrix.needsUpdate = true;
          sInst.castShadow = false; lInst.castShadow = false; bInst.castShadow = false;
          pg.add(sInst); pg.add(lInst); pg.add(bInst);""",
"""          const backGeo = new THREE.BoxGeometry(0.62, 0.42, 0.08);
          const bInst = new THREE.InstancedMesh(backGeo, woodM, seats.length); bInst.frustumCulled = false;
          /* 🧺 am109 #12 — 시트와 등받이 사이 세로 지지대 2개 (붕 뜬 등받이 연결) */
          const bPostGeo = new THREE.BoxGeometry(0.06, 0.34, 0.06);
          const bpInst = new THREE.InstancedMesh(bPostGeo, woodD, seats.length * 2); bpInst.name = 'icePicnicBackPosts'; bpInst.frustumCulled = false;
          const dm = new THREE.Object3D();
          seats.forEach((st, i) => {
            const gy = groundHeight(st.x, st.z);
            dm.position.set(st.x, gy + 0.48, st.z); dm.rotation.order = 'XYZ'; dm.rotation.set(0, 0, 0); dm.scale.set(1, 1, 1); dm.updateMatrix(); sInst.setMatrixAt(i, dm.matrix);
            /* 🧺 am108 #9 → am109 #12 — 등받이를 좌석 뒤 0.33m · 조금 내려(gy+0.78) 시트에 붙이고 지지대 2개로 연결 */
            dm.position.set(st.x - Math.sin(st.yaw) * 0.33, gy + 0.78, st.z - Math.cos(st.yaw) * 0.33); dm.rotation.order = 'YXZ'; dm.rotation.set(-0.10, st.yaw, 0); dm.updateMatrix(); bInst.setMatrixAt(i, dm.matrix);
            for (let k = 0; k < 2; k++) {
              const lx = (k ? 0.2 : -0.2);
              const px2 = st.x - Math.sin(st.yaw) * 0.29 + Math.cos(st.yaw) * lx;
              const pz2 = st.z - Math.cos(st.yaw) * 0.29 - Math.sin(st.yaw) * lx;
              dm.position.set(px2, gy + 0.60, pz2); dm.rotation.order = 'YXZ'; dm.rotation.set(0, st.yaw, 0); dm.updateMatrix(); bpInst.setMatrixAt(i * 2 + k, dm.matrix);
            }
            for (let k = 0; k < 4; k++) { const ang = k * Math.PI / 2 + Math.PI / 4; dm.position.set(st.x + Math.cos(ang) * 0.2, gy + 0.23, st.z + Math.sin(ang) * 0.2); dm.rotation.order = 'XYZ'; dm.rotation.set(0, 0, 0); dm.updateMatrix(); lInst.setMatrixAt(i * 4 + k, dm.matrix); }
            st.gy = gy;
          });
          sInst.instanceMatrix.needsUpdate = true; lInst.instanceMatrix.needsUpdate = true; bInst.instanceMatrix.needsUpdate = true; bpInst.instanceMatrix.needsUpdate = true;
          sInst.castShadow = false; lInst.castShadow = false; bInst.castShadow = false; bpInst.castShadow = false;
          pg.add(sInst); pg.add(lInst); pg.add(bInst); pg.add(bpInst);""")

# ---------- W22. 별관 TV: tiktokBoard 블록의 다락방 TV 블록 뒤에 추가
rep("""    /* Jua 폰트가 늦게 도착하면 글자가 기본 폰트로 굳는다 — 준비되면 다시 그린다 */
    const redrawAll = () => {""",
"""    /* 📺 am109 #1·#22 — 1층 찜질방 별관 큰 벽걸이 TV(16:9). 광장 전광판과 '선택된 채널'만 연동(재생 상태는 연동 X).
       화면은 자기 캔버스 카드(대기) → main.js 가 별도 <video> 로 재생(VideoTexture)을 붙인다. */
    if (world.cabinJjim && world.cabinJjim.group) {
      try {
        const tvw = 10.4, tvh = 5.85;
        const tvG = new THREE.Group(); tvG.name = 'cabinJjimTv';
        tvG.position.set(13.5, 4.8, 52.0 - 0.11); tvG.rotation.y = Math.PI;   // 남쪽 벽면을 바라봄(방 안쪽 −z)
        const mFrame = new THREE.MeshStandardMaterial({ color: 0x22160f, roughness: 0.5, metalness: 0.25 });
        const mGoldT = new THREE.MeshStandardMaterial({ color: 0xd9a441, roughness: 0.36, metalness: 0.6, emissive: 0x4a3208, emissiveIntensity: 0.4 });
        const frO = new THREE.Mesh(new THREE.BoxGeometry(tvw + 0.72, tvh + 0.72, 0.22), mFrame); frO.position.z = -0.03; tvG.add(frO);
        const trG = new THREE.Mesh(new THREE.BoxGeometry(tvw + 0.42, tvh + 0.42, 0.24), mGoldT); trG.position.z = 0.0; tvG.add(trG);
        const inB = new THREE.Mesh(new THREE.BoxGeometry(tvw + 0.16, tvh + 0.16, 0.26), new THREE.MeshStandardMaterial({ color: 0x090706, roughness: 0.6 })); inB.position.z = 0.01; tvG.add(inB);
        const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 576;
        const ctx2 = cv.getContext('2d');
        const tx2 = new THREE.CanvasTexture(cv); tx2.colorSpace = THREE.SRGBColorSpace; tx2.anisotropy = 4;
        const scrMat = new THREE.MeshBasicMaterial({ map: tx2, toneMapped: false, fog: false });
        const scr = new THREE.Mesh(new THREE.PlaneGeometry(tvw, tvh), scrMat); scr.position.z = 0.16; scr.name = 'cabinJjimTvScreen'; tvG.add(scr);
        tvG.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        (world.cabinJjim.group || world.cabinRoom).add(tvG);
        const tvRef = { group: tvG, screen: scr, canvas: cv, ctx: ctx2, tex: tx2, mat: scrMat, w: tvw, h: tvh, idx: -2, poster: null, posterSrc: '',
          drawCard(ch, idx) {
            try {
              const c = ctx2, W2 = 1024, H2 = 576;
              const gr = c.createLinearGradient(0, 0, 0, H2); gr.addColorStop(0, '#0a1730'); gr.addColorStop(0.55, '#12305c'); gr.addColorStop(1, '#050e20');
              c.fillStyle = gr; c.fillRect(0, 0, W2, H2);
              c.strokeStyle = '#7fd0ff'; c.lineWidth = 10; c.strokeRect(16, 16, W2 - 32, H2 - 32);
              if (tvRef.poster) { try { c.drawImage(tvRef.poster, W2 - 452, 66, 400, 444); } catch (e) {} }
              c.textAlign = 'left'; c.textBaseline = 'middle';
              c.fillStyle = '#8fd8ff'; c.font = '700 34px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
              c.fillText('📺 WINTER DAYDREAM TV', 56, 86);
              const title = ch ? String(ch.title || '') : '채널을 골라 주세요';
              let fs = 58; c.font = '700 ' + fs + 'px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
              while (fs > 26 && c.measureText(title).width > (tvRef.poster ? 520 : 900)) { fs -= 2; c.font = '700 ' + fs + 'px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif'; }
              c.fillStyle = '#ffe066'; c.fillText(title, 56, 236);
              const sub = ch ? String(ch.sub || '') : '화면을 톡 누르면 채널 목록이 열려요';
              c.fillStyle = '#d8ecff'; c.font = '700 32px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
              c.fillText(sub, 56, 320, tvRef.poster ? 520 : 900);
              c.fillStyle = '#9fd0ff'; c.font = '700 28px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
              c.fillText('톡! 채널 목록 · 재생은 이 TV 따로', 56, 500);
            } catch (e) {}
            tx2.needsUpdate = true;
          },
          setChannel(idx, ch) {
            if (idx === tvRef.idx) return;
            tvRef.idx = idx; tvRef.poster = null; tvRef.posterSrc = '';
            tvRef.drawCard(ch, idx);
            const p = ch && ch.poster ? String(ch.poster) : '';
            if (p) { try { const im = new Image(); im.onload = () => { if (tvRef.idx !== idx) return; tvRef.poster = im; tvRef.drawCard(ch, idx); }; im.src = p; } catch (e) {} }
          },
        };
        tvRef.drawCard(null, -1);
        world.cabinJjimTv = tvRef;
      } catch (e) { world.cabinJjimTv = null; }
    }

    /* Jua 폰트가 늦게 도착하면 글자가 기본 폰트로 굳는다 — 준비되면 다시 그린다 */
    const redrawAll = () => {""")

open(p, 'w', encoding='utf-8').write(s)
print('world.js patched OK', len(s))

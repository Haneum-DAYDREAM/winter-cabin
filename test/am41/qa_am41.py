"""am41 기능 QA — 오디오·공·조명·창문/액자·코코아·입장시야·윤성모 이사·갤러리 영상·관리자 게이트 등.
usage: python3 test/am41/qa_am41.py [local|live]
"""
import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

NET = sys.argv[1] if len(sys.argv) > 1 else 'local'
R = []

def chk(name, cond, extra=''):
    R.append((name, bool(cond), extra))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra) if extra else ''), flush=True)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False, net=NET, ver=VER)
        chk('boot: no pageerror', not errs, errs[:2])
        chk('boot: __WT ready', await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"))

        # ---------- 1층 입장 시야 ----------
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1300)
        c1 = await pg.evaluate("() => { const W = window.__WT; return { cam: W.camera.position.toArray().map(v => +v.toFixed(2)), dist: +W.view.dist.toFixed(2), yaw: W.view.yaw, pitch: +W.view.pitch.toFixed(2) }; }")
        chk('1F entry: camera inside south wall (z<18.9)', c1['cam'][2] < 18.9, c1)
        chk('1F entry: dist fits', c1['dist'] <= 12.2, c1)

        # ---------- 2층 입장 ----------
        await pg.evaluate("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(1600)
        c2 = await pg.evaluate("() => { const W = window.__WT; return { cam: W.camera.position.toArray().map(v => +v.toFixed(2)), dist: +W.view.dist.toFixed(2) }; }")
        chk('2F entry: camera inside south wall (z<18.9)', c2['cam'][2] < 18.9, c2)
        chk('2F entry: dist fits', c2['dist'] <= 12.2, c2)

        # ---------- 조명 고정 + 버튼 삭제 ----------
        li = await pg.evaluate("""() => { const W = window.__WT; const w = W.world;
          return { ctxLightEl: !!document.getElementById('ctx-light'), lightsOn: W.atticLights(),
            amb: +w.atticAmbientLight.intensity.toFixed(1), shelter: +w.atticShelterLight.intensity.toFixed(1),
            cozy: W.atticCozyState() }; }""")
        chk('light: #ctx-light 버튼 DOM 없음', li['ctxLightEl'] is False)
        chk('light: atticLights 고정 false', li['lightsOn'] is False)
        chk('light: shelter night value 3.5', abs(li['shelter'] - 3.5) < 0.01, li['shelter'])
        chk('fire: 불꽃 5장', li['cozy']['flames'] == 5, li['cozy']['flames'])
        chk('fire: fireLight 강화(>40)', li['cozy']['fireLight'] > 40, li['cozy']['fireLight'])
        chk('fire: fireLight2 있음(>10)', li['cozy']['fireLight2'] > 10, li['cozy']['fireLight2'])
        chk('fire: ASMR off (want=false, vol=0)', li['cozy']['fireSfx']['want'] is False and li['cozy']['fireSfx']['vol'] == 0, li['cozy']['fireSfx'])
        chk('snack/karaoke 존재', li['cozy']['hasSnack'] and li['cozy']['hasKaraoke'])

        # ---------- 오디오: 2층에서 1층 세로형 TV 정지 ----------
        await pg.wait_for_timeout(2600)
        tv = await pg.evaluate("() => { const r = window.__WT.world.roomTV; return r ? { paused: r.video ? !!r.video.paused : null, muted: !!r.muted } : null; }")
        chk('audio: 2층에서 1층 세로형 TV pause+mute', (tv is None) or (tv['paused'] is True and tv['muted'] is True), tv)
        car = await pg.evaluate("() => window.__WT.atticCarol()")
        print('  carol', json.dumps(car, ensure_ascii=False), flush=True)

        # ---------- 갤러리 영상: 기본 정지 포스터, 탭한 1개만 재생 ----------
        g0 = await pg.evaluate("() => window.__WT.atticGallery()")
        chk('gallery: 입장 직후 재생 중인 영상 0', len(g0['videosPlaying']) == 0, g0['videosPlaying'])
        chk('gallery: 액자 11개', g0['frames'] == 11, g0['frames'])
        # 영상 항목이 나올 때까지 그 액자를 넘긴다
        found = None
        for gi in range(11):
            for _ in range(12):
                g = await pg.evaluate("(i) => { const W = window.__WT; W.atticGalleryNext(i); return W.atticGallery(); }", gi)
                if g['cur'][gi] and g['cur'][gi]['t'] == 'v':
                    found = gi; break
            if found is not None: break
        g1 = None
        for _ in range(12):
            await pg.wait_for_timeout(700)
            g1 = await pg.evaluate("() => window.__WT.atticGallery()")
            if len(g1['videosPlaying']) == 1: break
        chk('gallery: 탭 후 영상 1개만 재생', len(g1['videosPlaying']) == 1, g1['videosPlaying'])
        act = await pg.evaluate("() => window.__WT.atticGalleryActive()")
        chk('gallery: active 와 재생 일치', act is not None and act['gi'] == found, act)
        # 다른 액자(사진) 탭 → 영상은 멈춤
        other = (found + 1) % 11
        for _ in range(12):
            g = await pg.evaluate("(i) => { const W = window.__WT; W.atticGalleryNext(i); return W.atticGallery(); }", other)
            if g['cur'][other]['t'] == 'p': break
        g2 = None
        for _ in range(8):
            await pg.wait_for_timeout(500)
            g2 = await pg.evaluate("() => window.__WT.atticGallery()")
            if len(g2['videosPlaying']) == 0: break
        chk('gallery: 다른 사진 액자 탭 → 영상 0', len(g2['videosPlaying']) == 0, g2['videosPlaying'])

        # ---------- 창문 / 액자 / 사무실 액자 제거 ----------
        wf = await pg.evaluate("() => ({ n: (window.__WT.world.atticWindows || []).length, list: window.__WT.atticWindowsInfo(), off: (window.__WT.world.atticOfficeFrames || []).length, insta: !!window.__WT.world.atticInstaPic, gal: (window.__WT.world.atticGalleryFrames || []).length })")
        print('  windows', json.dumps(wf, ensure_ascii=False), flush=True)
        eastShelterWins = [w for w in wf['list'] if w['x'] > 25 and w['z'] < 1.5]
        chk('windows: 동쪽 쉼터 벽 창문 없음', len(eastShelterWins) == 0, eastShelterWins)
        chk('windows: 총 개수 6 (북3·서2·동 파노라마1)', wf['n'] == 6, wf['n'])
        chk('frames: 사무실 액자 0 · 인스타 액자 없음', wf['off'] == 0 and wf['insta'] is False, wf)
        chk('frames: 갤러리 11개', wf['gal'] == 11, wf['gal'])

        # ---------- 코코아 테이블 = 팻말 바로 아래 ----------
        cz = await pg.evaluate("() => window.__WT.atticCozyState()")
        chk('cocoa: 테이블 z≈-25.1 (팻말 아래)', abs(cz['cocoaPos']['z'] + 25.1) < 0.35, cz['cocoaPos'])
        chk('snack: (14.8,-25.1)', abs(cz['snackPos']['x'] - 14.85) < 0.4 and abs(cz['snackPos']['z'] + 25.05) < 0.4, cz['snackPos'])

        # ---------- 공(태양이) : 쉼터 안 기본 자리 + 던지기 반환 ----------
        b0 = await pg.evaluate("() => window.__WT.petBallState('attic')")
        chk('ball: rest 상태 · 쉼터 안(z<-1.2)', b0[0]['state'] == 'rest' and b0[0]['z'] < -1.2 and b0[0]['visible'], b0)
        blk = await pg.evaluate("() => ({ old: window.__WT.petBallBlocked('attic', -5.69, 0.98), shelter: window.__WT.petBallBlocked('attic', 0, -3.6), cabin: window.__WT.petBallBlocked('cabin', -8.48, 2.96) })")
        chk('ball: 옛 DB 위치(사무실) 차단 판정 · 쉼터 자리 통과', blk['old'] is True and blk['shelter'] is False, blk)
        # 옛 DB 위치로 rest 적용 → 기본 자리로 리셋되는지
        await pg.evaluate("() => window.__WT.petBallApplyRest('attic', -5.69, 0.98)")
        b1 = await pg.evaluate("() => window.__WT.petBallState('attic')")
        chk('ball: 사무실 좌표 rest 적용 → 쉼터 기본 자리로 리셋', b1[0]['z'] < -1.2, b1)
        # 던지기 → 따라오기 반환 (플레이어 근처로)
        await pg.evaluate("() => window.__WT.atticSeed(4.0, -4.5, 0)")
        await pg.wait_for_timeout(1200)
        th = await pg.evaluate("() => { const W = window.__WT; const ok = W.taeyangThrowBall(0); return ok; }")
        print('  throw', th, flush=True)
        ret = None
        for _pi in range(70):
            await pg.wait_for_timeout(1000)
            ret = await pg.evaluate("""() => { const W = window.__WT; const b = W.petBallState('attic')[0]; const t = W.taeyangState(); const p = W.player.pos;
              return { state: b.state, x: b.x, z: b.z, carryT: b.carryT, task: t.task, tx: +Math.hypot(b.x - p.x, b.z - p.z).toFixed(2) }; }""")
            if _pi % 5 == 0: print('   poll', _pi, ret, flush=True)
            if ret['state'] == 'rest' and ret['task'] is None and ret['tx'] <= 1.8: break
        chk('ball: 던지기 → 물어와 플레이어 1.8m 이내에 내려놓음', ret['state'] == 'rest' and ret['tx'] <= 1.8, ret)

        # ---------- 태양이 2층 쉼터 전용 ----------
        tb = await pg.evaluate("() => window.__WT.taeyangFloorCfg().bound")
        chk('taeyang: 2층 bound z1 ≤ -1.2 (사무실 금지)', tb['z1'] <= -1.2, tb)

        # ---------- 스탠드 무드등 개별 ON/OFF ----------
        lp0 = await pg.evaluate("() => window.__WT.atticBedLamps()")
        chk('bedlamp: 3개 · 기본 ON · 점광원 16', len(lp0) == 3 and all(l['on'] for l in lp0) and abs(lp0[0]['light'] - 16) < 0.1, lp0)
        await pg.evaluate("() => window.__WT.atticBedLampSet(0, false)")
        lp1 = await pg.evaluate("() => window.__WT.atticBedLamps()")
        chk('bedlamp: 0번 끄면 0번만 off·light 0', (not lp1[0]['on']) and lp1[0]['light'] == 0 and lp1[1]['on'] and lp1[2]['on'], lp1)
        # 버튼 표시(가까이 가면 show)
        await pg.evaluate("() => window.__WT.atticSeed(18.9, -18.2, 0)")
        await pg.wait_for_timeout(1500)
        vis = await pg.evaluate("() => !!document.getElementById('ctx-bedlamp').classList.contains('show')")
        chk('bedlamp: 침대 옆 가면 [스탠드] 버튼 표시', vis is True)
        await pg.evaluate("() => document.getElementById('ctx-bedlamp').click()")
        await pg.wait_for_timeout(300)
        lp2 = await pg.evaluate("() => window.__WT.atticBedLamps()")
        chk('bedlamp: 버튼 클릭 → 0번 다시 on', lp2[0]['on'] is True, lp2[0])

        # ---------- 해먹 흔들기 ----------
        hp = await pg.evaluate("() => ({ h: window.__WT.world.atticHammocks[0].pos, idx: 0 })")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.h.x, p.h.z + 0.2, 0)", hp)
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => window.__WT.atticPoseToggle('hammock', 0)")
        await pg.wait_for_timeout(800)
        pose = await pg.evaluate("() => window.__WT.state.roomPose")
        chk('hammock: 눕기 상태', pose == 'hammock', pose)
        sw0 = await pg.evaluate("() => window.__WT.hammockSwing()")
        sws = await pg.evaluate("() => window.__WT.hammockSwingState()")
        chk('hammock: [흔들기] → amp>0', sw0 is True and sws['amp'] > 0.1, sws)
        await pg.wait_for_timeout(500)
        sws2 = await pg.evaluate("() => window.__WT.hammockSwingState()")
        chk('hammock: 흔들림(rotZ 변화)', abs(sws2['rotZ']) > 0.02 or abs(sws2['x'] - 21.85) > 0.01, sws2)
        showsw = await pg.evaluate("() => !!document.getElementById('ctx-hammock-swing').classList.contains('show')")
        chk('hammock: 해먹 누운 상태에서 [흔들기] 버튼 표시', showsw is True)
        await pg.evaluate("() => window.__WT.atticPoseToggle('hammock', 0)")
        await pg.wait_for_timeout(400)

        # ---------- 윤성모 이사 복구 ----------
        ys = await pg.evaluate("() => window.__WT.yoonState()")
        chk('yoon: rigScale 1 (am39 정상 키)', abs(ys.get('rigScale', 9) - 1) < 0.01, ys)

        # ---------- 대사 / 티키타카 / 채팅 호칭 ----------
        await pg.evaluate("() => { window.__WT.npcKeywordReact('성모야 뭐해'); }")
        await pg.wait_for_timeout(400)
        yb = await pg.evaluate("() => window.__WT.yoonState().bubbles")
        chk('chat: "성모야" → 윤성모 이사 대답', len(yb) > 0, yb)
        await pg.evaluate("() => { window.__WT.npcKeywordReact('동명아'); }")
        await pg.wait_for_timeout(400)
        hb = await pg.evaluate("() => window.__WT.hongState().bubbles")
        chk('chat: "동명아" → 홍동명 대표 대답', len(hb) > 0, hb)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.officeBanterStart(); }")
        ban = None
        for _ in range(20):
            await pg.wait_for_timeout(1000)
            ban = await pg.evaluate("() => window.__WT.officeBanter()")
            if ban['active']: break
        chk('banter: 대표↔이사 티키타카 시작', ban is not None and ban['active'] is not None, ban)

        # ---------- 이불 색 ----------
        qc = await pg.evaluate("""() => { const W = window.__WT; const w = W.world; const q = w.roomBedQuilt && w.roomBedQuilt.children[0].material.color.getHexString(); const bl = w.roomBedBlanket && w.roomBedBlanket.material.color.getHexString(); const beds = W.atticBedsInfo ? W.atticBedsInfo() : []; return { q, bl, beds: beds.map((b) => b.quiltColor) }; }""")
        chk('quilt: 1층 quilt 색 == blanket 색', qc['q'] == qc['bl'], qc)
        chk('quilt: 2층 quilt 색 == c4869b', all(c == 'c4869b' for c in qc['beds']), qc['beds'])

        # ---------- 관리자 게이트 (미등록 기기) ----------
        g = await pg.evaluate("() => ({ allow: window.__WT.adminGate('omxdw1bhwqkcvsr26'), deny: window.__WT.adminGate('not_registered_xyz'), deny2: window.__WT.adminGate(''), me: window.__WT.adminGate() })")
        chk('admin gate: 허용 해시 통과 / 임의 id 차단', g['allow'] is True and g['deny'] is False and g['deny2'] is False, g)
        for _ in range(5):
            await pg.evaluate("() => window.__WT.atticBedTap()")
        await pg.wait_for_timeout(300)
        op = await pg.evaluate("() => ({ open: window.__WT.adminModalOpen(), cls: document.getElementById('admin-mode-modal').classList.contains('open') })")
        chk('admin gate: 미등록 기기 5탭 → 모달 안 열림', op['open'] is False and op['cls'] is False, op)
        print('errs', errs[:5], cerrs[:5], bad[:5], flush=True)
        await ctx.close()

        # ---------- 허용 기기(승이 owner id) 컨텍스트 ----------
        ctx2 = await br.new_context(viewport={'width': 1280, 'height': 800})
        await ctx2.add_init_script("try { localStorage.setItem('wc_owner_id_v1', 'omxdw1bhwqkcvsr26'); } catch (e) {}")
        pg2 = await ctx2.new_page()
        e2 = []
        pg2.on('pageerror', lambda e: e2.append(str(e)[:200]))
        await pg2.route('**/rest/v1/**', lambda route, request: asyncio.ensure_future(
            route.fulfill(status=201, body='', headers={'content-type': 'application/json'}) if '/rest/v1/' in request.url and request.method in ('POST', 'PATCH', 'DELETE') else
            (route.fulfill(status=200, body=json.dumps(CFG_ROWS), headers={'content-type': 'application/json'}) if 'kind=eq.config' in request.url else
             (route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'}) if '/rest/v1/' in request.url else route.continue_()))))
        await pg2.add_init_script(WS_BLOCK)
        await pg2.goto(url(NET, VER, PORT), wait_until='load', timeout=180000)
        await pg2.wait_for_timeout(2400)
        try:
            if await pg2.is_visible('#gift-notice.on'): await pg2.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg2.is_visible('#intro-nick'):
                await pg2.fill('#intro-nick', '승이(테스트)'); await pg2.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg2.wait_for_timeout(2400)
        for _ in range(60):
            if await pg2.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg2.wait_for_timeout(1000)
        await pg2.wait_for_timeout(600)
        await pg2.evaluate("() => window.__enterCabinForGame()"); await pg2.wait_for_timeout(800)
        await pg2.evaluate("() => window.__WT.atticEnter()"); await pg2.wait_for_timeout(800)
        await pg2.evaluate("() => window.__WT.atticExit()"); await pg2.wait_for_timeout(900)
        me = await pg2.evaluate("() => window.__WT.myOwner()")
        for _ in range(5):
            await pg2.evaluate("() => window.__WT.atticBedTap()")
        await pg2.wait_for_timeout(400)
        op2 = await pg2.evaluate("() => ({ open: window.__WT.adminModalOpen(), cls: document.getElementById('admin-mode-modal').classList.contains('open') })")
        chk('admin gate: 허용 기기(승이) 5탭 → 모달 열림', op2['open'] is True and op2['cls'] is True, op2)
        print('  owner', me, 'errs2', e2[:3], flush=True)
        await ctx2.close()
        await br.close()

    fails = [r for r in R if not r[1]]
    print('\n== SUMMARY %d/%d PASS ==' % (len(R) - len(fails), len(R)), flush=True)
    for f in fails: print('  FAIL:', f[0], f[2])

asyncio.run(main())

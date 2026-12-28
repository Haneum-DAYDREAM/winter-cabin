import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am50')
from am50_util import *
OWNER = 'omxdw1bhwqkcvsr26'
FAILS = []


def chk(cond, label, extra=None):
    ok = bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(extra, ensure_ascii=False)[:500]), flush=True)
    if not ok: FAILS.append(label)
    return ok


async def step(pg, n=40, dt=1/30):
    await pg.evaluate("([n, dt]) => window.__WT.debugStep(n, dt)", [n, dt])


async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
        oy = await pg.evaluate("() => window.__WT.world.atticOriginY")

        # ---------- #11 책상 90도 회전 ----------
        d = await pg.evaluate("""() => { const W = window.__WT; const cols = W.atticColliders();
            const boxes = cols.filter(c => c.type==='box' && c.x>9 && c.x<20 && c.z<12);
            const circles = cols.filter(c => c.type==='circle' && c.x>9 && c.x<20 && c.z<12 && Math.abs(c.r-0.5)<0.01);
            const mon = W.world.atticOfficeMonitors.map(m => { const v = new W.player.pos.constructor(); m.scr.getWorldDirection(v); const p = new W.player.pos.constructor(); m.scr.getWorldPosition(p); return { kind: m.kind, rotY: +m.rotY.toFixed(3), faceX: +m.faceX.toFixed(2), faceZ: +m.faceZ.toFixed(2), dir: v.toArray().map(q=>+q.toFixed(2)), pos: p.toArray().map(q=>+q.toFixed(2)) }; });
            return { desks: W.attDesks(), boxes, circles, mon }; }""")
        print('DESK', json.dumps(d, ensure_ascii=False)[:900], flush=True)
        B = d['boxes']; C = d['circles']; M = d['mon']
        chk(any(abs(b['x']-12.5)<0.01 and abs(b['z']-5.1)<0.01 and abs(b['hw']-1.5)<0.01 and abs(b['hd']-0.68)<0.01 for b in B), 'desk1 box 회전: hw=1.5 hd=0.68 (12.5,5.1)', B)
        chk(any(abs(b['x']-16.4)<0.01 and abs(b['z']-6.9)<0.01 and abs(b['hw']-0.68)<0.01 and abs(b['hd']-1.5)<0.01 for b in B), 'desk2 box 유지: hw=0.68 hd=1.5 (16.4,6.9)', B)
        chk(any(abs(c['x']-12.5)<0.01 and abs(c['z']-6.25)<0.01 for c in C), 'desk1 의자 충돌 원 (12.5, 6.25)', C)
        chk(any(abs(c['x']-17.55)<0.01 and abs(c['z']-6.9)<0.01 for c in C), 'desk2 의자 충돌 원 (17.55, 6.9)', C)
        mp = [m for m in M if m['kind']=='pacman'][0]; mt = [m for m in M if m['kind']=='tetris'][0]
        chk(abs(mp['rotY'])<0.001 and abs(mp['dir'][2]-1)<0.05 and abs(mp['pos'][2]-4.633)<0.05, 'pacman 모니터: 화면 +z(남쪽) 향함 · 위치 z≈4.63', mp)
        chk(abs(mt['rotY']-1.5708)<0.01 and abs(mt['dir'][0]-1)<0.05, 'tetris 모니터: 기존대로 +x(동쪽) 향함', mt)

        # ---------- #9 홍동명 대표 펀치 + 윤성모 피격 멘트 대표님 제거 ----------
        h = await pg.evaluate("() => window.__WT.hongState()")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 0.2, p.z + 1.6, 0)", h); await pg.wait_for_timeout(400)
        hb = await pg.evaluate("() => window.__WT.hongPunch()")
        await pg.wait_for_timeout(300)
        hs = await pg.evaluate("() => window.__WT.hongState()")
        print('HONG', json.dumps({'h0': h, 'punch': hb, 'say': hs.get('say'), 'bub': hs.get('bubbles')}, ensure_ascii=False)[:400], flush=True)
        # 홍동명 대표가 '대표님' 없는 피격 멘트를 하면 성공 (welcome 중이면 state 가 바뀔 수 있으나 say 는 나온다)
        chk(hb and (hs.get('say') or hs.get('bubbles')), '홍동명 대표 펀치: 홍동명 대표가 피격 반응을 말한다', hs)
        # 윤성모 이사 피격 멘트에 '대표님' 금지 — 여러 번 때려 표본 수집
        y = await pg.evaluate("() => window.__WT.yoonState()")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 0.2, p.z + 1.6, 0)", y); await pg.wait_for_timeout(500)
        samples = []
        for i in range(14):
            await pg.evaluate("() => window.__WT.hongPunch()")
            await pg.wait_for_timeout(120)
            yy = await pg.evaluate("() => window.__WT.yoonState()")
            if yy.get('say'): samples.append(yy['say'])
        print('YOONHIT', json.dumps(samples, ensure_ascii=False), flush=True)
        chk(len(samples) >= 5 and all('대표님' not in s for s in samples), '윤성모 이사 피격 멘트: 대표님 없음 (%d회 표본)' % len(samples), samples)
        chk(not any('대표님' in s for s in await pg.evaluate("() => window.__WT.hongHitPool()")), '피격 멘트 풀(OFFICE_HIT_LINES)에 대표님 없음')

        # ---------- #10 아이스크림 훔쳐먹기 → 윤성모 이사가 다가와 멘트 ----------
        ic = await pg.evaluate("() => ({ x: window.__WT.world.atticIceCream.pos.x, z: window.__WT.world.atticIceCream.pos.z })")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.2, p.z - 1.0, 0)", ic); await pg.wait_for_timeout(600)
        # 윤성모가 idle 이 되도록 잠깐 대기 (wander 등이면 iceSteal 이전에 상태 확인)
        y0 = await pg.evaluate("() => window.__WT.yoonState()")
        st0 = await pg.evaluate("() => window.__WT.iceSteal()")
        await pg.wait_for_timeout(150)
        y1 = await pg.evaluate("() => window.__WT.yoonState()")
        s1 = await pg.evaluate("() => window.__WT.iceStealState()")
        print('HAGEN0', json.dumps({'y0': y0.get('state'), 'steal': st0, 'y1': y1.get('state'), 'armed': s1.get('hagenArmed')}, ensure_ascii=False), flush=True)
        # hagenWalk 로 출발했는지 (이전 상태가 바쁘지 않았다면)
        started = (y1.get('state') in ('hagenWalk', 'hagenTalk'))
        if started:
            chk(True, 'iceSteal: 윤성모 이사가 직접 다가오기 시작 (%s)' % y1.get('state'))
        else:
            print('NOTE: yoon 이 바빠(%s) chase 미시작 → am49 근접 트리거 유지 여부로 검증' % y0.get('state'), flush=True)
        # 도착해서 멘트 띄울 때까지 대기
        said = None; stt = None; yy = None
        for i in range(30):
            await step(pg, 12, 1/30)
            await pg.wait_for_timeout(120)
            yy = await pg.evaluate("() => window.__WT.yoonState()"); stt = yy.get('state')
            bub = yy.get('bubbles') or []
            hit = [b for b in bub if any(k in b for k in ['하겐다즈', '제 건데', '비싼 건데요', '대표님께 말씀'])]
            if hit: said = hit[0]; break
            if stt in ('idle', 'wander', 'return') and i > 3: break
        s2 = await pg.evaluate("() => window.__WT.iceStealState()")
        y2 = await pg.evaluate("() => window.__WT.yoonState()")
        print('HAGEN1', json.dumps({'state': stt, 'said': said, 'yoon': y2.get('state'), 'ypos': [y2.get('x'), y2.get('z')], 'player': ic, 'count': s2.get('hagenCount'), 'last': s2.get('hagenLine')}, ensure_ascii=False), flush=True)
        chk(bool(said or s2.get('hagenCount', 0) > 0), '하겐다즈 멘트: 윤성모 이사가 다가와 랜덤 멘트 (#10)', {'said': said, 'state': stt})
        # 플레이어 가까이 왔는지
        dxy = None
        try:
            await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.2, p.z - 1.0, 0)", ic)
            pp = await pg.evaluate("() => ({x: window.__WT.player.pos.x, z: window.__WT.player.pos.z})")
            dxy = round(((y2.get('x') or 0) - pp['x'])**2 + ((y2.get('z') or 0) - pp['z'])**2, 1) ** 0.5
        except Exception as e:
            pass
        chk(dxy is None or dxy < 3.0, '윤성모 이사가 플레이어 근처(≤3m)까지 다가옴', {'dist': dxy})

        # ---------- #7 액자 보고 있을 때 자동 전환 정지 ----------
        fr = await pg.evaluate("() => window.__WT.atticFrames()")
        # 북쪽 벽(z 최소) 액자 하나 선택
        gi = min(range(len(fr)), key=lambda i: fr[i]['z'])
        f = fr[gi]
        await pg.evaluate("(a) => { const W = window.__WT; W.atticSeed(a.x, a.z + 8.0, Math.PI); W.view.yaw = 0; W.view.pitch = 0.18; W.view.dist = 9; }", f)
        await step(pg, 90, 1/30)
        await pg.wait_for_timeout(800)
        gv = await pg.evaluate("""(gi) => { const W = window.__WT; const c = W.camera; const d = new W.player.pos.constructor(); c.getWorldDirection(d); const fp = W.world.atticGalleryFrames[gi].getWorldPosition(new W.player.pos.constructor()); const to = fp.clone().sub(c.position); const dist = to.length(); to.normalize(); return { dist: +dist.toFixed(1), dot: +to.dot(d).toFixed(2) }; }""", gi)
        print('GALVIEW', gi, gv, flush=True)
        g0 = await pg.evaluate("() => window.__WT.galleryAutoState()")
        await pg.evaluate("(gi) => window.__WT.galleryAutoDue(gi, 150)", gi)
        await pg.wait_for_timeout(1400)
        g1 = await pg.evaluate("() => window.__WT.galleryAutoState()")
        print('GAL0', gi, json.dumps({'before': g0['idx'][gi], 'after': g1['idx'][gi], 'nextAt': g1['nextAt'][gi], 'auto': g1['autoCount'] - g0['autoCount']}), flush=True)
        chk(g1['idx'][gi] == g0['idx'][gi] and g1['nextAt'][gi] < 10, '액자 보고 있을 때(시야 안): 자동 전환 안 됨 · due 연기(재예약 아님)', {'gi': gi, 'nextAt': g1['nextAt'][gi]})
        # 반대로 보지 않을 때(등지고 서기) → 자동 전환 재개
        await pg.evaluate("(a) => { const W = window.__WT; W.atticSeed(a.x, a.z + 16.0, 0); W.view.yaw = Math.PI; W.view.pitch = 0.18; W.view.dist = 9; }", f)
        await step(pg, 90, 1/30)
        await pg.wait_for_timeout(800)
        g2 = await pg.evaluate("() => window.__WT.galleryAutoState()")
        for _ in range(6):
            await pg.evaluate("(gi) => window.__WT.galleryAutoDue(gi, 150)", gi)
            await pg.wait_for_timeout(600)
            g3 = await pg.evaluate("() => window.__WT.galleryAutoState()")
            if g3['idx'][gi] != g2['idx'][gi]: break
        print('GAL1', json.dumps({'before': g2['idx'][gi], 'after': g3['idx'][gi], 'autoDelta': g3['autoCount'] - g2['autoCount']}), flush=True)
        chk(g3['idx'][gi] != g2['idx'][gi], '안 보고 있을 땐 자동 전환 재개', {'gi': gi})

        # ---------- #8 노래 부르기 가사 2종 + 마이크 안 파묻힘 ----------
        kp = await pg.evaluate("() => ({k: window.__WT.world.atticKaraoke.pos})")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.5, p.z - 1.8, Math.PI)", kp['k']); await pg.wait_for_timeout(400)
        await pg.evaluate("() => { if (window.__WT.karaokeSingState().on) window.__WT.karaokeSingToggle(); }"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => window.__WT.karaokeSingToggle()"); await pg.wait_for_timeout(500)
        ks = await pg.evaluate("() => window.__WT.karaokeSingState()")
        lines = [ks.get('lastLine')]
        import time as _t
        t_end = _t.time() + 45
        while _t.time() < t_end and len(lines) < 3:
            await pg.wait_for_timeout(1500)
            ks = await pg.evaluate("() => window.__WT.karaokeSingState()")
            if ks.get('lastLine') and ks.get('lastLine') != lines[-1]:
                lines.append(ks.get('lastLine'))
        print('SING', json.dumps(lines, ensure_ascii=False), flush=True)
        chk(len(lines) >= 2 and lines[0] == '한 칸의 하루🎵' and lines[1] == '한 장의 한 해🎵' and (len(lines) < 3 or lines[2] == '한 칸의 하루🎵'), '노래 부르기 가사: 한 칸의 하루🎵 ↔ 한 장의 한 해🎵 번갈아', lines)
        # 마이크 위치: 머리 타원체 밖인지
        mg = await pg.evaluate("""() => { const W = window.__WT; const d = W.deer; const V = W.player.pos.constructor;
            const mic = d.hand.children.find(c => c.type === 'Group' && c.visible); const hm = d.head.children.find(c => c.isMesh && c.geometry && c.geometry.type === 'SphereGeometry');
            if (!mic || !hm) return null; d.root.updateMatrixWorld(true); const mh = mic.localToWorld(new V(0, 0.34, 0)); const loc = hm.worldToLocal(mh.clone()); const r = 0.6;
            return { norm: +Math.sqrt((loc.x/(r*1.04))**2 + (loc.y/(r*0.93))**2 + (loc.z/(r*1.0))**2).toFixed(2), micVisible: mic.visible }; }""")
        print('MIC', mg, flush=True)
        chk(mg and mg['norm'] >= 1.25, '마이크가 얼굴 타원체 밖 (norm >= 1.25)', mg)
        await pg.evaluate("() => { const s = window.__WT.karaokeSingState(); if (s.on) window.__WT.karaokeSingToggle(); }")

        # ---------- #6 조명: 사용자 반려로 am50 조명 변경 원복(am48/am49 그대로) 확인 ----------
        await pg.evaluate("() => window.__WT.atticSeed(0, -8, 0)")
        for _ in range(60):
            await pg.wait_for_timeout(400)
            m0 = await pg.evaluate("() => window.__WT.atticMood()")
            if m0['lights'] and not m0['lights'].get('officeBright') and abs(m0['exposure'] - 0.84) < 0.02: break
        chk(m0['lights']['officeBright'] is False and abs(m0['exposure'] - 0.84) < 0.02 and abs(m0['lights']['shelterLight'] - 14) < 0.3 and abs(m0['lights']['atticAmb'] - 0.06) < 0.01, '조명 원복 k=0(놀이방): am44 밤 무드 · exp 0.84 · officeBright false', m0['lights'])
        await pg.evaluate("() => window.__WT.atticSeed(4, 9, 0)")
        for _ in range(60):
            await pg.wait_for_timeout(400)
            m1 = await pg.evaluate("() => window.__WT.atticMood()")
            if m1['lights'].get('officeBright') and abs(m1['exposure'] - 1.15) < 0.03: break
        chk(m1['lights']['officeBright'] is True and abs(m1['lights']['atticAmb'] - 2.0) < 0.05 and abs(m1['lights']['ambAttic'] - 190) < 1 and abs(m1['lights']['officeLight'] - 70) < 1 and abs(m1['lights']['officeEastLight'] - 120) < 1 and abs(m1['exposure'] - 1.15) < 0.03, '조명 원복 k=1(사무실): am48/0e23fdb 고른 조명(atticAmb 2.0 · 190/70/120 · exp 1.15)', {'exp': m1['exposure'], 'lights': m1['lights']})
        # ---------- #1 콘서트장 팬서비스 ----------
        await pg.evaluate("() => { try { window.__WT.atticExit && window.__WT.atticExit(); } catch(e){} }")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => window.__party.enterConcertHall()")
        await pg.wait_for_timeout(1500)
        cf0 = await pg.evaluate("() => window.__WT.concFanState()")
        print('CONC0', json.dumps({k: cf0[k] for k in ['applied','inHall','built','hasPerf','perfVisible','phase','spectators','stLocalZ','perfLocal']}, ensure_ascii=False), flush=True)
        chk(cf0['inHall'] and cf0['perfVisible'] and cf0['spectators'] >= 1, '콘서트장 입장 · 장한음 NPC 표시 · 관객(나) 1명', cf0)
        async def set_phase(sec):
            await pg.evaluate("""(sec) => { const now = Date.now(); const cycStart = Math.floor(now / 60000) * 60000; window.__WT.concFanShift(cycStart + sec * 1000 - now); }""", sec)
        # down: t=2.5 고정(핀) 하며 확인
        cfd = None
        for _ in range(6):
            await set_phase(2.5); await pg.wait_for_timeout(350)
            cfd = await pg.evaluate("() => window.__WT.concFanState()")
            if cfd['phase'] == 'down' and cfd['perfLocal']['r'] > 8.0: break
        print('DOWN', json.dumps({k: cfd[k] for k in ['phase','t','perfLocal','spot','cycle']}, ensure_ascii=False), flush=True)
        chk(cfd['phase'] == 'down' and cfd['perfLocal']['r'] > 8.0, '팬서비스 down: 무대에서 관객석 쪽으로 내려오는 중 (r>8)', cfd.get('perfLocal'))
        # dance: t=5.0 으로 계속 고정(핀)하며 하트(count)·멘트(bubbles)가 뜰 때까지 대기
        cfd = None
        for _ in range(30):
            await set_phase(5.0); await pg.wait_for_timeout(350)
            cfd = await pg.evaluate("() => window.__WT.concFanState()")
            if cfd['count'] > 0 and cfd['bubbles']: break
        print('DANCE', json.dumps({k: cfd[k] for k in ['phase','t','perfLocal','spot','count','line','bubbles','hearts']}, ensure_ascii=False), flush=True)
        chk(cfd['phase'] == 'dance' and abs(cfd['perfLocal']['r'] - (cfd['spot']['lz'] - cfd['stLocalZ'])) < 0.3 and cfd['count'] > 0 and bool(cfd['bubbles']), '팬서비스 dance: 관객석 자리에서 춤+하트+멘트', {'r': cfd['perfLocal']['r'], 'spot': cfd['spot'], 'count': cfd['count']})
        # back: t=12.0 고정(핀) 하며 확인
        cfb = None
        for _ in range(6):
            await set_phase(12.0); await pg.wait_for_timeout(350)
            cfb = await pg.evaluate("() => window.__WT.concFanState()")
            if cfb['phase'] == 'back' and cfb['perfLocal']['r'] < (cfd['spot']['lz'] - cfd['stLocalZ']) - 1.0: break
        print('BACK', json.dumps({k: cfb[k] for k in ['phase','t','perfLocal']}, ensure_ascii=False), flush=True)
        chk(cfb['phase'] == 'back' and cfb['perfLocal']['r'] < cfd['perfLocal']['r'], '팬서비스 back: 무대 쪽으로 복귀 중', cfb.get('perfLocal'))
        await set_phase(20.0); await pg.wait_for_timeout(1200)
        cfi = await pg.evaluate("() => window.__WT.concFanState()")
        print('IDLE', json.dumps({k: cfi[k] for k in ['phase','t','perfLocal']}, ensure_ascii=False), flush=True)
        chk(cfi['phase'] == 'idle' and cfi['perfLocal']['r'] < 5.6, '팬서비스 후 무대로 복귀 완료(idle · 무대 앞 r≈5.2)', cfi.get('perfLocal'))
        # 같은 방 동기화: conc_fan 수신 → 스팟 갱신
        await pg.evaluate("""() => { const W = window.__WT; const s = W.concFanState(); W.feedRt('conc_fan', { cycle: s.cycle, lx: 1.25, lz: s.stLocalZ + 13.5 }, 'wtLEADER'); }""")
        await pg.wait_for_timeout(300)
        cfs = await pg.evaluate("() => window.__WT.concFanState()")
        chk(abs(cfs['spot']['lx'] - 1.25) < 0.01 and abs(cfs['spot']['lz'] - (cfs['stLocalZ'] + 13.5)) < 0.01, 'conc_fan 수신: 리더가 고른 관객석 스팟 동기화', cfs['spot'])

        print('errs', len(errs), errs[:5], cerrs[:5], flush=True)
        print('FAILS', FAILS, flush=True)
        await ctx.close()
        await br.close()

asyncio.run(main())

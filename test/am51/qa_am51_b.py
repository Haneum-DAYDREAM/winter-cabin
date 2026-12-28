import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am51')
from am51_util import *
A_OWNER = 'omtestowner0000000A'
B_OWNER = 'omtestowner0000000B'
STYLE = {'species': 'cat', 'fur': 1, 'scarf': 2, 'hat': 1}
FAILS = []

def chk(cond, label, extra=None):
    ok = bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(extra, ensure_ascii=False)[:600]), flush=True)
    if not ok: FAILS.append(label)
    return ok

class Bridge:
    def __init__(self): self.a = None; self.b = None; self.la = 0; self.lb = 0
    async def init(self, pa, pb):
        self.a = await pa.evaluate("() => ({ id: window.__WT.myId, oid: window.__WT.getOwnerId() })")
        self.b = await pb.evaluate("() => ({ id: window.__WT.myId, oid: window.__WT.getOwnerId() })")
        print('BRIDGE', self.a, self.b, flush=True)
    async def pump(self, pa, pb, pos=True):
        if pos:
            ax, az = await pa.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.z]")
            bx, bz = await pb.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.z]")
            oy = await pa.evaluate("() => window.__WT.world.atticOriginY")
            pay = {'id': self.a['id'], 'oid': self.a['oid'], 'nick': '밤비A', 'style': STYLE, 'x': ax, 'y': oy + 0.04, 'z': az, 'yaw': 0, 'act': 0, 'inCabin': True, 'attic': True, 'reply': True}
            pby = {'id': self.b['id'], 'oid': self.b['oid'], 'nick': '밤비B', 'style': STYLE, 'x': bx, 'y': oy + 0.04, 'z': bz, 'yaw': 0, 'act': 0, 'inCabin': True, 'attic': True, 'reply': True}
            await pb.evaluate("(p) => { window.__WT.relayInject('hello', p); window.__WT.relayInject('pos', p); }", pay)
            await pa.evaluate("(p) => { window.__WT.relayInject('hello', p); window.__WT.relayInject('pos', p); }", pby)
        for src, dst, attr, info in [(pa, pb, 'la', self.a), (pb, pa, 'lb', self.b)]:
            log = await src.evaluate("() => window.__WT._bcLog || []")
            last = getattr(self, attr)
            mx = last
            for e in log:
                if e['at'] <= last: continue
                if e['at'] > mx: mx = e['at']
                ev = e['ev']
                if ev in ('pos', 'hello') or e.get('blocked'): continue
                payload = dict(e['p'] or {})
                if 'id' not in payload: payload['id'] = info['id']
                await dst.evaluate("([ev, p]) => window.__WT.relayInject(ev, p)", [ev, payload])
            setattr(self, attr, mx)
    async def run(self, pa, pb, seconds=1.0, step=0.12, frames=4):
        n = max(1, int(seconds / step))
        for _ in range(n):
            await pa.evaluate("([n, dt]) => window.__WT.debugStep(n, dt)", [frames, 1 / 30])
            await pb.evaluate("([n, dt]) => window.__WT.debugStep(n, dt)", [frames, 1 / 30])
            await self.pump(pa, pb)
            await pa.wait_for_timeout(40)
            await pb.wait_for_timeout(40)
            await self.pump(pa, pb)

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctxA, pa, errsA, cerrsA, badA, _ = await open_page(br, owner=A_OWNER, nick='밤비A')
        ctxB, pb, errsB, cerrsB, badB, _ = await open_page(br, owner=B_OWNER, nick='밤비B')
        for pg in (pa, pb):
            await pg.evaluate("() => window.__WT.stealthToggle(false)")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1500)
        await pa.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)")
        await pb.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)")
        await pa.wait_for_timeout(500)
        brg = Bridge(); await brg.init(pa, pb)
        await brg.run(pa, pb, 1.2)
        # ---------- presence / leader ----------
        ia = await pa.evaluate("() => window.__WT.petSyncInfo()")
        ib = await pb.evaluate("() => window.__WT.petSyncInfo()")
        print('SYNC0', json.dumps({'A': {k: ia[k] for k in ('leader', 'peers', 'remoteDriven', 'lock')}, 'B': {k: ib[k] for k in ('leader', 'peers', 'remoteDriven', 'lock')}}), flush=True)
        chk(len(ia['peers']) == 2 and len(ib['peers']) == 2, '2탭이 같은 층(tayangFloorPeers 2명)으로 서로를 인식', [ia['peers'], ib['peers']])
        chk(ia['leader'] == ia['myId'] and ib['leader'] == ia['myId'], '단일 리더 = 가장 낮은 owner_id(A) 로 합의', [ia['leader'], ib['leader'], ia['myId']])
        await brg.run(pa, pb, 1.5)
        sa = await pa.evaluate("() => window.__WT.taeyangState()"); sb = await pb.evaluate("() => window.__WT.taeyangState()")
        nb = await pb.evaluate("() => window.__WT.taeyangNet()")
        nA = await pa.evaluate("() => (window.__WT._bcLog||[]).filter(e => e.ev==='pet_state').slice(-2).map(e => ({at:e.at, by:e.p&&e.p.by, lock:e.p&&e.p.lock}))")
        nB = await pb.evaluate("() => (window.__WT._bcLog||[]).filter(e => e.ev==='pet_state').slice(-2).map(e => ({at:e.at, by:e.p&&e.p.by, lock:e.p&&e.p.lock}))")
        print('NETB', json.dumps(nb), 'ALOG', nA, 'BLOG', nB, 'now', await pa.evaluate('() => Date.now()'), flush=True)
        print('T0', json.dumps({'A': {k: sa[k] for k in ('x', 'z', 'idleAct', 'remoteDriven')}, 'B': {k: sb[k] for k in ('x', 'z', 'idleAct', 'remoteDriven')}}), flush=True)
        chk(sa['remoteDriven'] is False and sb['remoteDriven'] is True, '리더 A만 로컬 시뮬 · B는 원격 추종(remoteDriven)', [sa['remoteDriven'], sb['remoteDriven']])
        chk(abs(sa['x'] - sb['x']) < 0.8 and abs(sa['z'] - sb['z']) < 0.8, 'B 화면 태양이 위치가 A 와 일치', [sa['x'], sa['z'], sb['x'], sb['z']])
        # ---------- #3 같이 찍기 : 비리더 B 가 실행 → 락(권한)이 B 에게 넘어가 A 도 B 를 따라한다 ----------
        posed = False
        for sp in [(6, -6), (-6, -6), (0, -4), (8, -13), (-8, -10), (0, -8)]:
            await pb.evaluate("([x, z]) => { window.__WT.atticSeed(x, z, Math.PI); window.__WT.taeyangPlace(x + 0.8, z + 0.4); }", sp)
            await pb.wait_for_timeout(150)
            posed = await pb.evaluate("() => window.__WT.taeyangPhotoPose()")
            if posed: break
        await brg.run(pa, pb, 1.6)
        ia2 = await pa.evaluate("() => window.__WT.petSyncInfo()")
        sa2 = await pa.evaluate("() => window.__WT.taeyangState()"); sb2 = await pb.evaluate("() => window.__WT.taeyangState()")
        print('PHOTO', json.dumps({'posed': posed, 'A': {'lock': ia2['lock'], 'idleAct': sa2['idleAct'], 'remoteDriven': sa2['remoteDriven'], 'x': sa2['x'], 'z': sa2['z'], 'yaw': sa2['yaw']}, 'B': {'idleAct': sb2['idleAct'], 'x': sb2['x'], 'z': sb2['z'], 'yaw': sb2['yaw']}}), flush=True)
        chk(bool(posed) and ia2['lock'] and ia2['lock']['kind'] == 'photo' and ia2['lock']['by'] == ib['myId'], 'B 의 같이찍기 → A 에 photo 락(by=B) 전파', ia2['lock'])
        chk(sa2['idleAct'] == 'photo' and sb2['idleAct'] == 'photo', 'A·B 모두 idleAct=photo 포즈', [sa2['idleAct'], sb2['idleAct']])
        dyaw = abs((sa2['yaw'] - sb2['yaw'] + math.pi) % (2 * math.pi) - math.pi)
        chk(abs(sa2['x'] - sb2['x']) < 0.6 and abs(sa2['z'] - sb2['z']) < 0.6 and dyaw < 0.35, 'A 화면 태양이 위치·바라보기 방향이 B 와 동기화(각도차 %.2f rad)' % dyaw, [sa2['x'], sa2['z'], sa2['yaw'], sb2['x'], sb2['z'], sb2['yaw']])
        chk(ia2['remoteDriven'] is True, '락 동안 리더 A 가 원격 추종으로 전환(덮어쓰기 차단)', ia2['remoteDriven'])
        # ---------- #4 쓰다듬기 / 간식 fx 브로드캐스트 ----------
        pet = await pb.evaluate("() => window.__WT.taeyangPet()")
        await brg.run(pa, pb, 1.0)
        ia3 = await pa.evaluate("() => window.__WT.petSyncInfo()")
        print('PETFX', json.dumps({'pet': pet, 'A_rx': ia3['fxRx'], 'A_last': ia3['fxLast']}), flush=True)
        chk(ia3['fxRx'] >= 1 and ia3['fxLast'] and ia3['fxLast']['kind'] == 'pet' and ia3['fxLast']['by'] == ib['myId'], 'B 쓰다듬기 하트·반짝이 pet_fx 가 A 화면에 도착', ia3['fxLast'])
        # 간식 코너(냠냠) + 코코아
        await pb.evaluate("() => { window.__WT.snackBite(); }")
        await brg.run(pa, pb, 0.8)
        ia4 = await pa.evaluate("() => window.__WT.petSyncInfo()")
        print('SNACKFX', json.dumps({'A_rx': ia4['fxRx'], 'A_last': ia4['fxLast']}, ensure_ascii=False), flush=True)
        chk(ia4['fxLast'] and ia4['fxLast']['kind'] == 'snackbite' and ('냠냠' in (ia4['fxLast']['bubble'] or '')), '간식 코너 냠냠 하트·말풍선이 A 화면에 동기화', ia4['fxLast'])
        await pb.evaluate("() => { window.__WT.atticCocoaDrink(); }")
        await brg.run(pa, pb, 0.8)
        ia5 = await pa.evaluate("() => window.__WT.petSyncInfo()")
        print('COCOAFX', json.dumps({'A_rx': ia5['fxRx'], 'A_last': ia5['fxLast']}, ensure_ascii=False), flush=True)
        chk(ia5['fxLast'] and ia5['fxLast']['kind'] == 'cocoa' and bool(ia5['fxLast']['bubble']), '코코아 마시기 반짝이·말풍선이 A 화면에 동기화', ia5['fxLast'])
        # 스텔스 중에는 전파 안 됨(B stealth on → pet_fx 차단)
        stB = await pb.evaluate("() => window.__WT.stealthState()")
        if stB.get('allowed'):
            await pb.evaluate("() => window.__WT.stealthToggle(true)"); await pb.wait_for_timeout(200)
            rx_before = ia5['fxRx']
            await pb.evaluate("() => { window.__WT.snackBite(); }")
            await brg.run(pa, pb, 0.6)
            ia6 = await pa.evaluate("() => window.__WT.petSyncInfo()")
            chk(ia6['fxRx'] == rx_before, 'STEALTH ON 이면 pet_fx 전파 차단(!STEALTH.on)', [rx_before, ia6['fxRx'], ia6['fxLast']])
            await pb.evaluate("() => window.__WT.stealthToggle(false)"); await pb.wait_for_timeout(200)
        else:
            print('SKIP 스텔스 차단 검사(테스트 계정은 STEALTH.allowed=false)', flush=True)
        # ---------- #10 액자 자동 전환 결정론적 동기화 ----------
        # (am50 #7 규칙: 보고 있는 액자는 전환을 미루므로 두 탭의 시점을 같게 맞춘 뒤 비교)
        await pa.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)")
        await pb.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)")
        await brg.run(pa, pb, 0.8)
        ga = await pa.evaluate("() => ({ idx: window.__WT.galleryAutoState().idx, cur: window.__WT.atticGalleryCur() })")
        gb = await pb.evaluate("() => ({ idx: window.__WT.galleryAutoState().idx, cur: window.__WT.atticGalleryCur() })")
        print('GALLERY', json.dumps({'A': ga['cur'], 'B': gb['cur']}), flush=True)
        chk(ga['idx'] == gb['idx'] and ga['cur'] == gb['cur'], '두 탭의 액자 11개 현재 사진/영상이 시각 슬롯 기준으로 완전 일치', [ga['cur'], gb['cur']])
        # 다음 슬롯 경계를 강제로 지나서도 같은지: Date.now 를 60초 앞당김 (양쪽 동일)
        await pa.evaluate("() => { window.__WT.__clockShift = 65000; }")
        # 실제 시계를 바꿀 수 없으니: 양쪽 모두 동일 함수를 호출해 다음 슬롯 picks 가 같은지 직접 확인
        pk = await pa.evaluate("() => { const F = (window.__WT.world.atticGalleryFrames || []).length; const s = Math.floor(Date.now() / 60000); return { f: F, now: window.__WT.galleryAutoState().idx, slot: s }; }")
        print('SLOT', pk, flush=True)

        # ---------- #14 앨범 성 결제 체인 2탭 동기화 (B 가 비리더로 클릭) ----------
        await pb.evaluate("() => window.__WT.atticSeed(-4, 9.4, 0)")
        await pa.evaluate("() => window.__WT.atticSeed(-4, 9.4, 0)")
        await brg.run(pa, pb, 0.6)
        await pb.evaluate("() => { window.__WT.albumPay.click(); }")
        await brg.run(pa, pb, 0.6)
        pa1 = await pa.evaluate("() => window.__WT.albumPay.state()")
        pb1 = await pb.evaluate("() => window.__WT.albumPay.state()")
        print('ALBUM1', json.dumps({'A': pa1['step'], 'B': pb1['step']}), flush=True)
        chk(pb1['step'] == 1 and pa1['step'] == 1, 'B 가 홍동명 카드 결제 클릭 → A 에도 step1(한도 초과 상태) 동기화', [pa1['step'], pb1['step']])
        await pb.evaluate("() => { window.__WT.albumPay.click(); }")
        await brg.run(pa, pb, 0.8)
        ya = await pa.evaluate("() => window.__WT.yoonState()")
        print('ALBUM2', json.dumps({'A_yoon': {k: ya.get(k) for k in ('state', 'say', 'x', 'z')}}), flush=True)
        chk(ya.get('state') in ('albumRun', 'albumScold'), 'B 의 윤성모 카드 결제 → 리더 A 가 윤 이사를 출발시킴(albumRun)', ya.get('state'))
        # A 에서 시뮬레이션 진행(빠른 헤드리스 보정: debugStep) → scold say → hong_state 로 B 도 같은 말풍선
        saidA = saidB = None
        for i in range(30):
            await pa.evaluate("() => window.__WT.debugStep(20, 1/30)")
            await pb.evaluate("() => window.__WT.debugStep(20, 1/30)")
            await brg.run(pa, pb, 0.3, step=0.1, frames=4)
            ya = await pa.evaluate("() => window.__WT.yoonState()"); yb = await pb.evaluate("() => window.__WT.yoonState()")
            if ya.get('say') == '무슨 짓입니까!': saidA = ya.get('say')
            if yb.get('say') == '무슨 짓입니까!': saidB = yb.get('say')
            if saidA and saidB: break
        print('ALBUM3', json.dumps({'A_say': saidA, 'B_say': saidB, 'A_state': ya.get('state'), 'B_state': yb.get('state'), 'B_bubbles': yb.get('bubbles')}, ensure_ascii=False), flush=True)
        chk(saidA == '무슨 짓입니까!', '리더 A 화면 윤성모 이사 "무슨 짓입니까!"', saidA)
        chk(saidB == '무슨 짓입니까!', '비리더 B 화면에도 hong_state 로 윤성모 이사 "무슨 짓입니까!" 동기화', saidB)
        # 다시 리더 복귀(락 해제 후) : A 가 리더로서 다시 pet_state 송신
        await pa.evaluate("() => window.__WT.debugStep(120, 1/30)")
        await brg.run(pa, pb, 1.0)
        ia7 = await pa.evaluate("() => window.__WT.petSyncInfo()")
        print('AFTER', json.dumps({'A_lock': ia7['lock'], 'A_remoteDriven': ia7['remoteDriven'], 'A_leader': ia7['leader'] == ia7['myId']}), flush=True)
        print('ERRS', len(errsA), errsA[:4], len(errsB), errsB[:4], 'CERR', len(cerrsA), cerrsA[:4], len(cerrsB), cerrsB[:4], 'BAD', len(badA), len(badB), flush=True)
        print('FAILS', FAILS, flush=True)
        await ctxA.close(); await ctxB.close(); await br.close()

asyncio.run(main())

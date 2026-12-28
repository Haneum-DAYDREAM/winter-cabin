import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am52')
from am52_util import *
A_OWNER = 'omtestowner0000000A'
B_OWNER = 'omtestowner0000000B'
STYLE = {'species': 'cat', 'fur': 1, 'scarf': 2, 'hat': 1}
FAILS = []

def chk(cond, label, extra=None):
    ok = bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(extra, ensure_ascii=False)[:700]), flush=True)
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
    async def run(self, pa, pb, seconds=1.0, step=0.12, frames=4, pos=True):
        n = max(1, int(seconds / step))
        for _ in range(n):
            await pa.evaluate("([n, dt]) => window.__WT.debugStep(n, dt)", [frames, 1 / 30])
            await pb.evaluate("([n, dt]) => window.__WT.debugStep(n, dt)", [frames, 1 / 30])
            await self.pump(pa, pb, pos)
            await pa.wait_for_timeout(40); await pb.wait_for_timeout(40)
            await self.pump(pa, pb, pos)

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctxA, pa, errsA, cerrsA, badA, _ = await open_page(br, owner=A_OWNER, nick='밤비A')
        ctxB, pb, errsB, cerrsB, badB, _ = await open_page(br, owner=B_OWNER, nick='밤비B')
        for pg in (pa, pb):
            await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(150)
            await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(600)
            await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1400)
            await pg.evaluate("() => window.__WT.atticSeed(5.5, 15.4, 0)")
        await pa.wait_for_timeout(400)
        brg = Bridge(); await brg.init(pa, pb)
        await brg.run(pa, pb, 1.0)
        ia = await pa.evaluate("() => window.__WT.petSyncInfo()"); ib = await pb.evaluate("() => window.__WT.petSyncInfo()")
        chk(ia['leader'] == ia['myId'] and ib['leader'] == ia['myId'] and len(ia['peers']) == 2, '2탭 같은 층 · 리더=A', [ia.get('leader'), ib.get('leader'), len(ia.get('peers') or [])])
        # B(비리더)가 홍동명 카드 클릭
        await pb.evaluate("() => { window.__WT.albumPay.click(); }")
        await brg.run(pa, pb, 0.5)
        sa = await pa.evaluate("() => window.__WT.albumPay.state()"); sb = await pb.evaluate("() => window.__WT.albumPay.state()")
        print('S1', json.dumps({'A': {'step': sa['step'], 'bub': sa['bubbles']}, 'B': {'step': sb['step'], 'bub': sb['bubbles']}}, ensure_ascii=False), flush=True)
        chk(sa['step'] == 1 and sb['step'] == 1, 'B 홍동명 카드 클릭 → A·B 모두 step1 동기화', [sa['step'], sb['step']])
        chk(sa['toasts'][0] is None or not (sa['toasts'][0]['show'] and '한도 초과' in sa['toasts'][0]['el']), 'A 화면 토스트에 한도초과 중복 없음', sa['toasts'])
        # B 가 윤성모 카드 클릭 → A(리더)가 윤 이사 출발
        await pb.evaluate("() => { window.__WT.albumPay.click(); }")
        await brg.run(pa, pb, 0.8)
        ya = await pa.evaluate("() => window.__WT.albumPay.state().yoonState")
        print('S2_yoonA', ya, flush=True)
        chk(ya in ('albumRun', 'albumScold'), 'B 윤성모 카드 결제 → 리더 A 가 윤 이사 출발', ya)
        # 시뮬레이션 진행: 둘 다 같은 말풍선 → 리셋 broadcast → 두 탭 모두 step 0
        saidA = saidB = None; resetBoth = None
        for i in range(60):
            await pa.evaluate("() => window.__WT.debugStep(10, 1/30)")
            await pb.evaluate("() => window.__WT.debugStep(10, 1/30)")
            await brg.run(pa, pb, 0.25, step=0.1, frames=2)
            sa = await pa.evaluate("() => window.__WT.albumPay.state()"); sb = await pb.evaluate("() => window.__WT.albumPay.state()")
            if sa['yoonSay'] == '무슨 짓입니까!': saidA = saidA or sa['yoonSay']
            if sb['yoonSay'] == '무슨 짓입니까!': saidB = saidB or sb['yoonSay']
            if saidA and sa['step'] == 0:
                resetBoth = (sa['step'], sb['step'])
                break
        print('SYNC3', json.dumps({'saidA': saidA, 'saidB': saidB, 'stepA': sa['step'], 'stepB': sb['step'], 'resetsA': sa['resets'], 'resetsB': sb['resets']}, ensure_ascii=False), flush=True)
        chk(saidA == '무슨 짓입니까!' and saidB == '무슨 짓입니까!', '양쪽 다 윤 이사 "무슨 짓입니까!" 동기화', [saidA, saidB])
        chk(sa['step'] == 0 and sb['step'] == 0, '말풍선 끝 → 리더 A 리셋 방송으로 A·B 모두 step 0 (홍동명 카드)', [sa['step'], sb['step']])
        lbls = await asyncio.gather(pa.evaluate("() => document.querySelector('#ctx-album .lbl').textContent"), pb.evaluate("() => document.querySelector('#ctx-album .lbl').textContent"))
        chk(lbls[0] == '홍동명 카드로 결제하기' and lbls[1] == '홍동명 카드로 결제하기', '두 탭 버튼 라벨 모두 [홍동명 카드로 결제하기] 로 리셋', lbls)
        # B 가 다시 클릭 → step1 (홍동명) 부터
        await pb.evaluate("() => { window.__WT.albumPay.click(); }")
        await brg.run(pa, pb, 0.4)
        sb2 = await pb.evaluate("() => window.__WT.albumPay.state()")
        chk(sb2['step'] == 1 and any(b['who'] == 'deer' and b['text'] == '삐빅- 한도 초과입니다.' for b in sb2['bubbles']), '리셋 뒤 B 재클릭 → 홍동명 카드부터 재시작', sb2['bubbles'])
        print('ERRS', len(errsA), errsA[:3], len(errsB), errsB[:3], 'CERR', len(cerrsA), cerrsA[:4], len(cerrsB), cerrsB[:4], 'BAD', len(badA), len(badB), flush=True)
        print('FAILS', FAILS, flush=True)
        await ctxA.close(); await ctxB.close(); await br.close()

asyncio.run(main())

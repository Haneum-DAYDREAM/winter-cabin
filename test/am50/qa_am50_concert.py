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
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1200)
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
        await ctx.close(); await br.close()

asyncio.run(main())

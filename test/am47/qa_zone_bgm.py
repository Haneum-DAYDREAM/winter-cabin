import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am47'

async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width': 640, 'height': 420}, False)
        await H.to_cabin(pg, 400); await H.to_attic(pg, 1500)
        # --- 모니터 구역 진입 트리거 ---
        await pg.evaluate("() => window.__WT.atticSeed(8, 8.0, -1.57)")
        await pg.wait_for_timeout(1200)
        t0 = await pg.evaluate("() => { const s = window.__WT.officeInspectState(); return { trig: s.triggers, insp: s.inspectCount }; }")
        await pg.evaluate("() => window.__WT.atticSeed(17.3, 8.0, -1.57)")
        got = None
        for i in range(70):
            await pg.wait_for_timeout(500)
            st = await pg.evaluate("() => { const s = window.__WT.officeInspectState(); return { trig: s.triggers, insp: s.inspectCount, last: s.lastTrigger, state: s.state }; }")
            if st['trig'] > t0['trig']:
                got = (i, st); break
        print('RES inspect', json.dumps({'before': t0, 'hit': got}), flush=True)
        # 쿨다운 후 재진입 테스트는 생략(시간) — 상태만 찍음
        # --- BGM: 캐롤 강제 정지 → 아무 터치 1회 → 복구? ---
        await pg.wait_for_timeout(1500)
        before = await pg.evaluate("() => window.__WT.atticCarolState()")
        await pg.evaluate("() => { window.__WT.audioQaHold(true); }")
        await pg.wait_for_timeout(400)
        held = await pg.evaluate("() => window.__WT.atticCarolState()")
        await pg.evaluate("() => { window.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true })); }")
        await pg.wait_for_timeout(1500)
        after = await pg.evaluate("() => window.__WT.atticCarolState()")
        print('RES bgm', json.dumps({'before': before, 'held': held, 'after': after}), flush=True)
        print('ERRS', errs[:3], cerrs[:3])
        await br.close()
asyncio.run(main())

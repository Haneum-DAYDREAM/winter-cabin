import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'
async def poll(pg, js, cond, timeout=40, step=0.3):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js)
        if cond(last): return last
        await pg.wait_for_timeout(int(step*1000))
    return last
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':480,'height':360}, False)
        await H.to_cabin(pg, 600); await H.to_attic(pg, 1200)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.world.atticFridge && (window.__WT.world.atticFridge.target = 0); }")
        # ---------- sneak eat ----------
        await pg.evaluate("() => window.__WT.atticSeed(-23.2, 13.9, 1.57)")
        sh = await poll(pg, "() => document.getElementById('ctx-icecream').classList.contains('show')", lambda v: v is True, 15, 0.3)
        print('ctx-icecream shown', sh)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        await pg.wait_for_timeout(500)
        print('SNEAK noticed', await pg.evaluate("() => window.__WT.iceStealState()"))
        say1 = await poll(pg, "() => window.__WT.rpsState().yoonSay", lambda v: v is not None, 15, 0.3)
        print('SNEAK yoonSay', say1)
        await pg.evaluate("() => window.__WT.coneEatStop()")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.99; window.__WT.iceSteal(); Math.random = R; }")
        await pg.wait_for_timeout(500)
        print('SNEAK not noticed', await pg.evaluate("() => window.__WT.iceStealState()"))
        await pg.wait_for_timeout(2500)
        print('SNEAK yoonSay after quiet', await pg.evaluate("() => window.__WT.rpsState().yoonSay"))
        await pg.evaluate("() => window.__WT.coneEatStop()")
        await pg.wait_for_timeout(400)

        # ---------- taeyang chat commands ----------
        ts0 = await pg.evaluate("() => window.__WT.taeyangState()")
        print('TAE0', {k: ts0.get(k) for k in ('mode','idleAct','sleeping','x','z','yaw','bubbles')})
        # 줄 수 있는 자리로 시드? 태양이는 쉼터에 있음. 플레이어를 쉼터 중앙으로
        await pg.evaluate("(x) => window.__WT.atticSeed(x, -6, 0)", ts0.get('x', 0) + 1.0)
        await pg.wait_for_timeout(500)
        await pg.fill('#chat-input', '앉아')
        await pg.press('#chat-input', 'Enter')
        await pg.wait_for_timeout(700)
        print('SIT', await pg.evaluate("() => window.__WT.taeyangCmdState()"), await pg.evaluate("() => window.__WT.taeyangState().bubbles"))
        await pg.wait_for_timeout(1500)
        print('SIT+', await pg.evaluate("() => window.__WT.taeyangCmdState()"))
        await pg.wait_for_timeout(1200)
        await pg.fill('#chat-input', '태양아 돌아!')
        await pg.press('#chat-input', 'Enter')
        await pg.wait_for_timeout(500)
        print('SPIN', await pg.evaluate("() => window.__WT.taeyangCmdState()"), await pg.evaluate("() => window.__WT.taeyangState().bubbles"))
        for i in range(6):
            await pg.wait_for_timeout(350)
            print('SPIN+', i, await pg.evaluate("() => { const s = window.__WT.taeyangCmdState(); return { kind: s.chatKind, t: s.chatT, rot: s.rootRotY, yaw: s.yaw, rigY: s.rigY }; }"))
        print('TAE end', await pg.evaluate("() => window.__WT.taeyangCmdState()"))

        # bubble height check
        await pg.wait_for_timeout(1200)
        await pg.fill('#chat-input', '태양아 사랑해')
        await pg.press('#chat-input', 'Enter')
        await pg.wait_for_timeout(700)
        print('LOVE bubble', await pg.evaluate("() => window.__WT.taeyangCmdState()"), await pg.evaluate("() => window.__WT.taeyangState().bubbles"))
        print('errs', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())

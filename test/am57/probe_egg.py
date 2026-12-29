import sys, asyncio, json, math, os
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'shots/'
os.makedirs(SH, exist_ok=True)

async def main():
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1100, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    await pg.evaluate("""() => { const W=window.__WT; W.player.pos.set(-36.0, 220.04, 15.8); W.player.yaw = -1.5; W.player.targetYaw = -1.5;
       W.player.baseY = 220.04; W.view.yaw = 1.57; W.view.pitch = 0.25; W.view.dist = 7.5; }""")
    await pg.wait_for_timeout(600)
    # make sure NPC static-ish: force hong idle
    await pg.evaluate("() => { const W=window.__WT; }")
    r = await pg.evaluate("() => window.__WT.jjimEgg('ceo')")
    print('tap ->', r)
    import time
    t0 = time.time()
    for i in range(18):
        st = await pg.evaluate("() => { const s = window.__WT.jjimEggState(); return { active: s.active, phase: s.phase, t: s.t, target: s.target, cracked: s.cracked, player: s.player, hong: s.hong, yoon: s.yoon, my: s.myBubbles, fx: s.fx, eggVis: s.eggVisible }; }")
        print(round(time.time()-t0,2), json.dumps(st, ensure_ascii=False))
        if i == 3:
            await pg.screenshot(path=SH + 'egg_dash.png')
        if i == 6:
            await pg.screenshot(path=SH + 'egg_crack.png')
        await pg.wait_for_timeout(220)
    # after finish, test sikhye toggle
    r2 = await pg.evaluate("() => window.__WT.jjimEgg()")
    await pg.wait_for_timeout(400)
    print('second tap ->', r2, await pg.evaluate("() => ({ st: window.__WT.jjimState().eatMode, active: window.__WT.jjimEggState().active, my: window.__WT.jjimEggState().myBubbles })"))
    print('errs', errs[:5], cerrs[:5])
    await br.close(); await p.stop()

asyncio.run(main())

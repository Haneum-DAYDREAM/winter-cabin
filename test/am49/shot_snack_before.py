import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am49')
from am49_util import *

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner='omxdw1bhwqkcvsr26')
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const W = window.__WT; W.view.yaw = Math.PI; W.view.pitch = 0.22; W.view.dist = 5.0; W.atticSeed(14.85, -21.5, 0); }")
        await pg.wait_for_timeout(1500)
        # custom canvas shots (bypasses UI)
        await canvas_shot(pg, TMP + 'snack_before_front.png', {'tx':14.85,'ty':221.0,'tz':-24.9,'yaw':0.0,'pitch':0.30,'dist':4.2,'hideDeer':True}, fov=52)
        await canvas_shot(pg, TMP + 'snack_before_side.png', {'tx':14.85,'ty':221.0,'tz':-24.9,'yaw':-0.9,'pitch':0.4,'dist':4.2,'hideDeer':True}, fov=52)
        await canvas_shot(pg, TMP + 'snack_before_top.png', {'tx':14.9,'ty':220.6,'tz':-24.9,'yaw':0.0,'pitch':1.05,'dist':4.2,'hideDeer':True}, fov=52)
        await canvas_shot(pg, TMP + 'snack_wide.png', {'tx':14.5,'ty':221.6,'tz':-24.2,'yaw':0.0,'pitch':0.42,'dist':7.5,'hideDeer':True}, fov=52)
        hcat([TMP+'snack_before_front.png', TMP+'snack_before_side.png'], TMP+'snack_before_2.png')
        hcat([TMP+'snack_before_top.png', TMP+'snack_wide.png'], TMP+'snack_before_3.png')
        print('errs', len(errs), errs[:3], cerrs[:3])
        await br.close()
asyncio.run(main())

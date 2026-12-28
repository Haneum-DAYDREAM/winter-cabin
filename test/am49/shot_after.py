import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am49')
from am49_util import *

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner='omxdw1bhwqkcvsr26')
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2000)
        await pg.evaluate("() => { const W = window.__WT; W.view.yaw = Math.PI; W.view.pitch = 0.22; W.view.dist = 5.0; W.atticSeed(14.85, -21.5, 0); }")
        await pg.wait_for_timeout(1500)
        await canvas_shot(pg, TMP + 'snack_after_front.png', {'tx':14.85,'ty':221.1,'tz':-24.88,'yaw':0.0,'pitch':0.32,'dist':3.6,'hideDeer':True}, fov=52)
        await canvas_shot(pg, TMP + 'snack_after_side.png', {'tx':14.85,'ty':221.1,'tz':-24.88,'yaw':-0.9,'pitch':0.42,'dist':3.6,'hideDeer':True}, fov=52)
        await canvas_shot(pg, TMP + 'snack_after_top.png', {'tx':14.85,'ty':220.7,'tz':-24.88,'yaw':0.0,'pitch':1.0,'dist':3.6,'hideDeer':True}, fov=52)
        await canvas_shot(pg, TMP + 'snack_after_wide.png', {'tx':14.3,'ty':221.6,'tz':-24.0,'yaw':0.0,'pitch':0.42,'dist':7.5,'hideDeer':True}, fov=52)
        hcat([TMP+'snack_after_front.png', TMP+'snack_after_side.png'], TMP+'snack_after_2.png')
        hcat([TMP+'snack_after_top.png', TMP+'snack_after_wide.png'], TMP+'snack_after_3.png')
        # desk area views
        await canvas_shot(pg, TMP + 'desk_after_east.png', {'tx':14.5,'ty':221.2,'tz':6.0,'yaw':1.5708,'pitch':0.32,'dist':9.5,'hideDeer':True}, fov=52)
        await canvas_shot(pg, TMP + 'desk_after_west.png', {'tx':14.5,'ty':221.2,'tz':6.0,'yaw':-1.5708,'pitch':0.32,'dist':9.5,'hideDeer':True}, fov=52)
        await canvas_shot(pg, TMP + 'desk_after_top.png', {'tx':14.5,'ty':220.8,'tz':6.0,'yaw':0.0,'pitch':1.05,'dist':9.0,'hideDeer':True}, fov=52)
        await canvas_shot(pg, TMP + 'desk_after_south.png', {'tx':14.5,'ty':221.4,'tz':5.5,'yaw':0.0,'pitch':0.4,'dist':11.0,'hideDeer':True}, fov=52)
        hcat([TMP+'desk_after_east.png', TMP+'desk_after_west.png'], TMP+'desk_after_2.png')
        hcat([TMP+'desk_after_top.png', TMP+'desk_after_south.png'], TMP+'desk_after_3.png')
        print('errs', len(errs), errs[:3], cerrs[:3])
        await br.close()
asyncio.run(main())

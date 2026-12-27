import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
from shot_util import canvas_shot
H.VER = '20261228am46'
TMP = '/workspace/work/haneum-winter-cabin-git/test/am46/'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':640,'height':400}, False)
        await H.to_cabin(pg, 400); await H.to_attic(pg, 1200)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.world.atticFridge && (window.__WT.world.atticFridge.target = 0); }")
        kinfo = await pg.evaluate("() => window.__WT.world.atticKaraoke.pos")
        await pg.evaluate("(p) => window.__WT.atticSeed(p[0] + 1.6, p[1] + 1.2, 1.9)", [kinfo['x'], kinfo['z']])
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__WT.karaokeSingToggle()")
        await pg.wait_for_timeout(2200)
        print('KARA', await pg.evaluate("() => window.__WT.karaokeSingState()"))
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z, window.__WT.player.yaw]")
        await canvas_shot(pg, TMP+'kara_front.png', {'tx':pp[0],'ty':pp[1]+1.15,'tz':pp[2],'yaw':pp[3]+0.45,'pitch':0.05,'dist':3.0,'hideDeer':False}, fov=46)
        print('errs', errs[:5], cerrs[:5])
        await br.close()
asyncio.run(main())

import sys, asyncio, json, time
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
        kinfo = await pg.evaluate("() => ({ k: window.__WT.world.atticKaraoke.pos, tv: window.__WT.world.atticKaraokeTv.pos })")
        kx, kz = kinfo['k']['x'], kinfo['k']['z']
        await pg.evaluate("(p) => window.__WT.atticSeed(p[0] + 1.4, p[1] + 1.4, -2.4)", [kx, kz])
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__WT.karaokeSingToggle()")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=TMP+'kara_ui2.png')
        print('shot doc ok')
        # pause video to avoid slow toDataURL? try canvas with timeout
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z, window.__WT.player.yaw]")
        try:
            await asyncio.wait_for(canvas_shot(pg, TMP+'kara_sing.png', {'tx':pp[0],'ty':pp[1]+1.15,'tz':pp[2],'yaw':pp[3]+Math.PI+0.6,'pitch':0.06,'dist':3.2,'hideDeer':False}, fov=46), timeout=45)
            print('canvas ok')
        except Exception as e:
            print('canvas FAIL', repr(e)[:120])
        try:
            await asyncio.wait_for(pg.evaluate("() => window.__WT.karaokeSingToggle()"), timeout=20)
        except Exception as e:
            print('toggle off FAIL', repr(e)[:100])
        print('errs', errs[:5], cerrs[:5])
        await br.close()
asyncio.run(main())

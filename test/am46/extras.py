import sys, asyncio, json, time, math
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
        # --- karaoke sing ---
        kinfo = await pg.evaluate("() => ({ k: window.__WT.world.atticKaraoke.pos, tv: window.__WT.world.atticKaraokeTv.pos })")
        kx, kz = kinfo['k']['x'], kinfo['k']['z']
        await pg.evaluate("(p) => window.__WT.atticSeed(p[0] + 1.4, p[1] + 1.4, -2.4)", [kx, kz])
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__WT.karaokeSingToggle()")
        await pg.wait_for_timeout(2500)
        st = await pg.evaluate("() => window.__WT.karaokeSingState()")
        print('KARA', json.dumps(st))
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z, window.__WT.player.yaw]")
        await canvas_shot(pg, TMP+'kara_sing.png', {'tx':pp[0],'ty':pp[1]+1.15,'tz':pp[2],'yaw':pp[3]+math.pi+0.6,'pitch':0.06,'dist':3.4,'hideDeer':False}, fov=46)
        await canvas_shot(pg, TMP+'kara_tv.png', {'tx':kinfo['tv']['x'],'ty':kinfo['tv']['y']+0.3,'tz':kinfo['tv']['z'],'yaw':-2.35,'pitch':0.02,'dist':5.2,'hideDeer':True}, fov=58)
        print('KARA off', await pg.evaluate("() => { window.__WT.karaokeSingToggle(); return window.__WT.karaokeSingState(); }"))
        # --- taeyang sit ---
        ts = await pg.evaluate("() => window.__WT.taeyangState()")
        print('TAE', {k: ts.get(k) for k in ('x','z','yaw','mode','idleAct','sleeping','floor')})
        await pg.evaluate("(x) => window.__WT.atticSeed(x, -6, 0)", ts.get('x', 0) + 1.2)
        await pg.wait_for_timeout(500)
        await pg.fill('#chat-input', '태양아 앉아')
        await pg.press('#chat-input', 'Enter')
        await pg.wait_for_timeout(6000)
        print('SIT', await pg.evaluate("() => window.__WT.taeyangCmdState()"))
        ts2 = await pg.evaluate("() => window.__WT.taeyangState()")
        pp2 = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z]")
        tyx, tyz = ts2.get('x'), ts2.get('z')
        yaw = math.atan2(pp2[0] - tyx, pp2[2] - tyz)
        await canvas_shot(pg, TMP+'tae_sit.png', {'tx':tyx,'ty':220.9,'tz':tyz,'yaw':yaw,'pitch':0.14,'dist':2.9,'hideDeer':True}, fov=46)
        print('errs', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())

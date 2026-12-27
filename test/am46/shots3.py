import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
from shot_util import canvas_shot
H.VER = '20261228am46'
TMP = '/workspace/work/haneum-winter-cabin-git/test/am46/'
async def poll(pg, js, cond, timeout=25, step=0.3):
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
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        await H.to_cabin(pg, 500); await H.to_attic(pg, 1500)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.world.atticFridge && (window.__WT.world.atticFridge.target = 0); }")
        # --- snowball UI: shelter vs office (DOM shots) ---
        await pg.evaluate("() => window.__WT.atticSeed(0, -6, 0)")
        await poll(pg, "() => window.__WT.snowballZone().btnHidden", lambda v: v is True, 20)
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=TMP+'e_shelter.png')
        await pg.evaluate("() => window.__WT.atticSeed(4, 8.5, 0)")
        await poll(pg, "() => window.__WT.snowballZone().btnHidden", lambda v: v is False, 20)
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=TMP+'e_office.png')
        print('snow shots ok')
        # --- karaoke sing ---
        kinfo = await pg.evaluate("() => ({ k: window.__WT.world.atticKaraoke ? window.__WT.world.atticKaraoke.pos : null, tv: window.__WT.world.atticKaraokeTv ? window.__WT.world.atticKaraokeTv.pos : null })")
        print('karaoke pos', kinfo)
        kx = kinfo['k']['x']; kz = kinfo['k']['z']
        await pg.evaluate("(p) => window.__WT.atticSeed(p[0] + 1.6, p[1] + 1.6, -2.4)", [kx, kz])
        await pg.wait_for_timeout(800)
        print('ctx karaoke shown', await pg.evaluate("() => document.getElementById('ctx-karaoke').classList.contains('show')"))
        await pg.evaluate("() => document.getElementById('ctx-karaoke').click()")
        await pg.wait_for_timeout(1200)
        print('KARA state', await pg.evaluate("() => window.__WT.karaokeSingState()"))
        await pg.wait_for_timeout(1800)
        print('KARA state2', await pg.evaluate("() => window.__WT.karaokeSingState()"))
        await pg.screenshot(path=TMP+'g_kara_ui.png')
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z, window.__WT.player.yaw]")
        await canvas_shot(pg, TMP+'g_kara_shot.png', {'tx':pp[0],'ty':pp[1]+1.1,'tz':pp[2],'yaw':pp[3]+Math.PI+0.5,'pitch':0.1,'dist':4.2,'hideDeer':False}, fov=52)
        # karaoke TV in background view
        await canvas_shot(pg, TMP+'g_kara_tv.png', {'tx':kinfo['tv']['x'],'ty':kinfo['tv']['y']+0.6,'tz':kinfo['tv']['z'],'yaw':-2.2,'pitch':0.05,'dist':5.0,'hideDeer':True}, fov=55)
        await pg.evaluate("() => document.getElementById('ctx-karaoke').click()")
        await pg.wait_for_timeout(600)
        print('KARA off', await pg.evaluate("() => window.__WT.karaokeSingState()"))
        print('errs', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())

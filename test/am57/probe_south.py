import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *
OWNER = 'omxdw1bhwqkcvsr26'

async def main():
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, _, _ = await open_page(br, vp={'width': 800, 'height': 500}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-28.2, 14.6, 0); W.view.yaw = 0; W.view.pitch=0.3; }")
    await pg.wait_for_timeout(300)
    await pg.keyboard.down('w'); await pg.wait_for_timeout(4000); await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    print('after C', await pg.evaluate("() => { const W=window.__WT; return { x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2) }; }"))
    await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-29.0, 17.0, 0); W.view.yaw = Math.PI; W.view.pitch=0.3; }")
    await pg.wait_for_timeout(300)
    print('init', await pg.evaluate("() => { const W=window.__WT; return { x:W.player.pos.x, z:W.player.pos.z, vy:W.view.yaw, py:W.player.yaw, ty:W.player.targetYaw }; }"))
    await pg.keyboard.down('w')
    for i in range(10):
        await pg.wait_for_timeout(500)
        print(i, await pg.evaluate("() => { const W=window.__WT; return { x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2), vy:+W.view.yaw.toFixed(2), py:+W.player.yaw.toFixed(2), ty:+W.player.targetYaw.toFixed(2) }; }"))
    await pg.keyboard.up('w')
    await br.close(); await p.stop()
asyncio.run(main())

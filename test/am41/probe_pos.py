import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1920, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(900)
        await to_attic(pg, 1500)
        await pg.evaluate("() => window.__WT.atticSeed(10.3, -21.0, 0.0)")
        await pg.wait_for_timeout(1500)
        st = await pg.evaluate("() => { const W = window.__WT; return { pos: [W.player.pos.x, W.player.pos.y, W.player.pos.z].map(v => +v.toFixed(2)), cam: [W.camera.position.x, W.camera.position.y, W.camera.position.z].map(v => +v.toFixed(2)), tgt: [W.view.target.x, W.view.target.y, W.view.target.z].map(v => +v.toFixed(2)), view: { yaw: +W.view.yaw.toFixed(2), pitch: +W.view.pitch.toFixed(2), dist: +W.view.dist.toFixed(2) } }; }")
        print('AFTER SEED', json.dumps(st), flush=True)
        await pg.evaluate("() => { const W = window.__WT; W.view.yaw = -0.73; W.view.pitch = 0.02; W.view.dist = 6.2; try { W.snapCamera(); } catch (e) {} }")
        await pg.wait_for_timeout(600)
        st2 = await pg.evaluate("() => { const W = window.__WT; return { pos: [W.player.pos.x, W.player.pos.y, W.player.pos.z].map(v => +v.toFixed(2)), cam: [W.camera.position.x, W.camera.position.y, W.camera.position.z].map(v => +v.toFixed(2)), tgt: [W.view.target.x, W.view.target.y, W.view.target.z].map(v => +v.toFixed(2)) }; }")
        print('AFTER CAM', json.dumps(st2), flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

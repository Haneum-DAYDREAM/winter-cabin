import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(800)
        await to_attic(pg, 2000)
        r = await pg.evaluate("""() => { const W = window.__WT; const ck = W.world.atticClock;
          const p = new (W.camera.position.constructor)(); ck.group.getWorldPosition(p);
          let vis = true, o = ck.group; while (o) { if (!o.visible) vis = false; o = o.parent; }
          const ck2 = W.world.atticRoom ? true : false;
          W.atticSeed(-23.5, 2.7, 0); W.player.pos.y = 227.4 - 1.15; W.player.baseY = W.player.pos.y;
          W.view.yaw = 1.5708; W.view.pitch = 0; W.view.dist = 6; W.snapCamera();
          return { ckPos: [p.x, p.y, p.z], vis, size: ck.size, inRoom: !!ck.group.parent, roomName: ck.group.parent && ck.group.parent.name, playerY: W.player.pos.y, target: [W.view.target.x, W.view.target.y, W.view.target.z] }; }""")
        print(json.dumps(r), flush=True)
        await pg.wait_for_timeout(1200)
        print('cam', await pg.evaluate("() => JSON.stringify(window.__WT.camInfo ? window.__WT.camInfo() : null)"), flush=True)
        print('target', await pg.evaluate("() => JSON.stringify([window.__WT.view.target.x, window.__WT.view.target.y, window.__WT.view.target.z])"), flush=True)
        await pg.screenshot(path='test/am42/probe/clock_dbg.png')
        await ctx.close(); await br.close()
asyncio.run(main())

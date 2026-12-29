import sys, asyncio, json, os
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *
OWNER = 'omxdw1bhwqkcvsr26'

async def seed(pg, x, z, vyaw=0):
    await pg.evaluate("""([x, z, vy]) => { const W = window.__WT; W.atticSeed(x, z, 0); W.view.yaw = vy; W.view.pitch = 0.30; W.view.dist = 12.2; W.view.target.set(x, 220 + 1.2, z); }""", [x, z, vyaw])
    await pg.wait_for_timeout(250)
async def pos(pg):
    return await pg.evaluate("() => { const W=window.__WT; return {x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2)}; }")
async def walk_until(pg, key, js, timeout=30000):
    await pg.keyboard.down(key)
    try:
        await pg.wait_for_function(js, timeout=timeout, polling=150); ok=True
    except Exception: ok=False
    await pg.keyboard.up(key); await pg.wait_for_timeout(250)
    return ok

async def main():
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 960, 'height': 600}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1700)
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    # A. enter through door: from office (-24.0, 16.6) facing west, walk w
    await seed(pg, -24.0, 16.6, 1.5708)
    okA = await walk_until(pg, 'w', "() => window.__WT.player.pos.x < -32.0", 40000)
    pA = await pos(pg); print('A enter→platform front', okA, pA, flush=True)
    await pg.keyboard.down('w'); await pg.wait_for_timeout(3000); await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    print('A pushed against platform', await pos(pg), flush=True)
    # A2. south wall inner: seed (-27.0, 19.0) walk d (z+) → blocked near 19.1
    await seed(pg, -27.0, 17.0, 1.5708)
    await pg.keyboard.down('s'); await pg.wait_for_timeout(5000); await pg.keyboard.up('s'); await pg.wait_for_timeout(200)
    print('A2 inner z clamp', await pos(pg), flush=True)
    # B. closed wall north half from office: seed (-23.5, 10.5) walk w
    await seed(pg, -23.5, 10.5, 1.5708)
    await pg.keyboard.down('w'); await pg.wait_for_timeout(5000); await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    print('B office→north wall blocked', await pos(pg), flush=True)
    # C. inside room north pocket: seed (-28.2, 14.4) view.yaw=0 walk w → z should fall below 13.8 (into pocket) until alcove bench
    await seed(pg, -28.2, 14.4, 0.0)
    okC = await walk_until(pg, 'w', "() => window.__WT.player.pos.z < 11.6", 40000)
    print('C into north pocket', okC, await pos(pg), flush=True)
    await pg.keyboard.down('w'); await pg.wait_for_timeout(3000); await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    print('C pushed against alcove bench', await pos(pg), flush=True)
    # D. exit: seed (-30.0, 16.2) view.yaw=-PI/2 → forward +x; walk w until x > -24
    await seed(pg, -28.6, 16.2, -1.5708)
    okD = await walk_until(pg, 'w', "() => window.__WT.player.pos.x > -23.5", 40000)
    print('D exit to office', okD, await pos(pg), flush=True)
    # E. path along back aisle: seed (-37.5, 15.5) walk south ('s' with view.yaw=1.5708 → +z?) test move to z>17.5
    await seed(pg, -37.6, 15.6, 1.5708)
    okE = await walk_until(pg, 'a', "() => window.__WT.player.pos.z > 16.0", 30000)
    print('E back aisle walk', okE, await pos(pg), flush=True)
    print('ERRS', errs[:5], cerrs[:5], bad[:5], flush=True)
    await ctx.close(); await br.close(); await p.stop()
asyncio.run(main())

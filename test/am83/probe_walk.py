import sys, asyncio
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import *

async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am83_probe', nick='승이(테스트)')
    await pg.wait_for_timeout(2500)
    print('before', await pg.evaluate("() => { const W = window.__WT; const h = W.world.concertHallPos; return { inHall: W.state.inHall, hall: h ? [h.x, h.z] : null, pos: [W.player.pos.x, W.player.pos.z], applied: !!window.__party.CONC.applied, d: h ? Math.hypot(W.player.pos.x - h.x, W.player.pos.z - h.z) : null, started: W.state.started, intro: W.state.intro }; }"))
    await pg.evaluate("() => { const W = window.__WT; const h = W.world.concertHallPos; W.teleport(h.x, h.z + 6); }")
    for i in range(6):
        await pg.wait_for_timeout(400)
        print(i, await pg.evaluate("() => { const W = window.__WT; const h = W.world.concertHallPos; return { inHall: window.__party.CONC.inHall, d: +Math.hypot(W.player.pos.x - h.x, W.player.pos.z - h.z).toFixed(2), pos: [+W.player.pos.x.toFixed(1), +W.player.pos.z.toFixed(1)], concMuted: W.world.concertScreen ? W.world.concertScreen.muted : null }; }"))
    await ctx.close(); await br.close(); await p.stop()

asyncio.run(main())

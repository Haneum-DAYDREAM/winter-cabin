import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *
async def main():
    serve(); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_h', nick='윤슬')
    r = await pg.evaluate("""() => { const W = window.__WT; try { W.enterConcertHall(); return { ok: true, inHall: W.CONC.inHall, win: !!window.__concInHall, pos: [W.player.pos.x, W.player.pos.z], entry: W.world.concertEntryPos ? [W.world.concertEntryPos.x, W.world.concertEntryPos.z] : null, hall: W.world.concertHallPos ? [W.world.concertHallPos.x, W.world.concertHallPos.z] : null }; } catch (e) { return { err: String(e && e.stack || e) }; } }""")
    print('enter', r)
    await pg.wait_for_timeout(1500)
    print('after', await pg.evaluate("() => ({ inHall: window.__WT.CONC.inHall, win: !!window.__concInHall, pos: [window.__WT.player.pos.x, window.__WT.player.pos.z], tv: window.__WT.tvState().muted, conc: window.__WT.world.concertScreen && window.__WT.world.concertScreen.muted, o: window.__WT.outdoorAudioState() })"))
    print('errs', errs[:3], cerrs[:3])
    await ctx.close(); await br.close(); await p.stop()
asyncio.run(main())

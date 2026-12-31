import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *
async def main():
    serve(); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_d', nick='윤슬')
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
    await pg.evaluate("() => { try { window.__atticArcadeNotice.hide(); } catch (e) {} }")
    for v in ['cabin', 'attic']:
        r = await pg.evaluate("([v]) => { const r = window.__WT.arcade.open('pacman', { venue: v }); return r; }", [v])
        await pg.wait_for_timeout(400)
        a = await pg.evaluate("() => ({ r: null, w: document.getElementById('arcade-canvas').toDataURL().length, st: (() => { const s = window.__WT.arcade.state(); return { open: s.open, game: s.game, venue: s.venue, t: s.t, score: s.score, over: s.over }; })() })")
        t = await pg.evaluate("() => window.__WT.arcade.tick(0.02, 40)")
        await pg.wait_for_timeout(200)
        b = await pg.evaluate("() => ({ w: document.getElementById('arcade-canvas').toDataURL().length, st: (() => { const s = window.__WT.arcade.state(); return { open: s.open, t: s.t, score: s.score, over: s.over, lives: s.lives }; })() })")
        # draw directly via debug? use tick then check
        print(v, 'open', r, a, 'tick->', t, b)
        await pg.evaluate("() => window.__WT.arcade.close()")
    print('errs', errs[:3], 'cerrs', cerrs[:3])
    await ctx.close(); await br.close(); await p.stop()
asyncio.run(main())

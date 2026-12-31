import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_load', nick='윤슬')
    print('errs', errs[:5], 'cerrs', cerrs[:5], 'bad', bad[:5])
    print('WT', await pg.evaluate("() => ({ ready: !!(window.__WT && window.__WT.ready), arcade: !!window.__WT.arcade, open: !!(window.__WT.arcade && window.__WT.arcade.open) })"))
    await pg.evaluate("() => window.__WT.arcade.open('pacman', { venue: 'cabin' })")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__WT.arcade.setScore(12450)")
    await pg.wait_for_timeout(200)
    print('hud', await pg.evaluate("() => ({ score: document.getElementById('arcade-score').textContent, best: document.getElementById('arcade-best').textContent })"))
    await pg.click('#arcade-close'); await pg.wait_for_timeout(300)
    await pg.click('#arcade-quit-stop'); await pg.wait_for_timeout(600)
    print('over', await pg.evaluate("() => ({ t: document.getElementById('arcade-over-title').textContent, s: document.getElementById('arcade-over-score').textContent, b: document.getElementById('arcade-over-best').textContent, st: window.__WT.arcade.state().lastSubmit })"))
    print('errs2', errs[:5], 'cerrs2', cerrs[:5], 'bad', bad[:5], 'posts', posts[:5])
    await ctx.close(); await br.close(); await p.stop()

asyncio.run(main())

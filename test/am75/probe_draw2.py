import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *
async def main():
    serve(); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_d2', nick='윤슬')
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2000)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
    await pg.evaluate("() => { try { window.__atticArcadeNotice.hide(); } catch (e) {} }")
    # simulate: open jump → tick → setScore → close → stop → wait → close
    await pg.evaluate("() => window.__WT.arcade.open('jump', { venue: 'attic' })"); await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__WT.arcade.setScore(12450)")
    await pg.click('#arcade-close'); await pg.wait_for_timeout(300)
    await pg.click('#arcade-quit-stop'); await pg.wait_for_timeout(500)
    await pg.click('#arcade-close'); await pg.wait_for_timeout(220)
    # now open pacman cabin
    await pg.evaluate("() => window.__WT.arcade.open('pacman', { venue: 'cabin' })")
    await pg.wait_for_timeout(400)
    print('A right after open:', await pg.evaluate("() => ({ w: document.getElementById('arcade-canvas').toDataURL().length, st: (() => { const s = window.__WT.arcade.state(); return { open: s.open, game: s.game, t: s.t, over: s.over, running: s.running, paused: s.paused, quitConfirm: s.quitConfirm, rankOpen: s.rankingOpen }; })() })"))
    await pg.evaluate("() => window.__WT.arcade.tick(0.02, 40)"); await pg.wait_for_timeout(200)
    print('B after tick:', await pg.evaluate("() => ({ w: document.getElementById('arcade-canvas').toDataURL().length, t: window.__WT.arcade.state().t, over: window.__WT.arcade.state().over })"))
    await pg.evaluate("() => window.__WT.arcade.setScore(12450)"); await pg.wait_for_timeout(160)
    await pg.click('#arcade-close'); await pg.wait_for_timeout(320)
    print('C at popup:', await pg.evaluate("() => ({ w: document.getElementById('arcade-canvas').toDataURL().length })"))
    await pg.click('#arcade-quit-stop'); await pg.wait_for_timeout(700)
    print('D after stop:', await pg.evaluate("() => ({ w: document.getElementById('arcade-canvas').toDataURL().length, over: window.__WT.arcade.state().over })"))
    print('errs', errs[:3], 'cerrs', cerrs[:3])
    await ctx.close(); await br.close(); await p.stop()
asyncio.run(main())

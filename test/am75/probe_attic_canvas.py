import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *
TAP_MON_JS = """(i) => {
  const W = window.__WT, w = W.world;
  const m = w.atticOfficeMonitors[i];
  m.scr.updateWorldMatrix(true, false);
  const e = m.scr.matrixWorld.elements;
  const tx = e[12], ty = e[13], tz = e[14];
  const c = W.camera;
  c.position.set(tx + m.faceX * 2.7, ty + 0.12, tz + m.faceZ * 2.7);
  c.lookAt(tx, ty, tz);
  c.updateMatrixWorld(true);
  const v = W.player.pos.clone().set(tx, ty, tz).project(c);
  const sx = (v.x * 0.5 + 0.5) * window.innerWidth, sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
  W.tapAt(sx, sy);
  return { sx: +sx.toFixed(1), sy: +sy.toFixed(1) };
}"""
async def main():
    serve(); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_ac', nick='윤슬')
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2200)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
    await pg.evaluate("() => { try { window.__atticArcadeNotice.hide(); } catch (e) {} }")
    print('kinds', await pg.evaluate("() => window.__WT.world.atticOfficeMonitors.map(m => m.kind)"))
    await pg.evaluate(TAP_MON_JS, 0); await pg.wait_for_timeout(500)
    print('state', await pg.evaluate("() => { const s = window.__WT.arcade.state(); const c = document.getElementById('arcade-canvas'); return { open: s.open, game: s.game, venue: s.venue, cw: c.width, ch: c.height, rect: c.getBoundingClientRect().toJSON(), w: c.toDataURL().length }; }"))
    await pg.evaluate("() => window.__WT.arcade.tick(0.02, 30)"); await pg.wait_for_timeout(300)
    print('after tick', await pg.evaluate("() => { const c = document.getElementById('arcade-canvas'); return { w: c.toDataURL().length, st: window.__WT.arcade.state().score }; }"))
    import base64
    u = await pg.evaluate("() => document.getElementById('arcade-canvas').toDataURL('image/png')")
    open('/workspace/tmp_am75/dbg_canvas0.png','wb').write(base64.b64decode(u.split(',',1)[1]))
    await pg.click('#arcade-close'); await pg.wait_for_timeout(300)
    await pg.click('#arcade-quit-continue'); await pg.wait_for_timeout(250)
    print('after continue', await pg.evaluate("() => ({ w: document.getElementById('arcade-canvas').toDataURL().length, over: window.__WT.arcade.state().over, t: window.__WT.arcade.state().t, score: window.__WT.arcade.state().score })"))
    await pg.click('#arcade-close'); await pg.wait_for_timeout(280)
    print('at popup2', await pg.evaluate("() => ({ w: document.getElementById('arcade-canvas').toDataURL().length, qc: window.__WT.arcade.state().quitConfirm })"))
    await pg.click('#arcade-quit-stop'); await pg.wait_for_timeout(500)
    print('after stop', await pg.evaluate("() => ({ w: document.getElementById('arcade-canvas').toDataURL().length, over: window.__WT.arcade.state().over })"))
    u2 = await pg.evaluate("() => document.getElementById('arcade-canvas').toDataURL('image/png')")
    open('/workspace/tmp_am75/dbg_canvas1.png','wb').write(base64.b64decode(u2.split(',',1)[1]))
    print('errs', errs[:3], cerrs[:3])
    await ctx.close(); await br.close(); await p.stop()
asyncio.run(main())

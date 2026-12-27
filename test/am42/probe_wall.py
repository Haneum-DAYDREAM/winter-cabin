import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
OUT='test/am42/probe'
JS = """(a) => { const W = window.__WT;
  W.atticSeed(a.px, a.pz, a.pyaw == null ? 0 : a.pyaw);
  W.player.pos.y = a.ty - 1.15; W.player.baseY = W.player.pos.y;
  try { W.deer.root.visible = !!a.deer; } catch (e) {}
  W.view.yaw = a.yaw; W.view.pitch = a.pitch; W.view.dist = a.dist;
  try { W.snapCamera(); } catch (e) {}
  return true; }"""
async def shot(pg, path, a, wait=1200):
    await pg.evaluate(JS, a); await pg.wait_for_timeout(wait)
    await pg.evaluate(JS, a); await pg.wait_for_timeout(700)
    await pg.screenshot(path=path)
    print('shot', path, flush=True)
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(900)
        await to_attic(pg, 2200)
        await shot(pg, f'{OUT}/wall_south.png', {'px': -2.2, 'pz': 16.5, 'ty': 225.4, 'yaw': 3.14159, 'pitch': 0.02, 'dist': 7.5})
        await shot(pg, f'{OUT}/wall_clock.png', {'px': -23.5, 'pz': 2.7, 'ty': 227.4, 'yaw': 1.5708, 'pitch': 0.0, 'dist': 6.0})
        await shot(pg, f'{OUT}/kotatsu_view.png', {'px': 13.4, 'pz': -18.0, 'ty': 221.7, 'yaw': -0.25, 'pitch': 0.5, 'dist': 7.0})
        await shot(pg, f'{OUT}/karaoke_office.png', {'px': -20.8, 'pz': 15.0, 'ty': 221.8, 'yaw': 2.72, 'pitch': 0.22, 'dist': 5.5})
        print('errs', errs[:5], cerrs[:5], bad[:5], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())

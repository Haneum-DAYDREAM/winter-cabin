import os, sys, json, asyncio, base64
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
OUT='test/am42/probe'
JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  try { W.deer.root.visible = false; } catch (e) {}
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz);
  r.render(s, c);
  return r.domElement.toDataURL('image/jpeg', 0.9); }"""
async def shot(pg, path, a):
    url = await pg.evaluate(JS, a)
    open(path, 'wb').write(base64.b64decode(url.split(',', 1)[1]))
    print('shot', path, flush=True)
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(800)
        await to_attic(pg, 2200)
        await shot(pg, f'{OUT}/wall_south.png', {'tx': -2.2, 'ty': 225.3, 'tz': 18.5, 'yaw': 3.14159, 'pitch': 0.0, 'dist': 8.0})
        await shot(pg, f'{OUT}/wall_clock.png', {'tx': -25.4, 'ty': 227.2, 'tz': 2.7, 'yaw': 1.5708, 'pitch': 0.0, 'dist': 6.5})
        await shot(pg, f'{OUT}/kotatsu_view.png', {'tx': 13.4, 'ty': 220.8, 'tz': -20.0, 'yaw': -0.45, 'pitch': 0.42, 'dist': 7.0})
        await shot(pg, f'{OUT}/karaoke_office.png', {'tx': -20.8, 'ty': 221.6, 'tz': 17.3, 'yaw': 2.06, 'pitch': 0.18, 'dist': 5.5})
        await shot(pg, f'{OUT}/north_wall.png', {'tx': 0, 'ty': 223.5, 'tz': -25.5, 'yaw': 0.0, 'pitch': 0.0, 'dist': 19.0})
        print('errs', errs[:5], cerrs[:5], bad[:5], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())

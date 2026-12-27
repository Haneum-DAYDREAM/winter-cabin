import os, sys, json, asyncio, base64
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz); r.render(s, c); return r.domElement.toDataURL('image/jpeg', 0.9); }"""
async def shot(pg, path, a):
    url = await pg.evaluate(JS, a); open(path, 'wb').write(base64.b64decode(url.split(',',1)[1])); print('shot', path, flush=True)
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(700)
        await to_attic(pg, 2000)
        await shot(pg, 'test/am42/probe/sign_close.png', {'tx': -25.9, 'ty': 224.3, 'tz': -17.0, 'yaw': 1.5708, 'pitch': 0.0, 'dist': 5.0})
        info = await pg.evaluate("() => { const W = window.__WT; const sc = W.world.atticTaeyangCorner; const sg = sc.sign; const m = sg.material.map; return { vis: sg.visible, hasMap: !!m, img: m && m.image ? [m.image.width, m.image.height] : null, texts: !!sc.stickers.length }; }")
        print(json.dumps(info), flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())

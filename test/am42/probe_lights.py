import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(800)
        await to_attic(pg, 2200)
        out = await pg.evaluate("""() => { const W = window.__WT; const res = [];
          W.scene.traverse(o => { if (o.isLight) { const wp = new (o.position.constructor)(); o.getWorldPosition(wp);
            if (true) res.push({ t: o.type, c: o.color ? o.color.getHexString() : '', i: +o.intensity.toFixed(2), d: +(o.distance||0).toFixed(0), x: +wp.x.toFixed(1), y: +(wp.y-220).toFixed(1), z: +wp.z.toFixed(1), vis: o.visible, nm: o.name || '' }); } });
          return res; }""")
        print(json.dumps(out, ensure_ascii=False, indent=0), flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())

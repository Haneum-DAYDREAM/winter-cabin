import sys, asyncio, json, os
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am58')
from am58_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    print('ERRS', errs[:5], 'CERR', cerrs[:5], 'BAD', bad[:5], flush=True)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    inv = await pg.evaluate("""() => { const W=window.__WT, w=W.world, JJ=w.atticJjimRoom, g=w.atticJjim && w.atticJjim.group;
      g.updateMatrixWorld(true);
      let ceil=null;
      g.traverse(o => { if (o.name === 'jjimCeil') { o.updateMatrixWorld(true); const e=o.matrixWorld.elements; const p=o.geometry.parameters; ceil={w:p.width,h:p.height,d:p.depth,x:+e[12].toFixed(2),y:+e[13].toFixed(2),z:+e[14].toFixed(2)}; const bb=new W.camera.position.constructor(); o.geometry.computeBoundingBox(); const b=o.geometry.boundingBox; ceil.local={x0:b.min.x,x1:b.max.x,z0:b.min.z,z1:b.max.z}; } });
      return { room: JJ, jjim: W.jjimState(), ceil, backFit: w.atticJjimBackSignFit,
        colliders: (w.atticColliders||[]).filter(c => c.x < -24.5 && c.z > 2).map(c => ({t:c.type,x:+c.x.toFixed(2),z:+c.z.toFixed(2),hw:c.hw,hd:c.hd,r:c.r})),
        collidersTotal: (w.atticColliders||[]).length };
    }""")
    print(json.dumps(inv, ensure_ascii=False, indent=1), flush=True)
    print('ERRS2', errs[:5], 'CERR2', cerrs[:5], 'BAD2', bad[:5], flush=True)
    await ctx.close(); await br.close(); await p.stop()

asyncio.run(main())

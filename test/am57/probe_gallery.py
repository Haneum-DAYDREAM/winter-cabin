import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *

OWNER = 'omxdw1bhwqkcvsr26'

async def main():
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1800)
    info = await pg.evaluate("""() => {
      const W = window.__WT; const fr = W.world.atticGalleryFrames || [];
      const g = W.atticGallery ? W.atticGallery() : null;
      const out = fr.map((f, i) => { const p = new (f.position.constructor)(); f.getWorldPosition(p);
        return { i, x: +p.x.toFixed(2), y: +p.y.toFixed(2), z: +p.z.toFixed(2), sc: [+f.scale.x.toFixed(2), +f.scale.y.toFixed(2)], rotY: +f.rotation.y.toFixed(2),
                 wv: f.userData.wideVideoBoost || null, basePos: f.userData.basePos || null, bs: f.userData.baseScale,
                 cur: g && g.cur ? g.cur[i] : null }; });
      const sign = W.world.atticTaeyangCorner && W.world.atticTaeyangCorner.sign ? (()=>{ const p = new (W.world.atticTaeyangCorner.sign.position.constructor)(); W.world.atticTaeyangCorner.sign.getWorldPosition(p); return [+p.x.toFixed(2), +p.y.toFixed(2), +p.z.toFixed(2)]; })() : null;
      const objs = []; W.world.atticRoom.traverse(o => { if (o.isMesh && o.position.x < -24 && o.position.z < -8 && o.position.z > -20 && o.position.y > 2.5) objs.push({ n: o.name || '', px: +o.position.x.toFixed(1), py: +o.position.y.toFixed(1), pz: +o.position.z.toFixed(1), ty: o.geometry && o.geometry.type }); });
      return { frames: out, sign, gal: g ? { idx: g.idx, scales: g.scales, cur: g.cur.map(c => c ? [c.t, c.w, c.h] : null) } : null, objs: objs.slice(0, 40) };
    }""")
    print(json.dumps(info, ensure_ascii=False, indent=1))
    await br.close(); await p.stop()

asyncio.run(main())

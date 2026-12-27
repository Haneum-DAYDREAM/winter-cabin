import os, sys, json, asyncio
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am45'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        await H.to_cabin(pg, 600); await H.to_attic(pg, 1800)
        r = await pg.evaluate("""() => { const W = window.__WT; const w = W.world;
          const out = {};
          out.decor = w.atticOfficeDecor ? w.atticOfficeDecor.desks : null;
          out.colliders = (w.atticColliders||[]).filter(c => c.x > 15 && c.z < 15 && c.type==='box');
          out.ice = W.iceCreamInfo ? W.iceCreamInfo() : null;
          out.lights = w.atticLightState ? w.atticLightState() : null;
          out.exp = W.renderer ? W.renderer.toneMappingExposure : null;
          out.attFrames = W.atticFrames ? W.atticFrames() : null;
          const fr = w.atticGalleryFrames||[];
          out.frameScales = fr.map(f => [f.position.x, f.position.y, f.position.z, +f.scale.x.toFixed(3), +f.scale.y.toFixed(3)]);
          // find monitor screen meshes: children of desks groups? search scene for plane 1.16x0.66 near x=20
          const mon = [];
          w.atticRoom.traverse(o => { if (o.isMesh && o.geometry && o.geometry.parameters && Math.abs((o.geometry.parameters.width||0)-1.16)<0.01) {
             const p = new (o.position.constructor)(); o.getWorldPosition(p);
             const n = new (o.position.constructor)(0,0,1).transformDirection(o.matrixWorld);
             mon.push({pos:[+p.x.toFixed(2),+p.y.toFixed(2),+p.z.toFixed(2)], normal:[+n.x.toFixed(2),+n.y.toFixed(2),+n.z.toFixed(2)]});
          }});
          out.monScreens = mon;
          return out; }""")
        print(json.dumps(r, ensure_ascii=False, indent=1))
        print('errs', errs[:5], cerrs[:5])
        await br.close()
asyncio.run(main())

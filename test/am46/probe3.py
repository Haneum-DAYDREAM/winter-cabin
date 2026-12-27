import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am45'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        await H.to_cabin(pg, 600); await H.to_attic(pg, 1800)
        r = await pg.evaluate("""() => { const W = window.__WT; const w = W.world; const out = [];
          const V = W.camera.position.constructor;
          w.atticRoom.traverse(o => { if (o.isGroup && Math.abs(o.position.x-20.7)<0.01 && Math.abs(o.position.z-4.6)<0.01) {
            o.children.forEach((c,i) => { if (c.isGroup) { const p = new V(); c.getWorldPosition(p); out.push({i, n:c.children.length, pos:[+p.x.toFixed(2),+p.y.toFixed(2),+p.z.toFixed(2)]}); } });
            const p = new V(); o.getWorldPosition(p); out.push({deskGroup:[p.x,p.y,p.z], rot:o.rotation.y});
          }});
          // search any object with userData or name 'chair'
          return out; }""")
        print(json.dumps(r, ensure_ascii=False))
        await br.close()
asyncio.run(main())

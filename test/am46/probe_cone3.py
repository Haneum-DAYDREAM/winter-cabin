import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':400,'height':300}, False)
        await H.to_cabin(pg, 400); await H.to_attic(pg, 1000)
        await pg.evaluate("() => window.__WT.atticSeed(-23.2, 13.9, -1.5708)")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        await pg.wait_for_timeout(800)
        r = await pg.evaluate("""() => { const W = window.__WT; const hand = W.deer.hand; const c = hand.children[hand.children.length-1]; const out=[];
          c.traverse((o) => { if (o.isMesh) out.push([o.geometry.type, '#'+o.material.color.getHexString(), '#'+o.material.emissive.getHexString(), +o.material.emissiveIntensity.toFixed(2)]); });
          const p = new (W.camera.position.constructor)(); c.getWorldPosition(p);
          return { name: c.name, type: c.type, pos: [p.x.toFixed(2), p.y.toFixed(2), p.z.toFixed(2)], kids: c.children.length, out: out.slice(0,8), worldScale: c.getWorldScale(new (W.camera.position.constructor)()).toArray() }; }""")
        print('CONE', json.dumps(r))
        await br.close()
asyncio.run(main())

import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':640,'height':400}, False)
        await H.to_cabin(pg, 400); await H.to_attic(pg, 1000)
        await pg.evaluate("() => window.__WT.atticSeed(-23.2, 13.9, -1.5708)")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        for _ in range(30):
            await pg.wait_for_timeout(200)
            st = await pg.evaluate("() => window.__WT.iceStealState()")
            if st['animT'] and st['animT'] > 0.85: break
        info = await pg.evaluate("""() => { const W = window.__WT; const V = W.camera.position.constructor; const hand = W.deer.hand; const c = hand.children[hand.children.length-1];
          const res = [];
          c.traverse((o) => { if (o.isMesh && o.material && o.material.color && (o.material.color.getHexString() === 'ff9fc8' || o.material.color.getHexString() === 'fff3d0' || o.material.color.getHexString() === 'aef0ff')) { const p = new V(); o.getWorldPosition(p); res.push([o.material.color.getHexString(), +o.material.emissiveIntensity.toFixed(2), +p.x.toFixed(2), +p.y.toFixed(2), +p.z.toFixed(2), o.geometry.boundingSphere ? +o.geometry.boundingSphere.radius.toFixed(3) : null, o.scale.toArray().map(v=>+v.toFixed(2))]); } });
          const hp = new V(); W.deer.head.getWorldPosition(hp);
          return { res, head: [+hp.x.toFixed(2), +hp.y.toFixed(2), +hp.z.toFixed(2)], playerPos: [W.player.pos.x.toFixed(2), W.player.pos.y.toFixed(2), W.player.pos.z.toFixed(2)] }; }""")
        print('W', json.dumps(info))
        await br.close()
asyncio.run(main())

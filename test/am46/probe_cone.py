import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':400,'height':300}, False)
        await H.to_cabin(pg, 400); await H.to_attic(pg, 1200)
        r = await pg.evaluate("""() => { const W = window.__WT; const d = W.deer; return {
          handScale: d.hand.getWorldScale(new (d.hand.position.constructor)()).toArray(),
          handPos: d.hand.getWorldPosition(new (d.hand.position.constructor)()).toArray(),
          headScale: d.head.getWorldScale(new (d.head.position.constructor)()).toArray(),
          rootScale: d.root.scale.toArray(),
          armsRscale: d.arms.R.scale.toArray(), handLocal: d.hand.position.toArray(), armsRpos: d.arms.R.position.toArray(),
        }; }""")
        print('CONE', json.dumps(r))
        await br.close()
asyncio.run(main())

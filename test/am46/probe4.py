import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am45'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        await H.to_cabin(pg, 600); await H.to_attic(pg, 1200)
        r = await pg.evaluate("""() => window.__WT.world.atticColliders.filter(c => (c.z > -1)).map(c => c.type==='circle' ? ['c', +c.x.toFixed(1), +c.z.toFixed(1), +c.r.toFixed(2)] : ['b', +c.x.toFixed(1), +c.z.toFixed(1), +c.hw.toFixed(2), +c.hd.toFixed(2)])""")
        print(json.dumps(r))
        await br.close()
asyncio.run(main())

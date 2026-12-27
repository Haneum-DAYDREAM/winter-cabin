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
        r = await pg.evaluate("""() => { const out=[]; for (let i=0;i<12;i++){ window.__WT.world.atticOfficeMonitorTick(0.2); const m = window.__WT.attMonitors()[0]; out.push([i, m.pac, m.ghosts, m.pelletsLeft, m.caught]); } return out; }""")
        for x in r: print('T', json.dumps(x))
        await br.close()
asyncio.run(main())

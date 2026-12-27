import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

OUT = os.path.join(ROOT, 'test/am41/probe')
os.makedirs(OUT, exist_ok=True)

async def main():
    start_server(8463)
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs = None, None, None
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False, net='local', ver='20261227am41', port=8463)
        await to_cabin(pg)
        await to_attic(pg, 1500)
        await pg.evaluate("() => window.__WT.setAtticLights(false)")
        await pg.wait_for_timeout(800)
        await snap(pg, os.path.join(OUT, 'dark_office_front.png'), {'oy': 'attic', 'tx': -17.5, 'tz': 2.4, 'pyaw': -1.5708, 'yaw': 1.5708, 'pitch': 0.05, 'dist': 9.5})
        await snap(pg, os.path.join(OUT, 'dark_entry.png'), {'oy': 'attic', 'tx': 0, 'tz': 7.5, 'pyaw': 0, 'yaw': 0, 'pitch': 0.30, 'dist': 12.2})
        print('errs', errs[:3], cerrs[:3], bad[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

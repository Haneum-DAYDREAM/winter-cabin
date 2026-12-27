import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
OUT='test/am42/probe'
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(900)
        await to_attic(pg, 2200)
        await snap(pg, f'{OUT}/attic_south_wall.png', {'tx': -2.2, 'tz': 17.0, 'yaw': 3.14159, 'pitch': 0.12, 'dist': 6.5, 'pyaw': 0.0}, wait=2500)
        await snap(pg, f'{OUT}/attic_west_clock.png', {'tx': -25.0, 'tz': 2.7, 'yaw': 1.5708, 'pitch': 0.08, 'dist': 6.0, 'pyaw': -1.5708}, wait=2500)
        print('clock', await pg.evaluate("() => window.__WT.atticClockState()"), flush=True)
        print('errs', errs[:5], cerrs[:5], bad[:5], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())

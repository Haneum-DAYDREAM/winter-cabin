"""am42 probe — 2층 북서쪽 태양이 코너 위에서 내려다보기."""
import os, sys, json, asyncio
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'am41'))
from harness import *

OUT = '/workspace/work/haneum-winter-cabin-git/test/am42/probe'
os.makedirs(OUT, exist_ok=True)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1200)
        await to_attic(pg, 1500)
        await snap(pg, f'{OUT}/nw_top.png', {'tx': -22.2, 'tz': -15.6, 'yaw': 1.9, 'pitch': 0.95, 'dist': 13.0, 'pyaw': 0.5})
        await snap(pg, f'{OUT}/nw_west_wall.png', {'tx': -24.5, 'tz': -16.0, 'yaw': -1.5708, 'pitch': 0.15, 'dist': 8.0, 'pyaw': 1.5708})
        await snap(pg, f'{OUT}/nw_north.png', {'tx': -21.0, 'tz': -18.0, 'yaw': 3.1416, 'pitch': 0.12, 'dist': 8.0, 'pyaw': 0.0})
        print('errs', errs[:3], cerrs[:3], bad[:3], flush=True)
        await ctx.close()
        await br.close()

asyncio.run(main())

"""am42 probe — 북동쪽에서 북서쪽 코너 내려다보기."""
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
        await snap(pg, f'{OUT}/nw_from_ne.png', {'tx': -21.8, 'tz': -16.4, 'yaw': 0.74, 'pitch': 0.5, 'dist': 11.0, 'pyaw': 0.5})
        await snap(pg, f'{OUT}/nw_from_n.png', {'tx': -21.8, 'tz': -16.0, 'yaw': 0.15, 'pitch': 0.42, 'dist': 10.0, 'pyaw': 3.14})
        print('errs', errs[:3], cerrs[:3], bad[:3], flush=True)
        await ctx.close()
        await br.close()

asyncio.run(main())

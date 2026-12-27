"""am42 probe — 2층 북서쪽 태양이 코너 현재 모습 확인."""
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
        info = await pg.evaluate("""() => { const W = window.__WT; const w = W.world;
          const pc = w.petCorners.attic;
          return { pc: { x: pc.pos.x, z: pc.pos.z, food: pc.foodPos ? [pc.foodPos.x, pc.foodPos.z] : null, water: pc.waterPos ? [pc.waterPos.x, pc.waterPos.z] : null, cushion: pc.cushionPos ? [pc.cushionPos.x, pc.cushionPos.z] : null },
            colliders: (w.atticColliders||[]).filter(c => Math.hypot(c.x + 21, c.z + 15) < 8),
            bounds: W.taeyangFloors().attic.bound, cushionDef: W.taeyangState().cushion }; }""")
        print('INFO', json.dumps(info, ensure_ascii=False), flush=True)
        # 태양이 코너를 바라보는 구도 (북서쪽)
        await snap(pg, f'{OUT}/nw_corner.png', {'tx': -21.6, 'tz': -15.8, 'yaw': 2.55, 'pitch': 0.10, 'dist': 7.5, 'pyaw': 0.5})
        await snap(pg, f'{OUT}/nw_corner_high.png', {'tx': -21.6, 'tz': -15.8, 'yaw': 2.7, 'pitch': 0.34, 'dist': 10.5, 'pyaw': 0.5})
        await snap(pg, f'{OUT}/nw_wall.png', {'tx': -23.7, 'tz': -15.1, 'yaw': 1.1, 'pitch': 0.0, 'dist': 6.0, 'pyaw': 1.5})
        print('errs', errs[:3], cerrs[:3], bad[:3], flush=True)
        await ctx.close()
        await br.close()

asyncio.run(main())

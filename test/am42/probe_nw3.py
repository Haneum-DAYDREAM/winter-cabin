"""am42 probe — 2층 북서쪽 태양이 코너 위에서 내려다보기 (수직에 가깝게)."""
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
        # 카메라 직접 배치 (위에서 내려다보기)
        await pg.evaluate("""() => { const W = window.__WT; W.atticSeed(-21.5, -16.2, Math.PI);
          W.view.yaw = 0.0; W.view.pitch = 1.25; W.view.dist = 14.0; W.view.target.set(-21.5, W.player.pos.y + 0.2, -16.2);
          try { W.snapCamera && W.snapCamera(); } catch (e) {} }""")
        await pg.wait_for_timeout(2500)
        await pg.screenshot(path=f'{OUT}/nw_topdown.png'); print('shot topdown', flush=True)
        await pg.evaluate("""() => { const W = window.__WT; W.view.yaw = 0.0; W.view.pitch = 1.25; W.view.dist = 14.0; try { W.snapCamera && W.snapCamera(); } catch (e) {} }""")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=f'{OUT}/nw_topdown2.png'); print('shot topdown2', flush=True)
        print('errs', errs[:3], cerrs[:3], bad[:3], flush=True)
        await ctx.close()
        await br.close()

asyncio.run(main())

"""am42 스모크 — 로딩 오류 확인 + 기본 상태/스크린샷."""
import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

OUT = '/workspace/work/haneum-winter-cabin-git/test/am42/probe'
os.makedirs(OUT, exist_ok=True)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        print('boot errs', errs[:5], cerrs[:5], bad[:5], flush=True)
        print('ready', await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"), flush=True)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1500)
        st = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a42: window.__WT.taeyangAm42() })")
        print('cabin taeyang', json.dumps(st, ensure_ascii=False), flush=True)
        # 1층 오두막 북쪽 벽 (창문 제거 확인)
        await snap(pg, f'{OUT}/cabin_north.png', {'oy': 'cabin', 'tx': 0, 'tz': -8.5, 'yaw': 3.14, 'pitch': 0.15, 'dist': 11.0, 'pyaw': 3.14}, wait=800)
        # 2층 입장 → 상태
        await to_attic(pg, 2200)
        info = await pg.evaluate("() => ({ kot: window.__WT.atticKotatsu(), beds: window.__WT.atticBedsInfo(), frames: window.__WT.atticFrames().length, kara: window.__WT.atticKaraokeInfo(), auto: window.__WT.atticGalleryAuto(), label: window.__WT.taeyangLabelState(), windows: window.__WT.atticWindowsInfo(), banter: window.__WT.officeBanterState(), carol: window.__WT.atticCarolState() })")
        print('attic info', json.dumps(info, ensure_ascii=False), flush=True)
        await snap(pg, f'{OUT}/attic_corner.png', {'tx': -21.8, 'tz': -16.4, 'yaw': 0.74, 'pitch': 0.38, 'dist': 9.5, 'pyaw': 0.5})
        await snap(pg, f'{OUT}/attic_kotatsu.png', {'tx': 13.4, 'tz': -20.0, 'yaw': 0.2, 'pitch': 0.42, 'dist': 8.5, 'pyaw': 0.0})
        await snap(pg, f'{OUT}/attic_beds.png', {'tx': 21.5, 'tz': -22.4, 'yaw': -0.74, 'pitch': 0.34, 'dist': 12.0, 'pyaw': -0.74})
        await snap(pg, f'{OUT}/attic_office_kara.png', {'tx': -20.8, 'tz': 17.3, 'yaw': 2.06, 'pitch': 0.25, 'dist': 7.0, 'pyaw': 2.06})
        await snap(pg, f'{OUT}/attic_shelter_wide.png', {'tx': 0, 'tz': -13, 'yaw': 0.0, 'pitch': 0.32, 'dist': 11.5, 'pyaw': 0.0})
        await snap(pg, f'{OUT}/attic_south_wall.png', {'tx': -2.2, 'tz': 18.4, 'yaw': 0.0, 'pitch': 0.15, 'dist': 8.5, 'pyaw': 0.0})
        await snap(pg, f'{OUT}/attic_west_clock.png', {'tx': -25.0, 'tz': 2.7, 'yaw': 1.5708, 'pitch': 0.1, 'dist': 6.5, 'pyaw': -1.5708})
        await snap(pg, f'{OUT}/attic_north_wide.png', {'tx': 0, 'tz': -14, 'yaw': 3.14, 'pitch': 0.22, 'dist': 10.0, 'pyaw': 0.0})
        print('errs', errs[:8], cerrs[:8], bad[:8], flush=True)
        await ctx.close()
        await br.close()

asyncio.run(main())

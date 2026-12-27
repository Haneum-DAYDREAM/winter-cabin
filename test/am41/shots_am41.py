"""am41 스크린샷 — 요청분 + 검증용.
usage: python3 test/am41/shots_am41.py [outdir] [local|live] [only,names]
  am41_attic_wide · am41_attic_right_wall · am41_attic_fireplace_cocoa · am41_attic_office
  am41_cabin_entry · am41_attic_entry · am41_taeyang_ball  (+ extras)
"""
import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

OUT = sys.argv[1] if len(sys.argv) > 1 else '/workspace/downloads'
NET = sys.argv[2] if len(sys.argv) > 2 else 'local'
ONLY = sys.argv[3].split(',') if len(sys.argv) > 3 else None
os.makedirs(OUT, exist_ok=True)

def want(n):
    return (ONLY is None) or (n in ONLY)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        # ---------- 데스크톱 세션 ----------
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1920, 'height': 800}, False, net=NET, ver=VER)
        # 1층 입장 직후 (시야 점검)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1300)
        if want('am41_cabin_entry'):
            await pg.screenshot(path=f'{OUT}/am41_cabin_entry.png'); print('shot am41_cabin_entry', flush=True)
        c1 = await pg.evaluate("() => { const W = window.__WT; return { pos: [W.player.pos.x, W.player.pos.y, W.player.pos.z], cam: [W.camera.position.x, W.camera.position.y, W.camera.position.z].map(v => +v.toFixed(2)), view: { yaw: W.view.yaw, pitch: W.view.pitch, dist: +W.view.dist.toFixed(2) } }; }")
        print('CABIN_ENTRY', json.dumps(c1), flush=True)
        # 2층 입장 직후
        await to_attic(pg, 1600)
        if want('am41_attic_entry'):
            await pg.screenshot(path=f'{OUT}/am41_attic_entry.png'); print('shot am41_attic_entry', flush=True)
        c2 = await pg.evaluate("() => { const W = window.__WT; return { pos: [W.player.pos.x, W.player.pos.y, W.player.pos.z], cam: [W.camera.position.x, W.camera.position.y, W.camera.position.z].map(v => +v.toFixed(2)), view: { yaw: W.view.yaw, pitch: W.view.pitch, dist: +W.view.dist.toFixed(2) }, taeyang: W.taeyangState(), ball: W.petBallState ? W.petBallState('attic') : null }; }")
        print('ATTIC_ENTRY', json.dumps(c2, ensure_ascii=False), flush=True)

        # ---- 정적 구도 촬영 ----
        if want('am41_attic_wide'):
            await snap(pg, f'{OUT}/am41_attic_wide.png', {'tx': 0.0, 'tz': -13.0, 'yaw': 0.0, 'pitch': 0.32, 'dist': 11.5, 'pyaw': 0.0})
        if want('am41_attic_right_wall'):
            await snap(pg, f'{OUT}/am41_attic_right_wall.png', {'tx': 15.0, 'tz': -12.0, 'yaw': -1.5708, 'pitch': -0.02, 'dist': 13.0, 'pyaw': 1.5708})
        if want('am41_attic_fireplace_cocoa'):
            await snap(pg, f'{OUT}/am41_attic_fireplace_cocoa.png', {'tx': 9.4, 'tz': -20.3, 'yaw': -0.16, 'pitch': 0.08, 'dist': 5.6, 'pyaw': 0.0})
        if want('am41_attic_office'):
            await snap(pg, f'{OUT}/am41_attic_office.png', {'tx': -17.5, 'tz': 2.4, 'yaw': 1.5708, 'pitch': 0.05, 'dist': 9.5, 'pyaw': -1.5708})
        if want('am41_office_south'):
            await snap(pg, f'{OUT}/am41_office_south.png', {'tx': 0.0, 'tz': 12.0, 'yaw': 3.1416, 'pitch': 0.12, 'dist': 6.0, 'pyaw': 0.0})
        if want('am41_office_desks'):
            await snap(pg, f'{OUT}/am41_office_desks.png', {'tx': 20.7, 'tz': 7.0, 'yaw': -1.5708, 'pitch': 0.12, 'dist': 8.5, 'pyaw': 1.5708})
        if want('am41_taeyang_ball'):
            await snap(pg, f'{OUT}/am41_taeyang_ball.png', {'tx': 2.5, 'tz': -4.6, 'yaw': -0.45, 'pitch': 0.30, 'dist': 5.2, 'pyaw': -2.0})
        if want('am41_attic_beds'):
            await snap(pg, f'{OUT}/am41_attic_beds.png', {'tx': 18.4, 'tz': -12.6, 'yaw': 0.22, 'pitch': 0.16, 'dist': 6.4, 'pyaw': 0.0})
        if want('am41_attic_karaoke_snack'):
            await snap(pg, f'{OUT}/am41_attic_karaoke_snack.png', {'tx': 17.5, 'tz': -20.5, 'yaw': 0.5, 'pitch': 0.14, 'dist': 7.5, 'pyaw': 2.6})
        if want('am41_attic_halligalli'):
            await snap(pg, f'{OUT}/am41_attic_halligalli.png', {'tx': 0.5, 'tz': -5.6, 'yaw': 0.0, 'pitch': 0.62, 'dist': 4.2, 'pyaw': 0.0})
        if want('am41_attic_office_front'):
            await snap(pg, f'{OUT}/am41_attic_office_front.png', {'tx': 14.0, 'tz': 6.0, 'yaw': 1.5708, 'pitch': 0.30, 'dist': 11.0, 'pyaw': -1.5708})
        print('errs', errs[:5], cerrs[:5], bad[:5], flush=True)
        await ctx.close()

        # ---------- 모바일 세로(아이폰) 입장 시야 ----------
        ctx2, pg2, errs2, cerrs2, bad2 = await open_page(br, {'width': 393, 'height': 852}, True, net=NET, ver=VER)
        await pg2.evaluate("() => window.__enterCabinForGame()")
        await pg2.wait_for_timeout(1300)
        if want('am41_cabin_entry_mobile'):
            await pg2.screenshot(path=f'{OUT}/am41_cabin_entry_mobile.png'); print('shot mobile cabin entry', flush=True)
        await to_attic(pg2, 1600)
        if want('am41_attic_entry_mobile'):
            await pg2.screenshot(path=f'{OUT}/am41_attic_entry_mobile.png'); print('shot mobile attic entry', flush=True)
        c3 = await pg2.evaluate("() => { const W = window.__WT; return { cam: [W.camera.position.x, W.camera.position.y, W.camera.position.z].map(v => +v.toFixed(2)), view: { yaw: W.view.yaw, pitch: W.view.pitch, dist: +W.view.dist.toFixed(2) } }; }")
        print('MOBILE_ATTIC_ENTRY', json.dumps(c3), flush=True)
        print('errs2', errs2[:5], cerrs2[:5], bad2[:5], flush=True)
        await ctx2.close()
        await br.close()

asyncio.run(main())

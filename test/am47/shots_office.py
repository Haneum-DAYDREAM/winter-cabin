import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am46')
import harness as H
from shot_util import canvas_shot
H.VER = '20261228am47'
OUT = '/workspace/tmp_am47/'

async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width': 1280, 'height': 800}, False)
        await H.to_cabin(pg, 500); await H.to_attic(pg, 1500)
        # 오피스: 직원 책상 쪽에서 사무실 안을 보기
        await pg.evaluate("() => window.__WT.atticSeed(0, 11.5, Math.PI)")
        await pg.wait_for_timeout(900)
        await pg.evaluate("() => { const v = window.__WT.view; v.yaw = 0.0; v.pitch = 0.26; v.dist = 12.2; window.__WT.snapCamera(); }")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=OUT + 'office_now.png')
        # 오피스 내부를 바라보는 샷 (동쪽 직원 책상 쪽)
        await pg.evaluate("() => window.__WT.atticSeed(4, 8.2, -1.57)")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { const v = window.__WT.view; v.yaw = -1.57; v.pitch = 0.22; v.dist = 10.5; window.__WT.snapCamera(); }")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=OUT + 'office_east.png')
        # 사무실 안 중앙에서 북동쪽(ESN 간판·대표 책상) 보기
        await pg.evaluate("() => window.__WT.atticSeed(0, 6.0, 0)")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { const v = window.__WT.view; v.yaw = 2.6; v.pitch = 0.24; v.dist = 11.0; window.__WT.snapCamera(); }")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=OUT + 'office_room.png')
        # 쉼터: 쉼터 한가운데에서 북쪽(창·벽난로) 보기
        await pg.evaluate("() => window.__WT.atticSeed(0, -9.5, 0)")
        await pg.wait_for_timeout(900)
        await pg.evaluate("() => { const v = window.__WT.view; v.yaw = Math.PI; v.pitch = 0.28; v.dist = 13.5; window.__WT.snapCamera(); }")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=OUT + 'shelter_now.png')
        st = await pg.evaluate("() => ({ mood: window.__WT.atticMood ? window.__WT.atticMood() : null, z: window.__WT.player.pos.z })")
        print('MOOD', json.dumps(st)[:600])
        print('ERRS', errs[:3], cerrs[:3])
        await br.close()
asyncio.run(main())

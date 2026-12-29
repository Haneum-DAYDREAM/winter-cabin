import sys, asyncio, json, math, os
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'shots/'
os.makedirs(SH, exist_ok=True)

def cam_from(cam, tgt):
    dx, dy, dz = cam[0]-tgt[0], cam[1]-tgt[1], cam[2]-tgt[2]
    d = math.sqrt(dx*dx+dy*dy+dz*dz)
    return {'tx': tgt[0], 'ty': tgt[1], 'tz': tgt[2], 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy/d), 'dist': d}

async def main():
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    OY = 220
    shots = [
        ('entrance_office', cam_from((-5.0, OY+4.2, 17.4), (-26.0, OY+3.9, 15.6)), 56, False),
        ('entrance_office_wide', cam_from((-2.0, OY+4.4, 11.6), (-26.0, OY+4.0, 8.8)), 64, False),
        ('inside_door', cam_from((-27.2, OY+2.8, 16.4), (-36.5, OY+2.5, 13.2)), 70, False),
        ('inside_mid', cam_from((-29.2, OY+3.2, 14.2), (-38.0, OY+2.8, 13.4)), 74, False),
        ('inside_top', cam_from((-28.3, OY+4.8, 15.6), (-34.0, OY+3.6, 13.6)), 76, False),
    ]
    for name, a, fov, hide in shots:
        a['hideDeer'] = hide
        await canvas_shot(pg, SH + name + '.png', a, fov=fov)
    print('errs', errs[:5], cerrs[:5])
    await br.close(); await p.stop()

asyncio.run(main())

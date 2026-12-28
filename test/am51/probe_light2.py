import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am51')
from am51_util import *
OWNER = 'omxdw1bhwqkcvsr26'

def cam_shot_args(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / dist), 'dist': dist}

SET_JS = """(c) => { const L = window.__WT.world.atticLightRefs;
  for (const [k, v] of Object.entries(c)) { const l = L[k]; if (!l) continue;
    if (v.i != null) l.intensity = v.i; if (v.d != null) l.distance = v.d; if (v.dc != null) l.decay = v.dc;
    if (v.pos) l.position.set(v.pos[0], v.pos[1], v.pos[2]); if (v.col) l.color.set(v.col); }
  return window.__WT.atticMood(); }"""

CONFIGS = {
 'A1': {'ambAttic': {'i': 9, 'd': 12.5, 'dc': 1.0, 'pos': [0, 5.5, 11.5], 'col': 0xffe8cc},
        'officeLight': {'i': 9, 'd': 12.5, 'dc': 1.0, 'pos': [-17.5, 5.5, 11.5], 'col': 0xffe2c0},
        'officeEastLight': {'i': 9, 'd': 12.5, 'dc': 1.0, 'pos': [17.5, 5.5, 11.5], 'col': 0xffe8cc}},
 'A2': {'ambAttic': {'i': 13, 'd': 12.5, 'dc': 1.0, 'pos': [0, 5.5, 11.5], 'col': 0xffe8cc},
        'officeLight': {'i': 13, 'd': 12.5, 'dc': 1.0, 'pos': [-17.5, 5.5, 11.5], 'col': 0xffe2c0},
        'officeEastLight': {'i': 13, 'd': 12.5, 'dc': 1.0, 'pos': [17.5, 5.5, 11.5], 'col': 0xffe8cc}},
 'B1': {'ambAttic': {'i': 18, 'd': 13.0, 'dc': 1.15, 'pos': [0, 6.5, 11.5], 'col': 0xffe8cc},
        'officeLight': {'i': 18, 'd': 13.0, 'dc': 1.15, 'pos': [-17.5, 6.5, 11.5], 'col': 0xffe2c0},
        'officeEastLight': {'i': 18, 'd': 13.0, 'dc': 1.15, 'pos': [17.5, 6.5, 11.5], 'col': 0xffe8cc}},
}

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        oy = await pg.evaluate("() => window.__WT.world.atticOriginY")
        await pg.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)"); await pg.wait_for_timeout(3000)
        m = await pg.evaluate("() => window.__WT.atticMood()")
        print('MOOD', m['exposure'], m['skyDimK'], flush=True)
        for name, c in CONFIGS.items():
            mm = await pg.evaluate(SET_JS, c)
            await pg.wait_for_timeout(300)
            await canvas_shot(pg, TMP + f'L2_{name}_shelter.png', cam_shot_args(4, oy + 2.6, -21, 2, oy + 4.7, -7.5), fov=62)
            await canvas_shot(pg, TMP + f'L2_{name}_to_office.png', cam_shot_args(10, oy + 2.6, 7, 8, oy + 4.4, -8), fov=62)
            await canvas_shot(pg, TMP + f'L2_{name}_office_west.png', cam_shot_args(10, oy + 2.7, 9.5, -19, oy + 5.2, 1.0), fov=62)
            await canvas_shot(pg, TMP + f'L2_{name}_office_south.png', cam_shot_args(6, oy + 2.4, 9.5, 2, oy + 5.5, 19.5), fov=66)
        print('errs', len(errs), errs[:3], cerrs[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

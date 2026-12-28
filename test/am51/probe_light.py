import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am51')
from am51_util import *
OWNER = 'omxdw1bhwqkcvsr26'

def cam_shot_args(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / dist), 'dist': dist}

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        oy = await pg.evaluate("() => window.__WT.world.atticOriginY")
        # keep player in shelter so zone logic = shelter (am46 office lights, exposure 0.84, sky 0.13)
        await pg.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)"); await pg.wait_for_timeout(800)
        m = await pg.evaluate("() => window.__WT.atticMood()")
        print('MOOD_shelterzone', json.dumps({'exp': m['exposure'], 'sky': m['skyDimK'], 'lights': m['lights']}), flush=True)
        await canvas_shot(pg, TMP + 'L0_shelter_to_office_am46.png', cam_shot_args(10, oy + 2.6, 7, 8, oy + 4.4, -8), fov=62)
        await canvas_shot(pg, TMP + 'L0_office_from_south_am46.png', cam_shot_args(6, oy + 2.4, 9.5, 2, oy + 5.5, 19.5), fov=66)
        await canvas_shot(pg, TMP + 'L0_office_from_west_am46.png', cam_shot_args(10, oy + 2.7, 9.5, -19, oy + 5.2, 1.0), fov=62)
        # candidate: lower office lights
        cands = {
            'C1': {'amb': 320, 'w': 210, 'e': 235},
            'C2': {'amb': 260, 'w': 170, 'e': 190},
            'C3': {'amb': 380, 'w': 250, 'e': 280},
        }
        for name, c in cands.items():
            await pg.evaluate("""(c) => { const L = window.__WT.world.atticLightRefs; L.ambAttic.intensity = c.amb; L.officeLight.intensity = c.w; L.officeEastLight.intensity = c.e; }""", c)
            await pg.wait_for_timeout(300)
            await canvas_shot(pg, TMP + f'L_{name}_to_office.png', cam_shot_args(10, oy + 2.6, 7, 8, oy + 4.4, -8), fov=62)
            await canvas_shot(pg, TMP + f'L_{name}_office_south.png', cam_shot_args(6, oy + 2.4, 9.5, 2, oy + 5.5, 19.5), fov=66)
            await canvas_shot(pg, TMP + f'L_{name}_office_west.png', cam_shot_args(10, oy + 2.7, 9.5, -19, oy + 5.2, 1.0), fov=62)
        print('errs', len(errs), errs[:3], cerrs[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

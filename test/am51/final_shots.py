import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am51')
from am51_util import *
OWNER = 'omxdw1bhwqkcvsr26'

def cam_shot_args(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / dist), 'dist': dist}

async def shot(pg, path, a, fov=None, tries=4):
    for _ in range(tries):
        await canvas_shot(pg, path, a, fov=fov)
        try:
            im = Image.open(path).convert('L')
            if sum(im.resize((32, 20)).getdata()) / 640 > 8: return True
        except Exception:
            pass
        await pg.wait_for_timeout(500)
    print('SHOT_DARK', path, flush=True); return False

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
        # outdoor night shot (before entering attic)
        await shot(pg, TMP + 'plaza_night.png', cam_shot_args(0, 4.0, -6.0, 0, 14.0, 34.0), fov=64)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2200)
        oy = await pg.evaluate("() => window.__WT.world.atticOriginY")
        await pg.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)"); await pg.wait_for_timeout(1200)
        await shot(pg, DL + 'am51_light_from_shelter.png', cam_shot_args(2.0, oy + 2.0, 3.0, -2.0, oy + 4.6, -17.0), fov=68)
        await shot(pg, TMP + 'office_p1.png', cam_shot_args(-6.0, oy + 1.4, 9.0, 23.5, oy + 7.4, 17.4), fov=80)
        await shot(pg, TMP + 'office_p2.png', cam_shot_args(-21.5, oy + 1.6, 9.4, -5.5, oy + 4.4, 14.0), fov=60)
        await shot(pg, TMP + 'office_p3.png', cam_shot_args(-4.0, oy + 1.4, 10.6, -9.5, oy + 3.6, 17.5), fov=58)
        vcat([TMP + 'office_p1.png', TMP + 'office_p2.png'], DL + 'am51_light_from_office.png')
        await shot(pg, DL + 'am51_galaga_desk.png', cam_shot_args(18.8, oy + 1.45, 6.8, 17.9, oy + 2.1, 9.7), fov=50)
        await shot(pg, DL + 'am51_album_castle.png', cam_shot_args(-4.0, oy + 0.62, 12.0, -4.2, oy + 2.8, 15.4), fov=50)
        print('ERRS', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

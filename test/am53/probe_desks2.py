import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am53')
from am53_util import *

def cam(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / dist), 'dist': dist}

async def shot(pg, path, a, fov=None):
    for _ in range(3):
        await canvas_shot(pg, path, a, fov=fov)
        try:
            im = Image.open(path).convert('L')
            if sum(im.resize((32, 20)).getdata()) / 640 > 8:
                return
        except Exception:
            pass
        await pg.wait_for_timeout(400)

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner='omxdw1bhwqkcvsr26')
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(700)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2400)
        oy = await pg.evaluate("() => window.__WT.world.atticOriginY")
        await pg.evaluate("() => window.__WT.atticSeed(14.6, 9.6, 0)"); await pg.wait_for_timeout(700)
        r = await pg.evaluate("""() => { const W = window.__WT;
          const cols = (W.atticColliders() || []).filter(function (c) { return c.x > 8 && c.x < 24 && c.z > 1 && c.z < 9; });
          const mon = (W.attMonitors ? W.attMonitors() : []).map(function (m) { return { k: m.kind, x: +m.deskX.toFixed(2), z: +m.deskZ.toFixed(2) }; });
          return { cols: cols, mon: mon }; }""")
        print('DESK_COLS', json.dumps(r, ensure_ascii=False), flush=True)
        await shot(pg, TMP + 'desks_aerial53.png', cam(14.2, oy + 0.6, 5.4, 14.4, oy + 8.6, 12.8), fov=62)
        await shot(pg, TMP + 'desks_front53.png', cam(14.2, oy + 1.2, 5.0, 14.2, oy + 3.4, 14.2), fov=64)
        hcat([TMP + 'desks_aerial53.png', TMP + 'desks_front53.png'], DL + 'am53_desks_align.png')
        print('ERRS', len(errs), errs[:2], len(cerrs), cerrs[:2], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())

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
        info = await pg.evaluate("""() => { const W = window.__WT.world; return {
            desks: W.atticOfficeDecor.desks.map(d => ({x:d.x,z:d.z,hw:d.hw,hd:d.hd,chairX:d.chairX,chairZ:d.chairZ,rotY:d.rotY,monitor:d.monitor,label:d.label})),
            plants: W.atticOfficeDecor.plants, boxes: W.atticOfficeDecor.boxes,
            chairSeat: W.atticChairSeat, chairPos: [W.atticChairPos.x, W.atticChairPos.z],
            fridge: [W.atticFridge.pos.x, W.atticFridge.pos.z, W.atticFridge.stand.x, W.atticFridge.stand.z, W.atticFridge.front.x, W.atticFridge.front.z],
            ice: [W.atticIceCream.pos.x, W.atticIceCream.pos.z],
            frames: (W.atticGalleryFrames||[]).length,
            colliders: W.atticColliders.filter(c=> c.z>=-1 || c.type==='box').slice(0,30)
        }; }""")
        print('INFO', json.dumps(info, ensure_ascii=False)[:3000], flush=True)
        # user-like view: camera in office looking north toward partition
        await pg.evaluate("() => window.__WT.atticSeed(13, 12, Math.PI)")
        await pg.wait_for_timeout(500)
        await canvas_shot(pg, TMP + 'p_userlike.png', cam_shot_args(14, oy + 1.6, 5.5, 14.5, oy + 5.2, 14.5), fov=62)
        # wide office from west looking east (am50 v3)
        await canvas_shot(pg, TMP + 'p_office_w.png', cam_shot_args(10, oy + 2.7, 9.5, -19, oy + 5.2, 1.0), fov=62)
        # top-down map of office
        await canvas_shot(pg, TMP + 'p_top.png', cam_shot_args(0, oy + 0.1, 10.0, 0.01, oy + 42, 10.1), fov=50)
        # desks close
        await canvas_shot(pg, TMP + 'p_desks.png', cam_shot_args(15.0, oy + 1.2, 6.0, 9.0, oy + 4.4, 12.5), fov=58)
        print('errs', len(errs), errs[:3], cerrs[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

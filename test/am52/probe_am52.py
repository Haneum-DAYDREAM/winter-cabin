import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am52')
from am52_util import *

OWNER = 'omxdw1bhwqkcvsr26'

def cam(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx*dx + dy*dy + dz*dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy/dist), 'dist': dist}

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
        oy1 = await pg.evaluate("() => window.__WT.world.roomOriginY")
        # 1F pet corner aerial
        await canvas_shot(pg, TMP + 'p_1f_petcorner.png', cam(15.5, oy1 + 0.5, -8.5, 18.5, oy1 + 11.0, -2.5), fov=62)
        await canvas_shot(pg, TMP + 'p_1f_pet_top.png', {'tx': 15.5, 'ty': oy1, 'tz': -8.5, 'yaw': 0.0, 'pitch': 1.45, 'dist': 16}, fov=62)
        lay = await pg.evaluate("""() => { const W = window.__WT.world;
            const cols = (W.colliders||[]).filter(c => c.x > 8 && c.x < 24 && c.z > -18 && c.z < -2).map(c => ({t:c.type, x:+c.x.toFixed(2), z:+c.z.toFixed(2), r:c.r, hw:c.hw, hd:c.hd, rot:c.rot}));
            return { colliders: cols, pet: window.__WT.cabinLayout().petCorner, balls: window.__WT.petBalls ? null : null, cabin: window.__WT.cabinLayout() }; }""")
        print('1F_LAYOUT', json.dumps(lay, ensure_ascii=False)[:2600], flush=True)
        # attic
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2500)
        oy = await pg.evaluate("() => window.__WT.world.atticOriginY")
        desks = await pg.evaluate("""() => window.__WT.world.atticOfficeDecor.desks.map(d => ({x:d.x,z:d.z,hw:d.hw,hd:d.hd,chairX:d.chairX,chairZ:d.chairZ,rotY:d.rotY,faceX:d.faceX,faceZ:d.faceZ,label:d.label,monitor:d.monitor}))""")
        print('DESKS', json.dumps(desks), flush=True)
        alc = await pg.evaluate("""() => { const a = window.__WT.world.atticAlbumCastle; return a ? {x:a.x,z:a.z,hw:a.hw,hd:a.hd,topY:a.topY,radius:a.radius, scale:a.group.scale.x, pos:a.group.position.toArray()} : null; }""")
        print('CASTLE', json.dumps(alc), flush=True)
        cols = await pg.evaluate("""() => (window.__WT.world.atticColliders||[]).filter(c => c.x > 3 && c.x < 23 && c.z > 1 && c.z < 20).map(c => ({t:c.type, x:+c.x.toFixed(2), z:+c.z.toFixed(2), r:c.r, hw:c.hw, hd:c.hd, rot:c.rot}))""")
        print('ATTIC_COLS_E', json.dumps(cols), flush=True)
        boxes = await pg.evaluate("() => window.__WT.world.atticOfficeDecor.boxes")
        print('BOXES', json.dumps(boxes), flush=True)
        # aerial desk shot (top down-ish from south)
        await pg.evaluate("() => window.__WT.atticSeed(0, 9.5, Math.PI)"); await pg.wait_for_timeout(600)
        await canvas_shot(pg, TMP + 'p_desks_aerial.png', cam(14.6, oy + 0.6, 6.5, 14.8, oy + 12.5, 12.5), fov=60)
        await canvas_shot(pg, TMP + 'p_desks_front.png', cam(14.6, oy + 1.2, 6.5, 14.6, oy + 3.8, 16.0), fov=62)
        await canvas_shot(pg, TMP + 'p_castle_area.png', cam(2.0, oy + 0.8, 15.0, 2.0, oy + 9.5, 10.5), fov=66)
        await canvas_shot(pg, TMP + 'p_castle_floor.png', cam(3.0, oy + 0.5, 17.0, 3.0, oy + 12.0, 11.0), fov=62)
        await canvas_shot(pg, TMP + 'p_boxes.png', cam(7.5, oy + 1.0, 17.5, 6.5, oy + 3.0, 13.0), fov=60)
        print('ERRS', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

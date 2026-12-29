import sys, asyncio, json, os, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am58')
from am58_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'
SH = '/workspace/tmp_am58/shots/'
os.makedirs(SH, exist_ok=True)


def cam_from(cam, tgt):
    dx, dy, dz = cam[0]-tgt[0], cam[1]-tgt[1], cam[2]-tgt[2]
    d = math.sqrt(dx*dx+dy*dy+dz*dz)
    return {'tx': tgt[0], 'ty': tgt[1], 'tz': tgt[2], 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy/d), 'dist': d}


async def hide_npcs(pg, hide=True):
    await pg.evaluate("""(hide) => { const W=window.__WT; if (hide) { window.__hidN = []; W.scene.traverse(o => { if ((o.name==='hongRoot'||o.name==='yoonRoot') && o.visible) { o.visible=false; window.__hidN.push(o); } }); } else { for (const o of (window.__hidN||[])) o.visible=true; window.__hidN=[]; } }""", hide)


async def shot_cam(pg, path, cam, tgt, fov=60, hide_deer=False, hide_npc=True):
    if hide_npc: await hide_npcs(pg, True)
    a = cam_from(cam, tgt); a['hideDeer'] = hide_deer
    await canvas_shot(pg, path, a, fov=fov)
    if hide_npc: await hide_npcs(pg, False)


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 942, 'height': 1500}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    OY = 220
    # 1) office view like the phone photo (portrait-ish)
    await shot_cam(pg, SH + 'office_a.png', (-12.5, OY + 4.4, 17.2), (-26.0, OY + 4.6, 12.6), fov=62)
    await shot_cam(pg, SH + 'office_b.png', (-9.0, OY + 4.6, 16.3), (-26.0, OY + 5.0, 12.0), fov=62)
    # 2) inside — from entrance looking into the wider room
    await shot_cam(pg, SH + 'inside_1.png', (-25.0, OY + 3.4, 16.6), (-37.0, OY + 2.8, 12.0), fov=72)
    await shot_cam(pg, SH + 'inside_2.png', (-27.2, OY + 3.2, 18.2), (-39.0, OY + 3.4, 9.0), fov=76)
    await shot_cam(pg, SH + 'inside_up.png', (-28.0, OY + 3.0, 17.0), (-36.0, OY + 6.5, 12.4), fov=80)
    await shot_cam(pg, SH + 'inside_3.png', (-38.0, OY + 2.6, 17.6), (-30.0, OY + 2.6, 8.0), fov=76)
    # 3) straight path: entrance -> tray
    await shot_cam(pg, SH + 'path_1.png', (-26.2, OY + 2.0, 16.6), (-43.5, OY + 1.9, 16.6), fov=62)
    await shot_cam(pg, SH + 'path_2.png', (-20.0, OY + 3.2, 16.6), (-43.0, OY + 1.4, 16.6), fov=50)
    print('ERRS', errs[:3], cerrs[:3], bad[:3], flush=True)
    await ctx.close(); await br.close(); await p.stop()

asyncio.run(main())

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
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1200, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    await pg.evaluate("""() => { const W=window.__WT; W.scene.traverse(o => { if (o.name==='hongRoot'||o.name==='yoonRoot') o.visible=false; }); }""")
    # put player near the west wall as in IMG_7115
    await pg.evaluate("""() => { const W=window.__WT; W.player.pos.set(-20.5, 220.04, -12.6); W.player.baseY=220.04; W.player.yaw=1.4; W.player.targetYaw=1.4; W.view.yaw=1.45; W.view.pitch=0.12; W.view.dist=8.5; W.view.target.set(-25.9, 224.0, -12.6); }""")
    await pg.wait_for_timeout(500)
    # find v08
    g = await pg.evaluate("() => window.__WT.atticGallery()")
    print('idx', g['idx'], 'scales', g['scales'][8:11])
    # step frame 9 until wide video
    for _ in range(60):
        g = await pg.evaluate("() => window.__WT.atticGallery()")
        c = g['cur'][9]
        if c['t'] == 'v' and c['w'] > c['h']: break
        await pg.evaluate("() => window.__WT.atticGalleryNext(9)")
    print('frame9 now', await pg.evaluate("() => ({scale: window.__WT.atticGallery().scales[9], cur: window.__WT.atticGallery().cur[9], frames: window.__WT.atticFrames()})"))
    await pg.wait_for_timeout(1200)
    vp = await pg.evaluate("() => window.__WT.atticGallery().videosPlaying")
    print('videosPlaying', vp)
    await canvas_shot(pg, SH + 'frame9_wide.png', cam_from((-16.0, 224.4, -12.0), (-26.0, 224.9, -12.4)), fov=58)
    # now force next (photo/portrait) and compare
    await pg.evaluate("() => window.__WT.atticGalleryNext(9)")
    await pg.wait_for_timeout(600)
    print('frame9 next', await pg.evaluate("() => ({scale: window.__WT.atticGallery().scales[9], cur: window.__WT.atticGallery().cur[9]})"))
    await canvas_shot(pg, SH + 'frame9_next.png', cam_from((-16.0, 224.4, -12.0), (-26.0, 224.9, -12.4)), fov=58)
    print('errs', errs[:4], cerrs[:4])
    await br.close(); await p.stop()

asyncio.run(main())

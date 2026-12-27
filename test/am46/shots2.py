import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
from shot_util import canvas_shot
H.VER = '20261228am46'
TMP = '/workspace/work/haneum-winter-cabin-git/test/am46/'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        await H.to_cabin(pg, 500); await H.to_attic(pg, 1800)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.world.atticFridge && (window.__WT.world.atticFridge.target = 0); }")
        # 1) ice cream sticker close-up (front +x face of freezer at -24.85,13.9 -> sticker at x -24.41, y 220.42, z 13.9)
        await canvas_shot(pg, TMP+'c_sticker.png', {'tx':-24.42,'ty':220.44,'tz':13.9,'yaw':1.5708,'pitch':0.02,'dist':1.55,'hideDeer':True}, fov=42)
        # 2) sneak eat with cone in hand: player at (-23.2,13.9) facing -x (freezer)
        await pg.evaluate("() => window.__WT.atticSeed(-23.2, 13.9, -1.5708)")
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        for _ in range(40):
            await pg.wait_for_timeout(200)
            st = await pg.evaluate("() => window.__WT.iceStealState()")
            if st['animT'] and st['animT'] > 0.85: break
        print('steal state', st)
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z]")
        await canvas_shot(pg, TMP+'c_cone.png', {'tx':pp[0],'ty':pp[1]+1.1,'tz':pp[2],'yaw':-1.5708-0.35,'pitch':0.12,'dist':3.4,'hideDeer':False}, fov=46)
        await pg.evaluate("() => window.__WT.coneEatStop()")
        # 3) 15x frame: force frame 0 to a landscape item (prefer v08 video)
        r = await pg.evaluate("""() => { const W=window.__WT; for (let i=0;i<400;i++){ const c = String(W.atticGalleryCur()[0]||''); if (c.indexOf('v08')===0) break; W.atticGalleryNext(0); } return W.atticGalleryCur(); }""")
        print('gallery cur', r)
        await pg.wait_for_timeout(1500)
        await canvas_shot(pg, TMP+'d_frame_wide.png', {'tx':-15.25,'ty':225.5,'tz':-25.9,'yaw':0.0,'pitch':0.12,'dist':14.0,'hideDeer':True}, fov=52)
        await canvas_shot(pg, TMP+'d_frame_like.png', {'tx':-14.8,'ty':225.3,'tz':-25.9,'yaw':0.05,'pitch':0.2,'dist':9.0,'hideDeer':True}, fov=60)
        sc = await pg.evaluate("() => window.__WT.atticGallery().scales.slice(0,3)")
        st2 = await pg.evaluate("() => window.__WT.atticGallery().cur.slice(0,3)")
        print('scales', sc, 'cur', st2)
        print('errs', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())

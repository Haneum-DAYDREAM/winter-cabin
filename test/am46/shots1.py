import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
from shot_util import canvas_shot
from PIL import Image, ImageDraw, ImageFont
H.VER = '20261228am46'
OUT = '/workspace/downloads/'
TMP = '/workspace/work/haneum-winter-cabin-git/test/am46/'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        await H.to_cabin(pg, 500); await H.to_attic(pg, 2000)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.world.atticFridge && (window.__WT.world.atticFridge.target = 0); }")
        # advance monitor sim so both screens look alive
        await pg.evaluate("() => { for (let i=0;i<70;i++) window.__WT.world.atticOfficeMonitorTick(0.2); }")
        await pg.wait_for_timeout(500)
        print('mon', json.dumps(await pg.evaluate("() => window.__WT.attMonitors()")))
        # A: wide shot of the two desks from east (screens face east)
        await canvas_shot(pg, TMP+'a_wide.png', {'tx':19.1,'ty':221.75,'tz':7.7,'yaw':1.5708,'pitch':0.06,'dist':6.3,'hideDeer':True}, fov=58)
        # A2: pacman desk close
        await canvas_shot(pg, TMP+'a_pac.png', {'tx':19.0,'ty':221.62,'tz':4.6,'yaw':1.5708,'pitch':0.02,'dist':2.7,'hideDeer':True}, fov=46)
        # A3: tetris desk close
        await canvas_shot(pg, TMP+'a_tet.png', {'tx':19.0,'ty':221.62,'tz':10.8,'yaw':1.5708,'pitch':0.02,'dist':2.7,'hideDeer':True}, fov=46)
        # B1: office wide (bright)
        await canvas_shot(pg, TMP+'b_office.png', {'tx':2.0,'ty':222.2,'tz':8.5,'yaw':-1.1,'pitch':0.22,'dist':13.5,'hideDeer':True}, fov=58)
        # B2: shelter (warm)
        await canvas_shot(pg, TMP+'b_shelter.png', {'tx':0.0,'ty':222.0,'tz':-12.0,'yaw':0.0,'pitch':0.16,'dist':11.5,'hideDeer':True}, fov=58)
        # F: note-removed floor
        await canvas_shot(pg, TMP+'f_note.png', {'tx':-21.9,'ty':220.2,'tz':-22.9,'yaw':0.55,'pitch':0.5,'dist':5.2,'hideDeer':True}, fov=50)
        print('errs', errs[:5], cerrs[:5], bad[:5])
        print('world.atticNote', await pg.evaluate("() => typeof window.__WT.world.atticNote"))
        await br.close()
asyncio.run(main())

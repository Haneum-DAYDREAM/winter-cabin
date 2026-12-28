import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am48')
from am48_util import *
import numpy as np
from PIL import Image
OWNER = 'omxdw1bhwqkcvsr26'
def bright(p):
    a = np.asarray(Image.open(p).convert('RGB')); return round(float(a.mean()), 1)

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
        await pg.evaluate("() => { const W=window.__WT; W.taeyang.task=null; W.taeyang.petT=-1; W.taeyangPut(15.2, -9.15, 0); }")
        await pg.wait_for_timeout(200)
        await force_sleep(pg)
        await pg.wait_for_timeout(400)
        oy = await pg.evaluate("() => window.__WT.world.roomOriginY")
        await canvas_shot(pg, TMP + 'ty_front.png', {'tx':15.2,'ty':oy+0.42,'tz':-9.15,'yaw':-1.029,'pitch':0.20,'dist':4.6,'hideDeer':True}, fov=46)
        await canvas_shot(pg, TMP + 'ty_side.png', {'tx':15.2,'ty':oy+0.42,'tz':-9.15,'yaw':-1.029+1.5708,'pitch':0.12,'dist':4.8,'hideDeer':True}, fov=46)
        await canvas_shot(pg, TMP + 'ty_top.png', {'tx':15.2,'ty':oy+0.42,'tz':-9.15,'yaw':-1.029,'pitch':0.95,'dist':4.2,'hideDeer':True}, fov=46)
        b1 = [bright(TMP+'ty_front.png'), bright(TMP+'ty_side.png'), bright(TMP+'ty_top.png')]
        print('SHOTS cabin brightness', b1, flush=True)
        if min(b1) > 5: hcat([TMP + 'ty_front.png', TMP + 'ty_side.png', TMP + 'ty_top.png'], DL + 'am48_taeyang_cushion_fix.png')
        await pg.evaluate("() => window.__WT.taeyangWake()"); await pg.wait_for_timeout(400)

        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        for _ in range(25):
            mo = await pg.evaluate("() => window.__WT.atticMood()")
            if mo['exposure'] > 1.12 and mo['lights']['officeBright']: break
            await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.atticSeed(4, 8.2, -1.57)"); await pg.wait_for_timeout(700)
        await canvas_shot(pg, TMP + 'office_east.png', {'tx':4.0,'ty':221.15,'tz':8.2,'yaw':-1.57,'pitch':0.22,'dist':10.5,'hideDeer':True}, fov=62)
        b2 = bright(TMP+'office_east.png'); print('SHOTS office_east brightness', b2, flush=True)
        await pg.evaluate("() => window.__WT.atticSeed(0, 6.0, 0)"); await pg.wait_for_timeout(700)
        await canvas_shot(pg, TMP + 'office_room.png', {'tx':0.0,'ty':221.15,'tz':6.0,'yaw':2.6,'pitch':0.24,'dist':11.0,'hideDeer':True}, fov=62)
        b3 = bright(TMP+'office_room.png'); print('SHOTS office_room brightness', b3, flush=True)
        if min(b2, b3) > 5: hcat([TMP + 'office_east.png', TMP + 'office_room.png'], DL + 'am48_office_even_light.png')
        await canvas_shot(pg, DL + 'am48_esn_notice_bold.png', {'tx':-10.0,'ty':225.6,'tz':19.9,'yaw':3.14159,'pitch':0.0,'dist':5.4,'hideDeer':True}, fov=52)
        print('SHOTS notice brightness', bright(DL+'am48_esn_notice_bold.png'), flush=True)

        # 태양이 2층 핑크 쿠션·햇살 쿠션
        await pg.evaluate("() => { window.__WT.taeyang.task=null; window.__WT.taeyang.petT=-1; }")
        await force_sleep(pg, kind='cushion'); await pg.wait_for_timeout(400)
        mc = await pg.evaluate(MEASURE_JS)
        print('SHOTS attic cushion measure', json.dumps({k:mc[k] for k in ['root','bboxLocal','cushionPos','cushionTop','sleepSpot']}, ensure_ascii=False), flush=True)
        await canvas_shot(pg, TMP + 'ty_attic_cushion.png', {'tx':-23.7,'ty':220.40,'tz':-15.1,'yaw':1.40,'pitch':0.22,'dist':4.4,'hideDeer':True}, fov=46)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        for _ in range(15):
            w = await pg.evaluate("() => window.__WT.taeyangState()")
            if not w.get('sleeping') and w.get('headY', 0) > 0.7: break
            await pg.wait_for_timeout(300)
        await force_sleep(pg, kind='sun'); await pg.wait_for_timeout(400)
        ms = await pg.evaluate(MEASURE_JS)
        print('SHOTS attic sun measure', json.dumps({k:ms[k] for k in ['root','bboxLocal','sunPos','sunTop','sleepSpot']}, ensure_ascii=False), flush=True)
        await canvas_shot(pg, TMP + 'ty_attic_sun.png', {'tx':-21.95,'ty':220.30,'tz':-14.35,'yaw':1.42,'pitch':0.22,'dist':4.2,'hideDeer':True}, fov=46)
        b4 = [bright(TMP+'ty_attic_cushion.png'), bright(TMP+'ty_attic_sun.png')]
        print('SHOTS attic ty brightness', b4, flush=True)
        if min(b4) > 5: hcat([TMP + 'ty_attic_cushion.png', TMP + 'ty_attic_sun.png'], TMP + 'ty_attic_both.png')
        print('errs', len(errs), errs[:4], cerrs[:4])
        await br.close()
asyncio.run(main())

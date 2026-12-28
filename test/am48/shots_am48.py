import sys, asyncio, json, base64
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

        # 1) 폴라로이드 full-res 저장
        await pg.evaluate("() => window.__WT.teleport(64, -27.5)"); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { const b = document.getElementById('btn-photo'); if (b) b.click(); }")
        for _ in range(24):
            ok = await pg.evaluate("() => { const im = document.getElementById('photo-img'); return !!(im && im.src && im.src.startsWith('data:image') && im.naturalWidth > 800); }")
            if ok: break
            await pg.wait_for_timeout(500)
        await pg.wait_for_timeout(700)
        src = await pg.evaluate("() => document.getElementById('photo-img').src")
        if src and src.startswith('data:image/png;base64,'):
            open(DL + 'am48_polaroid_ivory_blue.png', 'wb').write(base64.b64decode(src.split(',', 1)[1]))
            im = Image.open(DL + 'am48_polaroid_ivory_blue.png')
            print('polaroid saved', im.size, flush=True)
            im.crop((0, int(im.size[1] * 0.78), im.size[0], im.size[1])).save(TMP + 'polaroid_title_crop.png')
        await pg.evaluate("() => { const b = document.getElementById('photo-close'); if (b) b.click(); }")
        await pg.wait_for_timeout(400)

        # 2) 1층 태양이 낮잠 (정면·측면·위)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
        await pg.evaluate("() => { const W=window.__WT; W.taeyang.task=null; W.taeyang.petT=-1; W.taeyangPut(15.2, -9.15, 0); }")
        await pg.wait_for_timeout(200)
        st = await force_sleep(pg)
        print('sleep state', st.get('sleeping'), st.get('sleepT'), st.get('headY'), flush=True)
        await pg.wait_for_timeout(500)
        m1 = await pg.evaluate(MEASURE_JS)
        print('cabin nap', json.dumps({k:m1[k] for k in ['root','bboxLocal','bboxRoom','cushionPos','cushionTop']}, ensure_ascii=False), flush=True)
        oy = await pg.evaluate("() => window.__WT.world.roomOriginY")
        await canvas_shot(pg, TMP + 'ty_front.png', {'tx':15.2,'ty':oy+0.42,'tz':-9.15,'yaw':-1.029,'pitch':0.20,'dist':4.6,'hideDeer':True}, fov=46)
        await canvas_shot(pg, TMP + 'ty_side.png', {'tx':15.2,'ty':oy+0.42,'tz':-9.15,'yaw':-1.029+1.5708,'pitch':0.12,'dist':4.8,'hideDeer':True}, fov=46)
        await canvas_shot(pg, TMP + 'ty_top.png', {'tx':15.2,'ty':oy+0.42,'tz':-9.15,'yaw':-1.029,'pitch':0.95,'dist':4.2,'hideDeer':True}, fov=46)
        print('cabin shots bright', bright(TMP+'ty_front.png'), bright(TMP+'ty_side.png'), bright(TMP+'ty_top.png'), flush=True)
        hcat([TMP + 'ty_front.png', TMP + 'ty_side.png', TMP + 'ty_top.png'], DL + 'am48_taeyang_cushion_fix.png')
        await pg.evaluate("() => window.__WT.taeyangWake()"); await pg.wait_for_timeout(400)

        # 3) 2층: 사무실 고른 조명 + 안내판 + 태양이 낮잠
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        for _ in range(30):
            mo = await pg.evaluate("() => window.__WT.atticMood()")
            if mo['exposure'] > 1.12 and mo['lights']['officeBright']: break
            await pg.wait_for_timeout(400)
        print('office mood', json.dumps(mo, ensure_ascii=False)[:400], flush=True)
        await pg.evaluate("() => window.__WT.atticSeed(4, 8.2, -1.57)"); await pg.wait_for_timeout(800)
        await canvas_shot(pg, TMP + 'office_east.png', {'tx':4.0,'ty':221.15,'tz':8.2,'yaw':-1.57,'pitch':0.22,'dist':10.5,'hideDeer':True}, fov=62)
        await pg.evaluate("() => window.__WT.atticSeed(0, 6.0, 0)"); await pg.wait_for_timeout(800)
        await canvas_shot(pg, TMP + 'office_room.png', {'tx':0.0,'ty':221.15,'tz':6.0,'yaw':2.6,'pitch':0.24,'dist':11.0,'hideDeer':True}, fov=62)
        print('office shots bright', bright(TMP+'office_east.png'), bright(TMP+'office_room.png'), flush=True)
        hcat([TMP + 'office_east.png', TMP + 'office_room.png'], DL + 'am48_office_even_light.png')
        await canvas_shot(pg, DL + 'am48_esn_notice_bold.png', {'tx':-10.0,'ty':225.6,'tz':19.9,'yaw':3.14159,'pitch':0.0,'dist':5.4,'hideDeer':True}, fov=52)
        print('notice bright', bright(DL+'am48_esn_notice_bold.png'), flush=True)

        # 4) 2층 태양이: 핑크 쿠션 & 햇살 미니방석
        await pg.evaluate("() => { window.__WT.taeyang.task=null; window.__WT.taeyang.petT=-1; }")
        st = await force_sleep(pg, kind='cushion')
        print('attic cushion sleep', st.get('sleeping'), st.get('sleepT'), st.get('headY'), flush=True)
        await pg.wait_for_timeout(500)
        mc = await pg.evaluate(MEASURE_JS)
        print('attic nap cushion', json.dumps({k:mc[k] for k in ['root','bboxLocal','bboxRoom','cushionPos','cushionTop','cushionR','sleepSpot']}, ensure_ascii=False), flush=True)
        await canvas_shot(pg, TMP + 'ty_attic_cushion.png', {'tx':-23.7,'ty':220.40,'tz':-15.1,'yaw':1.40,'pitch':0.22,'dist':4.4,'hideDeer':True}, fov=46)
        await pg.evaluate("() => window.__WT.taeyangWake()"); await pg.wait_for_timeout(400)
        # 웨이크가 반영될 때까지 잠시 대기(느린 렌더)
        for _ in range(15):
            w = await pg.evaluate("() => window.__WT.taeyangState()")
            if not w.get('sleeping') and w.get('headY', 0) > 0.7: break
            await pg.wait_for_timeout(300)
        st = await force_sleep(pg, kind='sun')
        print('attic sun sleep', st.get('sleeping'), st.get('sleepT'), st.get('headY'), flush=True)
        await pg.wait_for_timeout(500)
        ms = await pg.evaluate(MEASURE_JS)
        print('attic nap sun', json.dumps({k:ms[k] for k in ['root','bboxLocal','bboxRoom','sunPos','sunTop','sunR','sleepSpot']}, ensure_ascii=False), flush=True)
        await canvas_shot(pg, TMP + 'ty_attic_sun.png', {'tx':-21.95,'ty':220.30,'tz':-14.35,'yaw':1.42,'pitch':0.22,'dist':4.2,'hideDeer':True}, fov=46)
        print('attic ty shots bright', bright(TMP+'ty_attic_cushion.png'), bright(TMP+'ty_attic_sun.png'), flush=True)
        hcat([TMP + 'ty_attic_cushion.png', TMP + 'ty_attic_sun.png'], TMP + 'ty_attic_both.png')
        print('errs', len(errs), errs[:4], cerrs[:4])
        await br.close()
asyncio.run(main())

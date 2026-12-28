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
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
        await pg.evaluate("() => window.__WT.atticSeed(-21.4, -10.8, 0)"); await pg.wait_for_timeout(800)
        await pg.evaluate("() => { const W=window.__WT; W.taeyang.task=null; W.taeyang.petT=-1; }")
        await force_sleep(pg, kind='cushion'); await pg.wait_for_timeout(400)
        mc = await pg.evaluate(MEASURE_JS)
        print('E attic cushion', json.dumps({k:mc[k] for k in ['root','bboxLocal','bboxRoom','cushionPos','cushionTop','sleepSpot']}, ensure_ascii=False), flush=True)
        # 여러 카메라 각도로 시도 — 벽/소품 안에 들어가지 않는 각도 찾기
        cands = [
            ('a', {'tx':-23.7,'ty':220.42,'tz':-15.1,'yaw':0.62,'pitch':0.20,'dist':4.2}),
            ('b', {'tx':-23.7,'ty':220.42,'tz':-15.1,'yaw':1.05,'pitch':0.20,'dist':4.0}),
            ('c', {'tx':-23.7,'ty':220.42,'tz':-15.1,'yaw':0.2,'pitch':0.24,'dist':4.5}),
        ]
        best = None
        for nm, a in cands:
            pth = TMP + 'ty_ac_%s.png' % nm
            await canvas_shot(pg, pth, dict(a, hideDeer=True), fov=46)
            bb = bright(pth); print('E cushion cand', nm, bb, flush=True)
            if bb > 5: best = pth; break
        if best: Image.open(best).save(TMP + 'ty_attic_cushion.png')
        await pg.evaluate("() => window.__WT.taeyangWake()")
        for _ in range(15):
            w = await pg.evaluate("() => window.__WT.taeyangState()")
            if not w.get('sleeping') and w.get('headY', 0) > 0.7: break
            await pg.wait_for_timeout(300)
        await force_sleep(pg, kind='sun'); await pg.wait_for_timeout(400)
        ms = await pg.evaluate(MEASURE_JS)
        print('E attic sun', json.dumps({k:ms[k] for k in ['root','bboxLocal','bboxRoom','sunPos','sunTop','sleepSpot']}, ensure_ascii=False), flush=True)
        cands2 = [
            ('a', {'tx':-21.95,'ty':220.32,'tz':-14.35,'yaw':0.62,'pitch':0.20,'dist':3.9}),
            ('b', {'tx':-21.95,'ty':220.32,'tz':-14.35,'yaw':0.2,'pitch':0.24,'dist':4.2}),
        ]
        best2 = None
        for nm, a in cands2:
            pth = TMP + 'ty_as_%s.png' % nm
            await canvas_shot(pg, pth, dict(a, hideDeer=True), fov=46)
            bb = bright(pth); print('E sun cand', nm, bb, flush=True)
            if bb > 5: best2 = pth; break
        if best2: Image.open(best2).save(TMP + 'ty_attic_sun.png')
        if best and best2:
            hcat([TMP + 'ty_front.png', TMP + 'ty_side.png', TMP + 'ty_top.png'], TMP + 'row1.png')
            hcat([TMP + 'ty_attic_cushion.png', TMP + 'ty_attic_sun.png'], TMP + 'row2.png')
            vcat([TMP + 'row1.png', TMP + 'row2.png'], DL + 'am48_taeyang_cushion_fix.png')
        print('E errs', len(errs), errs[:4], len(cerrs), cerrs[:4])
        await br.close()
asyncio.run(main())

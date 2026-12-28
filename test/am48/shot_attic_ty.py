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
        for nm, a in [
            ('b', {'tx':-23.7,'ty':220.42,'tz':-15.1,'yaw':1.05,'pitch':0.20,'dist':4.0}),
            ('c', {'tx':-23.7,'ty':220.42,'tz':-15.1,'yaw':0.2,'pitch':0.24,'dist':4.5}),
            ('d', {'tx':-23.7,'ty':220.42,'tz':-15.1,'yaw':1.30,'pitch':0.26,'dist':3.6}),
        ]:
            pth = TMP + 'ty_ac_%s.png' % nm
            await canvas_shot(pg, pth, dict(a, hideDeer=True), fov=46)
            print(nm, bright(pth), flush=True)
        print('errs', errs[:3])
        await br.close()
asyncio.run(main())

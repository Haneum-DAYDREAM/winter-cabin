import sys, asyncio, os, shutil
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am63')
from am63_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'shots/'
DL = '/workspace/downloads/'


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2400)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1800)
    await pg.evaluate("() => { for (let i = 0; i < 46; i++) window.__WT.attMonTick(0.2); }")
    await pg.wait_for_timeout(200)
    await canvas_shot(pg, DL + 'am63_arcade_monitors.png', {'tx': 14.6, 'ty': 222.0, 'tz': 4.9, 'yaw': 0.0, 'pitch': 0.17, 'dist': 9.2, 'hideDeer': True}, fov=55)
    print('ERRS', errs[:3], cerrs[:3], bad[:3])
    await ctx.close(); await br.close(); await p.stop()
    shutil.copyfile(SH + 'galaga_play.png', DL + 'am63_arcade_galaga.png')
    print('copied galaga')

asyncio.run(main())

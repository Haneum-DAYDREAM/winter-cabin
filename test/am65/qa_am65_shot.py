import sys, asyncio, os
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am65')
from am65_util import *

OWNER = 'omxdw1bhwqkcvsr26'
OUT = '/workspace/downloads/am65_attic_popup.png'


async def wait_settled(pg, timeout=15):
    t0 = time.time()
    js = "() => { const e = document.getElementById('attic-arcade-notice'); if (!e || !e.classList.contains('on')) return true; const c = e.querySelector('.aan-card'); return (getComputedStyle(c).transform === 'none' && getComputedStyle(e).opacity === '1') ? true : null; }"
    while time.time() - t0 < timeout:
        if await pg.evaluate(js):
            return True
        await pg.wait_for_timeout(250)
    return False


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2400)
    await pg.evaluate("() => window.__WT.admSubmit('승이짱')")   # 실제 다락방 입장 경로(관리자 코드 → enterAttic)
    await pg.wait_for_timeout(700)
    settled = await wait_settled(pg)
    await pg.wait_for_timeout(900)
    st = await pg.evaluate("() => ({ inAttic: window.__WT.atticState().inAttic, on: document.getElementById('attic-arcade-notice').classList.contains('on'), msg: document.getElementById('attic-arcade-msg').textContent, errs: 0 })")
    await pg.screenshot(path=OUT)
    print('shot', OUT, 'settled', settled, st, 'errs', len(errs), len(cerrs), len(bad), flush=True)
    await ctx.close(); await br.close(); await p.stop()

asyncio.run(main())

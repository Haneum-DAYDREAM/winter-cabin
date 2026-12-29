import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *

OWNER = 'omxdw1bhwqkcvsr26'

async def main():
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    print('errs0', errs[:5], cerrs[:5])
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1900)
    st = await pg.evaluate("""() => { const W = window.__WT; return { jjim: W.jjimState(), ready: W.ready, errs: window.__lastErr || null,
        signs: (W.world.atticJjimSigns||[]).length, font: W.world.atticJjimFont }; }""")
    print(json.dumps(st, ensure_ascii=False)[:2500])
    print('errs', errs[:8], cerrs[:8], bad[:8])
    await br.close(); await p.stop()

asyncio.run(main())

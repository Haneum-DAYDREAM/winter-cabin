import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am50')
from am50_util import *

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner='omxdw1bhwqkcvsr26')
        print('load errs', len(errs), errs[:8], cerrs[:8], bad[:3])
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2000)
        info = await pg.evaluate("""() => ({desks: window.__WT.attDesks(), cols: window.__WT.atticColliders().filter(c => (c.x>9&&c.x<20&&c.z<12)).slice(0,12), mood: window.__WT.atticMood(), state: window.__WT.state.inAttic, adminPanel: (document.getElementById('admin-panel')||{}).className})""")
        print('info', json.dumps(info, ensure_ascii=False)[:3000])
        print('after errs', len(errs), errs[:8], cerrs[:8])
        await br.close()
asyncio.run(main())

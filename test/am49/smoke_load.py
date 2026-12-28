import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am49')
from am49_util import *

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner='omxdw1bhwqkcvsr26')
        print('load errs', len(errs), errs[:5], cerrs[:5], bad[:3])
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2000)
        info = await pg.evaluate("() => ({desks: window.__WT.attDesks(), snack: window.__WT.world.atticSnackCorner ? {x: window.__WT.world.atticSnackCorner.pos.x, z: window.__WT.world.atticSnackCorner.pos.z, top: window.__WT.world.atticSnackCorner.top, kids: window.__WT.world.atticSnackCorner.group.children.length} : null, state: window.__WT.state.inAttic})")
        print('info', json.dumps(info, ensure_ascii=False))
        print('after errs', len(errs), errs[:5], cerrs[:5])
        await br.close()
asyncio.run(main())

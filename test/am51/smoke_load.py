import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am51')
from am51_util import *
OWNER = 'omxdw1bhwqkcvsr26'

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        r = await pg.evaluate("""() => {
          const ap = document.getElementById('admin-panel'), mm = document.getElementById('admin-mode-modal');
          return { ready: !!(window.__WT && window.__WT.ready), adminPanelOpen: ap ? ap.classList.contains('open') : null,
            adminPanelOn: ap ? ap.classList.contains('on') : null, modalOpen: mm ? mm.classList.contains('open') : null,
            wtKeys: Object.keys(window.__WT || {}).length, gallery: !!(window.__WT && window.__WT.galleryAutoState) };
        }""")
        print('LOAD', json.dumps(r), flush=True)
        print('ERRS', len(errs), errs[:5], 'CERR', len(cerrs), cerrs[:5], 'BAD', len(bad), bad[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

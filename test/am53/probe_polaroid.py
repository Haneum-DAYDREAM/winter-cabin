import sys, asyncio, json, base64
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am53')
from am53_util import *

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner='omxdw1bhwqkcvsr26')
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.wait_for_timeout(600)
        # 보기 좋은 구도로 광장 한 컷
        await pg.evaluate("() => { const w = window.__WT.world; const t = w.tree.pos; window.__WT.teleport(t.x + 2, t.z + 14); }")
        await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__wcSi.photoOpen()")
        src = None
        for i in range(30):
            await pg.wait_for_timeout(700)
            st = await pg.evaluate("() => ({ open: !!document.getElementById('photo-sheet') && document.getElementById('photo-sheet').classList.contains('open'), cls: (document.getElementById('photo-sheet')||{}).className || '' })")
            src = await pg.evaluate("() => { const im = document.getElementById('photo-img'); return im && im.src && im.src.startsWith('data:image/png') ? im.src : null; }")
            if src: break
        print('PHOTO_STATE', json.dumps(st), 'got', bool(src), flush=True)
        if src:
            raw = base64.b64decode(src.split(',', 1)[1])
            open(DL + 'am53_polaroid_clean.png', 'wb').write(raw)
            print('saved', DL + 'am53_polaroid_clean.png', len(raw), flush=True)
        print('ERRS', len(errs), errs[:3], len(cerrs), cerrs[:3], len(bad), bad[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

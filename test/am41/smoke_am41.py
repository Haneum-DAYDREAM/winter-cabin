"""am41 빠른 스모크: 로컬 서버 → 부팅 → 1층/2층 입장 → 오류·상태 확인."""
import asyncio, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800})
        print('errs', errs[:10])
        print('cerrs', cerrs[:10])
        print('bad', bad[:10])
        ok = await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)")
        print('ready', ok)
        if ok:
            await to_cabin(pg, 1200)
            st = await pg.evaluate("() => { const W = window.__WT; return { keys: Object.keys(W).slice(0,80), pov: W.player ? {x: W.player.pos.x, y: W.player.pos.y, z: W.player.pos.z} : null, cam: W.camera ? {x:+W.camera.position.x.toFixed(2), y:+W.camera.position.y.toFixed(2), z:+W.camera.position.z.toFixed(2)} : null }; }")
            print('cabin', st)
            await pg.screenshot(path='test/am41/probe/smoke_cabin.png')
            await to_attic(pg, 1500)
            ac = await pg.evaluate("() => window.__WT.atticCozyState ? window.__WT.atticCozyState() : null")
            print('cozy', ac)
            gal = await pg.evaluate("() => window.__WT.atticGallery ? window.__WT.atticGallery() : null")
            print('gallery', gal)
            print('errs2', errs[:10])
            print('cerrs2', cerrs[:10])
            await pg.screenshot(path='test/am41/probe/smoke_attic.png')
        await br.close()

asyncio.run(main())

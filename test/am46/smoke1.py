import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        print('boot errs', errs[:6], cerrs[:6], bad[:6])
        await H.to_cabin(pg, 600); await H.to_attic(pg, 2000)
        await pg.wait_for_timeout(2500)
        r = await pg.evaluate("""() => { const W = window.__WT; return {
          monitors: W.attMonitors(), steps: W.world._monSteps, desks: W.attDesks(),
          lights: W.world.atticLightState(), exp: W.renderer.toneMappingExposure,
          sticker: W.iceSticker(), frames: W.atticFrames(), gallery: W.atticGallery().scales,
          snow: W.snowballZone(), errs: [] }; }""")
        print(json.dumps(r, ensure_ascii=False))
        print('after errs', errs[:5], cerrs[:5])
        await br.close()
asyncio.run(main())

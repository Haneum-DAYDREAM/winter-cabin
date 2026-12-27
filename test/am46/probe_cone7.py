import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
from shot_util import canvas_shot
from PIL import Image
H.VER = '20261228am46'
TMP = '/workspace/work/haneum-winter-cabin-git/test/am46/'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':640,'height':400}, False)
        await H.to_cabin(pg, 400); await H.to_attic(pg, 1000)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.world.atticFridge && (window.__WT.world.atticFridge.target = 0); }")
        await pg.evaluate("() => window.__WT.atticSeed(-22.6, 13.9, -1.5708)")
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        for _ in range(30):
            await pg.wait_for_timeout(200)
            st = await pg.evaluate("() => window.__WT.iceStealState()")
            if st['animT'] and st['animT'] > 0.85: break
        info = await pg.evaluate("""() => { const W = window.__WT; const V = W.camera.position.constructor; const c = W.deer.hand.children[W.deer.hand.children.length-1];
          c.traverse((o) => { if (o.isMesh && o.material && o.material.color && o.material.color.getHexString() === 'ff9fc8') { const p = new V(); o.getWorldPosition(p); window.__scoop = [+p.x.toFixed(2), +p.y.toFixed(2), +p.z.toFixed(2), o.material.emissiveIntensity]; } });
          return { scoop: window.__scoop, animT: W.iceStealState().animT }; }""")
        print('SCOOP', json.dumps(info))
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z]")
        await canvas_shot(pg, TMP+'c7.png', {'tx':pp[0],'ty':pp[1]+1.15,'tz':pp[2],'yaw':-2.15,'pitch':0.08,'dist':2.4,'hideDeer':False}, fov=46)
        await br.close()
asyncio.run(main())

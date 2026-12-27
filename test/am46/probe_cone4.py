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
        await pg.evaluate("() => window.__WT.atticSeed(-23.2, 13.9, -1.5708)")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        for _ in range(30):
            await pg.wait_for_timeout(200)
            st = await pg.evaluate("() => window.__WT.iceStealState()")
            if st['animT'] and st['animT'] > 0.85: break
        r = await pg.evaluate("""() => { const W = window.__WT; const hand = W.deer.hand; const c = hand.children[hand.children.length-1]; const out=[];
          c.traverse((o) => { if (o.isMesh) out.push([o.geometry.type, '#'+o.material.color.getHexString(), '#'+o.material.emissive.getHexString(), +o.material.emissiveIntensity.toFixed(2), o.material.type, o.material.toneMapped, o.material.visible, o.visible]); });
          return { vis: c.visible, kids: hand.children.length, out: out.slice(0, 10), emissiveMap: null }; }""")
        print('AT', json.dumps(r))
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z]")
        await canvas_shot(pg, TMP+'c4_a.png', {'tx':pp[0],'ty':pp[1]+1.15,'tz':pp[2],'yaw':-1.9,'pitch':0.05,'dist':2.2,'hideDeer':False}, fov=46)
        im = Image.open(TMP+'c4_a.png').convert('RGB'); w,h = im.size; print('size', w, h, 'center px', im.getpixel((w//2, int(h*0.52))), im.getpixel((w//2, int(h*0.6))))
        await pg.evaluate("""() => { const W = window.__WT; const hand = W.deer.hand; const c = hand.children[hand.children.length-1];
          c.traverse((o) => { if (o.isMesh && o.material) { o.material.emissiveIntensity = 3.0; o.material.needsUpdate = true; } }); }""")
        await canvas_shot(pg, TMP+'c4_b.png', {'tx':pp[0],'ty':pp[1]+1.15,'tz':pp[2],'yaw':-1.9,'pitch':0.05,'dist':2.2,'hideDeer':False}, fov=46)
        im = Image.open(TMP+'c4_b.png').convert('RGB'); print('boosted center px', im.getpixel((w//2, int(h*0.52))), im.getpixel((w//2, int(h*0.6))))
        await br.close()
asyncio.run(main())

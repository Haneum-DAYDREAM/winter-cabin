"""am42 — ESN 사무실 통창용 가로 와이드 단일 이미지(겨울 광장 야경) 캡처.

창문 비율 13.0 : 3.4 = 3.824:1 — 1536x402 로 렌더해서 저장.
usage: python3 test/am42/capture_pano.py
"""
import os, sys, json, asyncio, base64
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

OUT = '/workspace/work/haneum-winter-cabin-git/test/am42/probe'
os.makedirs(OUT, exist_ok=True)
W, H = 1536, 402     # 3.821:1 ≈ 13.0 : 3.4

SHOTS = [
    # name, pos(x,y,z), look(x,y,z), fov
    ('panoA', [0, 8.5, 31.0], [0, 6.0, 0.0], 72),
    ('panoB', [-20, 9.0, 24.0], [2, 5.0, -2.0], 74),
    ('panoC', [18.0, 8.0, 26.0], [-2, 5.5, -2.0], 76),
]

JS = """
(a) => { const W = window.__WT; const r = W.renderer, c = W.camera, s = W.scene;
  const old = { w: r.domElement.width, h: r.domElement.height, pr: r.getPixelRatio(), asp: c.aspect, fov: c.fov };
  try { W.deer.root.visible = false; } catch (e) {}
  r.setPixelRatio(1); r.setSize(%d, %d, false);
  c.aspect = %d / %d; c.fov = a.fov; c.updateProjectionMatrix();
  c.position.set(a.pos[0], a.pos[1], a.pos[2]);
  c.lookAt(a.look[0], a.look[1], a.look[2]);
  r.render(s, c);
  const url = r.domElement.toDataURL('image/jpeg', 0.9);
  r.setPixelRatio(old.pr); r.setSize(old.w, old.h, false);
  c.aspect = old.asp; c.fov = old.fov; c.updateProjectionMatrix();
  try { W.deer.root.visible = true; } catch (e) {}
  return { url, cam: c.position.toArray() };
}
""" % (W, H, W, H)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.wait_for_timeout(2500)
        for name, pos, look, fov in SHOTS:
            res = await pg.evaluate(JS, {'pos': pos, 'look': look, 'fov': fov})
            url = res['url']
            data = base64.b64decode(url.split(',', 1)[1])
            path = f'{OUT}/{name}.jpg'
            open(path, 'wb').write(data)
            print('saved', path, len(data), flush=True)
        print('errs', errs[:3], cerrs[:3], bad[:3], flush=True)
        await ctx.close()
        await br.close()

asyncio.run(main())

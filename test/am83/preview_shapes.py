"""am83 미리보기 — 동물 4종 + 하트 + 글자(2줄) 캔버스 미리보기 PNG 저장
usage: python3 test/am83/preview_shapes.py
"""
import os, sys, base64, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import *
from PIL import Image

OUT = '/workspace/tmp_am83/preview/'
os.makedirs(OUT, exist_ok=True)


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am83_prev', nick='승이(테스트)')
    await pg.wait_for_timeout(500)
    print('errs', errs[:3], 'cerrs', cerrs[:3], flush=True)
    imgs = []
    for kind in ['heart', 'cat', 'dog', 'mouse', 'deer']:
        url = await pg.evaluate("(k) => window.__party.nyShapeURL(k)", kind)
        path = OUT + f'shape_{kind}.png'
        open(path, 'wb').write(base64.b64decode(url.split(',', 1)[1]))
        imgs.append((kind, path))
    for key in ['bambiz', 'haneum']:
        url = await pg.evaluate("(k) => window.__party.nyCanvasURL(k)", key)
        path = OUT + f'text_{key}.png'
        open(path, 'wb').write(base64.b64decode(url.split(',', 1)[1]))
        imgs.append((key, path))
    await ctx.close(); await br.close(); await p.stop()
    # 480x480 도형 5종을 한 줄로 (어두운 밤하늘 배경 합성)
    tiles = []
    for name, path in imgs[:5]:
        im = Image.open(path).convert('RGBA')
        bg = Image.new('RGBA', im.size, (8, 10, 24, 255))
        bg.alpha_composite(im)
        tiles.append(bg.convert('RGB'))
    W = sum(t.width for t in tiles) + 10 * (len(tiles) + 1)
    out = Image.new('RGB', (W, 480 + 20), (8, 10, 24))
    x = 10
    for t in tiles:
        out.paste(t, (x, 10)); x += t.width + 10
    out.save(OUT + 'shapes_row.png')
    # 글자 2종
    rows = []
    for name, path in imgs[5:]:
        im = Image.open(path).convert('RGBA')
        bg = Image.new('RGBA', im.size, (8, 10, 24, 255))
        bg.alpha_composite(im)
        rows.append(bg.convert('RGB'))
    out2 = Image.new('RGB', (960, 360 * 2 + 30), (8, 10, 24))
    out2.paste(rows[0], (0, 10)); out2.paste(rows[1], (0, 380))
    out2.save(OUT + 'texts.png')
    print('done', OUT)

asyncio.run(main())

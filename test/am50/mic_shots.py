import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am50')
from am50_util import *
from PIL import Image, ImageDraw, ImageFont
import numpy as np
OWNER = 'omxdw1bhwqkcvsr26'
FONT = '/workspace/scratch_msgbook_v34/fonts/NanumGothic-Bold.ttf'
DL = '/workspace/downloads/'


def cam_shot_args(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / dist), 'dist': dist}


async def shot(pg, path, a, fov=None, tries=4):
    if fov:
        await pg.evaluate("(f) => { const c = window.__WT.camera; c.fov = f; c.updateProjectionMatrix(); }", fov)
    for i in range(tries):
        url = await pg.evaluate(RENDER_JS, a)
        if url and not url.startswith('ERR'):
            raw = base64.b64decode(url.split(',', 1)[1])
            open(path, 'wb').write(raw)
            arr = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
            if float(arr.mean()) > 1.0:
                print('shot', path, round(float(arr.mean()), 1), flush=True)
                return True
        await pg.wait_for_timeout(700)
    print('SHOT ERR', path, flush=True)
    return False


def labeled(paths, labels, out, pad=16, bar=56, bg=(18, 20, 28), fg=(240, 240, 245)):
    ims = [Image.open(p).convert('RGB') for p in paths]
    f = ImageFont.truetype(FONT, 30)
    w = sum(i.width for i in ims) + pad * (len(ims) + 1)
    h = max(i.height for i in ims) + bar + pad * 2
    canvas = Image.new('RGB', (w, h), bg)
    d = ImageDraw.Draw(canvas)
    x = pad
    for im, lb in zip(ims, labels):
        d.rectangle([x, pad, x + im.width, pad + bar - 8], fill=(34, 38, 52))
        d.text((x + 16, pad + 6), lb, font=f, fill=fg)
        canvas.paste(im, (x, pad + bar))
        x += im.width + pad
    canvas.save(out)
    print('composed', out, canvas.size, flush=True)


async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        kp = await pg.evaluate("() => ({k: window.__WT.world.atticKaraoke.pos})")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.5, p.z - 1.8, Math.PI)", kp['k']); await pg.wait_for_timeout(700)
        await pg.evaluate("() => { if (!window.__WT.karaokeSingState().on) window.__WT.karaokeSingToggle(); }")
        await pg.wait_for_timeout(1000)
        ks = await pg.evaluate("() => window.__WT.karaokeSingState()")
        print('KARAOKE', json.dumps({'on': ks.get('on'), 'line': ks.get('lastLine'), 'bub': ks.get('bubbles')}, ensure_ascii=False), flush=True)
        rp = await pg.evaluate("() => { const W = window.__WT; return { x: W.deer.root.position.x, y: W.deer.root.position.y, z: W.deer.root.position.z, yaw: W.deer.root.rotation.y }; }")
        fx, fz = math.sin(rp['yaw']), math.cos(rp['yaw']); rx, rz = math.cos(rp['yaw']), -math.sin(rp['yaw'])
        ok = await shot(pg, TMP + 'v6_mic_front.png', cam_shot_args(rp['x'], rp['y'] + 1.32, rp['z'], rp['x'] + fx * 2.4, rp['y'] + 1.5, rp['z'] + fz * 2.4), fov=50)
        ok2 = await shot(pg, TMP + 'v7_mic_quarter.png', cam_shot_args(rp['x'], rp['y'] + 1.32, rp['z'], rp['x'] + fx * 1.75 + rx * 1.45, rp['y'] + 1.72, rp['z'] + fz * 1.75 + rz * 1.45), fov=50)
        ok3 = await shot(pg, TMP + 'v8_mic_side.png', cam_shot_args(rp['x'], rp['y'] + 1.32, rp['z'], rp['x'] + rx * 2.6 + fx * 0.25, rp['y'] + 1.5, rp['z'] + rz * 2.6 + fz * 0.25), fov=50)
        if ok and ok2 and ok3:
            labeled([TMP + 'v6_mic_front.png', TMP + 'v7_mic_quarter.png', TMP + 'v8_mic_side.png'],
                    ['🎤 정면 — 마이크가 얼굴 앞·바깥 (안 파묻힘)', '🎤 45° — 얼굴 타원체 밖 norm≈1.4', '🎤 측면 — 손 앞쪽으로 빠짐'],
                    DL + 'am50_mic_position.png')
        print('errs', len(errs), errs[:3], cerrs[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

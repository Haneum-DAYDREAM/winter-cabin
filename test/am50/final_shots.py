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
        await pg.wait_for_timeout(600)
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
        oy = await pg.evaluate("() => window.__WT.world.atticOriginY")
        # ---- ① 놀이방 안 · ② 놀이방에서 본 사무실 (k = 0) ----
        await pg.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)")
        await pg.wait_for_timeout(400)
        await shot(pg, TMP + 'v1_shelter.png', cam_shot_args(4, oy + 2.6, -21, 2, oy + 4.7, -7.5), fov=62)
        await shot(pg, TMP + 'v2_to_office.png', cam_shot_args(10, oy + 2.6, 7, 8, oy + 4.4, -8), fov=62)
        m0 = await pg.evaluate("() => window.__WT.atticMood()")
        print('MOOD0', json.dumps({'k': m0['zoneK'], 'exp': m0['exposure'], 'sky': m0['skyDimK'], 'ambAttic': m0['lights']['ambAttic'], 'shelter': m0['lights']['shelterLight']}), flush=True)
        # ---- ③ ESN 사무실 안 (k = 1) ----
        await pg.evaluate("() => window.__WT.atticSeed(4, 9, 0)")
        m1 = None
        for _ in range(90):
            await pg.wait_for_timeout(500)
            m1 = await pg.evaluate("() => window.__WT.atticMood()")
            if m1['zoneK'] > 0.985: break
        print('MOOD1', json.dumps({'k': m1['zoneK'], 'exp': m1['exposure'], 'sky': m1['skyDimK'], 'ambAttic': m1['lights']['ambAttic'], 'shelter': m1['lights']['shelterLight'], 'atticAmb': m1['lights']['atticAmb']}), flush=True)
        await shot(pg, TMP + 'v3_office.png', cam_shot_args(10, oy + 2.7, 9.5, -19, oy + 5.2, 1.0), fov=62)
        # ---- #11 회전된 책상 확인샷 ----
        await shot(pg, TMP + 'v4_desk_close.png', cam_shot_args(12.9, oy + 1.5, 5.2, 9.4, oy + 3.6, 10.6), fov=58)
        await shot(pg, TMP + 'v5_desk_wide.png', cam_shot_args(14.0, oy + 1.6, 5.6, 3.0, oy + 5.4, 15.0), fov=62)
        # ---- #8 마이크 위치 ----
        kp = await pg.evaluate("() => ({k: window.__WT.world.atticKaraoke.pos})")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.5, p.z - 1.8, Math.PI)", kp['k']); await pg.wait_for_timeout(600)
        await pg.evaluate("() => { if (!window.__WT.karaokeSingState().on) window.__WT.karaokeSingToggle(); }")
        await pg.wait_for_timeout(900)
        ks = await pg.evaluate("() => window.__WT.karaokeSingState()")
        print('KARAOKE', json.dumps({'on': ks.get('on'), 'line': ks.get('lastLine'), 'bub': ks.get('bubbles')}, ensure_ascii=False), flush=True)
        rp = await pg.evaluate("() => { const W = window.__WT; return { x: W.deer.root.position.x, y: W.deer.root.position.y, z: W.deer.root.position.z, yaw: W.deer.root.rotation.y }; }")
        fx, fz = math.sin(rp['yaw']), math.cos(rp['yaw']); rx, rz = math.cos(rp['yaw']), -math.sin(rp['yaw'])
        await shot(pg, TMP + 'v6_mic_front.png', cam_shot_args(rp['x'], rp['y'] + 1.32, rp['z'], rp['x'] + fx * 2.4, rp['y'] + 1.5, rp['z'] + fz * 2.4), fov=50)
        await shot(pg, TMP + 'v7_mic_quarter.png', cam_shot_args(rp['x'], rp['y'] + 1.32, rp['z'], rp['x'] + fx * 1.75 + rx * 1.45, rp['y'] + 1.72, rp['z'] + fz * 1.75 + rz * 1.45), fov=50)
        await shot(pg, TMP + 'v8_mic_side.png', cam_shot_args(rp['x'], rp['y'] + 1.32, rp['z'], rp['x'] + rx * 2.6 + fx * 0.25, rp['y'] + 1.5, rp['z'] + rz * 2.6 + fz * 0.25), fov=50)

        labeled([TMP + 'v1_shelter.png', TMP + 'v2_to_office.png', TMP + 'v3_office.png'],
                ['① 놀이방 안 (k=0 · am44×1.22)', '② 놀이방에서 본 사무실 (k=0 · 은은한 불빛)', '③ ESN 사무실 안 (k=1 · 차분한 −18% 톤)'],
                DL + 'am50_lighting_3views.png')
        labeled([TMP + 'v6_mic_front.png', TMP + 'v7_mic_quarter.png', TMP + 'v8_mic_side.png'],
                ['🎤 정면 (마이크가 얼굴 앞·바깥)', '🎤 45° (얼굴 타원체 밖 norm≈1.4)', '🎤 측면 (손 앞쪽으로 빠짐)'],
                DL + 'am50_mic_position.png')
        labeled([TMP + 'v4_desk_close.png', TMP + 'v5_desk_wide.png'],
                ['#11 영업팀(pacman) 책상 90° 회전 — 모니터가 남쪽(+z) · 의자 (12.5, 6.25)', '#11 사무실 전체 — 왼쪽 책상만 회전 · 오른쪽 기획팀 책상 그대로'],
                DL + 'am50_desk_rotate.png')
        print('errs', len(errs), errs[:3], cerrs[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

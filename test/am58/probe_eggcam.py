import sys, asyncio, json, os, math, base64
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am58')
from am58_util import *
from PIL import Image, ImageDraw, ImageFont

OWNER = 'omxdw1bhwqkcvsr26'
SH = '/workspace/tmp_am58/shots/'
DL = '/workspace/downloads/'
FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'

STEP_SHOT = """(a) => { const W=window.__WT; W.jjimEggState();
  if (a.steps > 0) W.debugStep(a.steps, 1/60);
  const s = W.jjimEggState(); const c = s.cam; const cam = W.camera, r = W.renderer, sc = W.scene;
  cam.aspect = r.domElement.width / r.domElement.height; cam.updateProjectionMatrix();
  const cp = Math.cos(c.pitch), sp = Math.sin(c.pitch);
  cam.position.set(c.tx + Math.sin(c.yaw) * cp * c.dist, c.ty + sp * c.dist, c.tz + Math.cos(c.yaw) * cp * c.dist);
  cam.lookAt(c.tx, c.ty, c.tz); cam.updateMatrixWorld(true);
  r.render(sc, cam);
  return { url: r.domElement.toDataURL('image/png'), phase: s.phase, t: s.t, p: s.player, cam: c };
}"""


async def step_shot(pg, path, steps):
    res = await pg.evaluate(STEP_SHOT, {'steps': steps})
    raw = base64.b64decode(res['url'].split(',', 1)[1])
    tmp = path + '.raw.png'; open(tmp, 'wb').write(raw)
    Image.open(tmp).convert('RGB').save(path); os.remove(tmp)
    print('snap', os.path.basename(path), res['phase'], round(res['t'], 2), res['p'], flush=True)
    return res


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1700)
    await pg.evaluate("() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(8.0, 15.0); W.atticSeed(-42.6, 16.6, 1.5708); W.view.yaw=1.5708; W.view.pitch=0.24; W.view.dist=15.5; W.view.target.set(-42.6, 221.2, 16.6); }")
    await pg.wait_for_timeout(500)
    await step_shot(pg, SH + 'c_00_before.png', 0)
    await pg.evaluate("() => window.__WT.jjimEgg('ceo')")
    dT = await pg.evaluate("() => window.__WT.jjimEggState().dashT")
    await step_shot(pg, SH + 'c_01_dash.png', int(dT * 0.60 * 60))
    cur = await pg.evaluate("() => window.__WT.jjimEggState().t")
    await step_shot(pg, SH + 'c_02_crack.png', max(1, int((dT + 0.12 - cur) * 60)))
    cur = await pg.evaluate("() => window.__WT.jjimEggState().t")
    await step_shot(pg, SH + 'c_03_react.png', max(1, int((dT + 0.5 + 0.45 - cur) * 60)))
    print('ERRS', errs[:3], cerrs[:3], bad[:3], flush=True)
    await ctx.close(); await br.close(); await p.stop()

    ims = [Image.open(DL + 'egg_video_frame_05.png').convert('RGB'), Image.open(SH + 'c_02_crack.png').convert('RGB'), Image.open(SH + 'c_03_react.png').convert('RGB'), Image.open(SH + 'c_01_dash.png').convert('RGB')]
    H = 844
    th = [im.resize((int(im.width * H / im.height), H)) for im in ims]
    pad = 14; head = 84
    cv = Image.new('RGB', (sum(t.width for t in th) + pad * (len(th) + 1), H + head + pad), (18, 20, 28))
    dr = ImageDraw.Draw(cv)
    fb = ImageFont.truetype(FONT, 26); f = ImageFont.truetype(FONT, 20)
    dr.text((pad, 8), 'am58 #7  계란 깨기 시야 고정 — 윤승 님 프레임 05 구도 그대로 (모바일 390×844 · fov 60)', font=fb, fill=(255, 224, 150))
    caps = ['윤승 님 녹화 frame 05 (기준)', 'am58 고정 시야 — 탁! 순간', 'am58 고정 시야 — 반동·대사', 'am58 고정 시야 — 달려 나오는 중']
    x = pad
    for t, cap in zip(th, caps):
        dr.text((x + 4, 46), cap, font=f, fill=(226, 234, 250))
        cv.paste(t, (x, head)); x += t.width + pad
    cv.save(DL + 'am58_egg_cam_fix.png')
    print('deliver', DL + 'am58_egg_cam_fix.png', cv.size, flush=True)

asyncio.run(main())

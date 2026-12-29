import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am60')
from am60_util import *
from PIL import Image, ImageDraw, ImageFont

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'shots/'
os.makedirs(SH, exist_ok=True)
OY = 220
DL = '/workspace/downloads/'
FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'


def cam_from(cam, tgt):
    dx, dy, dz = cam[0]-tgt[0], cam[1]-tgt[1], cam[2]-tgt[2]
    d = math.sqrt(dx*dx+dy*dy+dz*dz)
    return {'tx': tgt[0], 'ty': tgt[1], 'tz': tgt[2], 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy/d), 'dist': d}


def compose(items, out, bg=(18, 20, 28), pad=12, title=None):
    ims = [Image.open(p).convert('RGB') for p, _ in items]
    w = max(i.width for i in ims) + pad * 2
    head = (48 if title else 0) + 40
    h = head + max(i.height for i in ims) + pad * 2
    cv = Image.new('RGB', (w, h), bg)
    dr = ImageDraw.Draw(cv)
    try:
        f = ImageFont.truetype(FONT, 24); fb = ImageFont.truetype(FONT, 30)
    except Exception:
        f = fb = ImageFont.load_default()
    if title:
        dr.text((pad, 8), title, font=fb, fill=(255, 224, 150))
    capY = 50 if title else 10
    dr.text((pad + 4, capY), items[0][1], font=f, fill=(226, 234, 250))
    cv.paste(ims[0], (pad, head + pad))
    cv.save(out)
    print('deliver', out, cv.size, flush=True)


async def shot(pg, path, cam, tgt, fov=62):
    a = cam_from(cam, tgt); a['hideDeer'] = True
    for attempt in range(4):
        await canvas_shot(pg, path, a, fov=fov)
        try:
            ex = Image.open(path).convert('RGB').getextrema()
            if max(e[1] for e in ex) > 20: return True
        except Exception:
            pass
        print('  black frame retry', attempt + 1, flush=True)
        await pg.wait_for_timeout(1500)
    return False


async def poll(pg, js, cond, timeout=90, step=0.4):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js)
        if cond(last): return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1200)
    # 웰컴 연출(홍동명 대표 → 자리 복귀) 빠르게 끝내기 위해 잠시 렌더러 축소
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    hs = await poll(pg, "() => window.__WT.hongState()", lambda s: s['state'] in ('idle', 'sit'), 90, 0.4)
    print('hong', hs['state'], hs['x'], hs['z'], flush=True)
    await pg.evaluate("() => { const W = window.__WT; try { W.renderer.setPixelRatio(window.devicePixelRatio || 1); W.renderer.setSize(window.innerWidth, window.innerHeight, false); } catch (e) {} }")
    await pg.wait_for_timeout(1500)
    # 확인샷용 배치: 윤성모 이사는 새 아이스크림 통 바로 옆(−22.4, 11.9) · 홍동명 대표는 자연 자리(홈 −16.4, 4.4)
    await poll(pg, "() => window.__WT.officeBanterState().active", lambda v: not v, 20, 0.3)
    await pg.evaluate("() => { window.__WT.yoonPut(-22.4, 11.9); window.__WT.atticSeed(-18.0, 9.0, -1.5707963); }")
    await pg.wait_for_timeout(1200)
    ok = await shot(pg, SH + 'am60_main.png', (-9.0, OY + 3.0, 9.8), (-24.0, OY + 2.0, 9.2), fov=62)
    if ok:
        compose([(SH + 'am60_main.png', 'ESN 사무실 — 왼쪽부터 찜질방 입구 · 이동한 아이스크림 냉동고(z 11.0) · 웰컴 드링크 냉장고(z 7.4) · 홍동명 대표 · 윤성모 이사')],
                DL + 'am60_icecream_moved.png',
                title='am60 · 아이스크림 냉동고를 왼쪽 빈 벽(찜질방 입구 ↔ 웰컴 드링크 냉장고)으로 이동 — 성모 이사 끼임 해결')
    print('errs', errs[:3], cerrs[:3], bad[:3], flush=True)
    await ctx.close(); await br.close(); await p.stop()

asyncio.run(main())

import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am62')
from am62_util import *
from PIL import Image, ImageDraw, ImageFont

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'shots/'
os.makedirs(SH, exist_ok=True)
DL = '/workspace/downloads/'
FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
OY = 120
CCX, CCZ = 13.6, 12.0


def cam_from(cam, tgt):
    dx, dy, dz = cam[0]-tgt[0], cam[1]-tgt[1], cam[2]-tgt[2]
    d = math.sqrt(dx*dx+dy*dy+dz*dz)
    return {'tx': tgt[0], 'ty': tgt[1], 'tz': tgt[2], 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy/d), 'dist': d}


def is_dark(path, thr=26):
    try:
        ex = Image.open(path).convert('RGB').getextrema()
        return max(e[1] for e in ex) < thr
    except Exception:
        return True


async def canvas_shot_retry(pg, path, cam, tgt, fov=60, hide_deer=True, tries=5):
    a = cam_from(cam, tgt); a['hideDeer'] = hide_deer
    for i in range(tries):
        await canvas_shot(pg, path, a, fov=fov)
        if not is_dark(path):
            return True
        print('  (dark canvas frame — retry %d)' % (i + 1), flush=True)
        await pg.wait_for_timeout(1000)
    return False


async def page_shot_retry(pg, path, tries=5):
    for i in range(tries):
        await pg.screenshot(path=path)
        if not is_dark(path, 20):
            return True
        print('  (dark page frame — retry %d)' % (i + 1), flush=True)
        await pg.wait_for_timeout(1000)
    return False


def grid(items, out, cols=2, title=None, bg=(16, 18, 26), pad=14):
    ims = [(Image.open(p).convert('RGB'), cap) for p, cap in items]
    cw = max(i.width for i, _ in ims); ch = max(i.height for i, _ in ims)
    rows = (len(ims) + cols - 1) // cols
    head = 58 if title else 0
    W = pad + cols * (cw + pad)
    H = head + rows * (ch + 46 + pad) + pad
    cv = Image.new('RGB', (W, H), bg)
    dr = ImageDraw.Draw(cv)
    try:
        fb = ImageFont.truetype(FONT, 26); f = ImageFont.truetype(FONT, 21)
    except Exception:
        fb = f = ImageFont.load_default()
    if title:
        dr.text((pad + 4, 12), title, font=fb, fill=(255, 224, 150))
    for i, (im, cap) in enumerate(ims):
        r, c = divmod(i, cols)
        x = pad + c * (cw + pad)
        y = head + r * (ch + 46 + pad)
        cv.paste(im, (x + (cw - im.width) // 2, y + (ch - im.height) // 2))
        dr.text((x + 6, y + ch + 8), cap, font=f, fill=(226, 234, 250))
    cv.save(out)
    print('deliver', out, cv.size, flush=True)


async def wait_js(pg, js, timeout=8, step=0.2, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last: return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def put_player(pg, x, z):
    await pg.evaluate("([x,z]) => { const W=window.__WT; W.player.pos.set(x, 120.04, z); W.player.baseY = 120.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }", [x, z])
    await pg.wait_for_timeout(400)


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(3000)

    # 1) 넓은 구도(캔버스) — 서쪽·동쪽 벽 해먹 2개씩 + 좌식 존
    await canvas_shot_retry(pg, SH + 'del_ov_west.png', (0, OY + 5.0, 0), (-24, OY + 1.2, 0), fov=70)
    await canvas_shot_retry(pg, SH + 'del_ov_east.png', (0, OY + 5.0, 0), (24, OY + 1.2, 0), fov=70)
    await canvas_shot_retry(pg, SH + 'del_cozy_zone.png', (13.6, OY + 5.0, 5.0), (13.6, OY + 0.6, 12.3), fov=62)

    # 2) 서쪽 남쪽 해먹(신규 idx1) 눕기 + 흔들기 버튼
    await put_player(pg, -21.5, 11.4)
    await wait_js(pg, "() => { const p = window.__WT.cabinPoseInfo(); return p.ctxShow && p.ctxLbl === '해먹에 눕기'; }", 5)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock' && window.__WT.cabinPoseInfo().swingShow", 5)
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => document.getElementById('ctx-hammock-swing').click()")
    await pg.wait_for_timeout(420)
    await page_shot_retry(pg, SH + 'del_ham_west.png')
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await pg.wait_for_timeout(700)

    # 3) 동쪽 남쪽 해먹(신규 idx3) 눕기 + 흔들기 버튼
    await put_player(pg, 21.5, 11.4)
    await wait_js(pg, "() => { const p = window.__WT.cabinPoseInfo(); return p.ctxShow && p.ctxLbl === '해먹에 눕기'; }", 5)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock' && window.__WT.cabinPoseInfo().swingShow", 5)
    await pg.wait_for_timeout(700)
    await page_shot_retry(pg, SH + 'del_ham_east.png')
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await pg.wait_for_timeout(700)

    seats = await pg.evaluate("() => window.__WT.cabinSeatsInfo()")

    # 4) 쿠션 idx0 앉기 + 일어나기 버튼
    s0 = seats[0]
    dx, dz = s0['x'] - CCX, s0['z'] - CCZ; L = math.hypot(dx, dz)
    await put_player(pg, s0['x'] + dx / L * 0.85, s0['z'] + dz / L * 0.85)
    await wait_js(pg, "() => window.__WT.cabinPoseInfo().ctxLbl === '쿠션에 앉기'", 5)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await wait_js(pg, "() => window.__WT.state.roomPose === 'cseat' && window.__WT.cabinPoseInfo().sIdx === 0", 5)
    await pg.wait_for_timeout(450)
    await page_shot_retry(pg, SH + 'del_seat_cushion.png')
    # 4b) 같은 자리에서 3/4 클로즈업(아바타 포함, 캔버스)
    await canvas_shot_retry(pg, SH + 'del_seat_close.png', (15.6, OY + 2.2, 13.9), (11.5, OY + 0.55, 10.65), fov=44, hide_deer=False)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await pg.wait_for_timeout(700)

    # 5) 빈백 idx4 앉기 + 일어나기 버튼
    s4 = seats[4]
    dx, dz = s4['x'] - CCX, s4['z'] - CCZ; L = math.hypot(dx, dz)
    await put_player(pg, s4['x'] + dx / L * 0.85, s4['z'] + dz / L * 0.85)
    await wait_js(pg, "() => window.__WT.cabinPoseInfo().ctxLbl === '빈백에 앉기'", 5)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await wait_js(pg, "() => window.__WT.state.roomPose === 'cseat' && window.__WT.cabinPoseInfo().sIdx === 4", 5)
    await pg.wait_for_timeout(450)
    await page_shot_retry(pg, SH + 'del_seat_beanbag.png')
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")

    grid([
        (SH + 'del_ham_west.png', '① 서쪽 남쪽 해먹(신규) — 눕기 + [흔들기] 버튼'),
        (SH + 'del_ham_east.png', '② 동쪽 남쪽 해먹(신규) — 눕기 + [흔들기] 버튼'),
        (SH + 'del_ov_west.png', '③ 1층 서쪽 벽 해먹 2개 (기존 z -9.8 + 신규 z 11.4)'),
        (SH + 'del_ov_east.png', '④ 1층 동쪽 벽 해먹 2개 (신규 z -11.4 · z 11.4)'),
    ], DL + 'am62_cabin_hammocks.png', cols=2, title='am62 · 1층 오두막 해먹 4개 (기존 1 + 신규 3) · 2층과 같은 흔들기')

    grid([
        (SH + 'del_seat_cushion.png', '① 쿠션에 앉기 (쿠션 4석) — [일어나기] 버튼'),
        (SH + 'del_seat_beanbag.png', '② 빈백에 앉기 (빈백 2석) — [일어나기] 버튼'),
        (SH + 'del_cozy_zone.png', '③ 좌식 존 쿠션 4 + 빈백 2 = 6석 (모두 앉기 가능)'),
        (SH + 'del_seat_close.png', '④ 쿠션에 앉은 모습 (테이블 바라보기)'),
    ], DL + 'am62_cabin_seats.png', cols=2, title='am62 · 1층 오두막 좌식 존 쿠션 4·빈백 2 앉기/일어나기')

    print('errs', errs[:3], cerrs[:3], bad[:3], flush=True)
    await ctx.close(); await br.close(); await p.stop()


asyncio.run(main())

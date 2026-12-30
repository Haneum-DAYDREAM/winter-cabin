import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am66')
from am66_util import *
from PIL import Image, ImageDraw, ImageFont

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'shots/'
DL = '/workspace/downloads/'
os.makedirs(SH, exist_ok=True)
FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
OY = 120


def cam_from(cam, tgt):
    dx, dy, dz = cam[0] - tgt[0], cam[1] - tgt[1], cam[2] - tgt[2]
    d = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tgt[0], 'ty': tgt[1], 'tz': tgt[2], 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / d), 'dist': d}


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
        print('  (dark frame — retry %d)' % (i + 1), flush=True)
        await pg.wait_for_timeout(900)
    return False


async def wait_js(pg, js, timeout=10, step=0.15, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


def font(sz):
    try:
        return ImageFont.truetype(FONT, sz)
    except Exception:
        return ImageFont.load_default()


def compose_cabin(out):
    """넓은 뷰 + 정면 3대 + 개별 클로즈업 3장 → 한 장"""
    pad = 18; bg = (14, 15, 22)
    top = [('wide.png', '1층 오두막 남쪽 벽 — 미니 오락기 3대(왼쪽부터 팩맨 · 레트로 점프 · 갤러그)'),
           ('front.png', '정면 — 화면 라이브 캔버스 + 상단 한글 네임플레이트 + 동전함 · 조이스틱')]
    bot = [('pac.png', '팩맨'), ('jump.png', '레트로 점프'), ('gal.png', '갤러그')]
    TW, TH = 800, 500
    BW, BH = 528, 330
    W = pad + 2 * (TW + pad)
    head = 76
    H = head + TH + 44 + pad + BH + 44 + pad
    cv = Image.new('RGB', (W, H), bg)
    dr = ImageDraw.Draw(cv)
    dr.text((pad, 16), '★ am66 — 1층 오두막 미니 레트로 오락기 3대 (팩맨 · 레트로 점프 · 갤러그)', font=font(30), fill=(255, 232, 170))
    dr.text((pad, 52), '랭킹 완전 분리: 1층 = cabin_pacman / cabin_jump / cabin_galaga  ·  2층 다락방 오락실 키는 그대로', font=font(18), fill=(170, 200, 240))
    x = pad
    for fn, cap in top:
        im = Image.open(SH + fn).convert('RGB').resize((TW, TH), Image.LANCZOS)
        cv.paste(im, (x, head)); dr.text((x + 4, head + TH + 8), cap, font=font(19), fill=(226, 232, 245)); x += TW + pad
    y = head + TH + 44 + pad
    x = pad
    for fn, cap in bot:
        im = Image.open(SH + fn).convert('RGB').resize((BW, BH), Image.LANCZOS)
        cv.paste(im, (x, y)); dr.text((x + 4, y + BH + 8), cap, font=font(20), fill=(226, 232, 245)); x += BW + pad
    cv.save(out)
    print('composed', out, cv.size, flush=True)


def compose_rank(out, items):
    """items = [(path, caption)] — 카드 부분을 잘라 나란히"""
    pad = 18; bg = (14, 15, 22)
    ims = []
    for path, rect, cap in items:
        im = Image.open(path).convert('RGB')
        if rect:
            x0 = max(0, int(rect[0]) - 18); y0 = max(0, int(rect[1]) - 18); x1 = min(im.width, int(rect[2]) + 18); y1 = min(im.height, int(rect[3]) + 18)
            im = im.crop((x0, y0, x1, y1))
        ims.append((im, cap))
    h = max(i.height for i, _ in ims)
    w = sum(i.width for i, _ in ims) + pad * (len(ims) + 1)
    head = 76
    cv = Image.new('RGB', (w, head + h + 46 + pad), bg)
    dr = ImageDraw.Draw(cv)
    dr.text((pad, 16), '★ am66 — 1층 오두막 오락기 vs 2층 다락방 오락실: 랭킹 완전 분리', font=font(30), fill=(255, 232, 170))
    dr.text((pad, 52), '같은 게임(팩맨)이라도 헤더·랭킹 제목·목록·localStorage 최고점수가 서로 섞이지 않는다', font=font(18), fill=(170, 200, 240))
    x = pad
    for im, cap in ims:
        cv.paste(im, (x, head)); dr.text((x + 4, head + h + 8), cap, font=font(19), fill=(226, 232, 245)); x += im.width + pad
    cv.save(out)
    print('composed', out, cv.size, flush=True)


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    pg.set_default_timeout(120000)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2500)
    # 화면 애니메이션을 24틱(≈4.8초) 진행시켜 각 게임의 대표 장면을 만든다
    await pg.evaluate("() => { const w = window.__WT.world; for (let i = 0; i < 24; i++) w.cabinArcadeTick(0.2); }")
    await pg.wait_for_timeout(250)

    await canvas_shot_retry(pg, SH + 'wide.png', (6.0, OY + 3.9, 5.2), (6.1, OY + 1.5, 19.5), fov=62)
    await canvas_shot_retry(pg, SH + 'front.png', (6.1, OY + 1.75, 12.6), (6.1, OY + 1.45, 19.5), fov=54)
    await canvas_shot_retry(pg, SH + 'pac.png', (7.5, OY + 1.72, 16.2), (7.5, OY + 1.47, 19.5), fov=48)
    await canvas_shot_retry(pg, SH + 'jump.png', (6.1, OY + 1.72, 16.2), (6.1, OY + 1.47, 19.5), fov=48)
    await canvas_shot_retry(pg, SH + 'gal.png', (4.7, OY + 1.72, 16.2), (4.7, OY + 1.47, 19.5), fov=48)

    # 랭킹 화면 — 1층(팩맨) · 2층(팩맨)
    async def rank_shot(venue, game, fn):
        await pg.evaluate("([g,v]) => window.__WT.arcade.open(g, { venue: v })", [game, venue])
        await pg.wait_for_timeout(500)
        await pg.evaluate("([g,v]) => window.__WT.arcade.rank(g, { force: true, venue: v })", [game, venue])
        st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 8, 0.15)
        await pg.wait_for_timeout(350)
        await pg.evaluate("() => { const c = document.getElementById('arcade-card'); c.style.boxShadow = 'none'; }")
        await pg.screenshot(path=SH + fn)
        rect = await pg.evaluate("() => { const r = document.getElementById('arcade-card').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }")
        info = await pg.evaluate("() => { const s = window.__WT.arcade.state(); return { title: s.title, rankTitle: s.rankTitle, rankRows: s.rankRows, rankMe: s.rankMe }; }")
        print('rank shot', venue, game, info, rect, flush=True)
        await pg.evaluate("() => window.__WT.arcade.closeRank()")
        await pg.evaluate("() => window.__WT.arcade.close()")
        await pg.wait_for_timeout(300)
        return rect, info

    rc1, i1 = await rank_shot('cabin', 'pacman', 'rank_cabin.png')
    rc2, i2 = await rank_shot('attic', 'pacman', 'rank_attic.png')
    print('ERRS', errs[:3], cerrs[:3], bad[:3], flush=True)
    try:
        await ctx.close(); await br.close(); await p.stop()
    except Exception as e:
        print('close warn', e)

    compose_cabin(DL + 'am66_cabin_arcade.png')
    compose_rank(DL + 'am66_ranking_separated.png', [
        (SH + 'rank_cabin.png', rc1, '1층 오두막 오락기 · 팩맨 — TOP 10 (cabin_* 기록만)'),
        (SH + 'rank_attic.png', rc2, '2층 다락방 오락실 · 팩맨 — TOP 10 (기존 키 기록만)'),
    ])
    print('DONE')


asyncio.run(main())

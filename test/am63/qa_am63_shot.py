import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am63')
from am63_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'shots/'
DL = '/workspace/downloads/'
os.makedirs(SH, exist_ok=True)


async def wait_js(pg, js, timeout=10, step=0.12, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2400)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1800)

    # 1) 다락방 직원 모니터 3대 원경 (화면 애니메이션 40틱 진행 후 렌더)
    await pg.evaluate("() => { for (let i = 0; i < 46; i++) window.__WT.attMonTick(0.2); }")
    await pg.wait_for_timeout(200)
    await canvas_shot(pg, SH + 'attic_monitors.png', {'tx': 14.6, 'ty': 222.0, 'tz': 4.9, 'yaw': 0.0, 'pitch': 0.26, 'dist': 7.2, 'hideDeer': True}, fov=52)

    # 2) 갤러그 플레이 (자동 연사 · 드래그로 적 편대 아래 이동)
    await pg.evaluate("() => window.openArcadeGame('galaga')")
    await wait_js(pg, "() => window.__WT.arcade.state().startT <= 0", 8)
    cb = await pg.evaluate("() => window.__WT.arcade.canvas()")
    # 적 편대 중앙 아래로 드래그했다 좌우로 살짝 흔들며 발사
    for i in range(26):
        fx = 0.5 + 0.26 * (1 if (i // 5) % 2 == 0 else -1) * ((i % 5) / 5.0 + 0.25)
        await pg.mouse.move(cb['x'] + cb['w'] * fx, cb['y'] + cb['h'] * 0.72)
        await pg.mouse.down()
        await pg.mouse.move(cb['x'] + cb['w'] * (fx + 0.02), cb['y'] + cb['h'] * 0.72)
        await pg.wait_for_timeout(160)
        await pg.mouse.up()
        st = await pg.evaluate("() => window.__WT.arcade.state()")
        if st['score'] >= 350 and st['combo'] >= 2:
            break
    await pg.wait_for_timeout(120)
    await pg.screenshot(path=SH + 'galaga_play.png')
    gs = await pg.evaluate("() => window.__WT.arcade.state()")
    print('galaga shot state', {k: gs[k] for k in ('score', 'combo', 'enemies', 'wave', 'hud')}, flush=True)
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(300)

    # 3) 벽돌깨기 플레이 (공 x 를 따라 바를 드래그)
    await pg.evaluate("() => window.openArcadeGame('breakout')")
    await wait_js(pg, "() => window.__WT.arcade.state().startT <= 0", 8)
    cb = await pg.evaluate("() => window.__WT.arcade.canvas()")
    await pg.mouse.move(cb['x'] + cb['w'] * 0.5, cb['y'] + cb['h'] * 0.72)
    await pg.mouse.down()
    t0 = time.time()
    while time.time() - t0 < 22:
        st = await pg.evaluate("() => window.__WT.arcade.state()")
        if st['score'] >= 210 and st['bricks'] <= 22:
            break
        bx = st['ballPos'][0] if st.get('ballPos') else 180
        await pg.mouse.move(cb['x'] + cb['w'] * max(0.08, min(0.92, bx / 360.0)), cb['y'] + cb['h'] * 0.72)
        await pg.wait_for_timeout(90)
    await pg.screenshot(path=SH + 'breakout_play.png')
    bs = await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.mouse.up()
    print('breakout shot state', {k: bs[k] for k in ('score', 'bricks', 'lives', 'stage', 'hud', 'ballPos')}, flush=True)
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(300)

    # 4) 레트로 점프 플레이 (장애물이 가까워지면 점프한 공중 순간을 캡처)
    await pg.evaluate("() => window.openArcadeGame('jump')")
    await wait_js(pg, "() => window.__WT.arcade.state().startT <= 0", 8)
    cb = await pg.evaluate("() => window.__WT.arcade.canvas()")
    shot = False
    t0 = time.time()
    while time.time() - t0 < 26:
        st = await pg.evaluate("() => window.__WT.arcade.state()")
        if st['over']:
            break
        pstate = st['p']
        ox = st.get('obX')
        if pstate and pstate[3] and ox is not None and 175 <= ox <= 250:
            await pg.mouse.click(cb['x'] + cb['w'] * 0.5, cb['y'] + cb['h'] * 0.6)
            await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.p && s.p[1] < 340 && !s.p[3]) ? s : null; }", 1.2, 0.03)
            await pg.screenshot(path=SH + 'jump_play.png')
            js = await pg.evaluate("() => window.__WT.arcade.state()")
            print('jump shot state', {k: js[k] for k in ('score', 'p', 'obX', 'obKind', 'starsGot', 'hud', 'speed')}, flush=True)
            shot = True
            break
        await pg.wait_for_timeout(45)
    if not shot:
        await pg.screenshot(path=SH + 'jump_play.png')
        print('jump shot fallback (no airborne window)')

    # 5) 점프 게임 오버 → 랭킹 화면
    await pg.evaluate("() => window.__WT.arcade.gameOver()")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__WT.arcade.rank(null, {force: true})")
    await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 6)
    await pg.wait_for_timeout(250)
    await pg.screenshot(path=SH + 'jump_rank.png')
    print('rank state', await pg.evaluate("() => { const s = window.__WT.arcade.state(); return { rows: s.rankRows, title: s.rankTitle, me: s.rankMe }; }"), flush=True)

    print('ERRS', errs[:3], cerrs[:3], bad[:3], flush=True)
    await ctx.close(); await br.close(); await p.stop()

    # 6) 대표 이미지 3장 합성 → downloads/
    hcat([SH + 'attic_monitors.png', SH + 'galaga_play.png'], DL + 'am63_arcade_galaga.png', pad=12)
    # 벽돌깨기: 플레이 화면 (+ 모니터 원경은 galaga 에 있으므로 단독)
    Image.open(SH + 'breakout_play.png').convert('RGB').save(DL + 'am63_arcade_breakout.png')
    hcat([SH + 'jump_play.png', SH + 'jump_rank.png'], DL + 'am63_arcade_jump.png', pad=12)
    print('DONE')

asyncio.run(main())

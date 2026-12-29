import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am64')
from am64_util import *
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

    # 1) 다락방 직원 모니터 3대 원경 — 영업팀 🟡팩맨 · 기획팀 🦘점프 · 개발팀 🚀갤러그
    #    (3대가 한 화면에 들어오도록 가로 뷰포트 1280×800 으로 렌더 후 다시 모바일 크기로)
    await pg.set_viewport_size({'width': 1280, 'height': 800})
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { for (let i = 0; i < 46; i++) window.__WT.attMonTick(0.2); }")
    await pg.wait_for_timeout(300)
    await canvas_shot(pg, SH + 'attic_monitors.png', {'tx': 14.6, 'ty': 221.0, 'tz': 4.9, 'yaw': 0.0, 'pitch': 0.30, 'dist': 8.2, 'hideDeer': True}, fov=54)
    mon_st = await pg.evaluate("() => window.__WT.attMonitors().map(m => ({ kind: m.kind, pelletsLeft: m.pelletsLeft, score: m.score }))")
    print('monitors state', mon_st, flush=True)
    await pg.set_viewport_size({'width': 390, 'height': 844})
    await pg.wait_for_timeout(700)

    # 2) 🟡 팩맨 플레이 화면 — 미로·쿠키·유령(파랑 겁먹음)·파워 펠렛·SCORE/BEST
    await pg.evaluate("() => window.openArcadeGame('pacman')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__WT.arcade.pause(true)")
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 30)")
    # 아래 긴 복도 왼쪽으로 쿠키 먹으며 이동
    await pg.keyboard.press('ArrowLeft')
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 18)")
    # 위쪽 긴 복도(3행) 오른쪽으로 쿠키 먹으며 이동
    await pg.evaluate("() => window.__WT.arcade.warp(2, 3)")
    await pg.keyboard.press('ArrowRight')
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 26)")
    # 왼쪽 아래 파워 펠렛(1,21) 먹으러 이동 → POWER! · 겁먹은 유령(파랑)
    await pg.evaluate("() => window.__WT.arcade.warp(3, 21)")
    await pg.keyboard.press('ArrowLeft')
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 9)")   # (2,21) 쿠키 → (1,21) 파워 펠렛 (POWER! 플로터)
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 16)")  # POWER! 플로터가 사라진 뒤
    # 겁먹은 유령 두 마리는 복도에(파랑), 한 마리는 팩맨 앞으로 보내 포획(+200 플로터 · 유령 눈알은 집으로)
    await pg.evaluate("() => window.__WT.arcade.ghostWarp(1, 4, 21, 'frightened')")
    await pg.evaluate("() => window.__WT.arcade.ghostWarp(2, 3, 20, 'frightened')")
    await pg.evaluate("() => window.__WT.arcade.ghostWarp(0, 1, 21, 'frightened')")
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 1)")
    stt = await pg.evaluate("() => window.__WT.arcade.state()")
    print('pacman shot state', {k: stt[k] for k in ('score', 'cookies', 'pelletsLeft', 'powerT', 'frightened', 'ghostsEaten', 'lives', 'stage', 'hud', 'ghostModes', 'ghostTiles', 'pac')}, flush=True)
    await pg.wait_for_timeout(150)
    await pg.screenshot(path=SH + 'pacman_play.png')

    # 3) 참고용: 팩맨 랭킹 · 겁먹음 종료 직전 깜빡임 순간
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 84)")   # powerT ≤ 1.8 (깜빡임 구간)
    await pg.screenshot(path=SH + 'pacman_blink.png')
    bl = await pg.evaluate("() => window.__WT.arcade.state()")
    print('blink state', {k: bl[k] for k in ('powerT', 'frightened', 'ghostModes', 'lives', 'over')}, flush=True)
    await pg.evaluate("() => window.__WT.arcade.gameOver()")
    await pg.wait_for_timeout(450)
    await pg.evaluate("() => window.__WT.arcade.rank(null, {force: true})")
    rk = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 6) or await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.wait_for_timeout(200)
    await pg.screenshot(path=SH + 'pacman_rank.png')
    print('rank state', {k: rk[k] for k in ('rankRows', 'rankTitle', 'rankMe', 'rankFirst')}, flush=True)

    print('ERRS', errs[:3], cerrs[:3], bad[:3], flush=True)
    await ctx.close(); await br.close(); await p.stop()

    # 4) 대표 이미지 2장 → downloads/
    Image.open(SH + 'pacman_play.png').convert('RGB').save(DL + 'am64_arcade_pacman.png')
    Image.open(SH + 'attic_monitors.png').convert('RGB').save(DL + 'am64_arcade_monitors.png')
    print('DONE', DL + 'am64_arcade_pacman.png', DL + 'am64_arcade_monitors.png', flush=True)


asyncio.run(main())

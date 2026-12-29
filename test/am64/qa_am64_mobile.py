import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am64')
from am64_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
RES = []


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:900] if info != '' else ''), flush=True)


async def wait_js(pg, js, timeout=10, step=0.15, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def put_player(pg, x, z):
    await pg.evaluate("([x,z]) => { const W=window.__WT; const OY=W.world.atticOriginY; W.player.pos.set(x, OY+0.04, z); W.player.baseY = OY+0.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }", [x, z])
    await pg.wait_for_timeout(450)


async def st(pg):
    return await pg.evaluate("() => window.__WT.arcade.state()")


async def tick(pg, dt=0.05, n=1):
    return await pg.evaluate("([d,n]) => window.__WT.arcade.tick(d, n)", [dt, n])


TAP_MON_JS = """(i) => {
  const W = window.__WT, w = W.world;
  const m = w.atticOfficeMonitors[i];
  m.scr.updateWorldMatrix(true, false);
  const e = m.scr.matrixWorld.elements;
  const tx = e[12], ty = e[13], tz = e[14];
  const c = W.camera;
  c.position.set(tx + m.faceX * 2.7, ty + 0.12, tz + m.faceZ * 2.7);
  c.lookAt(tx, ty, tz);
  c.updateMatrixWorld(true);
  const v = W.player.pos.clone().set(tx, ty, tz).project(c);
  const sx = (v.x * 0.5 + 0.5) * window.innerWidth;
  const sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
  W.tapAt(sx, sy);
  return { sx: +sx.toFixed(1), sy: +sy.toFixed(1), tx: +tx.toFixed(2), ty: +ty.toFixed(2), tz: +tz.toFixed(2), faceX: m.faceX, faceZ: m.faceZ };
}"""


async def main():
    serve()
    p = await async_playwright().start()
    # ============================================================ I. 모바일 390×844
    br = await launch(p)
    ctx2, pg2, errs2, cerrs2, bad2, posts2, bodies2 = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pg2.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg2.wait_for_timeout(300)
    await pg2.evaluate("() => window.__enterCabinForGame()")
    await pg2.wait_for_timeout(2400)
    await pg2.evaluate("() => window.__WT.atticEnter()")
    await pg2.wait_for_timeout(2000)

    for gi, g in enumerate(['pacman', 'jump', 'galaga']):
        await pg2.evaluate("(g) => window.openArcadeGame(g)", g)
        await pg2.wait_for_timeout(500)
        m = await pg2.evaluate("""() => { const c = document.getElementById('arcade-canvas').getBoundingClientRect();
            const card = document.getElementById('arcade-card').getBoundingClientRect();
            const tabs = document.getElementById('arcade-tabs').getBoundingClientRect();
            const cl = document.getElementById('arcade-close').getBoundingClientRect();
            const rb = document.getElementById('arcade-rank-btn').getBoundingClientRect();
            const rs = document.getElementById('arcade-restart').getBoundingClientRect();
            const dp = document.getElementById('arcade-dpad');
            const dpr = dp.getBoundingClientRect();
            return { c: [c.left, c.top, c.right, c.bottom, c.width, c.height], card: [card.left, card.top, card.right, card.bottom], tabs: [tabs.top, tabs.bottom], close: [cl.left, cl.top, cl.width, cl.height], rankBtn: [rb.left, rb.top, rb.right, rb.bottom], restart: [rs.right, rs.bottom],
                     dp: [dpr.left, dpr.top, dpr.right, dpr.bottom, getComputedStyle(dp).display],
                     vw: innerWidth, vh: innerHeight, sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight,
                     cardScroll: document.getElementById('arcade-card').scrollHeight, cardClient: document.getElementById('arcade-card').clientHeight }; }""")
        ok_lay = (m['card'][0] >= -0.5 and m['card'][1] >= -0.5 and m['card'][2] <= m['vw'] + 0.5 and m['card'][3] <= m['vh'] + 0.5
                  and m['c'][0] >= 0 and m['c'][1] >= 0 and m['c'][2] <= m['vw'] and m['c'][3] <= m['vh']
                  and m['close'][0] > 0 and m['close'][1] > 0 and m['rankBtn'][2] <= m['vw'] and m['restart'][0] <= m['vw']
                  and m['sw'] <= m['vw'] and m['sh'] <= m['vh'] and m['cardScroll'] <= m['cardClient'] + 2
                  and (m['dp'][4] == 'grid') == (g == 'pacman')
                  and (g != 'pacman' or (m['dp'][1] >= m['c'][3] - 1 and m['dp'][3] <= m['card'][3])))
        chk(f'I{gi+1} 모바일 390×844 · {g}: 카드·캔버스·탭·✕·랭킹/다시 버튼 모두 뷰포트 안 · 가로/세로 스크롤 0 · 카드 자체 스크롤 0' + (' · D-pad 표시' if g == 'pacman' else ' · D-pad 숨김'), ok_lay, m)

    # 모바일 팩맨 조작: 스와이프 + D-pad
    await pg2.evaluate("() => window.openArcadeGame('pacman')")
    await pg2.wait_for_timeout(400)
    await pg2.evaluate("() => window.__WT.arcade.pause(true)")
    await tick(pg2, 0.05, 30)
    cb = await pg2.evaluate("() => window.__WT.arcade.canvas()")
    # 스와이프(드래그)로 왼쪽
    await pg2.mouse.move(cb['x'] + cb['w'] * 0.65, cb['y'] + cb['h'] * 0.7); await pg2.mouse.down()
    await pg2.mouse.move(cb['x'] + cb['w'] * 0.35, cb['y'] + cb['h'] * 0.7, steps=8)
    await pg2.mouse.up()
    t1 = await pg2.evaluate("() => window.__WT.arcade.state()")
    await tick(pg2, 0.05, 16)
    t2 = await pg2.evaluate("() => window.__WT.arcade.state()")
    chk('I4 모바일 팩맨 스와이프(왼쪽 드래그) → 방향 예약 [-1,0] · 왼쪽 이동 + 쿠키 점수 상승 · HUD 반영',
        t1['pac']['desired'] == [-1, 0] and t2['pac']['tx'] < 10 and t2['score'] > 0 and t2['hud']['score'] == str(t2['score']).zfill(6),
        {'desired': t1['pac']['desired'], 'pac': t2['pac'], 'score': t2['score'], 'hud': t2['hud']})
    # D-pad: 위로 → (오른쪽으로 먼저 돌아간 뒤) 위로
    dpr = await pg2.evaluate("() => { const b = document.querySelector('#arcade-dpad .dp.right').getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; }")
    await pg2.mouse.click(dpr['x'], dpr['y'])
    r1 = await pg2.evaluate("() => window.__WT.arcade.state()")
    await tick(pg2, 0.05, 10)
    r2 = await pg2.evaluate("() => window.__WT.arcade.state()")
    dpu = await pg2.evaluate("() => { const b = document.querySelector('#arcade-dpad .dp.up').getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; }")
    await pg2.mouse.click(dpu['x'], dpu['y'])
    r3 = await pg2.evaluate("() => window.__WT.arcade.state()")
    chk('I5 모바일 팩맨 화면 하단 D-pad: ▶ 누름 → 방향 [1,0] 로 이동 · ▲ 누름 → 방향 [0,-1] 예약',
        r1['pac']['desired'] == [1, 0] and r2['pac']['dir'] == [1, 0] and r2['pac']['tx'] > t2['pac']['tx']
        and r3['pac']['desired'] == [0, -1],
        {'r1': r1['pac'], 'r2': r2['pac'], 'r3': r3['pac']})
    # 모바일 게임 오버 오버레이 · 랭킹 패널
    await tick(pg2, 0.05, 6)
    await pg2.evaluate("() => window.__WT.arcade.gameOver()")
    await pg2.wait_for_timeout(450)
    mo = await pg2.evaluate("""() => { const s = window.__WT.arcade.state(); const ov = document.getElementById('arcade-over').getBoundingClientRect(); const card = document.getElementById('arcade-card').getBoundingClientRect();
        return { s: { over: s.over, overShown: s.overShown, overTitle: s.overTitle, overScore: s.overScore }, ov: [ov.left, ov.top, ov.right, ov.bottom], card: [card.left, card.top, card.right, card.bottom] }; }""")
    chk('I6 모바일 팩맨 게임 오버 오버레이가 카드 안에 들어옴 (NEW BEST 축하 · SCORE)',
        mo['s']['overShown'] and 'NEW BEST' in mo['s']['overTitle']
        and mo['ov'][0] >= mo['card'][0] - 1 and mo['ov'][1] >= mo['card'][1] - 1 and mo['ov'][2] <= mo['card'][2] + 1 and mo['ov'][3] <= mo['card'][3] + 1, mo)
    await pg2.evaluate("() => document.getElementById('arcade-over-rank').click()")
    rkm = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 6)
    rkl = await pg2.evaluate("""() => { const r = document.getElementById('arcade-ranking').getBoundingClientRect(); const l = document.getElementById('arcade-rk-list');
        return { rect: [r.left, r.top, r.right, r.bottom], rows: l.querySelectorAll('.arc-rk-row').length, sw: document.documentElement.scrollWidth }; }""")
    chk('I7 모바일 팩맨 랭킹 패널 표시 · 스테이지 안 · 6행 렌더 · 가로 스크롤 0',
        bool(rkm) and rkl['rows'] == 6 and rkl['rect'][0] >= 0 and rkl['rect'][2] <= 390.5 and rkl['sw'] <= 390, rkl)
    await pg2.screenshot(path=SH + 'mobile_pacman_rank.png')
    await pg2.evaluate("() => window.__WT.arcade.close()")
    await pg2.wait_for_timeout(300)

    # 모바일 갤러그 · 점프 회귀 (짧게)
    await pg2.evaluate("() => window.openArcadeGame('galaga')")
    await pg2.wait_for_timeout(400)
    await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return s.startT <= 0 ? s : null; }", 10, 0.15)
    cb = await pg2.evaluate("() => window.__WT.arcade.canvas()")
    await pg2.mouse.move(cb['x'] + cb['w'] * 0.5, cb['y'] + cb['h'] * 0.7); await pg2.mouse.down()
    await pg2.mouse.move(cb['x'] + cb['w'] * 0.25, cb['y'] + cb['h'] * 0.7, steps=8)
    g1 = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return s.ship && s.ship[0] < 140 ? s : null; }", 6) or await pg2.evaluate("() => window.__WT.arcade.state()")
    await pg2.mouse.up()
    g2 = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return s.score > 0 ? s : null; }", 16)
    chk('I8 모바일 갤러그 회귀: 드래그로 기체 왼쪽 이동 · 자동 연사 점수 상승', g1['ship'][0] < 140 and bool(g2) and g2['score'] > 0, {'ship': g1['ship'], 'score': g2['score'] if g2 else None})
    await pg2.evaluate("() => window.openArcadeGame('jump')")
    await pg2.wait_for_timeout(400)
    await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return s.startT <= 0 ? s : null; }", 10, 0.15)
    cb = await pg2.evaluate("() => window.__WT.arcade.canvas()")
    await pg2.touchscreen.tap(cb['x'] + cb['w'] * 0.5, cb['y'] + cb['h'] * 0.6)
    j1 = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.p && s.p[1] < 396 && !s.p[3]) ? s : null; }", 4, 0.05) or await pg2.evaluate("() => window.__WT.arcade.state()")
    chk('I9 모바일 레트로 점프 회귀: 화면 터치 탭 → 점프 (공중)', j1['p'][1] < 396 and not j1['p'][3], {'p': j1['p']})
    await pg2.evaluate("() => window.__WT.arcade.close()")
    await pg2.wait_for_timeout(200)
    chk('I10 모바일 콘솔 pageerror 0 · console error 0 · 4xx/5xx 0', len(errs2) == 0 and len(cerrs2) == 0 and len(bad2) == 0, {'errs': errs2[:3], 'cerrs': cerrs2[:3], 'bad': bad2[:3]})
    await ctx2.close()
    await br.close()


    fails = [r for r in RES if not r[1]]
    print('\n==== am64 QA (mobile) SUMMARY: %d/%d PASS, %d FAIL ====' % (len(RES) - len(fails), len(RES), len(fails)), flush=True)
    for f in fails:
        print('FAILED:', f[0], '|', str(f[2])[:600], flush=True)
    await p.stop()
    sys.exit(0 if not fails else 1)


asyncio.run(main())

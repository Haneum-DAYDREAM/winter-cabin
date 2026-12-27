"""am43 QA (4) — 2층 웰컴 보리차 즉시 전달(#5) · 2층 낮잠 방향/중앙(#10) · 재입장 시 매번"""
import os, sys, json, asyncio, time, math
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

PASS = []; FAIL = []
def ok(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail)[:260] if detail else ''), flush=True)

async def poll(fn, cond, timeout=10.0, step=0.2):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await fn()
        if cond(last): return last
        await asyncio.sleep(step)
    return last

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1000)

        # ---- #5 웰컴 보리차 타임라인 ----
        t0 = time.time()
        await pg.evaluate("() => window.__WT.atticEnter()")
        tl = []; seen_bubbles = set(); saw_toast = ''
        first = None
        for i in range(400):
            hs = await pg.evaluate("() => ({ h: window.__WT.hongState(), toast: (document.getElementById('toast') || {}).textContent || '' })")
            st = hs['h'].get('state')
            for b in (hs['h'].get('bubbles') or []): seen_bubbles.add(b)
            if hs['toast'] and '보리차' in hs['toast']: saw_toast = hs['toast']
            if first is None:
                first = (round(time.time() - t0, 2), st, hs['h'].get('x'), hs['h'].get('z'))
            if not tl or tl[-1][1] != st:
                tl.append([round(time.time() - t0, 2), st])
            if st == 'greetTalk':
                break
            await pg.wait_for_timeout(150)
        t_greet = round(time.time() - t0, 2)
        print('WELCOME', json.dumps(tl, ensure_ascii=False), 'first', first, 't_greetTalk', t_greet, flush=True)
        ok('#5 starts_at_fridge', first is not None and first[1] == 'fridgeOpen', first)
        ok('#5 states_flow', [x[1] for x in tl][:4] == ['fridgeOpen', 'takeDrink', 'toPlayer', 'greetTalk'], tl)
        ok('#5 welcome_drink_bubble', any('웰컴 드링크' in b for b in seen_bubbles), list(seen_bubbles)[:5])
        # greetTalk 후 0.6게임초(헤드리스 ~15초) 뒤 둘째 대사 + 토스트
        after = None
        for _ in range(120):
            after = await pg.evaluate("() => ({ h: window.__WT.hongState(), toast: (document.getElementById('toast') || {}).textContent || '' })")
            if any('오셨어요' in b for b in (after['h'].get('bubbles') or [])) or '보리차' in after['toast']: break
            await pg.wait_for_timeout(250)
        print('after greetTalk', json.dumps({'say': after['h'].get('say'), 'bubbles': after['h'].get('bubbles'), 'toast': after['toast']}, ensure_ascii=False), flush=True)
        ok('#5 greeting_line', any('안녕하십니까' in b for b in (after['h'].get('bubbles') or [])) or '안녕하십니까' in (after['h'].get('say') or ''), after['h'].get('bubbles'))
        ok('#5 second_line_or_toast', any('오셨어요' in b for b in (after['h'].get('bubbles') or [])) or '보리차' in after['toast'] or '보리차' in saw_toast, (after['h'].get('bubbles'), after['toast'], saw_toast))
        print('t_greetTalk_real_sec', t_greet, flush=True)

        # ---- #10 2층 낮잠 — 햇살 방석 / 핑크 방석 ----
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('sun')")
        ts2 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True and r.get('sleepSpot') == 'sun', 12)
        want2 = await pg.evaluate("(t) => window.__WT.taeyangNapFaceYaw(t.x, t.z)", ts2)
        dy2 = abs(((ts2['yaw'] - want2 + math.pi) % (2 * math.pi)) - math.pi)
        _sx = -21.95 + math.sin(ts2['yaw']) * 0.44 - math.cos(ts2['yaw']) * 0.265; _sz = -14.35 + math.cos(ts2['yaw']) * 0.44 + math.sin(ts2['yaw']) * 0.265
        ok('#10 attic_sun_center', abs(ts2['x'] - _sx) < 0.02 and abs(ts2['z'] - _sz) < 0.02, (ts2['x'], ts2['z'], round(_sx, 2), round(_sz, 2)))
        ok('#10 attic_sun_faces_room', dy2 < 0.08 and abs(ts2['yaw'] - 1.42) < 0.06, (round(ts2['yaw'], 3), round(want2, 3)))
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('cushion')")
        ts3 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True and r.get('sleepSpot') == 'cushion', 12)
        want3 = await pg.evaluate("(t) => window.__WT.taeyangNapFaceYaw(t.x, t.z)", ts3)
        dy3 = abs(((ts3['yaw'] - want3 + math.pi) % (2 * math.pi)) - math.pi)
        _px = -23.7 + math.sin(ts3['yaw']) * 0.44 - math.cos(ts3['yaw']) * 0.265; _pz = -15.1 + math.cos(ts3['yaw']) * 0.44 + math.sin(ts3['yaw']) * 0.265
        ok('#10 attic_pink_center', abs(ts3['x'] - _px) < 0.02 and abs(ts3['z'] - _pz) < 0.02, (ts3['x'], ts3['z'], round(_px, 2), round(_pz, 2)))
        ok('#10 attic_pink_faces_room', dy3 < 0.08 and abs(ts3['yaw'] - 1.40) < 0.06, (round(ts3['yaw'], 3), round(want3, 3)))
        await pg.evaluate("() => window.__WT.taeyangWake()")

        # ---- #5 두 번째 입장에도 다시 ----
        await pg.evaluate("() => window.__WT.atticExit()")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(600)
        h2 = await pg.evaluate("() => window.__WT.hongState()")
        ok('#5 second_entry_restarts', h2.get('state') in ('fridgeOpen', 'takeDrink', 'toPlayer'), h2.get('state'))

        print('SUCCESS', len(PASS), 'FAIL', len(FAIL), FAIL, flush=True)
        print('errs', errs[:4], 'cerrs', cerrs[:4], 'bad', bad[:4], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

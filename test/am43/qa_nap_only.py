"""am43 #10 낮잠 회귀 확인: 1층 방석 · 2층 햇살/핑크 방석 — 앵커 보정(몸통 중심 = 방석 중앙) + 방 안쪽 방향"""
import os, sys, json, asyncio, math, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

PASS = []; FAIL = []
def ok(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail)[:220] if detail else ''), flush=True)

FWD = 0.44; RIGHT = 0.265

def anchor(cx, cz, yaw):
    f, c = math.sin(yaw), math.cos(yaw)
    return (cx + f * FWD - c * RIGHT, cz + c * FWD + f * RIGHT)

async def poll(fn, cond, timeout=12.0, step=0.2):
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
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(500)
        for _ in range(4):
            if await pg.evaluate("() => window.__WT.taeyangSleepNow()"): break
            await pg.wait_for_timeout(600)
        ts = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True, 12)
        ex, ez = anchor(15.2, -9.15, ts['yaw'])
        want = await pg.evaluate("(t) => window.__WT.taeyangNapFaceYaw(t.x, t.z)", ts)
        dyaw = abs(((ts['yaw'] - want + math.pi) % (2 * math.pi)) - math.pi)
        ok('#10 cabin.center', abs(ts['x'] - ex) < 0.02 and abs(ts['z'] - ez) < 0.02 and ts.get('sleepPin') == [round(ts['x'], 3), round(ts['z'], 3)], f"root=({ts['x']},{ts['z']}) exp=({ex:.2f},{ez:.2f}) pin={ts.get('sleepPin')}")
        ok('#10 cabin.faces_room', dyaw < 0.08, round(ts['yaw'], 3))
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await to_attic(pg, 600)
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('sun')")
        a = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True and r.get('sleepSpot') == 'sun', 12)
        ex, ez = anchor(-21.95, -14.35, a['yaw'])
        ok('#10 sun.center', abs(a['x'] - ex) < 0.02 and abs(a['z'] - ez) < 0.02, f"root=({a['x']},{a['z']}) exp=({ex:.2f},{ez:.2f})")
        ok('#10 sun.faces_room', abs(a['yaw'] - 1.42) < 0.05, round(a['yaw'], 3))
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('cushion')")
        b = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True and r.get('sleepSpot') == 'cushion', 12)
        ex, ez = anchor(-23.7, -15.1, b['yaw'])
        ok('#10 pink.center', abs(b['x'] - ex) < 0.02 and abs(b['z'] - ez) < 0.02, f"root=({b['x']},{b['z']}) exp=({ex:.2f},{ez:.2f})")
        ok('#10 pink.faces_room', abs(b['yaw'] - 1.40) < 0.05, round(b['yaw'], 3))
        print('SUCCESS', len(PASS), 'FAIL', len(FAIL), FAIL, flush=True)
        print('errs', errs[:3], cerrs[:3], bad[:3], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())

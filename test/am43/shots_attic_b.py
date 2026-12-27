"""am43 2층 HUD 스크린샷 B: 태양이 집 폰트 · 낮잠 앞 방향 · 침대 스탠드 버튼"""
import os, sys, json, asyncio, time, base64, math
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
import numpy as np
from PIL import Image

DL = '/workspace/downloads'
OUT = 'test/am43/qa_shots'

HELP = """
window.__qa = {
  place(x, z) { const W = window.__WT; const y = W.player.pos.y; W.player.pos.set(x, y, z); W.player.baseY = y; try { W.deer.root.position.copy(W.player.pos); } catch (e) {} return true; },
  aimT(off, pitch, dist) { const W = window.__WT; const t = W.taeyangState(); const p = W.player.pos; const yaw = Math.atan2(t.x - p.x, t.z - p.z) + off; W.view.yaw = yaw; W.view.pitch = pitch; W.view.dist = dist; try { W.snapCamera(); } catch (e) {} return true; },
};
true;
"""


def mean_of(path):
    im = np.asarray(Image.open(path).convert('RGB')).astype(float)
    return round(float(im.mean()), 1)


async def take(pg, path):
    for i in range(8):
        try:
            await pg.screenshot(path=path, timeout=45000); return True
        except Exception as e:
            print('  shot retry', i, str(e)[:46], flush=True); await pg.wait_for_timeout(1200)
    return False


async def poll(fn, cond, timeout=15.0, step=0.25):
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
        ctx = pg = None
        for attempt in range(3):
            ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
            await pg.evaluate(HELP)
            await pg.evaluate("() => window.__enterCabinForGame()")
            await pg.wait_for_timeout(1000)
            await pg.evaluate("() => window.__WT.taeyangWake()")
            await to_attic(pg, 600)
            await pg.wait_for_timeout(800)
            await take(pg, f'{OUT}/_checkb.png')
            m = mean_of(f'{OUT}/_checkb.png')
            print('attempt', attempt, 'check mean', m, flush=True)
            if m >= 130: break
            print('  dark load — retry', flush=True)
            await ctx.close(); ctx = None
        if ctx is None:
            print('FAILED bright check'); await br.close(); return

        # 1) 태양이 집 팻말 (Galmuri11)
        await snap(pg, f'{DL}/am43_taeyang_house_font.png', {'oy': 'attic', 'tx': -21.6, 'tz': -16.3, 'yaw': 0.74, 'pitch': 0.38, 'dist': 9.2, 'pyaw': 0.5}, wait=1200)
        print('shot house font', mean_of(f'{DL}/am43_taeyang_house_font.png'), flush=True)

        # 2) 태양이 낮잠 — 햇살 방석 (앞 방향·정중앙)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('sun')")
        ts2 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True and r.get('sleepSpot') == 'sun', 15)
        await pg.evaluate("(t) => window.__qa.place(t.x + 2.3, t.z + 2.4)", ts2)
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__qa.aimT(0.4, 0.3, 4.6)")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => window.__WT.snapCamera()")
        await pg.wait_for_timeout(900)
        await take(pg, f'{DL}/am43_taeyang_nap_front.png')
        print('shot nap sun', mean_of(f'{DL}/am43_taeyang_nap_front.png'), json.dumps({k: ts2.get(k) for k in ('x', 'z', 'y', 'yaw')}), flush=True)

        # 3) 핑크 방석
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('cushion')")
        ts3 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True and r.get('sleepSpot') == 'cushion', 15)
        await pg.evaluate("(t) => window.__qa.place(t.x + 2.3, t.z + 2.4)", ts3)
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__qa.aimT(0.4, 0.32, 4.6)")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => window.__WT.snapCamera()")
        await pg.wait_for_timeout(900)
        await take(pg, f'{OUT}/taeyang_nap_front_pink.png')
        print('shot nap pink', mean_of(f'{OUT}/taeyang_nap_front_pink.png'), flush=True)
        await pg.evaluate("() => window.__WT.taeyangWake()")

        # 4) 침대 앞 → 스탠드 버튼
        await snap(pg, f'{DL}/am43_bed_stand_near.png', {'oy': 'attic', 'tx': 21.5, 'tz': -19.9, 'yaw': 0.0, 'pitch': 0.42, 'dist': 7.5, 'pyaw': 0.0}, wait=1500)
        info = await pg.evaluate("""() => ({ show: document.getElementById('ctx-bedlamp').classList.contains('show'), lbl: (document.querySelector('#ctx-bedlamp .lbl') || {}).textContent })""")
        print('bedlamp btn', info, 'mean', mean_of(f'{DL}/am43_bed_stand_near.png'), flush=True)
        print('errs', errs[:4], cerrs[:4], bad[:6], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

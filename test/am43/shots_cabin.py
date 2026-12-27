"""am43 1층 오두막 스크린샷: 간식 주기 연출 · 1층 낮잠(앞 방향)"""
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


async def poll(fn, cond, timeout=20.0, step=0.25):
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
        await pg.evaluate(HELP)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1500)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)

        # 간식 주기
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.7, t.z + 0.3); }")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => document.getElementById('ctx-snack').click()")
        await pg.wait_for_timeout(300)
        f0 = await pg.evaluate("() => window.__WT.taeyangFeed()")
        await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().bubbles.join(',')"), lambda s: '냠냠' in (s or ''), 45, 0.3)
        await pg.evaluate("() => window.__qa.aimT(0.5, 0.28, 4.6)")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { const W = window.__WT; try { W.snapCamera(); } catch (e) {} }")
        await pg.wait_for_timeout(700)
        await take(pg, f'{DL}/am43_taeyang_snack.png')
        print('shot snack', mean_of(f'{DL}/am43_taeyang_snack.png'), 'feedT0', f0, flush=True)
        await take(pg, f'{OUT}/taeyang_snack_2.png')
        await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().task"), lambda v: v is None, 70, 0.4)

        # 1층 낮잠
        for _ in range(4):
            ok = await pg.evaluate("() => window.__WT.taeyangSleepNow()")
            if ok: break
            await pg.wait_for_timeout(700)
        ts = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True, 15)
        await pg.evaluate("(t) => window.__qa.place(t.x + 1.6, t.z + 1.6)", ts)
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__qa.aimT(0.35, 0.34, 3.8)")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => { const W = window.__WT; try { W.snapCamera(); } catch (e) {} }")
        await pg.wait_for_timeout(700)
        await take(pg, f'{OUT}/cabin_nap_front.png')
        print('cabin nap', json.dumps({k: ts.get(k) for k in ('x', 'z', 'yaw', 'sleeping', 'sleepSpot')}, ensure_ascii=False), mean_of(f'{OUT}/cabin_nap_front.png'), flush=True)
        print('errs', errs[:3], cerrs[:3], bad[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

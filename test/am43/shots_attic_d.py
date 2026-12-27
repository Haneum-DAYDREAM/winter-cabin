"""am43 2층 스크린샷 D: 낮잠 앞 방향(카메라 정면 구도) · 유튜브 곡 전광판 카드"""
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

RENDER_JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  try { W.deer.root.visible = !!a.deer; } catch (e) {}
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz);
  try { r.render(s, c); } catch (e) { return 'ERR ' + String(e); }
  return r.domElement.toDataURL('image/jpeg', 0.92); }"""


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


async def canvas_shot(pg, path, a):
    for i in range(4):
        url = await pg.evaluate(RENDER_JS, a)
        if isinstance(url, str) and url.startswith('ERR'):
            print('  canvas_shot err retry', i, url[:140], flush=True); await pg.wait_for_timeout(1200); continue
        open(path, 'wb').write(base64.b64decode(url.split(',', 1)[1]))
        try: await pg.evaluate('() => { try { window.__WT.deer.root.visible = true; } catch (e) {} }')
        except Exception: pass
        print('shot', path, mean_of(path), flush=True); return True
    print('  canvas_shot FAILED', path, flush=True); return False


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
            await take(pg, f'{OUT}/_checkd.png')
            m = mean_of(f'{OUT}/_checkd.png')
            print('attempt', attempt, 'check mean', m, flush=True)
            if m >= 130: break
            print('  dark load — retry', flush=True)
            await ctx.close(); ctx = None
        if ctx is None:
            print('FAILED bright check'); await br.close(); return

        # 1) 태양이 낮잠 — 햇살 방석
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('sun')")
        ts2 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True and r.get('sleepSpot') == 'sun', 15)
        await pg.evaluate("(t) => window.__qa.place(t.x + 2.7, t.z + 2.7)", ts2)
        await pg.wait_for_timeout(600)
        await pg.evaluate("(v) => window.__qa.aimT(3.45, 0.34, 4.9)", 0)
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => window.__WT.snapCamera()")
        await pg.wait_for_timeout(900)
        await take(pg, f'{DL}/am43_taeyang_nap_front.png')
        print('shot nap sun', mean_of(f'{DL}/am43_taeyang_nap_front.png'), json.dumps({k: ts2.get(k) for k in ('x', 'z', 'y', 'yaw')}), flush=True)
        await canvas_shot(pg, f'{OUT}/taeyang_nap_sun_top.png', {'tx': ts2['x'], 'ty': 220.5, 'tz': ts2['z'], 'yaw': 0.78, 'pitch': 0.72, 'dist': 4.2, 'deer': True})

        # 2) 핑크 방석
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('cushion')")
        ts3 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True and r.get('sleepSpot') == 'cushion', 15)
        await pg.evaluate("(t) => window.__qa.place(t.x + 2.7, t.z + 2.7)", ts3)
        await pg.wait_for_timeout(600)
        await pg.evaluate("(v) => window.__qa.aimT(3.45, 0.34, 4.9)", 0)
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => window.__WT.snapCamera()")
        await pg.wait_for_timeout(900)
        await take(pg, f'{OUT}/taeyang_nap_front_pink.png')
        print('shot nap pink', mean_of(f'{OUT}/taeyang_nap_front_pink.png'), json.dumps({k: ts3.get(k) for k in ('x', 'z', 'y', 'yaw')}), flush=True)
        await pg.evaluate("() => window.__WT.taeyangWake()")

        # 3) 유튜브 곡 → 전광판 카드 (썸네일)
        await pg.evaluate("() => window.__WT.karaokeSelect(2)")
        await pg.wait_for_timeout(2500)
        ks = await pg.evaluate("() => window.__WT.karaokeState()")
        print('tv state', json.dumps(ks['tv'], ensure_ascii=False), flush=True)
        await canvas_shot(pg, f'{OUT}/office_karaoke_tv_yt.png', {'tx': -17.4, 'ty': 226.45, 'tz': 19.9, 'yaw': 3.14159, 'pitch': 0.0, 'dist': 13.0})
        await pg.evaluate("() => window.__WT.karaokeSelect(7)")
        await pg.wait_for_timeout(2000)
        await canvas_shot(pg, f'{OUT}/office_karaoke_tv_yt2.png', {'tx': -17.4, 'ty': 226.45, 'tz': 19.9, 'yaw': 3.14159, 'pitch': 0.0, 'dist': 13.0})
        await pg.evaluate("() => window.__WT.karaokeSelect(0)")
        await pg.wait_for_timeout(500)
        print('errs', errs[:4], cerrs[:4], bad[:6], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

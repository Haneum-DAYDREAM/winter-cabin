"""am43 2층 스크린샷 A: 쉼터 무드 · 액자 11개 · 태양이 집 폰트 · 낮잠(앞 방향) · 침대 스탠드 버튼"""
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
  try { W.deer.root.visible = false; } catch (e) {}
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
            print('  canvas_shot err retry', i, url[:120], flush=True)
            await pg.wait_for_timeout(1200); continue
        open(path, 'wb').write(base64.b64decode(url.split(',', 1)[1]))
        try: await pg.evaluate('() => { try { window.__WT.deer.root.visible = true; } catch (e) {} }')
        except Exception: pass
        print('shot', path, mean_of(path), flush=True); return True
    print('  canvas_shot FAILED', path, flush=True); return False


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
        ctx = pg = None
        for attempt in range(3):
            ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
            await pg.evaluate(HELP)
            await pg.evaluate("() => window.__enterCabinForGame()")
            await pg.wait_for_timeout(1000)
            await pg.evaluate("() => window.__WT.taeyangWake()")
            await to_attic(pg, 600)
            await pg.wait_for_timeout(800)
            await take(pg, f'{OUT}/_check.png')
            m = mean_of(f'{OUT}/_check.png')
            print('attempt', attempt, 'check mean', m, flush=True)
            if m >= 130: break
            print('  dark load — retry', flush=True)
            await ctx.close(); ctx = None
        if ctx is None:
            print('FAILED bright check'); await br.close(); return

        # 액자 11개 배치 (캔버스 렌더: 벽면 한눈에)
        await canvas_shot(pg, f'{OUT}/gallery_north_11.png', {'tx': 0, 'ty': 226.6, 'tz': -25.5, 'yaw': 0.0, 'pitch': 0.0, 'dist': 24.0})
        await canvas_shot(pg, f'{OUT}/gallery_east_11.png', {'tx': 25.5, 'ty': 226.4, 'tz': -11.0, 'yaw': -1.5708, 'pitch': 0.0, 'dist': 23.0})
        await canvas_shot(pg, f'{OUT}/gallery_west_11.png', {'tx': -25.5, 'ty': 226.4, 'tz': -9.0, 'yaw': 1.5708, 'pitch': 0.0, 'dist': 21.0})

        # 2층 쉼터 무드 (am40_attic_cozy_dark 비교)
        await snap(pg, f'{DL}/am43_shelter_mood.png', {'oy': 'attic', 'tx': 0, 'tz': -13, 'yaw': 0.0, 'pitch': 0.32, 'dist': 11.5, 'pyaw': 0.0}, wait=1200)
        print('shot shelter', mean_of(f'{DL}/am43_shelter_mood.png'), flush=True)
        await take(pg, f'{OUT}/_check2.png'); print('  recheck', mean_of(f'{OUT}/_check2.png'), flush=True)

        # 태양이 집 팻말 — Galmuri11 + 스티커 제거
        await snap(pg, f'{DL}/am43_taeyang_house_font.png', {'oy': 'attic', 'tx': -21.6, 'tz': -16.3, 'yaw': 0.74, 'pitch': 0.38, 'dist': 9.2, 'pyaw': 0.5}, wait=1200)
        print('shot house font', mean_of(f'{DL}/am43_taeyang_house_font.png'), flush=True)

        # 태양이 낮잠 — 햇살 방석
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('sun')")
        ts2 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True and r.get('sleepSpot') == 'sun', 12)
        await pg.evaluate("(t) => window.__qa.place(t.x + 2.4, t.z + 2.5)", ts2)
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__qa.aimT(0.4, 0.3, 4.4)")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__WT.snapCamera()")
        await pg.wait_for_timeout(700)
        await take(pg, f'{DL}/am43_taeyang_nap_front.png')
        print('sun nap', json.dumps({k: ts2.get(k) for k in ('x', 'z', 'y', 'yaw', 'sleeping', 'sleepSpot', 'sleepPin')}, ensure_ascii=False), mean_of(f'{DL}/am43_taeyang_nap_front.png'), flush=True)
        await take(pg, f'{OUT}/_check3.png'); print('  recheck3', mean_of(f'{OUT}/_check3.png'), flush=True)

        # 핑크 방석
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('cushion')")
        ts3 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True and r.get('sleepSpot') == 'cushion', 12)
        await pg.evaluate("(t) => window.__qa.place(t.x + 2.4, t.z + 2.5)", ts3)
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__qa.aimT(0.4, 0.32, 4.4)")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__WT.snapCamera()")
        await pg.wait_for_timeout(700)
        await take(pg, f'{OUT}/taeyang_nap_front_pink.png')
        print('pink nap', json.dumps({k: ts3.get(k) for k in ('x', 'z', 'y', 'yaw', 'sleeping', 'sleepSpot', 'sleepPin')}, ensure_ascii=False), mean_of(f'{OUT}/taeyang_nap_front_pink.png'), flush=True)
        await pg.evaluate("() => window.__WT.taeyangWake()")

        # 침대 앞 접근 → 스탠드 버튼
        await snap(pg, f'{DL}/am43_bed_stand_near.png', {'oy': 'attic', 'tx': 21.5, 'tz': -19.9, 'yaw': 0.0, 'pitch': 0.42, 'dist': 7.5, 'pyaw': 0.0}, wait=1500)
        info = await pg.evaluate("""() => ({ show: document.getElementById('ctx-bedlamp').classList.contains('show'), lbl: (document.querySelector('#ctx-bedlamp .lbl') || {}).textContent })""")
        print('bedlamp btn', info, 'mean', mean_of(f'{DL}/am43_bed_stand_near.png'), flush=True)
        print('errs', errs[:4], cerrs[:4], bad[:6], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

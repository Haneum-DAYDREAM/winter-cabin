"""am42 완료 스크린샷 — 1층(포즈·간식·낮잠·발자국) + 2층(태양이 코너·집·이름표·갤러리·코타츠·조명)."""
import os, sys, json, asyncio, time, base64
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

DL = '/workspace/downloads'
OUT = 'test/am42/qa_shots'
os.makedirs(OUT, exist_ok=True)

HELP = """
window.__qa = {
  place(x, z) { const W = window.__WT; const y = W.player.pos.y; W.player.pos.set(x, y, z); W.player.baseY = y; try { W.deer.root.position.copy(W.player.pos); } catch (e) {} return true; },
  cam(yaw, pitch, dist) { const W = window.__WT; W.view.yaw = yaw; W.view.pitch = pitch; W.view.dist = dist; try { W.snapCamera(); } catch (e) {} return true; },
  aimT(off, pitch, dist) { const W = window.__WT; const t = W.taeyangState(); const p = W.player.pos; const yaw = Math.atan2(t.x - p.x, t.z - p.z) + off; W.view.yaw = yaw; W.view.pitch = pitch; W.view.dist = dist; try { W.snapCamera(); } catch (e) {} return true; },
};
true;
"""
RENDER_JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  try { W.deer.root.visible = false; } catch (e) {}
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz); r.render(s, c); return r.domElement.toDataURL('image/jpeg', 0.92); }"""

async def shot(pg, path, wait=900):
    await pg.wait_for_timeout(wait)
    await pg.evaluate("() => { const W = window.__WT; try { W.snapCamera(); } catch (e) {} }")
    await pg.wait_for_timeout(900)
    await pg.screenshot(path=path)
    print('shot', path, flush=True)

async def canvas_shot(pg, path, a):
    url = await pg.evaluate(RENDER_JS, a)
    open(path, 'wb').write(base64.b64decode(url.split(',', 1)[1]))
    print('shot', path, flush=True)

async def poll(fn, cond, timeout=30.0, step=0.3):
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
        await pg.wait_for_timeout(1300)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(400)

        # 1) 📸 같이 찍기
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.6, t.z + 0.1); return true; }")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => document.getElementById('ctx-photo').click()")
        await poll(lambda: pg.evaluate("() => window.__WT.taeyangAm42().photoT"), lambda v: v >= 0, 5)
        await pg.evaluate("() => window.__qa.aimT(0.55, 0.26, 5.4)")
        await shot(pg, f'{DL}/am42_taeyang_photo_pose.png', 900)
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 5.2, t.z); return true; }")
        await poll(lambda: pg.evaluate("() => window.__WT.taeyangAm42().photoT"), lambda v: v < 0, 6)

        # 2) 🦴 간식 주기
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.6, t.z + 0.1); return true; }")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => document.getElementById('ctx-snack').click()")
        await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().bubbles.join(',')"), lambda s: '냠냠' in (s or ''), 30)
        await pg.evaluate("() => window.__qa.aimT(0.5, 0.26, 4.2)")
        await shot(pg, f'{DL}/am42_taeyang_snack.png', 400)
        await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().task"), lambda v: v is None, 45)

        # 3) 🐾 발자국
        pw = await poll(lambda: pg.evaluate("() => ({ a: window.__WT.taeyangAm42(), ts: window.__WT.taeyangState() })"), lambda r: r['a']['pawActive'] > 0, 40)
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.4, t.z + 1.2); return true; }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__qa.aimT(0.45, 0.5, 4.6)")
        await shot(pg, f'{DL}/am42_taeyang_pawprints.png', 300)

        # 4) 😴 낮잠 높이 (방석 위 뽀송하게)
        await pg.evaluate("() => window.__WT.taeyangSleepNow()")
        s1 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] and r['y'] >= 0.55, 25)
        await pg.evaluate("(t) => window.__qa.place(t.x + 1.5, t.z + 1.5)", s1)
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__qa.aimT(0.35, 0.34, 3.6)")
        await shot(pg, f'{DL}/am42_taeyang_nap_height.png', 800)

        # ---------------- 2층 ----------------
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await to_attic(pg, 2400)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(400)
        # 태양이 용품 코너 (집·이름표·스티커·햇살 방석·밥/물그릇)
        await snap(pg, f'{DL}/am42_taeyang_house_sign.png', {'tx': -21.6, 'tz': -16.3, 'yaw': 0.74, 'pitch': 0.38, 'dist': 9.2, 'pyaw': 0.5})
        await snap(pg, f'{DL}/am42_taeyang_corner.png', {'tx': -21.9, 'tz': -16.0, 'yaw': 1.18, 'pitch': 0.32, 'dist': 10.5, 'pyaw': 1.5})
        await snap(pg, f'{OUT}/shelter_wide.png', {'tx': 0, 'tz': -13, 'yaw': 0.0, 'pitch': 0.32, 'dist': 11.5, 'pyaw': 0.0})
        await snap(pg, f'{OUT}/kotatsu.png', {'tx': 13.4, 'tz': -19.4, 'yaw': 0.35, 'pitch': 0.42, 'dist': 7.5, 'pyaw': 0.0})
        await snap(pg, f'{OUT}/beds_corner.png', {'tx': 21.0, 'tz': -21.0, 'yaw': -0.6, 'pitch': 0.34, 'dist': 10.0, 'pyaw': 0.0})

        # 벽면(캔버스 렌더: UI 없이 벽면 아이템 확인용)
        await canvas_shot(pg, f'{DL}/am42_whiteboard_clock.png', {'tx': -2.2, 'ty': 225.4, 'tz': 18.6, 'yaw': 3.14159, 'pitch': 0.0, 'dist': 8.0})
        await canvas_shot(pg, f'{OUT}/clock.png', {'tx': -25.4, 'ty': 227.2, 'tz': 2.7, 'yaw': 1.5708, 'pitch': 0.0, 'dist': 6.5})
        await canvas_shot(pg, f'{OUT}/north_wall.png', {'tx': 0, 'ty': 224.0, 'tz': -25.5, 'yaw': 0.0, 'pitch': 0.0, 'dist': 20.0})
        await canvas_shot(pg, f'{OUT}/west_wall.png', {'tx': -25.5, 'ty': 224.2, 'tz': -13.0, 'yaw': 1.5708, 'pitch': 0.0, 'dist': 21.0})
        print('errs', errs[:3], cerrs[:3], bad[:5], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

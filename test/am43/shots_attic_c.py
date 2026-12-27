"""am43 2층/사무실 스크린샷 C: 노래방 전광판(CARTOON) · 파노라마 통창 · 화이트보드 3줄 · 노래방 모달(10곡) · 유튜브 카드 · 1920 비교컷"""
import os, sys, json, asyncio, time, base64, math
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
import numpy as np
from PIL import Image

DL = '/workspace/downloads'
OUT = 'test/am43/qa_shots'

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
            print('  canvas_shot err retry', i, url[:140], flush=True); await pg.wait_for_timeout(1200); continue
        open(path, 'wb').write(base64.b64decode(url.split(',', 1)[1]))
        try: await pg.evaluate('() => { try { window.__WT.deer.root.visible = true; } catch (e) {} }')
        except Exception: pass
        print('shot', path, mean_of(path), flush=True); return True
    print('  canvas_shot FAILED', path, flush=True); return False


async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx = pg = None
        for attempt in range(3):
            ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
            await pg.evaluate("() => window.__enterCabinForGame()")
            await pg.wait_for_timeout(1000)
            await to_attic(pg, 600)
            await pg.wait_for_timeout(1000)
            await take(pg, f'{OUT}/_checkc.png')
            m = mean_of(f'{OUT}/_checkc.png')
            print('attempt', attempt, 'check mean', m, flush=True)
            if m >= 130: break
            print('  dark load — retry', flush=True)
            await ctx.close(); ctx = None
        if ctx is None:
            print('FAILED bright check'); await br.close(); return

        # 1) 사무실 남쪽 벽 — 노래방 전광판 (CARTOON 영상 VideoTexture)
        await pg.wait_for_timeout(800)
        await canvas_shot(pg, f'{DL}/am43_office_karaoke_tv.png', {'tx': -17.4, 'ty': 226.45, 'tz': 19.9, 'yaw': 3.14159, 'pitch': 0.0, 'dist': 13.0})
        await canvas_shot(pg, f'{OUT}/office_karaoke_tv_wide.png', {'tx': -17.4, 'ty': 225.6, 'tz': 19.9, 'yaw': 3.14159, 'pitch': 0.03, 'dist': 17.0})

        # 2) 사무실 동쪽 벽 — 파노라마 통창(세로 창살 4줄)
        await canvas_shot(pg, f'{OUT}/office_pano_window.png', {'tx': 25.9, 'ty': 226.75, 'tz': 8.0, 'yaw': -1.5708, 'pitch': 0.0, 'dist': 17.0})
        await canvas_shot(pg, f'{OUT}/office_pano_window_2.png', {'tx': 25.9, 'ty': 226.2, 'tz': 8.0, 'yaw': -1.5708, 'pitch': 0.0, 'dist': 13.5})

        # 3) 화이트보드 3줄
        await canvas_shot(pg, f'{DL}/am43_whiteboard_3lines.png', {'tx': -2.2, 'ty': 225.4, 'tz': 18.6, 'yaw': 3.14159, 'pitch': 0.0, 'dist': 8.0})

        # 4) 노래방 모달 (CARTOON) + 유튜브 채널
        await pg.evaluate("() => window.__WT.openKaraoke()")
        await pg.wait_for_timeout(1500)
        await take(pg, f'{DL}/am43_karaoke_modal.png')
        print('shot modal cartoon', mean_of(f'{DL}/am43_karaoke_modal.png'), flush=True)
        await pg.evaluate("() => window.__WT.karaokeSelect(2)")
        await pg.wait_for_timeout(2500)
        await take(pg, f'{DL}/am43_karaoke_modal_yt.png')
        print('shot modal yt', mean_of(f'{DL}/am43_karaoke_modal_yt.png'), flush=True)
        await pg.evaluate("() => window.__WT.closeKaraoke()")
        await pg.wait_for_timeout(2000)
        await canvas_shot(pg, f'{OUT}/office_karaoke_tv_yt.png', {'tx': -17.4, 'ty': 226.45, 'tz': 19.9, 'yaw': 3.14159, 'pitch': 0.0, 'dist': 13.0})
        ks = await pg.evaluate("() => window.__WT.karaokeState()")
        print('karaoke state after yt card', json.dumps({'idx': ks['idx'], 'tv': ks['tv']}, ensure_ascii=False), flush=True)
        await pg.evaluate("() => window.__WT.karaokeSelect(0)")
        await pg.wait_for_timeout(500)
        print('errs', errs[:4], cerrs[:4], bad[:6], flush=True)
        await ctx.close()

        # 5) 1920×800 비교 컷 (am40_attic_cozy_dark.png 와 같은 뷰포트)
        for attempt in range(4):
            ctx2, pg2, e2, c2, b2 = await open_page(br, {'width': 1920, 'height': 800}, False)
            await pg2.evaluate("() => window.__enterCabinForGame()")
            await pg2.wait_for_timeout(1000)
            await to_attic(pg2, 800)
            await pg2.wait_for_timeout(900)
            await take(pg2, f'{OUT}/_checkw.png')
            m = mean_of(f'{OUT}/_checkw.png')
            print('wide attempt', attempt, 'mean', m, flush=True)
            if m >= 130:
                await snap(pg2, f'{OUT}/shelter_mood_1920.png', {'oy': 'attic', 'tx': 0, 'tz': -13, 'yaw': 0.0, 'pitch': 0.32, 'dist': 11.5, 'pyaw': 0.0}, wait=1200)
                print('shot wide', mean_of(f'{OUT}/shelter_mood_1920.png'), flush=True)
                await ctx2.close()
                break
            await ctx2.close()
        await br.close()

asyncio.run(main())

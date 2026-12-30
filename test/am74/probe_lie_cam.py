"""am74 probe — 눕기 카메라 구도/탑뷰 확인용 임시 스크립트"""
import sys, asyncio, os
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am58')
from am58_util import *
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am74')
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')

PORT = 8575
VER = '20261231am74'
SH = '/workspace/tmp_am74/probe/'
os.makedirs(SH, exist_ok=True)
import am58_util as U
U.VER = VER


async def main():
    import qa_am74 as Q
    serve(PORT)
    Q.PORT = PORT
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await Q.open_page74(br, vp={'width': 1000, 'height': 700}, owner='omxdw1bhwqkcvsr26')
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    try: await pg.evaluate("() => { if (window.__atticArcadeNotice && window.__atticArcadeNotice.isOpen()) window.__atticArcadeNotice.hide(); }")
    except Exception: pass
    await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-37.48, 7.65, 0); W.atticPoseToggle('jjimmat', 4); }")
    await pg.wait_for_timeout(2200)
    await pg.screenshot(path=SH + 'lie4_desktop_default.png')
    await pg.evaluate("() => { const W=window.__WT; W.view.target.z -= 0.55; }")
    await pg.wait_for_timeout(1200)
    await pg.screenshot(path=SH + 'lie4_desktop_mid.png')
    return
    # 데스크톱 사이즈에서도
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(1206, 800, false); window.__WT.renderer.setPixelRatio(1); } catch (e) {} }")
    await pg.evaluate("() => { const W=window.__WT; W.view.yaw = 0.12; W.view.dist = 6.4; }")
    await pg.wait_for_timeout(1200)
    await pg.screenshot(path=SH + 'lie4_south_desktop.png')
    # 탑뷰 (기울인 각도)
    await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(400)
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(1206, 1512, false); window.__WT.renderer.setPixelRatio(1); } catch (e) {} }")
    await pg.evaluate("() => window.__WT.atticSeed(-25.6, 17.0, 0)")
    await Q.shot_cam(pg, SH + 'top_tilt.png', (-37.9, 220 + 8.1, 12.6), (-37.9, 220, 11.0), fov=95)
    await Q.shot_cam(pg, SH + 'top_old.png', (-39.0, 220 + 8.2, 11.5), (-39.0, 220, 11.51), fov=95)
    print('errs', errs[:3], cerrs[:3], bad[:3])
    await ctx.close()
    await br.close()
    await p.stop()

asyncio.run(main())

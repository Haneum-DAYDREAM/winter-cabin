import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

OUT = os.path.join(ROOT, 'test/am41/probe')
os.makedirs(OUT, exist_ok=True)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False, net='local', ver='20261227am41')
        # 1F entry view (right after entering cabin)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=os.path.join(OUT, 'entry_cabin.png'))
        st = await pg.evaluate("() => { const W = window.__WT; return { inCabin: W.state.inCabin, inAttic: W.state.inAttic, pos: { x: W.player.pos.x, y: W.player.pos.y, z: W.player.pos.z }, yaw: W.player.yaw, view: { yaw: W.view.yaw, pitch: W.view.pitch, dist: W.view.dist, ty: W.view.target.y, tz: W.view.target.z }, spawn: W.world.cabinSpawn || null }; }")
        print('CABIN ENTRY', json.dumps(st), flush=True)
        # attic entry
        await pg.evaluate("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=os.path.join(OUT, 'entry_attic.png'))
        st2 = await pg.evaluate("() => { const W = window.__WT; return { pos: { x: W.player.pos.x, y: W.player.pos.y, z: W.player.pos.z }, yaw: W.player.yaw, view: { yaw: W.view.yaw, pitch: W.view.pitch, dist: W.view.dist, ty: W.view.target.y, tz: W.view.target.z }, cam: W.camInfo ? W.camInfo() : null }; }")
        print('ATTIC ENTRY', json.dumps(st2), flush=True)
        info = await pg.evaluate("""() => { const W = window.__WT;
          const pba = W.world.petBall.attic; const list = W.taeyangBallList ? W.taeyangBallList('attic') : null;
          const ball = W.taeyangBallState(); const cnt = W.taeyangBallCount();
          const wins = (W.world.atticWindows||[]).map(w => ({ x: +w.position.x.toFixed(1), y: +w.position.y.toFixed(1), z: +w.position.z.toFixed(1), ry: +w.rotation.y.toFixed(2), w: w.userData.windowSize[0], h: w.userData.windowSize[1], photo: w.userData.windowPhoto }));
          const fr = (W.world.atticGalleryFrames||[]).map(f => ({ x: +f.position.x.toFixed(1), y: +f.position.y.toFixed(1), z: +f.position.z.toFixed(1), ry: +f.rotation.y.toFixed(2), vis: f.visible }));
          const ms = pba ? { meshPos: { x: pba.mesh.position.x, y: pba.mesh.position.y, z: pba.mesh.position.z }, visible: pba.mesh.visible, parent: pba.mesh.parent && pba.mesh.parent.name, rest: pba.rest, wp: pba.mesh.getWorldPosition(new (pba.mesh.position.constructor)()).toArray ? null : null } : null;
          return { ball: ball, cnt: cnt, pba: ms, wins: wins, frames: fr, lights: W.atticLights(), cozy: W.atticCozyState(), carol: W.atticCarol() }; }""")
        print('INFO', json.dumps(info, ensure_ascii=False), flush=True)
        # look at the ball from the pet corner
        await snap(pg, os.path.join(OUT, 'ball_area.png'), {'oy': 'attic', 'tx': -19.0, 'tz': -11.5, 'pyaw': 0, 'yaw': 0, 'pitch': 0.25, 'dist': 5.5})
        print('errs', errs[:5], cerrs[:5], bad[:5], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())

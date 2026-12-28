import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am46')
import harness as H
from shot_util import canvas_shot
H.VER = '20261228am47'
OUT = '/workspace/tmp_am47/'
MEAS_JS = """() => { const W = window.__WT; const d = W.deer; const cone = W.world && W.__coneProbe ? W.__coneProbe : null;
  return null; }"""

async def measure(pg):
    return await pg.evaluate("""() => { const W = window.__WT; const d = W.deer;
      // 콘은 손(deer.hand)의 자식 — deer.hand.children 중 userData.coneHeight 가진 그룹을 찾는다
      if (!W.__coneRef) { let c = null; for (const ch of d.hand.children) { if (ch.userData && ch.userData.coneHeight) c = ch; } if (!c) for (const ch of d.hand.children) if (ch.children.length > 5) c = ch; W.__coneRef = c; }
      const cone = W.__coneRef; if (!cone) return { err: 'no cone' };
      d.root.updateWorldMatrix(true, true);
      const loc = (x, y, z) => { const v = d.root.position.clone(); v.set(x, y, z); cone.localToWorld(v); d.root.worldToLocal(v); return [+v.x.toFixed(2), +v.y.toFixed(2), +v.z.toFixed(2)]; };
      const st = W.iceStealState();
      return { t: st.animT, on: st.animOn, sc: +(cone.scale.x).toFixed(2), rx: +cone.rotation.x.toFixed(2), base: loc(0, 0, 0), mid: loc(0, 0.52, 0), top: loc(0, 1.0, 0), arm: [+d.arms.R.rotation.x.toFixed(2), +d.arms.R.rotation.y.toFixed(2), +d.arms.R.rotation.z.toFixed(2)], pos: [+cone.position.x.toFixed(2), +cone.position.y.toFixed(2), +cone.position.z.toFixed(2)] }; }""")

async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width': 640, 'height': 420}, False)
        await H.to_cabin(pg, 400); await H.to_attic(pg, 1200)
        ic = await pg.evaluate("() => window.__WT.world.atticIceCream ? window.__WT.world.atticIceCream.pos : null")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.2, p.z + 1.0, 1.9)", ic)
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__WT.iceSteal()")
        for i in range(120):
            await pg.wait_for_timeout(250)
            m = await measure(pg)
            t = (m.get('t') or 0)
            if 0.95 <= t <= 1.35 and not getattr(measure, 'd1', False):
                measure.d1 = True; print('MID', json.dumps(m), flush=True)
                pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z, window.__WT.player.yaw]")
                await pg.evaluate("() => { try { window.__WT && window.__WT.snapCamera && 0; } catch(e){} }")
                await canvas_shot(pg, OUT + 'cone_front_mid.png', {'tx': pp[0], 'ty': pp[1] + 1.15, 'tz': pp[2], 'yaw': pp[3] + 0.0, 'pitch': 0.04, 'dist': 2.6, 'hideDeer': False}, fov=46)
                await canvas_shot(pg, OUT + 'cone_side_mid.png', {'tx': pp[0], 'ty': pp[1] + 1.15, 'tz': pp[2], 'yaw': pp[3] + 1.35, 'pitch': 0.04, 'dist': 2.6, 'hideDeer': False}, fov=46)
                print('after shots', json.dumps(await measure(pg)), flush=True)
            if 1.7 <= t <= 2.2 and not getattr(measure, 'd2', False):
                measure.d2 = True; print('LATE', json.dumps(m), flush=True); break
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z, window.__WT.player.yaw]")
        await canvas_shot(pg, OUT + 'cone_front_pre.png', {'tx': pp[0], 'ty': pp[1] + 1.15, 'tz': pp[2], 'yaw': pp[3] + 0.0, 'pitch': 0.04, 'dist': 2.6, 'hideDeer': False}, fov=46)
        await canvas_shot(pg, OUT + 'cone_side_pre.png', {'tx': pp[0], 'ty': pp[1] + 1.15, 'tz': pp[2], 'yaw': pp[3] + 1.35, 'pitch': 0.04, 'dist': 2.6, 'hideDeer': False}, fov=46)
        print('ERRS', errs[:3], cerrs[:3])
        await br.close()
asyncio.run(main())

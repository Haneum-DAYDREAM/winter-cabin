import sys, asyncio, json, math, os
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'shots/'
os.makedirs(SH, exist_ok=True)

async def main():
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1000, 'height': 900}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
    # hide NPCs for a clean look
    await pg.evaluate("""() => { const W=window.__WT; W.scene.traverse(o => { if (o.name==='hongRoot'||o.name==='yoonRoot') o.visible=false; });
      W.player.pos.set(-31.5, 220.04, 14.5); W.player.yaw = 0; W.player.targetYaw = 0; W.view.yaw = 0; W.view.pitch = 0.16; W.view.dist = 3.2; W.state.roomPose = null; }""")
    await pg.wait_for_timeout(600)
    r = await pg.evaluate("() => { const W=window.__WT; const ok = W.jjimTowel(true); return { ok, st: W.jjimState().towelMesh, pos:[W.player.pos.x,W.player.pos.z] }; }")
    print('towel', r)
    await pg.wait_for_timeout(900)
    info = await pg.evaluate("""() => { const W=window.__WT; const t=W.deer._jjimTowel; if(!t) return null; t.updateMatrixWorld(true);
      const b = new (W.camera.position.constructor)(); let mn=[1e9,1e9,1e9], mx=[-1e9,-1e9,-1e9];
      t.traverse(o => { if (o.isMesh && o.geometry) { o.geometry.computeBoundingBox(); const bb=o.geometry.boundingBox; const m=o.matrixWorld.elements;
        for (let i=0;i<8;i++){ const x=i&1?bb.max.x:bb.min.x, y=i&2?bb.max.y:bb.min.y, z=i&4?bb.max.z:bb.min.z;
          const wx=m[0]*x+m[4]*y+m[8]*z+m[12], wy=m[1]*x+m[5]*y+m[9]*z+m[13], wz=m[2]*x+m[6]*y+m[10]*z+m[14];
          mn[0]=Math.min(mn[0],wx); mn[1]=Math.min(mn[1],wy); mn[2]=Math.min(mn[2],wz); mx[0]=Math.max(mx[0],wx); mx[1]=Math.max(mx[1],wy); mx[2]=Math.max(mx[2],wz); } } });
      let n=0; t.traverse(o=>{ if(o.isMesh) n++; });
      let hd = W.deer.head; hd.getWorldPosition(b);
      return { meshes:n, mmn: mn.map(v=>+v.toFixed(2)), mmx: mx.map(v=>+v.toFixed(2)), headWorld:[+b.x.toFixed(2),+b.y.toFixed(2),+b.z.toFixed(2)], root:[W.deer.root.position.x, W.deer.root.position.y, W.deer.root.position.z] }; }""")
    print('hat', json.dumps(info))
    hy = info['headWorld'][1] + 0.25
    tx, tz = info['headWorld'][0], info['headWorld'][2]
    for name, yaw, pitch, dist in [('towel_front', 0.0, 0.08, 3.0), ('towel_34', 0.62, 0.10, 3.0), ('towel_side', 1.5, 0.08, 3.0), ('towel_back', 2.75, 0.12, 3.0), ('towel_34b', -0.62, 0.10, 3.0)]:
        a = {'tx': tx, 'ty': hy, 'tz': tz, 'yaw': yaw, 'pitch': pitch, 'dist': dist, 'hideDeer': False}
        await canvas_shot(pg, SH + name + '.png', a, fov=34)
    print('errs', errs[:5], cerrs[:5])
    await br.close(); await p.stop()

asyncio.run(main())

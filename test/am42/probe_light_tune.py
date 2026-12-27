import os, sys, json, asyncio, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
from PIL import Image
OUT='test/am42/probe'
def stats(p):
    im=np.asarray(Image.open(p).convert('RGB')).astype(float); h,w,_=im.shape
    c=im[int(h*0.25):int(h*0.75), int(w*0.15):int(w*0.85)]
    m=c.reshape(-1,3).mean(0); return [round(m[0],1),round(m[1],1),round(m[2],1), round(m[0]-m[2],1), round(m.mean(),1)]
JS = """(a) => { const W = window.__WT; const w = W.world;
  /* manipulate via world objects */
  const lights = []; W.world.atticRoom.traverse(o => { if (o.isLight) lights.push(o); });
  const amb = w.atticAmbientLight; const sh = w.atticShelterLight; const oe = w.atticOfficeEastLight;
  const byPos = (x,z) => lights.find(l => Math.abs(l.position.x - x) < 0.2 && Math.abs(l.position.z - z) < 0.2);
  if (a.amb) { amb.intensity = a.amb[0]; amb.distance = a.amb[1]; amb.position.set(a.amb[2], a.amb[3], a.amb[4]); if (a.amb[5]) amb.color.set(a.amb[5]); }
  if (a.sh) { sh.intensity = a.sh[0]; sh.distance = a.sh[1]; if (a.sh[2]) sh.color.set(a.sh[2]); }
  const fw = byPos(-15.5, -12.5), fe = byPos(15.5, -12.5);
  if (a.fill) { for (const f of [fw, fe]) { if (f) { f.intensity = a.fill[0]; f.distance = a.fill[1]; if (a.fill[2]) f.color.set(a.fill[2]); } } }
  const ol = lights.find(l => Math.abs(l.position.x + 19.5) < 0.3);
  if (a.ol) { ol.intensity = a.ol[0]; ol.distance = a.ol[1]; }
  if (a.ambient) { const al = lights.find(l => l.isAmbientLight); if (al) { al.intensity = a.ambient[0]; if (a.ambient[1]) al.color.set(a.ambient[1]); } }
  if (a.extra) { let ex = W.world.atticRoom.getObjectByName('__probeEx'); if (!ex) { ex = new (amb.constructor)(a.extra[3] || 0xffa050, a.extra[0], a.extra[1], 1.3); ex.name = '__probeEx'; ex.position.set(a.extra[2][0], a.extra[2][1], a.extra[2][2]); W.world.atticRoom.add(ex); } else { ex.intensity = a.extra[0]; ex.distance = a.extra[1]; ex.position.set(a.extra[2][0], a.extra[2][1], a.extra[2][2]); } }
  if (a.oe) { oe.intensity = a.oe[0]; oe.distance = a.oe[1]; }
  return { amb: [amb.intensity, amb.distance], sh: [sh.intensity, sh.distance], fill: fw ? fw.intensity : null, ol: ol ? ol.intensity : null };
}"""
CAM = {'tx': 0.0, 'tz': -13.0, 'yaw': 0.0, 'pitch': 0.32, 'dist': 11.5, 'pyaw': 0.0}
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1920, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(900)
        await to_attic(pg, 1500)
        configs = {
            'M_warm': {'amb':[2.5,140,-1,11,10.2], 'sh':[60,40,'ffa050'], 'fill':[8,34,'ffb066'], 'ol':[1,10], 'oe':[0,10], 'ambient':[0.30,'ff9d4a'], 'extra':[120,30,[0,10,-20],'ff9d4a']},
            'N_warm': {'amb':[2.5,140,-1,11,10.2], 'sh':[90,40,'ffa050'], 'fill':[12,34,'ffb066'], 'ol':[1,10], 'oe':[0,10], 'ambient':[0.30,'ff9d4a'], 'extra':[180,30,[0,10,-20],'ff9d4a']},
            'O_warm': {'amb':[2.5,140,-1,11,10.2], 'sh':[70,40,'ffa050'], 'fill':[10,34,'ffb066'], 'ol':[1,10], 'oe':[0,10], 'ambient':[0.30,'ff9d4a'], 'extra':[150,30,[0,12,-14],'ffa050']},
        }
        for name, cfg in configs.items():
            r = await pg.evaluate(JS, cfg)
            await pg.wait_for_timeout(500)
            path=f'{OUT}/lit_{name}.png'
            await snap(pg, path, CAM)
            print(name, r, stats(path), flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())

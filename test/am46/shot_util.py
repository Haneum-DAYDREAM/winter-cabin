import os, sys, json, asyncio, base64
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
from PIL import Image
RENDER_JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  if (a.hideDeer) { try { W.deer.root.visible = false; } catch (e) {} }
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz);
  try { r.render(s, c); } catch (e) { return 'ERR ' + String(e); }
  const url = r.domElement.toDataURL('image/jpeg', 0.95);
  if (a.hideDeer) { try { W.deer.root.visible = true; } catch (e) {} }
  return url; }"""
async def canvas_shot(pg, path, a, fov=None):
    if fov:
        await pg.evaluate("(f) => { const c = window.__WT.camera; c.fov = f; c.updateProjectionMatrix(); }", fov)
    url = await pg.evaluate(RENDER_JS, a)
    if not url or url.startswith('ERR'): print('ERR', path, url); return
    raw = base64.b64decode(url.split(',',1)[1])
    tmp = path + '.jpg'; open(tmp,'wb').write(raw)
    Image.open(tmp).convert('RGB').save(path); os.remove(tmp)
    print('shot', path, flush=True)

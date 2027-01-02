# -*- coding: utf-8 -*-
import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8608; OUT='/workspace/downloads/am103'
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
class Srv:
    def __init__(self,port):
        http.server.ThreadingHTTPServer.allow_reuse_address=True
        self.h=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Q,directory=ROOT))
        threading.Thread(target=self.h.serve_forever,daemon=True).start(); time.sleep(0.4)
async def wait_cam(pg, tx, ty, tz, yaw, pitch, dist, tries=40):
    for i in range(tries):
        d = await pg.evaluate("""(a) => { const c=window.__WT.camera.position; const dx=c.x-a[0], dy=c.y-a[1], dz=c.z-a[2]; return Math.hypot(dx,dy,dz); }""", [tx, ty, tz])
        if d < 1.2: return i
        await pg.wait_for_timeout(400)
    return -1
async def main():
    Srv(PORT); errs=[]
    async with async_playwright() as p:
        br=await launch(p); ctx=await br.new_context(viewport={'width':1280,'height':800}, timezone_id='Asia/Seoul')
        pg=await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        async def route(rq, request):
            u=request.url; m=request.method
            if '/rest/v1/' not in u: await rq.continue_(); return
            await rq.fulfill(status=200 if m=='GET' else 201, body=(json.dumps(CFG) if 'kind=eq.config' in u else ('[]' if m=='GET' else '')), headers={'content-type':'application/json'})
        await pg.route('**/rest/v1/**', route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam103hat');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270102am103', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick','승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(1600)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m&&m.classList.contains('open')){const b=document.getElementById('un-ok'); if(b)b.click(); m.classList.remove('open'); m.style.display='none';} const g=document.getElementById('gift-notice'); if(g) g.classList.remove('on'); }")
        for i in range(100):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800)
        info = await pg.evaluate("""async () => {
          const W = window.__WT, gs = W.world.giantSnowman;
          const chars = await import('./characters.js?v=20270102am103');
          window.__hatMod = chars;
          const gx = gs.pos.x, gy = gs.pos.y, gz = gs.pos.z;
          W.player.pos.set(gx + 0.5, W.world.groundHeight ? gy : gy, gz + 4.6);
          W.player.baseY = gy; W.player.yaw = Math.PI;
          W.deer.root.position.copy(W.player.pos);
          window.__gh = { gx, gy, gz };
          const ty = gy + 5.6;
          W.view.target.set(gx, ty, gz); W.view.yaw = 0.0; W.view.pitch = 0.16; W.view.dist = 15.0;
          W.camera.position.set(gx, ty + Math.sin(0.16) * 15.0, gz + Math.cos(0.16) * 15.0);
          W.camera.lookAt(gx, ty, gz);
          return { gs: [gx, gy, gz], kids: gs.group.children.length };
        }""")
        print('giant', info)
        await pg.wait_for_timeout(2500)
        kinds = [('gat','giant_snowman_real_gat.png'), ('bokgeon','giant_snowman_real_bokgeon.png'), ('jokduri','giant_snowman_real_jokduri.png'), ('bokgeon','giant_snowman_real_bokgeon_pastelblue.png')]
        for kind, fname in kinds:
            res = await pg.evaluate("""(kind) => {
              const W = window.__WT, gs = W.world.giantSnowman, chars = window.__hatMod;
              const inner = (gs.group.children && gs.group.children[0] && gs.group.children[0].isGroup) ? gs.group.children[0] : gs.group;
              if (window.__tmpHat) { try { inner.remove(window.__tmpHat); } catch (e) {} window.__tmpHat = null; }
              const hat = chars.buildSnowmanTraditionHat(kind);
              hat.visible = true; hat.position.set(0, 1.20, 0);
              inner.add(hat); window.__tmpHat = hat;
              let recolored = 0;
              if (kind === 'bokgeon' && String(window.__hatMode) === 'blue') {}
              return { kind, vis: hat.visible, kids: hat.children.length };
            }""", kind)
            if fname.endswith('pastelblue.png'):
                rc = await pg.evaluate("""() => {
                  const hat = window.__tmpHat; let n = 0;
                  const blue1 = { color: 0xb9def7 }, blue2 = { color: 0xd3ecff };
                  hat.traverse((o) => { if (o.isMesh && o.material && o.material.color) {
                    const hex = o.material.color.getHex();
                    if (hex === 0x1c1f2b) { o.material = o.material.clone(); o.material.color.setHex(0xb9def7); o.material.roughness = 0.55; o.material.emissive.setHex(0x2a4a6a); o.material.emissiveIntensity = 0.35; n++; }
                    else if (hex === 0x272b3a) { o.material = o.material.clone(); o.material.color.setHex(0xd3ecff); o.material.roughness = 0.6; o.material.emissive.setHex(0x2a4a6a); o.material.emissiveIntensity = 0.3; n++; }
                  } });
                  return n;
                }""")
                res['recolored'] = rc
            print(fname, res)
            await pg.wait_for_timeout(2600)
            await pg.screenshot(path=f'{OUT}/{fname}')
        await br.close()
    print('errs', errs[:4])
asyncio.run(main())

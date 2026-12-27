import os, sys, json, asyncio, time, base64
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
from PIL import Image, ImageDraw, ImageFont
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
async def canvas_shot(pg, path, a):
    url = await pg.evaluate(RENDER_JS, a)
    if not url or url.startswith('ERR'): print('ERR', path, url); return
    raw = base64.b64decode(url.split(',',1)[1])
    tmp = path + '.jpg'; open(tmp,'wb').write(raw)
    Image.open(tmp).convert('RGB').save(path); os.remove(tmp)
    print('shot', path, flush=True)
async def poll(fn, cond, timeout=20.0, step=0.15):
    t0=time.time(); last=None
    while time.time()-t0<timeout:
        last=await fn()
        if cond(last): return last
        await asyncio.sleep(step)
    return last
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        # --- single tab shots
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width':1280,'height':800}, False)
        await to_cabin(pg, 800); await to_attic(pg, 2000); await pg.wait_for_timeout(700)
        await canvas_shot(pg, '/workspace/downloads/am44_esn_logo.png', {'tx':-25.9,'ty':226.9,'tz':8.6,'yaw':1.5708,'pitch':0.0,'dist':8.0,'hideDeer':True})
        # RPS
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-12.8, 3.2, -0.6); }")
        await pg.wait_for_timeout(1000)
        await pg.evaluate("() => document.getElementById('ctx-rps').click()")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { const W=window.__WT; const R=Math.random; Math.random=()=>0.01; W.rpsPlay('r'); Math.random=R; }")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path='/workspace/downloads/am44_icecream_rps.png')
        await pg.evaluate("() => { window.__WT.rpsClose(); window.__WT.rpsReset(); }")
        await ctx.close()
        # sofa via small vp then canvas render
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width':480,'height':360}, False)
        await to_cabin(pg, 800); await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.evaluate("() => window.__WT.taeyangSofaForce()")
        tk = await pg.evaluate("() => window.__WT.taeyangTaskFull()")
        await pg.evaluate("(f) => window.__WT.taeyangPlace(f.x, f.z, true)", tk['front'])
        sit = await poll(lambda: pg.evaluate("() => window.__WT.taeyangTaskFull()"), lambda v: v and v['phase'] == 'sit', 25)
        await pg.wait_for_timeout(300)
        ts = await pg.evaluate("() => window.__WT.taeyangState()")
        await canvas_shot(pg, '/workspace/downloads/am44_taeyang_sofa.png', {'tx':ts['x'],'ty':120+0.75,'tz':ts['z'],'yaw':3.1416-0.4,'pitch':0.2,'dist':4.8,'hideDeer':False})
        await ctx.close()
        # --- stealth 2-tab shot at 1280
        ctxA = await br.new_context(viewport={'width':1280,'height':800})
        await ctxA.add_init_script("try{localStorage.setItem('wc_owner_id_v1','omxdw1bhwqkcvsr26');localStorage.setItem('wc_taeyang_on_v2','1');}catch(e){}")
        ctxB = await br.new_context(viewport={'width':1280,'height':800})
        await ctxB.add_init_script("try{localStorage.setItem('wc_owner_id_v1','otestb0001xyz');localStorage.setItem('wc_taeyang_on_v2','1');}catch(e){}")
        async def boot(ctx, nick):
            pg = await ctx.new_page()
            async def _route(route, request):
                u=request.url; mt=request.method
                if '/rest/v1/' in u and mt in ('POST','PATCH','DELETE'):
                    await route.fulfill(status=201, body='', headers={'content-type':'application/json'}); return
                if '/rest/v1/' in u and 'kind=eq.config' in u:
                    await route.fulfill(status=200, body=json.dumps(CFG_ROWS), headers={'content-type':'application/json'}); return
                if '/rest/v1/' in u:
                    await route.fulfill(status=200, body='[]', headers={'content-type':'application/json'}); return
                await route.continue_()
            await pg.route('**/rest/v1/**', _route)
            await pg.goto(url('local', VER, PORT), wait_until='load', timeout=180000)
            await pg.wait_for_timeout(2500)
            try:
                if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
                if await pg.is_visible('#intro-nick'):
                    await pg.fill('#intro-nick', nick); await pg.evaluate("() => document.getElementById('intro-start').click()")
            except Exception: pass
            await pg.wait_for_timeout(2500)
            for _ in range(50):
                if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
                await pg.wait_for_timeout(800)
            await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if (m&&m.classList.contains('open')) { const b=document.getElementById('un-ok'); if(b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
            for _ in range(30):
                if await pg.evaluate("() => window.__WT.isRealtime()"): break
                await pg.wait_for_timeout(500)
            return pg
        A = await boot(ctxA, '승이(테스트)'); B = await boot(ctxB, '친구(테스트)')
        for pg in (A, B):
            await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1200)
        await A.evaluate("() => window.__WT.atticSeed(-6, -9, Math.PI); window.__WT.view.yaw = 0.12; window.__WT.view.pitch = 0.28; window.__WT.view.dist = 9.5;")
        await B.evaluate("() => window.__WT.atticSeed(-6, -6, Math.PI); window.__WT.view.yaw = 0.12; window.__WT.view.pitch = 0.28; window.__WT.view.dist = 9.5;")
        await A.wait_for_timeout(1200)
        await A.evaluate("() => window.__WT.stealthToggle(true)")
        await A.wait_for_timeout(2500)
        await A.evaluate("() => { window.__WT.view.yaw = 0.12; window.__WT.view.pitch = 0.28; window.__WT.view.dist = 9.5; }")
        await A.wait_for_timeout(2500)
        await A.screenshot(path='/workspace/test/am44/qa_shots/stealth_A.png')
        await B.evaluate("() => { window.__WT.view.yaw = 0.12; window.__WT.view.pitch = 0.28; window.__WT.view.dist = 9.5; }")
        await B.wait_for_timeout(2500)
        await B.screenshot(path='/workspace/test/am44/qa_shots/stealth_B.png')
        hs = await B.evaluate("() => window.__WT.stealthState()")
        print('B hidden', hs['hidden'], flush=True)
        # compose
        ia = Image.open('/workspace/test/am44/qa_shots/stealth_A.png').convert('RGB'); ib = Image.open('/workspace/test/am44/qa_shots/stealth_B.png').convert('RGB')
        w,h = 640, 400
        ia = ia.resize((w,h)); ib = ib.resize((w,h))
        out = Image.new('RGB', (w*2, h+46), (15,16,22))
        out.paste(ia,(0,46)); out.paste(ib,(w,46))
        d = ImageDraw.Draw(out)
        try: f = ImageFont.truetype('/workspace/work/NanumGothic-Bold.ttf', 22)
        except Exception: f = ImageFont.load_default()
        d.text((14,10), 'A (해시 일치 기기 · 👻 투명 ON) — 내 화면: 내 아바타 반투명(0.35)', fill=(255,235,180), font=f)
        d.text((w+14,10), 'B (일반 기기 화면) — A 아바타·이름표·목록 완전 숨김', fill=(190,220,255), font=f)
        out.save('/workspace/downloads/am44_stealth_2tab.png')
        print('composed', flush=True)
        await ctxA.close(); await ctxB.close(); await br.close()
asyncio.run(main())

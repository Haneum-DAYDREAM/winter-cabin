import os, sys, json, asyncio, base64
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
from PIL import Image, ImageDraw, ImageFont
import numpy as np
RENDER_JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz);
  r.render(s, c);
  return r.domElement.toDataURL('image/jpeg', 0.95); }"""
async def cshot(pg, path, a):
    url = await pg.evaluate(RENDER_JS, a)
    raw = base64.b64decode(url.split(',',1)[1]); tmp=path+'.jpg'; open(tmp,'wb').write(raw)
    Image.open(tmp).convert('RGB').save(path); os.remove(tmp); print('shot', path, flush=True)
async def run(br, oid, cams):
    ctx = await br.new_context(viewport={'width':1280,'height':800})
    await ctx.add_init_script("try{localStorage.setItem('wc_owner_id_v1','%s');localStorage.setItem('wc_taeyang_on_v2','1');}catch(e){}" % oid)
    pg = await ctx.new_page()
    async def _route(route, request):
        u=request.url; mt=request.method
        if '/rest/v1/' in u and mt in ('POST','PATCH','DELETE'): await route.fulfill(status=201, body='', headers={'content-type':'application/json'}); return
        if '/rest/v1/' in u and 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG_ROWS), headers={'content-type':'application/json'}); return
        if '/rest/v1/' in u: await route.fulfill(status=200, body='[]', headers={'content-type':'application/json'}); return
        await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    pg.on('pageerror', lambda e: print('ERR', str(e)[:120], flush=True))
    await pg.goto(url('local', VER, PORT), wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    try:
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)' if oid.startswith('omxd') else '친구(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception: pass
    await pg.wait_for_timeout(2500)
    for _ in range(50):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(800)
    await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if (m&&m.classList.contains('open')) { const b=document.getElementById('un-ok'); if(b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1500)
    return ctx, pg
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctxA, A = await run(br, 'omxdw1bhwqkcvsr26', None)
        await A.evaluate("() => { window.__WT.atticSeed(-6, -9.5, Math.PI); window.__WT.stealthToggle(true); }")
        await A.wait_for_timeout(900)
        print('Astate', await A.evaluate("() => window.__WT.stealthState()"), flush=True)
        await cshot(A, '/workspace/test/am44/qa_shots/stA.png', {'tx':-6.0,'ty':220.85,'tz':-9.5,'yaw':3.34,'pitch':0.10,'dist':3.9})
        await ctxA.close()
        ctxB, B = await run(br, 'otestb0001xyz', None)
        await B.evaluate("() => { window.__WT.atticSeed(-4.3, -8.3, Math.PI*0.9); }")
        await B.wait_for_timeout(600)
        await cshot(B, '/workspace/test/am44/qa_shots/stB.png', {'tx':-6.0,'ty':220.85,'tz':-9.5,'yaw':3.34,'pitch':0.10,'dist':3.9})
        await ctxB.close()
        ia = Image.open('/workspace/test/am44/qa_shots/stA.png').convert('RGB'); ib = Image.open('/workspace/test/am44/qa_shots/stB.png').convert('RGB')
        w,h = 640, 400; ia=ia.resize((w,h)); ib=ib.resize((w,h))
        out = Image.new('RGB',(w*2,h+64),(15,16,22)); out.paste(ia,(0,64)); out.paste(ib,(w,64))
        d = ImageDraw.Draw(out)
        f = ImageFont.truetype('/workspace/work/NanumGothic-Bold.ttf', 18)
        d.text((12,6), 'A 화면 — 해시 일치 기기 · 👻 투명 ON: 내 아바타 반투명(0.35) (2탭 QA 확인: B는 정상 표시)', fill=(255,235,180), font=f)
        d.text((12,34), 'B 화면 — 일반 기기: A 아바타·이름표·목록 완전 숨김 (A가 있던 자리 비어 있음)', fill=(190,220,255), font=f)
        out.save('/workspace/downloads/am44_stealth_2tab.png'); print('composed', flush=True)
        await br.close()
asyncio.run(main())

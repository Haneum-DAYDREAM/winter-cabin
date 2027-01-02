# -*- coding: utf-8 -*-
"""am102 QA — 1층 찜질방(+노래방·오락기)·태양이 액자 이동·눈덩이 확률·1층 조명·세배·사슴 잡기 이름·흰 소원나무·얼음 낚시터·불가마·태양이"""
import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, launch, ARCADE_ROWS
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'
PORT = 8602
OUT = '/workspace/downloads/am102'
os.makedirs(OUT, exist_ok=True)
MODE = sys.argv[1] if len(sys.argv) > 1 else 'desktop'   # desktop | mobile
VW, VH = (1280, 800) if MODE == 'desktop' else (390, 844)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
class Srv:
    def __init__(self, port):
        http.server.ThreadingHTTPServer.allow_reuse_address = True
        self.h = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=ROOT))
        threading.Thread(target=self.h.serve_forever, daemon=True).start(); time.sleep(0.4)

REQ = {'post': 0, 'patch': 0, 'del': 0, 'get': 0}

async def main():
    Srv(PORT)
    rep = {'mode': MODE, 'shots': [], 'checks': {}, 'errs': []}
    async def route(rq, request):
        u = request.url; m = request.method
        if '/rest/v1/' not in u: await rq.continue_(); return
        if m == 'GET':
            REQ['get'] += 1
            if 'kind=eq.config' in u: await rq.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
            if 'arcade_score' in u: await rq.fulfill(status=200, body=json.dumps(ARCADE_ROWS), headers={'content-type': 'application/json'}); return
            await rq.fulfill(status=200, body='[]', headers={'content-type': 'application/json'}); return
        REQ['post' if m == 'POST' else ('patch' if m == 'PATCH' else 'del')] += 1
        await rq.fulfill(status=201, body='', headers={'content-type': 'application/json'})
    return_dummy = None
    async with async_playwright() as p:
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': VW, 'height': VH}, timezone_id='Asia/Seoul', is_mobile=(MODE == 'mobile'), has_touch=(MODE == 'mobile'), device_scale_factor=2 if MODE == 'mobile' else 1)
        pg = await ctx.new_page(); errs = rep['errs']
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:300]))
        pg.on('console', lambda m: errs.append('CONSOLE ' + m.text[:200]) if m.type == 'error' else None)
        await pg.route('**/rest/v1/**', route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam102qa1');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270102am102', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m&&m.classList.contains('open')){const b=document.getElementById('un-ok'); if(b)b.click(); m.classList.remove('open'); m.style.display='none';} }")
        for i in range(100):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(1200)
        W = "window.__WT"
        rep['checks']['wtKeys'] = await pg.evaluate("() => Object.keys(window.__WT).filter(k => /cam|view|zoom|pos|set|go/i.test(k))")
        async def shot(name):
            path = f'{OUT}/{MODE}_{name}.png'
            await pg.screenshot(path=path); rep['shots'].append(path); return path
        # ---------- 1) 광장 기본 ----------
        await shot('01_plaza')
        # ---------- 2) 낚시터 (🎣 버튼으로 이동) ----------
        rep['checks']['fishBtnText'] = await pg.evaluate("() => { const b=document.getElementById('concert-btn'); return b ? {show:b.classList.contains('show'), text:b.textContent} : null; }")
        await pg.evaluate("() => document.getElementById('concert-btn').click()")
        await pg.wait_for_timeout(1500)
        rep['checks']['afterGoFish'] = await pg.evaluate("() => { const a=window.__WT.coverApi(); const w=a.world; return { px:+a.player.pos.x.toFixed(2), pz:+a.player.pos.z.toFixed(2), pond: w.iceFishing.pos.toArray().map(v=>+v.toFixed(2)), seats: w.iceFishing.seats.length, holes: w.iceFishing.holes.length }; }")
        await shot('02_fishing_arrive')
        # 낚시 시작 → 단계 확인 → 타이밍 → 성공
        await pg.evaluate("() => window.__WT.iceFish.start()")
        st0 = await pg.evaluate("() => window.__WT.iceFish.state()")
        await pg.evaluate("() => window.__WT.iceFish.forceBiteAfter(0.05)")
        for i in range(40):
            s = await pg.evaluate("() => window.__WT.iceFish.state().phase")
            if s in ('bite', 'timing'): break
            await pg.wait_for_timeout(120)
        st1 = await pg.evaluate("() => window.__WT.iceFish.state()")
        for i in range(40):
            s = await pg.evaluate("() => window.__WT.iceFish.state().phase")
            if s == 'timing': break
            await pg.wait_for_timeout(150)
        st2 = await pg.evaluate("() => window.__WT.iceFish.state()")
        await shot('03_fishing_timing')
        await pg.evaluate("() => window.__WT.iceFish.tapCenter()")
        await pg.wait_for_timeout(500)
        st3 = await pg.evaluate("() => window.__WT.iceFish.state()")
        await shot('04_fishing_catch')
        # 희귀 강제 (황금 입질 + 진동)
        await pg.evaluate("() => { window.__WT.iceFish.forcedCatch('gsmelt'); window.__WT.iceFish.tapCenter && 0; }")
        await pg.wait_for_timeout(2600)
        await pg.evaluate("() => window.__WT.iceFish.forceBiteAfter(0.05)")
        for i in range(40):
            s = await pg.evaluate("() => window.__WT.iceFish.state().phase")
            if s == 'bite': break
            await pg.wait_for_timeout(120)
        stB = await pg.evaluate("() => window.__WT.iceFish.state()")
        for i in range(40):
            s = await pg.evaluate("() => window.__WT.iceFish.state().phase")
            if s == 'timing': break
            await pg.wait_for_timeout(120)
        await shot('05_fishing_gold_timing')
        await pg.evaluate("() => window.__WT.iceFish.tapCenter()")
        await pg.wait_for_timeout(400)
        stG = await pg.evaluate("() => window.__WT.iceFish.state()")
        await shot('06_fishing_gold_catch')
        await pg.evaluate("() => window.__WT.iceFish.stop()")
        await pg.evaluate("() => window.__WT.iceFish.openBoard()")
        await pg.wait_for_timeout(500)
        await shot('07_fishing_board')
        rep['checks']['iceFish'] = {'st0': st0['phase'], 'st1': st1['phase'], 'bang': st1.get('bangText'), 'st2': st2['phase'], 'barOn': st2.get('barOn'), 'st3': st3['phase'], 'res': st3.get('lastResult'), 'bookTotal': st3['book']['total'], 'goldBang': stB.get('bangText'), 'goldGold': stB.get('bangGold'), 'zone': stB.get('bar', {}).get('zoneHalf'), 'goldRes': stG.get('lastResult'), 'board': [b['name'] for b in stG.get('board', [])][:4], 'boardTab': stG.get('bookTab'), 'rodTier': stG.get('rodTier')}
        await pg.evaluate("() => window.__WT.iceFish.closeBook()")
        # ---------- 3) 케이크 옆 흰 소원나무 / 앨범성 ----------
        wl = await pg.evaluate("() => { const w=window.__WT.world; const t=w.wishTreeCakeLeft; return t ? { x:+t.pos.x.toFixed(2), z:+t.pos.z.toFixed(2), meta:t.meta } : null; }")
        rep['checks']['cakeLeftTree'] = wl
        if wl:
            await pg.evaluate(f"() => window.__WT.teleport({wl['x']+6:.2f}, {wl['z']+5:.2f})")
            await pg.wait_for_timeout(1200); await shot('08_wishtree_white')
        cs = await pg.evaluate("() => { const w=window.__WT.world; const c=w.atticAlbumCastle; return c ? { x:+(c.pos?c.pos.x:c.group.position.x).toFixed(1), z:+(c.pos?c.pos.z:c.group.position.z).toFixed(1), top:+c.topY.toFixed(2) } : null; }")
        rep['checks']['castle'] = cs
        if cs:
            await pg.evaluate(f"() => window.__WT.teleport({cs['x']:.2f}, {cs['z']+14:.2f})")
            await pg.wait_for_timeout(1200); await shot('09_album_castle')
        # ---------- 4) 광장 눈덩이(플레이크) ----------
        rep['checks']['flakes'] = await pg.evaluate("() => ({ count: document.querySelectorAll('.flake,.snowflake,.snow-pile').length, snowCount: window.__WT.snowballZone ? window.__WT.snowballZone().snowCount : null })")
        # ---------- 5) 세배 버튼 ----------
        rep['checks']['bowBtn'] = await pg.evaluate("() => { const b=document.getElementById('btn-wave'); return b ? b.textContent.trim() : null; }")
        await pg.evaluate("() => window.__WT.teleport(4, 20)")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => document.getElementById('btn-wave').click()")
        await pg.wait_for_timeout(700)
        await shot('10_bow')
        rep['checks']['bow'] = await pg.evaluate("() => ({ wave: window.__WT.state ? document.querySelectorAll('.bubble').length : null })")
        # ---------- 6) 1층 오두막 (찜질방 · 조명) ----------
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(2500)
        rep['checks']['cabin1f'] = await pg.evaluate("() => { const w=window.__WT.world; const cj=w.cabinJjim; return { inCabin: window.__WT.world ? true : null, zone: cj.zone, mats: cj.mats.length, boxes: cj.colliders.boxes.length, circles: cj.colliders.circles.length, karaoke: cj.karaoke ? [cj.karaoke.pos.x, cj.karaoke.pos.z] : null, tray: [cj.tray.pos.x, cj.tray.pos.z], towel: [cj.towel.pos.x, cj.towel.pos.z], arcade: w.cabinArcade.list.map(c => [c.kind, c.x, c.z]), frames: (w.frameSpecs||[]).filter(f=>f.title && /태양이/.test(f.title)).map(f=>[f.title, f.x, f.z]) }; }")
        await shot('11_cabin1f_enter')
        await br.close()
    return rep
rep = asyncio.run(main())
print(json.dumps(rep, ensure_ascii=False, indent=1)[:7000])

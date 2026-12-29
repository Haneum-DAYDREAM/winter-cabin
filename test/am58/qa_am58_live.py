import os, sys, json, asyncio, time, hashlib, urllib.request
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am58')
from am58_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261229am58'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:300] if info != '' else ''), flush=True)


def md5_url(u, tries=6):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + '?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(5)
    return None


def md5_file(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


async def main():
    local = '/workspace/work/haneum-winter-cabin-git/'
    for f in ['index.html', 'main.js', 'world.js']:
        lv = md5_url(LIVE + f)
        lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})
    p = await async_playwright().start()
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
    pg = await ctx.new_page()
    errs, cerrs, bad, reqs = [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url) if ('main.js' in r.url or 'world.js' in r.url) else None)
    CFG = [{"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"}]

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))
    await pg.goto(LIVE + 'index.html?v=' + VER, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    chk('라이브 캐시버스트: index.html → main.js?v=20261229am58 → world.js?v=20261229am58 로드', any('main.js?v=20261229am58' in u for u in reqs) and any('world.js?v=20261229am58' in u for u in reqs), reqs[:4])
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1000)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2000)
    d = await pg.evaluate("""() => { const W=window.__WT, w=W.world; const j=W.jjimState(); const g=w.atticJjim && w.atticJjim.group;
      let ceil=null, backFit=w.atticJjimBackSignFit||null;
      if (g) g.traverse(o => { if (o.name==='jjimCeil') { o.updateMatrixWorld(true); const e=o.matrixWorld.elements; const p=o.geometry.parameters; ceil={w:p.width,d:p.depth,x:+e[12].toFixed(2),y:+e[13].toFixed(2)}; } });
      return { room: j.room, mats: (j.mats||[]).map(m => [m.x, m.z]), tray: j.trayPos, towel: j.towelPos, signs: (w.atticJjimSigns||[]).length, font: w.atticJjimFont,
               fontOk: document.fonts.check('700 64px "Galmuri11"'), gallery: W.atticGallery(), castle: !!(w.atticAlbumCastle && w.atticAlbumCastle.layers === 30),
               cols: (w.atticColliders||[]).filter(c => c.x < -24.5).map(c => ({t:c.type,x:+c.x.toFixed(2),z:+c.z.toFixed(2),hw:c.hw,hd:c.hd})), ceil, backFit,
               kotatsu: !!(w.atticCozy && w.atticCozy.kotatsu), cozy: !!w.cabinCozy, fridge: [w.atticFridge.pos.x, w.atticFridge.pos.z] }; }""")
    r = d['room']
    chk('라이브 찜질방 am58: 입구 z 13.8~19.4 · 안쪽 x -45~-26 · z 5.0~19.8 · w 14.8 · d 19 · 천장 8.6', r and abs(r['openZ0']-13.8)<.01 and abs(r['openZ1']-19.4)<.01 and abs(r['x0']+45)<.01 and abs(r['z0']-5.0)<.01 and abs(r['z1']-19.8)<.01
        and abs(r['w']-14.8)<.01 and abs(r['d']-19)<.01 and abs(r['ceilY']-8.6)<.01 and abs(r['cz']-12.4)<.01, r)
    c = d['ceil'] or {}
    chk('라이브 am58 #1·#3 천장: 폭 14.8 · 깊이 18.92(서쪽 벽 안쪽 x≈-26.08 부터 · 중심 x -35.54) · y 228.72 · ESN 앞 가로 줄 없음',
        abs(c.get('w',0)-14.8)<.01 and abs(c.get('d',0)-18.92)<.01 and abs(c.get('x',0)+35.54)<.02 and (c.get('x',0)+c.get('d',0)/2) <= -26.05 and abs(c.get('y',0)-228.72)<.02, c)
    chk('라이브 찜질방 내부: 매트4 (x -34.6 · z 7.15~12.85) · 트레이(-44.3,16.6) · 수건(-27.25,18.45) · 간판 4종 Galmuri11 · 뒤벽 간판 자동맞춤(fs≤52)',
        len(d['mats']) == 4 and all(abs(m[0]+34.6)<.01 and 6.9 < m[1] < 13.1 for m in d['mats']) and abs(d['tray'][0]+44.3)<.01 and abs(d['tray'][1]-16.6)<.01
        and abs(d['towel'][0]+27.25)<.01 and abs(d['towel'][1]-18.45)<.01 and d['signs'] == 4 and d['font'] == 'Galmuri11' and d['fontOk'] is True
        and d['backFit'] and d['backFit']['fs'] <= 52 and d['backFit']['textW'] <= d['backFit']['maxW'], {k: d[k] for k in ('mats','tray','towel','signs','backFit')})
    chk('라이브 am58 #5 평상·매트 콜라이더 삭제 (x-34.3 상자 없음) · 새 벽 z5.0/x-45/tray(-44.3,16.6)/bench(-44.28,10)/포켓벤치(-30,5.55) 반영',
        not any(cc['t']=='box' and abs(cc['x']+34.3)<.01 and abs(cc.get('hw') or 0) <= 2.0 and abs(cc['z']-13.8)<.01 for cc in d['cols'])
        and any(cc['t']=='box' and abs(cc['x']+35.5)<.02 and abs(cc['z']-5.0)<.02 for cc in d['cols'])
        and any(cc['t']=='box' and abs(cc['x']+45.0)<.02 for cc in d['cols'])
        and any(cc['t']=='box' and abs(cc['x']+44.3)<.02 and abs(cc['z']-16.6)<.02 for cc in d['cols'])
        and any(cc['t']=='box' and abs(cc['x']+44.28)<.02 and abs(cc['z']-10.0)<.02 for cc in d['cols'])
        and any(cc['t']=='box' and abs(cc['x']+30.0)<.02 and abs(cc['z']-5.55)<.02 for cc in d['cols']), len(d['cols']))
    # gallery wide video 1.5x (am57 회귀)
    i8 = await pg.evaluate("() => window.__WT.atticGalleryFind('v08.mp4')"); ip = await pg.evaluate("() => window.__WT.atticGalleryFind('p20.jpg')")
    await pg.evaluate("(i) => window.__WT.atticGallerySet(9, i, true)", i8); await pg.wait_for_timeout(500)
    g1 = await pg.evaluate("() => ({ cur: window.__WT.atticGallery().cur[9], sc: window.__WT.atticGallery().scales[9] })")
    await pg.evaluate("(i) => window.__WT.atticGallerySet(9, i, false)", ip); await pg.wait_for_timeout(400)
    g2 = await pg.evaluate("() => ({ cur: window.__WT.atticGallery().cur[9], sc: window.__WT.atticGallery().scales[9] })")
    chk('라이브 am57 회귀: 태양이 집 옆 액자 가로 영상 v08 → 1.5배(1.305×0.592) / 사진 → 복귀(≤0.87)', g1['cur']['t']=='v' and abs(g1['sc']['x']-1.305)<.005 and abs(g1['sc']['y']-0.592)<.01 and g2['sc']['x']<=0.875, {'wide': g1['sc'], 'photo': g2['sc']})
    chk('라이브 회귀: 앨범 성 30층 · 코타츠 · 1층 아늑화 · 냉장고 z7.4 그대로', d['castle'] and d['kotatsu'] and d['cozy'] and abs(d['fridge'][1]-7.4)<.01, {'castle': d['castle'], 'kotatsu': d['kotatsu'], 'fridge': d['fridge']})
    # egg crack on live — 새 타이밍·경로·카메라
    await pg.evaluate("() => { const W=window.__WT; W.hongPut(-16.4,4.4); W.yoonPut(-13.4,4.2); W.atticSeed(-42.6,16.6,1.5708); W.view.yaw=1.5708; W.view.pitch=0.24; W.view.dist=12.2; W.view.target.set(-42.6, 221.2, 16.6); }"); await pg.wait_for_timeout(300)
    e0 = await pg.evaluate("() => window.__WT.jjimEgg('ceo')")
    s0 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, dashT:s.dashT, backT:s.backT, pathPts:s.pathPts, camSaved:s.camSaved }; }")
    await pg.evaluate("() => { window.__WT.debugStep(140, 1/60); }"); await pg.wait_for_timeout(200)
    e1 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, target:s.target, cracked:s.cracked, cam:s.cam, hong:{eggT:s.hong.eggT, bubbles:s.hong.bubbles}, fx:s.fx }; }")
    await pg.evaluate("() => { window.__WT.debugStep(260, 1/60); }"); await pg.wait_for_timeout(200)
    e2 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, player:s.player, from:s.from, cam:s.cam, camSaved:s.camSaved }; }")
    await pg.evaluate("() => { window.__WT.debugStep(90, 1/60); }"); await pg.wait_for_timeout(200)
    e3 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, cam:s.cam, camSaved:s.camSaved, camBackT:s.camBackT, player:s.player }; }")
    chk('라이브 am58 #6·#7 계란 → dash 1.8~2.2s(실측 %.2f) · 경로 문 개구부 경유(4점) · 탁! 순간 카메라 고정(yaw 1.571·pitch 0.28·dist 12.2) · 종료 후 원래 시야 복귀' % s0['dashT'],
        e0 is True and 1.8 <= s0['dashT'] <= 2.2 and abs(s0['backT']-1.2)<0.01 and len(s0['pathPts']) == 4 and e1['cracked'] and e1['target']=='ceo' and e1['hong']['eggT']>0 and e1['hong']['bubbles'] and e1['fx']>0
        and abs(e1['cam']['yaw']-1.571)<0.02 and abs(e1['cam']['pitch']-0.28)<0.02 and abs(e1['cam']['dist']-12.2)<0.05
        and (not e2['active']) and abs(e2['player'][0]-e2['from'][0])<0.05 and abs(e3['cam']['pitch']-e3['camSaved']['pitch'])<0.05 and abs(e3['cam']['tx']-e3['player'][0])<0.5,
        {'s0': s0, 'e1': e1, 'e2': e2, 'e3': e3})
    # towel 1안 on live
    tw = await pg.evaluate("""() => { const W=window.__WT; W.atticSeed(-28.2,17.4,-1.5); return new Promise(r => setTimeout(() => { const ok=W.jjimTowel(true); const t=W.deer._jjimTowel; let n=0; if (t) t.traverse(o=>{ if(o.isMesh) n++; }); r({ ok, on: W.jjimState().towelOn, n }); }, 500)); }""")
    await pg.evaluate("() => window.__WT.jjimTowel(false)")
    chk('라이브 am57 회귀: 양머리 수건 1안 착용 8메쉬', tw['ok'] and tw['on'] and tw['n'] == 8, tw)
    chk('라이브 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'\n==== am58 LIVE: {npass}/{len(RES)} PASS ====', flush=True)
    for n, ok, info in RES:
        if not ok: print('FAILED:', n, '|', str(info)[:300], flush=True)

asyncio.run(main())

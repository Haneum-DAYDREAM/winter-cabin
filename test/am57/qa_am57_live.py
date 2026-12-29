import os, sys, json, asyncio, time, hashlib, urllib.request
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261229am57'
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
    chk('라이브 캐시버스트: index.html → main.js?v=20261229am57 → world.js?v=20261229am57 로드', any('main.js?v=20261229am57' in u for u in reqs) and any('world.js?v=20261229am57' in u for u in reqs), reqs[:4])
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1000)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2000)
    d = await pg.evaluate("""() => { const W=window.__WT, w=W.world; const j=W.jjimState(); const g=w.atticGallery;
      return { room: j.room, mats: (j.mats||[]).length, tray: j.trayPos, towel: j.towelPos, signs: (w.atticJjimSigns||[]).length, font: w.atticJjimFont, fontOk: document.fonts.check('700 64px "Galmuri11"'),
               gallery: W.atticGallery(), castle: !!(w.atticAlbumCastle && w.atticAlbumCastle.layers === 30), cols: (w.atticColliders||[]).length }; }""")
    r = d['room']
    chk('라이브 찜질방 am57: 입구 z 13.8~19.4 · 안쪽 x -41~-26 · z 8.4~19.8 · 천장 7.6', r and abs(r['openZ0']-13.8)<.01 and abs(r['openZ1']-19.4)<.01 and abs(r['x0']+41)<.01 and abs(r['z0']-8.4)<.01 and abs(r['z1']-19.8)<.01 and abs(r['ceilY']-7.6)<.01, r)
    chk('라이브 찜질방 내부: 매트4 · 트레이(-40.3,17.65) · 수건(-27.25,18.45) · 간판 4종 Galmuri11', d['mats'] == 4 and abs(d['tray'][0]+40.3)<.01 and abs(d['towel'][0]+27.25)<.01 and d['signs'] == 4 and d['font'] == 'Galmuri11' and d['fontOk'] is True, d)
    # gallery wide video 1.5x
    i8 = await pg.evaluate("() => window.__WT.atticGalleryFind('v08.mp4')"); ip = await pg.evaluate("() => window.__WT.atticGalleryFind('p20.jpg')")
    await pg.evaluate("(i) => window.__WT.atticGallerySet(9, i, true)", i8); await pg.wait_for_timeout(500)
    g1 = await pg.evaluate("() => ({ cur: window.__WT.atticGallery().cur[9], sc: window.__WT.atticGallery().scales[9], pos: window.__WT.atticFrames()[9] })")
    await pg.evaluate("(i) => window.__WT.atticGallerySet(9, i, false)", ip); await pg.wait_for_timeout(400)
    g2 = await pg.evaluate("() => ({ cur: window.__WT.atticGallery().cur[9], sc: window.__WT.atticGallery().scales[9], pos: window.__WT.atticFrames()[9] })")
    chk('라이브 #7 태양이 집 옆 액자: 가로 영상 v08 → 1.5배(1.305×0.592) / 사진 → 복귀(≤0.87)', g1['cur']['t']=='v' and abs(g1['sc']['x']-1.305)<.005 and abs(g1['sc']['y']-0.592)<.01 and g2['sc']['x']<=0.875, {'wide': g1['sc'], 'photo': g2['sc']})
    # egg crack on live
    await pg.evaluate("() => { const W=window.__WT; W.hongPut(-16.4,4.4); W.yoonPut(-13.4,4.2); W.atticSeed(-36.0,15.8,-1.5); }"); await pg.wait_for_timeout(300)
    e0 = await pg.evaluate("() => window.__WT.jjimEgg('ceo')")
    await pg.evaluate("() => { window.__WT.debugStep(62, 1/60); }"); await pg.wait_for_timeout(200)
    e1 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, target:s.target, cracked:s.cracked, hong:{eggT:s.hong.eggT, bubbles:s.hong.bubbles}, fx:s.fx }; }")
    await pg.evaluate("() => { window.__WT.debugStep(200, 1/60); }"); await pg.wait_for_timeout(200)
    e2 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return { active:s.active, player:s.player, from:s.from }; }")
    chk('라이브 #5 계란 → 대표 머리 탁!(반동·말풍선·파티클) → 3.1초 뒤 복귀·제어 정상', e0 is True and e1['cracked'] and e1['target']=='ceo' and e1['hong']['eggT']>0 and e1['hong']['bubbles'] and e1['fx']>0 and (not e2['active']) and abs(e2['player'][0]-e2['from'][0])<0.05, {'e1': e1, 'e2': e2})
    # towel 1안 on live
    tw = await pg.evaluate("""() => { const W=window.__WT; W.atticSeed(-28.2,17.4,-1.5); return new Promise(r => setTimeout(() => { const ok=W.jjimTowel(true); const t=W.deer._jjimTowel; let n=0, spiral=0; if (t) t.traverse(o=>{ if(o.isMesh){ n++; const ms=Array.isArray(o.material)?o.material:[o.material]; for(const m of ms) if(m&&m.map&&m.map.image&&m.map.image.width===256) spiral++; } }); r({ ok, on: W.jjimState().towelOn, n, spiral }); }, 500)); }""")
    await pg.evaluate("() => window.__WT.jjimTowel(false)")
    chk('라이브 #1 양머리 수건 1안: 착용 8메쉬 · 스파이럴 캔버스 텍스처', tw['ok'] and tw['on'] and tw['n'] == 8 and tw['spiral'] >= 2, tw)
    chk('라이브 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'\n==== am57 LIVE: {npass}/{len(RES)} PASS ====', flush=True)
    for n, ok, info in RES:
        if not ok: print('FAILED:', n, '|', str(info)[:300], flush=True)

asyncio.run(main())

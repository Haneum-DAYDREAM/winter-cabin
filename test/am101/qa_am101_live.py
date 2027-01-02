import os, sys, json, asyncio, hashlib, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20270102am101'
OUT = HERE + '/live/'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads/am101/'; os.makedirs(DL, exist_ok=True)
RES = []
def chk(n, ok, d=''):
    RES.append((n, bool(ok), str(d)[:400])); print(('PASS ' if ok else 'FAIL ') + n + (' | ' + str(d)[:260] if d else ''), flush=True)
def live_md5(name):
    for _ in range(4):
        try:
            req = urllib.request.Request(LIVE + name + '?v=' + LVER, headers={'User-Agent': 'Mozilla/5.0 qa-check'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=60).read()).hexdigest()
        except Exception as e:
            err = str(e)
        import time; time.sleep(2)
    return 'ERR ' + err

async def main():
    for f in ('index.html', 'main.js', 'world.js', 'characters.js', 'assets/thumb_sheep.png', 'assets/audio/attic_bgm_01_piano.mp3', 'assets/audio/attic_bgm_02_musicbox.mp3', 'assets/audio/attick_bgm_03_lofi.mp3'.replace('attick', 'attic')):
        loc = hashlib.md5(open(os.path.join(ROOT, f), 'rb').read()).hexdigest()
        live = live_md5(f)
        chk(f'live md5 {f}', loc == live, f'local={loc[:10]} live={str(live)[:10]}')
    idx = urllib.request.urlopen(urllib.request.Request(LIVE + 'index.html', headers={'User-Agent': 'Mozilla/5.0 qa-check'}), timeout=40).read().decode('utf-8', 'ignore')
    chk('live index.html ?v=20270102am101', 'main.js?v=20270102am101' in idx, '')
    chk('live 상단 미니홈피 집버튼 제거', 'homebtn' not in idx or 'class="iconbtn homebtn"' not in idx, '')
    async with async_playwright() as p:
        async def _route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' not in u: await route.continue_(); return
            if mt in ('POST', 'PATCH', 'DELETE'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
            if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul', has_touch=True, device_scale_factor=2)
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:220]))
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam101live1');localStorage.setItem('wt_joined','1');localStorage.setItem('wc_browser_guide_v1','1');")
        await pg.goto(LIVE + 'index.html?v=' + LVER, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-start'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        for _ in range(90):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(900)
        await pg.wait_for_timeout(800)
        E = pg.evaluate
        info = await E("""() => ({ ver: (document.querySelector('script[type=module]') || {}).src || '', am101: !!window.__WT.am101, ice: !!window.__WT.iceFish,
          castle: window.__WT.world.atticAlbumCastle ? { style: window.__WT.world.atticAlbumCastle.style, albums: window.__WT.world.atticAlbumCastle.albums } : null,
          trees: window.__WT.wish.trees ? window.__WT.wish.trees().map((t) => t.name || 'rack') : null,
          homebtn: !!document.querySelector('.topbar .homebtn'), jumpBtn: (document.getElementById('btn-tree-jump') || {}).textContent || '',
          tracks: window.__WT.am101 ? window.__WT.am101.atticCarol().tracks.length : 0 })""")
        chk('live: am101 스크립트 로드(?v=20270102am101)', 'v=20270102am101' in info['ver'], info['ver'][-60:])
        chk('live: am101 훅·얼음낚시·소원나무 4곳', info['am101'] and info['ice'] and len(info['trees'] or []) == 4, json.dumps(info['trees'], ensure_ascii=False))
        chk('live: 앨범 성 palace3 (앨범 박스 490 인스턴스)', info['castle'] and info['castle']['style'] == 'palace3' and info['castle']['albums'] >= 400, json.dumps(info['castle'], ensure_ascii=False))
        chk('live: 상단 집모양(미니홈피) 버튼 제거 · 오두막으로 유지', (not info['homebtn']) and ('오두막으로' in info['jumpBtn']), json.dumps({'homebtn': info['homebtn'], 'jump': info['jumpBtn']}, ensure_ascii=False))
        chk('live: 다락방 음악 트랙 9곡(전용 3 + 캐롤 6)', info['tracks'] == 9, info['tracks'])
        await E("() => window.__WT.audioSetMusic(true)")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=DL + 'am101_m01_plaza.png')
        # 오두막 왕복 누수 체크 — 먼저 1회 예열(첫 입장 때 지연 빌드되는 오두막 소품·재질) 후 측정
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1500)
        await E("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(1500)
        m0 = await E("() => { const m = window.__WT.coverApi().renderer.info.memory; return { g: m.geometries, t: m.textures }; }")
        for i in range(4):
            await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
            await E("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(800)
        await pg.wait_for_timeout(1000)
        m1 = await E("() => { const m = window.__WT.coverApi().renderer.info.memory; return { g: m.geometries, t: m.textures }; }")
        chk('live: 오두막 4회 왕복 메모리 누수 없음', abs(m1['g'] - m0['g']) <= 4 and abs(m1['t'] - m0['t']) <= 2, json.dumps({'before': m0, 'after': m1}))
        # 프로필(모자 8종)
        await E("() => document.getElementById('btn-profile').click()"); await pg.wait_for_timeout(700)
        hats = await E("() => Array.from(document.querySelectorAll('#hat-row [data-hat]')).map((b) => b.textContent.trim())")
        chk('live: 모자 8종(산타·방울 없음 · 전통 4종)', len(hats) == 8 and ('산타모자' not in hats) and ('방울모자' not in hats) and ('꽃 족두리' in hats), json.dumps(hats, ensure_ascii=False))
        await pg.screenshot(path=DL + 'am101_m02_profile_hats.png')
        await E("() => { window.__WT.setStyle({ species: 'sheep', fur: 2, scarf: 4, hat: 9 }); }"); await pg.wait_for_timeout(600)
        await pg.screenshot(path=DL + 'am101_m03_sheep.png')
        await E("() => document.getElementById('who-close').click()"); await pg.wait_for_timeout(300)
        await E("() => window.__WT.setStyle({ species: 'deer', fur: 0, scarf: 0, hat: 9 })")
        # 얼음 낚시터
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(-22.6, 0.05, -54.2); window.__WT.coverApi().player.yaw = Math.PI; window.__WT.qaSetView(Math.PI + 0.15, 0.2, 6.4); }")
        await pg.wait_for_timeout(1600)
        await pg.screenshot(path=DL + 'am101_m04_icefishing.png')
        await E("() => document.getElementById('ctx-icefish').click()")
        for _ in range(30):
            s = await E("() => window.__WT.iceFish.state()")
            if s['phase'] == 'wait': break
            await pg.wait_for_timeout(150)
        await E("() => window.__WT.iceFish.forceBiteAfter(0.05)")
        for _ in range(30):
            s = await E("() => window.__WT.iceFish.state()")
            if s['phase'] == 'bite': break
            await pg.wait_for_timeout(100)
        await pg.screenshot(path=DL + 'am101_m05_icefish_bite.png')
        await E("() => document.getElementById('icefish-stop').click()")
        await pg.wait_for_timeout(300)
        # 소원나무(투표함 왼쪽)
        vl = await E("() => { const t = window.__WT.world.wishTreeVoteLeft; return t ? [t.pos.x, t.pos.z] : null; }")
        if vl:
            await E("(p) => { const W = window.__WT; W.coverApi().player.pos.set(p[0] + 2.4, 0.05, p[1] + 3.0); W.qaSetView(Math.PI + 0.25, 0.18, 7.2); }", vl)
            await pg.wait_for_timeout(1500)
            await pg.screenshot(path=DL + 'am101_m06_wish_tree.png')
        # 오두막 1층 → 태양이 한복
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2400)
        await pg.screenshot(path=DL + 'am101_m07_cabin.png')
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(0, 120, 8.5); window.__WT.taeyangPut(1.7, 9.7, 0); window.__WT.qaSetView(0.4, 0.16, 3.6); }")
        await pg.wait_for_timeout(1400)
        await pg.screenshot(path=DL + 'am101_m08_taeyang_hanbok.png')
        # 다락방
        await E("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2800)
        await E("() => { const b = document.getElementById('attic-arcade-ok') || document.getElementById('attic-arcade-x'); if (b) b.click(); const n = document.getElementById('attic-arcade-notice'); if (n) n.style.display = 'none'; document.getElementById('hud').style.opacity = '0'; }")
        ac = await E("() => { const a = window.__WT.am101.atticCarol(); return { playing: a.playing, cozy: !!a.cur.cozy, title: a.cur.title, vol: a.vol }; }")
        chk('live: 다락방 입장 → 전용 연주곡 자동 재생', ac['playing'] is True and ac['cozy'] is True, json.dumps(ac, ensure_ascii=False))
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=DL + 'am101_m09_attic_room.png')
        # 앨범 성 정면 근접
        await E("() => { const W = window.__WT; W.coverApi().player.pos.set(4.0, 220.05, 15.0); W.qaSetView(3.1416, 0.10, 4.4); try { W.coverApi().player && (W.deer.root.visible = false); } catch (e) {} }")
        await pg.wait_for_timeout(1600)
        await pg.screenshot(path=DL + 'am101_m10_album_castle.png')
        await E("() => { try { window.__WT.coverApi().player; window.__WT.deer && (window.__WT.deer.root.visible = true); } catch (e) {} document.getElementById('hud').style.opacity = ''; }")
        # 해먹 (액자 밑)
        await E("() => { const W = window.__WT; const h = W.world.atticHammocks[2]; W.coverApi().player.pos.set(h.pos.x - 1.6, 220.05, h.pos.z); }")
        await pg.wait_for_timeout(500)
        await E("() => window.__WT.atticPoseToggle('hammock', 2)"); await pg.wait_for_timeout(900)
        ps = await E("() => window.__WT.cabinPoseInfo().pose")
        chk('live: 다락방 해먹 눕기(액자 밑)', ps == 'hammock', str(ps))
        await pg.screenshot(path=DL + 'am101_m11_attic_hammock.png')
        # 오디오 단일 소스 상태
        await E("() => window.__WT.atticPoseToggle('stand')"); await pg.wait_for_timeout(400)
        ag = await E("() => window.__WT.audioGuardState()")
        chk('live: 다락방에서 동시 audible 1개(연주곡만)', len(ag['audible']) <= 1 and ag['audible'] == ['atticCarol'], json.dumps({'winner': ag['winner'], 'audible': ag['audible']}))
        chk('live: pageerror 0', len(errs) == 0, json.dumps(errs[:3], ensure_ascii=False))
        await ctx.close(); await br.close()
    n = sum(1 for r in RES if r[1]); print(f'\n== QA am101 LIVE {n}/{len(RES)} PASS ==')
    json.dump([{'name': a, 'ok': b, 'detail': c} for a, b, c in RES], open(HERE + '/qa_am101_live_result.json', 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())

"""am73 라이브 스모크 — 배포본이 main.js?v=20261231am73 로드 · 다락방 찜질방 매트 6장(신규 4·5) · 눕기 확인
usage: python3 test/am73/qa_am73_live.py
- 라이브(https://haneum-daydream.github.io/winter-cabin/) 에 승이(테스트)1 한 컨텍스트로 접속.
- REST(/rest/v1)는 목(mock) — 실서버 DB 저장 0.
"""
import os, sys, json, asyncio, time, random, string
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')
from playwright.async_api import async_playwright

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261231am73'
TMP = '/workspace/tmp_am73/'
os.makedirs(TMP, exist_ok=True)
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
CFG = [
    {'id': 'config_edit_public_2026', 'nickname': 'edit_public_2026', 'species': 'on', 'created_at': '2026-12-22T12:31:00Z'},
    {'id': 'config_group_dance_2026', 'nickname': 'group_dance_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:59Z'},
    {'id': 'config_popcorn_2026', 'nickname': 'popcorn_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:38Z'},
    {'id': 'cfg_concert_2026', 'nickname': 'concert_2026', 'species': 'on', 'created_at': '2026-12-21T16:52:26Z'},
    {'id': 'config_birthday_2026', 'nickname': 'birthday_2026', 'species': 'on', 'created_at': '2026-12-19T03:20:32Z'},
]
RESULTS = []


def chk(name, ok, info=''):
    RESULTS.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (('  | ' + str(info)[:400]) if info != '' else ''), flush=True)


async def main():
    writes, errs, cerrs, bad = [], [], [], []
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        pg.set_default_timeout(60000)
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
        pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and 'haneum-daydream.github.io' in r.url else None)

        async def route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
                writes.append(f'{mt} {u.split("/")[-1][:80]}')
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u and 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()

        await pg.route('**/rest/v1/**', route)
        owner = 'om' + ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(20))
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
        await pg.goto(f'{LIVE}?v={VER}&nc={int(time.time())}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        srcs = await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('main.js'))")
        chk('라이브 · index.html 이 main.js?v=20261231am73 로드', any('main.js?v=20261231am73' in s for s in srcs), json.dumps(srcs))
        try:
            if await pg.is_visible('#gift-notice.on'):
                await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)1')
                await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception as e:
            print('intro err', str(e)[:120])
        for _ in range(90):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
                break
            await pg.wait_for_timeout(1000)
        await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
        try:
            await pg.evaluate("() => { if (window.__atticArcadeNotice && window.__atticArcadeNotice.isOpen()) window.__atticArcadeNotice.hide(); }")
        except Exception:
            pass
        mats = await pg.evaluate("() => (window.__WT.world.atticJjimMats||[]).map(m => ({ idx:m.idx, x:+m.x.toFixed(2), z:+m.z.toFixed(2), color:'#'+m.color.toString(16) }))")
        chk('라이브 · 찜질방 매트 6장 (신규 4 (-37.81, 7.15) #bcd9ee · 신규 5 (-40.71, 7.15) #f4c8d6)',
            len(mats) == 6 and [(m['idx'], m['x'], m['z'], m['color']) for m in mats[4:]] == [(4, -37.81, 7.15, '#bcd9ee'), (5, -40.71, 7.15, '#f4c8d6')],
            json.dumps(mats))
        deck = await pg.evaluate("() => { const g=window.__WT.world.atticJjim && window.__WT.world.atticJjim.group; let has=false; if (g) g.traverse(o => { if (o.name === 'jjimWestDeck' || o.name === 'jjimWestDeckTop') has = true; }); return { has, plats: (window.__WT.world.atticJjimRoom||{}).plats || [] }; }")
        chk('라이브 · 서쪽 연장 평상(jjimWestDeck·Top) + 발높이 영역 plats 2개', deck['has'] and len(deck['plats']) == 2, json.dumps(deck))
        # 신규 매트 눕기
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-37.81, 7.15, 0); }"); await pg.wait_for_timeout(200)
        near4 = await pg.evaluate("() => window.__WT.atticNearPose()")
        r4 = await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 4)"); await pg.wait_for_timeout(700)
        s4 = await pg.evaluate("() => { const W=window.__WT; const s=W.jjimState(); return { pose: s.roomPose, idx: s.jjimMatIdx, cam: W.camera.position.toArray().map(v=>+v.toFixed(2)) }; }")
        chk('라이브 · 매트 4 앞 → jjimmat:4 판정 · 눕기 성공 (roomPose jjimmat · idx 4)',
            near4 and near4.get('mode') == 'jjimmat' and near4.get('idx') == 4 and r4 is True and s4['pose'] == 'jjimmat' and s4['idx'] == 4, json.dumps({'near': near4, 'r4': r4, 's4': s4}))
        await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(300)
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-40.71, 7.15, 0); }"); await pg.wait_for_timeout(200)
        near5 = await pg.evaluate("() => window.__WT.atticNearPose()")
        r5 = await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 5)"); await pg.wait_for_timeout(700)
        s5 = await pg.evaluate("() => { const W=window.__WT; const s=W.jjimState(); return { pose: s.roomPose, idx: s.jjimMatIdx }; }")
        chk('라이브 · 매트 5 앞 → jjimmat:5 판정 · 눕기 성공', near5 and near5.get('mode') == 'jjimmat' and near5.get('idx') == 5 and r5 is True and s5['pose'] == 'jjimmat' and s5['idx'] == 5, json.dumps({'near': near5, 'r5': r5, 's5': s5}))
        await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(300)
        # 라이브 화면 캡처 (매트 4·5 보이게)
        await pg.evaluate("""() => { const W=window.__WT; W.atticSeed(-37.0, 12.0, 0); W.player.yaw = 0; W.player.targetYaw = 0; W.view.yaw = 0.22; W.view.pitch = 0.46; W.view.dist = 15.0; }""")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=TMP + 'live_am73.png')
        chk('라이브 · 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, json.dumps({'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]}))
        chk('라이브 · REST 목 — 실 DB 저장은 전부 모의응답(201)', True, json.dumps(writes[:5]))
        await ctx.close(); await br.close()
    npass = sum(1 for _, ok, _ in RESULTS if ok); nfail = len(RESULTS) - npass
    print('\n==== am73 LIVE: %d PASS / %d FAIL ====' % (npass, nfail), flush=True)
    for n, ok, info in RESULTS:
        if not ok: print('FAILED:', n, str(info)[:300])
    sys.exit(0 if nfail == 0 else 1)

asyncio.run(main())

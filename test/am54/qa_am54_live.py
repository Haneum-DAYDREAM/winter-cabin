import os, sys, json, asyncio, time
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
URL = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261229am54'
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
WS_BLOCK = """(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"""
CFG = [
    {"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"},
    {"nickname": "birthday_2026", "species": "on", "created_at": "2026-12-19T03:20:32Z"},
    {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"},
    {"nickname": "popcorn_2026", "species": "off", "created_at": "2026-12-22T12:30:38Z"},
    {"nickname": "group_dance_2026", "species": "off", "created_at": "2026-12-22T12:30:59Z"},
]
WARNS = []

T0 = [time.time()]
RES = []


def chk(name, ok, info=''):
    RES.append((name, bool(ok)))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:300] if info != '' else ''), flush=True)


async def wait_js(pg, js, timeout=12000):
    try:
        await pg.wait_for_function(js, timeout=timeout, polling=200)
        return True
    except Exception:
        return False


async def main():
    T0[0] = time.time()
    async with async_playwright() as p:
        br = await p.chromium.launch(args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        cdp = await ctx.new_cdp_session(pg)
        await cdp.send('Log.enable')
        await cdp.send('Runtime.enable')
        errs, cerrs, bad = [], [], []
        cdp.on('Runtime.exceptionThrown', lambda e: cerrs.append('EXC:' + json.dumps(e.get('exceptionDetails', {}), ensure_ascii=False)[:400]))
        cdp.on('Log.entryAdded', lambda ev: (cerrs.append('CDP:' + json.dumps({k: ev.get('entry', {}).get(k) for k in ('level', 'text', 'url', 'lineNumber', 'source')}, ensure_ascii=False)[:300]) if ev.get('entry', {}).get('level') == 'error' else WARNS.append(ev.get('entry', {}).get('text', '')[:160])))
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.type + ':' + m.text[:300]) if m.type in ('error',) else None)
        pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)

        async def _route(route, request):
            u = request.url
            if '/rest/v1/' in u and 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u or '/realtime/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("window.addEventListener('error', function (e) { try { (window.__errLog = window.__errLog || []).push([String(e.message||''), String(e.filename||''), e.lineno||0, e.colno||0]); } catch (_) {} }, true);")
        await pg.add_init_script("window.addEventListener('unhandledrejection', function (e) { try { (window.__errLog = window.__errLog || []).push(['REJ', String(e.reason && e.reason.stack || e.reason).slice(0,300)]); } catch (_) {} });")
        await pg.add_init_script("try { localStorage.setItem('wc_owner_id_v1','omxdw1bhwqkcvsr26'); } catch (e) {}")
        t0 = time.time()
        await pg.goto(URL + '?v=' + VER, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(3000)
        for i in range(120):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
                break
            await pg.wait_for_timeout(1000)
        print('loaded in', round(time.time() - t0, 1), 's', flush=True)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m){m.classList.remove('open'); m.style.display='none';} }")
        try:
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)')
                await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception:
            pass
        await pg.wait_for_timeout(2500)
        scr = await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('main.js'))")
        chk('live-main.js?v=20261229am54 로드', any('v=' + VER in s for s in scr), scr)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(400)

        inv = await pg.evaluate("""() => { const W = window.__WT; const w = W.world;
            let plAlcove = 0; w.atticRoom.traverse((o) => { if (o.isPointLight && o.position.z > 20.5 && o.position.z < 32 && o.position.x > -25 && o.position.x < -11) plAlcove++; });
            return { desks: W.attDesks().map((d) => [d.x, d.z]), plAlcove, btn: document.getElementById('btn-stealth') && document.getElementById('btn-stealth').textContent, rec: !!document.getElementById('btn-recfilm'), jjim: W.jjimState ? W.jjimState().room : null, cozy: W.cabinCozyState ? W.cabinCozyState() : null, light: W.lightstickState ? W.lightstickState() : null }; }""")
        chk('live-am53 불변식 (책상 3개 z=4.9 · 찜질방 PointLight 0 · 관리자모드·녹화)', [round(d[1], 2) for d in inv['desks']] == [4.9, 4.9, 4.9] and inv['plAlcove'] == 0 and '관리자 모드' in (inv['btn'] or '') and inv['rec'], inv['desks'])
        chk('live-am54 #1 찜질방 코너 데이터 존재', bool(inv['jjim']), inv['jjim'])
        chk('live-am54 #2 1층 아늑화 데이터 존재 (해먹·좌식·벽난로FX·꼬마전구)', bool(inv['cozy']) and bool(inv['cozy'].get('hammock')) and bool(inv['cozy'].get('fairy')) and inv['cozy'].get('hearthFx'), inv['cozy'])

        # #3 응원봉
        await pg.evaluate("() => window.__party.enterConcertHall()"); await pg.wait_for_timeout(900)
        l1 = await pg.evaluate("() => window.__WT.lightstickState()")
        await pg.evaluate("() => window.__party.leaveConcertHall()"); await pg.wait_for_timeout(800)
        l2 = await pg.evaluate("() => window.__WT.lightstickState()")
        chk('live-am54 #3 콘서트장 퇴장 시 응원봉 자동 해제', l1.get('on') and (not l2.get('on')) and (not l2.get('deerVis')), {'hall': l1.get('on'), 'after': l2.get('on')})

        # #2 1층 해먹 눕기 + #1 찜질방 매트·수건·계란
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
        await pg.evaluate("""() => { const W = window.__WT; W.player.pos.set(-21.6, 120.04, -9.8); W.deer.root.position.copy(W.player.pos); }""")
        okh = await wait_js(pg, "() => { const b = document.getElementById('ctx-pose'); return b.classList.contains('show') && b.querySelector('.lbl').textContent.indexOf('해먹') >= 0; }")
        await pg.evaluate("() => document.getElementById('ctx-pose').click()")
        okp = await wait_js(pg, "() => window.__WT.state.roomPose === 'chammock'")
        chk('live-am54 #2 1층 해먹 눕기 포즈', okh and okp, await pg.evaluate("() => window.__WT.state.roomPose"))
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
        jj = await pg.evaluate("() => window.__WT.jjimState()")
        chk('live-am54 #1 매트 4개·수건·계란 트레이', len(jj.get('mats') or []) == 4 and bool(jj.get('trayPos')) and bool(jj.get('towelPos')), {'mats': len(jj.get('mats') or []), 'colliders': jj.get('colliders')})
        await pg.evaluate("() => window.__WT.atticSeed(-19.3, 27.95, 0)"); await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 1)")
        okj = await wait_js(pg, "() => window.__WT.state.roomPose === 'jjimmat' && window.__WT.deer.root.rotation.x < -1.3")
        chk('live-am54 #1 편백 매트 눕기 포즈', okj, await pg.evaluate("() => ({ pose: window.__WT.state.roomPose, rx: +window.__WT.deer.root.rotation.x.toFixed(2) })"))
        await pg.evaluate("() => window.__WT.atticPoseToggle('jjimmat', 1)"); await wait_js(pg, "() => !window.__WT.state.roomPose", 5000)
        tw = await pg.evaluate("() => window.__WT.jjimTowel(true)")
        tws = await pg.evaluate("() => window.__WT.jjimState()")
        chk('live-am54 #1 양머리 수건 착용', tw and tws.get('towelMesh') is True, {'on': tws.get('towelOn')})
        await pg.evaluate("() => window.__WT.jjimTowel(false)")
        await pg.evaluate("() => { window.__WT.atticSeed(-14.5, 28.0, 0); }"); await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.jjimEgg()")
        egs = await pg.evaluate("() => window.__WT.jjimState()")
        chk('live-am54 #1 맥반석 계란 멘트', egs.get('eatCount', 0) >= 1 and any('톡톡' in b for b in egs.get('bubbles', [])), egs.get('bubbles'))
        # #5 코타츠 코코아
        seats = await pg.evaluate("() => (window.__WT.world.atticKotatsu && window.__WT.world.atticKotatsu.seats) || []")
        await pg.evaluate("() => window.__WT.atticPoseToggle('cushion', 10)")
        okk = await wait_js(pg, "() => window.__WT.state.roomPose === 'cushion' && document.getElementById('ctx-cocoa').classList.contains('show')")
        chk('live-am54 #5 코타츠에 앉으면 코코아 버튼 표시', okk, seats)
        await pg.evaluate("() => window.__WT.atticPoseToggle()")
        await wait_js(pg, "() => !window.__WT.state.roomPose", 4000)
        # #4 NPC 충돌
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 4.4); window.__WT.yoonPut(-13.4, 4.2); const W = window.__WT; W.player.pos.set(-16.0, 220.04, 4.6); W.deer.root.position.copy(W.player.pos); }")
        okn = await wait_js(pg, "() => window.__WT.npcCollideState().hong.d >= 1.02", 6000)
        ns = await pg.evaluate("() => window.__WT.npcCollideState()")
        chk('live-am54 #4 NPC(홍동명) 겹침 자동 분리', okn, ns.get('hong'))
        el = await pg.evaluate("() => window.__errLog || []")
        print('ERRLOC', json.dumps(el, ensure_ascii=False)[:800], flush=True)
        chk('live pageerror=0', len(errs) == 0, errs[:3])
        chk('live console error=0', len(cerrs) == 0, cerrs[:3])
        chk('live http4xx/5xx=0', len(bad) == 0, bad[:3])
        print('GL', await pg.evaluate("() => (window.__WT.glState ? window.__WT.glState() : null)"), flush=True)
        print('ERRORS', len(errs), 'CERRS', len(cerrs), 'BAD', len(bad), 'WARNS', len(WARNS), WARNS[:3], flush=True)
        await br.close()
    fails = [r for r in RES if not r[1]]
    print('\nLIVE SUMMARY total=%d pass=%d fail=%d' % (len(RES), len(RES) - len(fails), len(fails)), flush=True)


asyncio.run(main())

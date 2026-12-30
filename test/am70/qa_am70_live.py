"""am70 LIVE QA — GitHub Pages 라이브(배포된 am70) 2인 접속 검증
usage: python3 test/am70/qa_am70_live.py

- 로컬 static 서버(127.0.0.1)로 am70 코드를 서빙하되, 실시간은 실제 Supabase Realtime 에 그대로 접속한다.
- REST(/rest/v1)는 전부 목(mock) — 실서버 DB 저장 0.
- 두 개의 브라우저 컨텍스트(데스크톱 1280×800 + 모바일 390×844)가 서로의 아바타·위치·채팅을 실제로 보는지 확인한다.
- 테스트 닉네임: 승이(테스트)1 / 승이(테스트)2
"""
import os, sys, json, asyncio, threading, http.server, functools, time, random, string
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'
PORT = 8530
VER = '20261230am70'
DL = '/workspace/downloads/'
TMP = '/workspace/tmp_am70/'
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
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


def static_checks():
    mj = open(os.path.join(ROOT, 'main.js'), encoding='utf-8').read()
    ij = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    chk('static · cache buster am70 (index→main)', 'main.js?v=20261230am70' in ij)
    chk('static · Supabase Realtime URL (apikey + vsn=1.0.0)', 'poqisxptpkuurzfhsalm.supabase.co/realtime/v1/websocket?apikey=' in mj and '&vsn=1.0.0' in mj)
    chk('static · Render 릴레이 2순위 폴백 유지', "RT_URL_RENDER = 'wss://winter-rt-relay.onrender.com'" in mj and 'const RT_URLS = [RT_URL_SB, RT_URL_RENDER]' in mj)
    chk('static · old single-URL connect 제거', 'new WebSocket(RT_URL)' not in mj and 'new WebSocket(rtCurUrl)' in mj)


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        h = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT))
        threading.Thread(target=h.serve_forever, daemon=True).start()
    except OSError:
        pass
    time.sleep(0.4)


def rand_owner(n):
    return 'om' + n + ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(14))


async def boot(br, vp, mobile, nick, owner, writes, errs, cerrs):
    kw = dict(viewport=vp)
    if mobile:
        kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    pg.set_default_timeout(60000)
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)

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
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    await pg.goto(f'{LIVE}index.html?v={VER}', wait_until='load', timeout=180000)
    await pg.wait_for_timeout(1800)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', nick)
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception as e:
        print('intro err', str(e)[:120])
    for _ in range(90):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
            break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(1000)
    for _ in range(5):
        vis = await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); return !!(m && getComputedStyle(m).display !== 'none' && (m.classList.contains('open') || m.style.display === 'flex')); }")
        if not vis:
            break
        await pg.evaluate("() => { const b = document.getElementById('un-ok'); if (b) b.click(); const m = document.getElementById('update-notice-modal'); if (m) { m.classList.remove('open'); m.style.display = 'none'; } }")
        await pg.wait_for_timeout(300)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    return ctx, pg


async def rtstate(pg):
    return await pg.evaluate("""() => { const W = window.__WT; const r = W.rt(); const api = W.coverApi();
        const oth = []; api.others.forEach((a, k) => oth.push({ id: k, nick: a.nick, x: +(a.root ? a.root.position.x : 0).toFixed(2), z: +(a.root ? a.root.position.z : 0).toFixed(2), visible: !!(a.root && a.root.visible) }));
        const pill = document.getElementById('online-pill'); const cnt = document.getElementById('online-count');
        return { ...r, othersList: oth, count: cnt ? cnt.textContent : null, pillOffline: pill ? pill.classList.contains('offline') : null, pillTitle: pill ? pill.title : null,
                 nick: (window.__WT.state && window.__WT.state.nick) || null, bc: (window.__WT._bcLog || []).slice(-6).map(x => ({ ev: x.ev, joined: x.joined })) }; }""")


async def main():
    static_checks()
    writes, errs_a, cerrs_a, errs_b, cerrs_b = [], [], [], [], []
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        # 1) 데스크톱 — 승이(테스트)1 부터 접속해 대기
        ctxA, pgA = await boot(br, {'width': 1280, 'height': 800}, False, '승이(테스트)1', rand_owner('a'), writes, errs_a, cerrs_a)
        t0 = time.time()
        joinedA = False
        for _ in range(40):
            stA = await rtstate(pgA)
            if stA.get('joined'):
                joinedA = True
                break
            await pgA.wait_for_timeout(500)
        stA = await rtstate(pgA)
        chk('A · Supabase Realtime join 성공', joinedA, json.dumps({k: stA.get(k) for k in ('joined', 'url', 'urlIdx')}, ensure_ascii=False))
        chk('A · 접속 URL = Supabase Realtime (1순위)', 'poqisxptpkuurzfhsalm.supabase.co/realtime/v1/websocket' in str(stA.get('url')) and stA.get('urlIdx') == 0, stA.get('url'))
        chk('A · online pill 온라인 상태(offline 아님)', stA.get('pillOffline') is False and stA.get('pillTitle') == '함께 꾸미는 밤비즈 목록', str(stA.get('pillTitle')))

        # 2) 모바일 — 승이(테스트)2 접속
        ctxB, pgB = await boot(br, {'width': 390, 'height': 844}, True, '승이(테스트)2', rand_owner('b'), writes, errs_b, cerrs_b)
        joinedB = False
        for _ in range(40):
            stB = await rtstate(pgB)
            if stB.get('joined'):
                joinedB = True
                break
            await pgB.wait_for_timeout(500)
        stB = await rtstate(pgB)
        chk('B · Supabase Realtime join 성공', joinedB, json.dumps({k: stB.get(k) for k in ('joined', 'url', 'urlIdx')}, ensure_ascii=False))

        # 3) 서로 보이는지 (presence/broadcast)
        a_sees_b = b_sees_a = False
        t_seen = time.time()
        for _ in range(40):
            stA = await rtstate(pgA); stB = await rtstate(pgB)
            a_sees_b = any(o['nick'] == '승이(테스트)2' for o in stA['othersList'])
            b_sees_a = any(o['nick'] == '승이(테스트)1' for o in stB['othersList'])
            if a_sees_b and b_sees_a:
                break
            await pgB.wait_for_timeout(500)
        chk('A · 화면에 승이(테스트)2 아바타 등장', a_sees_b, json.dumps(stA['othersList'], ensure_ascii=False))
        chk('B · 화면에 승이(테스트)1 아바타 등장', b_sees_a, json.dumps(stB['othersList'], ensure_ascii=False))
        chk('A · 접속자 수 2명 이상', int(stA.get('count') or 0) >= 2, stA.get('count'))
        chk('B · 접속자 수 2명 이상', int(stB.get('count') or 0) >= 2, stB.get('count'))
        print('  (상호 인식까지 %.1fs)' % (time.time() - t_seen), flush=True)

        # 4) 위치 동기화 — A 를 옮기면(걸어가게 두면) B 화면의 A 아바타가 A 의 실제 좌표를 따라와야
        before = next((o for o in stB['othersList'] if o['nick'] == '승이(테스트)1'), None)
        await pgA.evaluate("""() => { const W = window.__WT; W.player.pos.x = 2.10; W.player.pos.z = 9.50; }""")
        await pgA.wait_for_timeout(1200)
        ap = await pgA.evaluate("""() => ({ x: +window.__WT.player.pos.x.toFixed(2), z: +window.__WT.player.pos.z.toFixed(2) })""")
        av = None
        converge = False
        for _ in range(30):  # 원격 아바타는 목표 좌표로 부드럽게 이어 달려온다(최대 ~15초 관찰)
            stB = await rtstate(pgB)
            av = next((o for o in stB['othersList'] if o['nick'] == '승이(테스트)1'), None)
            if av and abs(av['x'] - ap['x']) < 0.8 and abs(av['z'] - ap['z']) < 0.8:
                converge = True
                break
            await pgB.wait_for_timeout(500)
        chk('B · A 위치 동기화 (A 실제 좌표로 아바타 이동)', bool(av) and converge and (av['x'] != before['x'] or av['z'] != before['z']),
            json.dumps({'A': ap, 'B_avatar': av, 'before': before}, ensure_ascii=False))

        # 5) 채팅 — A 가 보내면 B 채팅 로그에 도착
        msg = 'am70 테스트 ' + str(int(time.time()) % 10000)
        await pgA.evaluate("""(m) => { const i = document.getElementById('chat-input'); i.value = m; i.dispatchEvent(new Event('input', { bubbles: true })); const b = document.getElementById('chat-send'); b.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); }""", msg)
        await pgA.wait_for_timeout(300)
        got_chat = False
        for _ in range(20):
            logs = await pgB.evaluate("() => window.__WT.chatLogState()")
            if any(msg in x for x in logs.get('items', [])):
                got_chat = True
                break
            await pgB.wait_for_timeout(400)
        chk('B · A 채팅 수신', got_chat, json.dumps(logs.get('items', [])[-3:], ensure_ascii=False))
        bcA = await pgA.evaluate("() => (window.__WT._bcLog || []).slice(-12).map(x => ({ ev: x.ev, joined: x.joined }))")
        chk('A · 송신 브로드캐스트 joined=true (pos/chat)', any(x['ev'] == 'chat' and x['joined'] for x in bcA) and any(x['ev'] == 'pos' and x['joined'] for x in bcA), json.dumps(bcA, ensure_ascii=False))

        # 스크린샷 (증빙)
        try:
            await pgA.screenshot(path=f'{DL}am70_deployed_desktop_A.png')
            await pgB.screenshot(path=f'{DL}am70_deployed_mobile_B.png')
            chk('screenshots saved', True, f'{DL}am70_deployed_desktop_A.png · am70_deployed_mobile_B.png')
        except Exception as e:
            chk('screenshots saved', False, str(e)[:120])

        chk('A · pageerror 없음', len(errs_a) == 0, errs_a[:3])
        chk('B · pageerror 없음', len(errs_b) == 0, errs_b[:3])
        # 3D/네트워크 콘솔 에러 중 실시간 관련만 실패 처리
        rt_errs = [e for e in (cerrs_a + cerrs_b) if 'websocket' in e.lower() or 'realtime' in e.lower() or 'wss://' in e.lower()]
        chk('A/B · WebSocket/Realtime 콘솔 에러 없음', len(rt_errs) == 0, rt_errs[:4])
        print('  writes(mock):', writes[:8], ' cerrs:', (cerrs_a + cerrs_b)[:5], flush=True)
        await ctxA.close()
        await ctxB.close()
        await br.close()

    print('\nSUMMARY', sum(1 for _, ok, _ in RESULTS if ok), '/', len(RESULTS), ' PASS')
    json.dump([{'name': n, 'ok': ok, 'info': str(i)[:400]} for n, ok, i in RESULTS], open(f'{TMP}qa_am70_live_result.json', 'w'), ensure_ascii=False, indent=1)
    return 0 if all(ok for _, ok, _ in RESULTS) else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))

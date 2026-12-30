"""am71 QA — 할리갈리 상태(hg_presence) 전송 최적화 로컬 Playwright 2컨텍스트 검증
usage: python3 test/am71/qa_am71.py

- 로컬 static 서버(127.0.0.1)로 am71 코드를 서빙, 실시간은 실제 Supabase Realtime(am70 경로)에 접속.
- REST(/rest/v1)는 전부 목(mock) — 실서버 DB 저장 0.
- 두 컨텍스트: 데스크톱 1280×800 "승이(테스트)1" + 모바일 390×844 "승이(테스트)2".
- 확인 항목:
  1) 일반 접속(할리갈리 미참여) 10초간 _bcLog 에 hg_presence 0건
  2) 할리갈리 방 입장 → 상대 화면 hgState='wait' · 13초 정지 중 keepalive 1건만(2초 반복 없음)
     · 봇 시작 → 상대 화면 hgState='play' · 퇴장 → 상대 화면 hgState='' · 퇴장 후 다시 0건
  3) 일반 멀티플레이(서로 아바타 보임·위치 이동·채팅) 정상
  4) 정적: index.html 캐시버스트 am71 · RT_POS_MS=450 유지 · 2초 주기 hg_presence 브로드캐스트 제거
"""
import os, sys, json, asyncio, threading, http.server, functools, time, random, string
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'
PORT = 8531
VER = '20261230am71'
DL = '/workspace/downloads/'
TMP = '/workspace/tmp_am71/'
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
    chk('static · cache buster am71 (index→main.js)', 'main.js?v=20261230am71' in ij and 'main.js?v=20261230am70' not in ij)
    chk('static · 2초 주기 무조건 hg_presence 브로드캐스트 제거 (호출은 헬퍼 1곳만)',
        mj.count("broadcast('hg_presence'") == 1 and 'function broadcastHgPresence(st, force = false)' in mj)
    chk('static · broadcastHgPresence + 12초 keepalive', 'HG_PRES_KEEPALIVE_MS = 12000' in mj and 'function broadcastHgPresence(' in mj)
    chk('static · RT_POS_MS = 450 유지(위치 전송 주기 무변경)', 'const RT_POS_MS = 450;' in mj)
    chk('static · pos/chat 브로드캐스트 경로 무변경', "const bytes = broadcast('pos', payload);" in mj)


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
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={VER}', wait_until='load', timeout=180000)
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
        const oth = []; api.others.forEach((a, k) => oth.push({ id: k, nick: a.nick, x: +(a.root ? a.root.position.x : 0).toFixed(2), z: +(a.root ? a.root.position.z : 0).toFixed(2),
          visible: !!(a.root && a.root.visible), hgState: a.hgState || '', hgBubAt: a._hgBubAt || 0 }));
        const pill = document.getElementById('online-pill'); const cnt = document.getElementById('online-count');
        return { ...r, othersList: oth, count: cnt ? cnt.textContent : null, pillOffline: pill ? pill.classList.contains('offline') : null,
                 nick: (window.__WT.state && window.__WT.state.nick) || null }; }""")


async def myinfo(pg):
    return await pg.evaluate("() => window.__WT.myInfo()")


async def clear_bc(pg):
    await pg.evaluate("() => { window.__WT._bcLog = []; }")


async def bc_events(pg, ev):
    return await pg.evaluate("""(ev) => (window.__WT._bcLog || []).filter(x => x.ev === ev).map(x => ({ ev: x.ev, hg: x.p ? x.p.hg : undefined, joined: x.joined, at: x.at }))""", ev)


async def bc_summary(pg):
    return await pg.evaluate("""() => { const m = {}; for (const x of (window.__WT._bcLog || [])) m[x.ev] = (m[x.ev] || 0) + 1; return m; }""")


async def hg_other(pg, oid):
    return await pg.evaluate("""(oid) => { const a = window.__WT.coverApi().others.get(oid); return a ? { hgState: a.hgState || '', hgBubAt: a._hgBubAt || 0, visible: !!(a.root && a.root.visible), nick: a.nick } : null; }""", oid)


async def main():
    static_checks()
    serve()
    writes, errs_a, cerrs_a, errs_b, cerrs_b = [], [], [], [], []
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        # 1) 데스크톱 — 승이(테스트)1
        ctxA, pgA = await boot(br, {'width': 1280, 'height': 800}, False, '승이(테스트)1', rand_owner('a'), writes, errs_a, cerrs_a)
        joinedA = False
        for _ in range(40):
            stA = await rtstate(pgA)
            if stA.get('joined'):
                joinedA = True
                break
            await pgA.wait_for_timeout(500)
        stA = await rtstate(pgA)
        chk('A · Realtime join 성공', joinedA, json.dumps({k: stA.get(k) for k in ('joined', 'url', 'urlIdx')}, ensure_ascii=False))
        infoA = await myinfo(pgA)
        chk('A · 투명 모드 OFF(일반 접속 상태)', infoA.get('stealth') is False, json.dumps(infoA, ensure_ascii=False))

        # 2) 모바일 — 승이(테스트)2
        ctxB, pgB = await boot(br, {'width': 390, 'height': 844}, True, '승이(테스트)2', rand_owner('b'), writes, errs_b, cerrs_b)
        joinedB = False
        for _ in range(40):
            stB = await rtstate(pgB)
            if stB.get('joined'):
                joinedB = True
                break
            await pgB.wait_for_timeout(500)
        stB = await rtstate(pgB)
        chk('B · Realtime join 성공', joinedB, json.dumps({k: stB.get(k) for k in ('joined', 'url', 'urlIdx')}, ensure_ascii=False))
        infoB = await myinfo(pgB)
        idA, idB = infoA.get('id'), infoB.get('id')

        # 3) 서로 보이는지
        a_sees_b = b_sees_a = False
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

        # 4) 위치 동기화 — A 를 옮기면 B 화면의 A 아바타가 따라와야 (pos 450ms 그대로)
        before = next((o for o in stB['othersList'] if o['nick'] == '승이(테스트)1'), None)
        await pgA.evaluate("() => { const W = window.__WT; W.player.pos.x = 2.10; W.player.pos.z = 9.50; }")
        await pgA.wait_for_timeout(1200)
        ap = await pgA.evaluate("() => ({ x: +window.__WT.player.pos.x.toFixed(2), z: +window.__WT.player.pos.z.toFixed(2) })")
        av = None; converge = False
        for _ in range(30):
            stB = await rtstate(pgB)
            av = next((o for o in stB['othersList'] if o['nick'] == '승이(테스트)1'), None)
            if av and abs(av['x'] - ap['x']) < 0.8 and abs(av['z'] - ap['z']) < 0.8:
                converge = True
                break
            await pgB.wait_for_timeout(500)
        chk('B · A 위치 동기화 (450ms pos 정상)', bool(av) and converge and (av['x'] != before['x'] or av['z'] != before['z']),
            json.dumps({'A': ap, 'B_avatar': av, 'before': before}, ensure_ascii=False))

        # 5) 채팅 — A 가 보내면 B 채팅 로그에 도착
        msg = 'am71 테스트 ' + str(int(time.time()) % 10000)
        await pgA.evaluate("""(m) => { const i = document.getElementById('chat-input'); i.value = m; i.dispatchEvent(new Event('input', { bubbles: true })); const b = document.getElementById('chat-send'); b.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); }""", msg)
        await pgA.wait_for_timeout(300)
        got_chat = False
        for _ in range(20):
            logsB = await pgB.evaluate("() => window.__WT.chatLogState()")
            if any(msg in x for x in logsB.get('items', [])):
                got_chat = True
                break
            await pgB.wait_for_timeout(400)
        chk('B · A 채팅 수신', got_chat, json.dumps(logsB.get('items', [])[-3:], ensure_ascii=False))
        bcAnow = await bc_summary(pgA)
        chk('A · pos/chat 브로드캐스트 정상 기록', bcAnow.get('pos', 0) > 0 and bcAnow.get('chat', 0) > 0, json.dumps(bcAnow, ensure_ascii=False))

        # ===== 검증 1) 일반 접속(할리갈리 미참여) 10초간 hg_presence 0건 =====
        await clear_bc(pgA); await clear_bc(pgB)
        await pgA.wait_for_timeout(10000)
        hgA = await bc_events(pgA, 'hg_presence'); hgB = await bc_events(pgB, 'hg_presence')
        sumA = await bc_summary(pgA); sumB = await bc_summary(pgB)
        chk('일반 접속 · A 10초간 hg_presence 전송 0건', len(hgA) == 0, json.dumps({'hg_presence': hgA, 'all': sumA}, ensure_ascii=False))
        chk('일반 접속 · B 10초간 hg_presence 전송 0건', len(hgB) == 0, json.dumps({'hg_presence': hgB, 'all': sumB}, ensure_ascii=False))
        chk('일반 접속 · 10초간 정지 pos keepalive(8s) 1회 이상 — 로그 정상 동작', sumA.get('pos', 0) >= 1, json.dumps(sumA, ensure_ascii=False))

        # ===== 2) 할리갈리 방 입장/퇴장 상대 화면 반영 =====
        await pgA.evaluate("() => window.__enterCabinForGame()")
        await pgB.evaluate("() => window.__enterCabinForGame()")
        await pgA.wait_for_timeout(1200)
        in_cab = await pgA.evaluate("() => ({ inCabin: !!window.__WT.state.inCabin, inAttic: !!window.__WT.state.inAttic })")
        chk('A/B · 오두막 1층 입장(inCabin)', in_cab.get('inCabin') is True and in_cab.get('inAttic') is False, json.dumps(in_cab, ensure_ascii=False))

        # 방 선택: 1·2번 중 진행 중이 아닌 방
        pick = await pgA.evaluate("""() => { const hg = window.__WT.hgRef(); for (const r of [1, 2]) { if (!hg.rooms[r].active) return r; } return 0; }""")
        chk('A · 빈 할리갈리 방 존재(1·2번 중)', pick in (1, 2), str(pick))

        await clear_bc(pgA); await pgA.wait_for_timeout(200)
        await pgA.evaluate("(r) => window.__WT.enterHalliRoom(r)", pick)
        await pgA.wait_for_timeout(900)
        hg_enter = await bc_events(pgA, 'hg_presence')
        myroom = await pgA.evaluate("() => window.__WT.hgRef().myRoom")
        chk('A · 방 입장 직후 hg_presence wait 1회만 전송', myroom == pick and len(hg_enter) == 1 and hg_enter[0].get('hg') == 'wait' and hg_enter[0].get('joined') is True,
            json.dumps({'myRoom': myroom, 'sends': hg_enter}, ensure_ascii=False))

        # 상대(B) 화면의 A 아바타 hgState = 'wait', 말풍선 반복 표시(수신측 로직 그대로)
        ob = None
        for _ in range(20):
            ob = await hg_other(pgB, idA)
            if ob and ob.get('hgState') == 'wait':
                break
            await pgB.wait_for_timeout(300)
        chk('B 화면 · A 아바타 hgState="wait" 반영', bool(ob) and ob.get('hgState') == 'wait', json.dumps(ob, ensure_ascii=False))

        # 13초 정지(방 대기 유지) — 예전이면 2초마다 6~7회 전송. 이제는 keepalive(12초) 1회만.
        await clear_bc(pgA)
        await pgA.wait_for_timeout(13000)
        hg_wait = await bc_events(pgA, 'hg_presence')
        sum_wait = await bc_summary(pgA)
        chk('방 대기 13초 · hg_presence keepalive 1회만(2초 반복 없음)', len(hg_wait) == 1 and hg_wait[0].get('hg') == 'wait',
            json.dumps({'sends': hg_wait, 'all': sum_wait}, ensure_ascii=False))
        # keepalive 는 12초 간격 → 13초 창에서 1회. 2회 이상이면 실패(너무 잦음).
        chk('방 대기 · 13초간 hg_presence 2회 미만', len(hg_wait) < 2, str(len(hg_wait)))

        # 봇 시작 → 'play' 반영
        await clear_bc(pgA)
        await pgA.evaluate("() => window.__WT.hgBotQuickStart(1)")
        await pgA.wait_for_timeout(900)
        hg_play = await bc_events(pgA, 'hg_presence')
        st_room = await pgA.evaluate("() => { const hg = window.__WT.hgRef(); const rm = hg.rooms[hg.myRoom]; return rm ? { active: rm.active, finished: rm.finished } : null; }")
        chk('A · 봇 게임 시작 → hg_presence play 전송', bool(st_room) and st_room.get('active') is True and len(hg_play) >= 1 and all(x.get('hg') == 'play' for x in hg_play),
            json.dumps({'room': st_room, 'sends': hg_play}, ensure_ascii=False))
        ob2 = None
        for _ in range(20):
            ob2 = await hg_other(pgB, idA)
            if ob2 and ob2.get('hgState') == 'play':
                break
            await pgB.wait_for_timeout(300)
        chk('B 화면 · A 아바타 hgState="play" 반영', bool(ob2) and ob2.get('hgState') == 'play', json.dumps(ob2, ensure_ascii=False))
        # B 화면에 할리갈리 말풍선이 실제로 뜨는지(수신측 버블 로직 유지)
        bub = await pgB.evaluate("""() => { const a = window.__WT.coverApi().others.get(%s); return a ? { hgBubAt: a._hgBubAt || 0, hgState: a.hgState || '' } : null; }""" % json.dumps(idA))
        chk('B 화면 · A 머리 위 할리갈리 말풍선 표시됨(_hgBubAt 갱신)', bool(bub) and bub.get('hgBubAt', 0) > 0 and bub.get('hgState') == 'play', json.dumps(bub, ensure_ascii=False))

        # 퇴장 → '' 1회, 상대 hgState 해제
        await clear_bc(pgA)
        await pgA.evaluate("() => window.__WT.leaveHalliQueue()")
        await pgA.wait_for_timeout(800)
        hg_leave = await bc_events(pgA, 'hg_presence')
        myroom2 = await pgA.evaluate("() => window.__WT.hgRef().myRoom")
        chk('A · 퇴장 → hg_presence "" 1회 전송', myroom2 is None and len(hg_leave) == 1 and hg_leave[0].get('hg') == '' and hg_leave[0].get('joined') is True,
            json.dumps({'myRoom': myroom2, 'sends': hg_leave}, ensure_ascii=False))
        ob3 = None
        for _ in range(20):
            ob3 = await hg_other(pgB, idA)
            if ob3 and ob3.get('hgState') == '':
                break
            await pgB.wait_for_timeout(300)
        chk('B 화면 · A 아바타 hgState="" 해제', bool(ob3) and ob3.get('hgState') == '', json.dumps(ob3, ensure_ascii=False))

        # 퇴장 후 다시 6초 — hg_presence 0건
        await clear_bc(pgA); await pgA.wait_for_timeout(6000)
        hg_after = await bc_events(pgA, 'hg_presence')
        sum_after = await bc_summary(pgA)
        chk('퇴장 후 6초 · hg_presence 0건', len(hg_after) == 0, json.dumps({'hg_presence': hg_after, 'all': sum_after}, ensure_ascii=False))

        # 오두막 안에서도 서로 아바타 보임·채팅 정상
        stA2 = await rtstate(pgA); stB2 = await rtstate(pgB)
        chk('오두막 안 · 서로 아바타 보임 유지', any(o['nick'] == '승이(테스트)2' for o in stA2['othersList']) and any(o['nick'] == '승이(테스트)1' for o in stB2['othersList']),
            json.dumps({'A': stA2['othersList'], 'B': stB2['othersList']}, ensure_ascii=False)[:400])
        msg2 = 'am71 실내 테스트 ' + str(int(time.time()) % 10000)
        await pgA.evaluate("""(m) => { const i = document.getElementById('chat-input'); i.value = m; i.dispatchEvent(new Event('input', { bubbles: true })); const b = document.getElementById('chat-send'); b.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); }""", msg2)
        await pgA.wait_for_timeout(300)
        got2 = False
        for _ in range(20):
            logsB2 = await pgB.evaluate("() => window.__WT.chatLogState()")
            if any(msg2 in x for x in logsB2.get('items', [])):
                got2 = True
                break
            await pgB.wait_for_timeout(400)
        chk('오두막 안 · A 채팅 B 수신', got2, json.dumps(logsB2.get('items', [])[-3:], ensure_ascii=False))

        # 스크린샷(증빙)
        try:
            await pgA.screenshot(path=f'{DL}am71_desktop_A.png')
            await pgB.screenshot(path=f'{DL}am71_mobile_B.png')
            chk('screenshots saved', True, f'{DL}am71_desktop_A.png · {DL}am71_mobile_B.png')
        except Exception as e:
            chk('screenshots saved', False, str(e)[:120])

        chk('A · pageerror 없음', len(errs_a) == 0, errs_a[:3])
        chk('B · pageerror 없음', len(errs_b) == 0, errs_b[:3])
        rt_errs = [e for e in (cerrs_a + cerrs_b) if 'websocket' in e.lower() or 'realtime' in e.lower() or 'wss://' in e.lower()]
        chk('A/B · WebSocket/Realtime 콘솔 에러 없음', len(rt_errs) == 0, rt_errs[:4])
        print('  writes(mock):', writes[:8], ' cerrs:', (cerrs_a + cerrs_b)[:5], flush=True)
        await ctxA.close()
        await ctxB.close()
        await br.close()

    print('\nSUMMARY', sum(1 for _, ok, _ in RESULTS if ok), '/', len(RESULTS), ' PASS')
    json.dump([{'name': n, 'ok': ok, 'info': str(i)[:400]} for n, ok, i in RESULTS], open(f'{TMP}qa_am71_result.json', 'w'), ensure_ascii=False, indent=1)
    return 0 if all(ok for _, ok, _ in RESULTS) else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))

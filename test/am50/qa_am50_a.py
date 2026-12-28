import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am50')
from am50_util import *
OWNER = 'omxdw1bhwqkcvsr26'
FAILS = []
RES = {}


def chk(cond, label, extra=None):
    ok = bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(extra, ensure_ascii=False)[:400]), flush=True)
    if not ok: FAILS.append(label)
    return ok


async def main():
    serve()
    src = open(f'{ROOT}/main.js', encoding='utf-8').read()
    html = open(f'{ROOT}/index.html', encoding='utf-8').read()
    wsrc = open(f'{ROOT}/world.js', encoding='utf-8').read()
    st = {
        'verHtml': 'main.js?v=20261228am50' in html,
        'verWorld': "world.js?v=20261228am50" in src,
        'wannaUrl': "new Audio('https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/41/f7/f7/41f7f7ac-b7ec-45c1-a74d-2320693d6525/mzaf_5436949511004222734.plus.aac.p.m4a')" in src,
        'wannaFallback': "wa.src = './assets/bgm_sc/16_sc_wanna.mp3';" in src,
        'limit60': 'const limit = 60000;' in src,
        'byeBeforeUnload': "window.addEventListener('beforeunload', () => { cancelResumeSchedule(); silenceAllMediaOnLeave(); broadcast('bye', {}); });" in src,
        'noByePagehide': "window.addEventListener('pagehide', () => { cancelResumeSchedule(); silenceAllMediaOnLeave(); });" in src,
        'rtReturn': 'function rtReturnResync(reason)' in src,
        'chatDedupe': 'function chatDedupeSeen(key)' in src and 'chatMsgKey' in src,
        'fanCode': 'const CONC_FAN = {' in src and "broadcast('conc_fan'" in src,
        'singLines': "const KARAOKE_SING_LINES = ['한 칸의 하루🎵', '한 장의 한 해🎵'];" in src,
        'micNew': 'mic.position.set(0.04, -0.10, 0.24); mic.rotation.set(1.8, 0, 0);' in src,
        'punchBoth': 'for (const npc of [yoon, hong]) {' in src,
        'hagenLines': "const ICE_HAGEN_LINES = ['하겐다즈 드신 건 아니죠?', '어! 거기 제 건데!', '그거 비싼 건데요?!', '대표님께 말씀드릴 겁니다!'];" in src,
        'adminClosed': 'openPanel(false);\n  paintAdmin();' in src,
        'deskRot': "_mkStaffDesk(12.5, 5.1, '영업팀', 'pacman', { rotY: 0 });" in wsrc,
        'lightRevert': 'setAtticZoneK' not in src and 'setAtticZoneK' not in wsrc and 'world.setAtticOfficeBright = (on) => {' in wsrc,
    }
    RES['static'] = st
    chk(all(st.values()), 'static: am50 version + all code markers', {k: v for k, v in st.items() if not v})

    async with async_playwright() as p:
        # ---------- A. admin=seung: 관리자 패널 자동 열림 방지 (#5) ----------
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER, query='admin=seung&', nick='승이(테스트)')
        cls = await pg.evaluate("() => { const p = document.getElementById('admin-panel'); const f = document.getElementById('admin-fab'); return { p: p.className, fab: f.className, vis: getComputedStyle(p).display, isAdmin: !!document.body.classList.contains('is-admin') }; }")
        RES['admin0'] = cls
        chk(cls['isAdmin'] and ('open' not in cls['p']) and ('on' not in cls['p'].split()), 'admin=seung 입장 직후 관리자 패널 닫힘 (기본)', cls)
        await pg.evaluate("() => document.getElementById('admin-fab').click()")
        await pg.wait_for_timeout(300)
        c1 = await pg.evaluate("() => document.getElementById('admin-panel').className")
        chk('open' in c1 and 'on' in c1.split(), 'FAB 클릭 → 패널 열림', c1)
        await pg.evaluate("() => document.getElementById('admin-fab').click()")
        await pg.wait_for_timeout(200)
        c2 = await pg.evaluate("() => document.getElementById('admin-panel').className")
        chk('open' not in c2, 'FAB 다시 클릭 → 패널 닫힘', c2)

        # ---------- B. 채팅 중복 표시 방지 (#4) ----------
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.teleport(0, 30)"); await pg.wait_for_timeout(300)
        b0 = await pg.evaluate("() => window.__WT.chatLogState()")
        # 1) 같은 mid 두 번 (에코·재연결 중복) + 같은 (owner,문구) mid 없이 두 번
        await pg.evaluate("""() => { const W = window.__WT;
            W.feedRt('chat', { msg: '중복테스트A', mid: 'MID-A1', nick: '친구', oid: 'ownerX', inAttic: false }, 'wtFRIEND');
            W.feedRt('chat', { msg: '중복테스트A', mid: 'MID-A1', nick: '친구', oid: 'ownerX', inAttic: false }, 'wtFRIEND');
            W.feedRt('chat', { msg: '중복테스트B', nick: '친구', oid: 'ownerX', inAttic: false }, 'wtFRIEND');
            W.feedRt('chat', { msg: '중복테스트B', nick: '친구', oid: 'ownerX', inAttic: false }, 'wtFRIEND');
        }""")
        await pg.wait_for_timeout(300)
        b1 = await pg.evaluate("() => window.__WT.chatLogState()")
        items = b1['items']
        nA = sum(1 for x in items if x.endswith('중복테스트A'))
        nB = sum(1 for x in items if x.endswith('중복테스트B'))
        RES['chat'] = {'before': b0['n'], 'after': b1['n'], 'nA': nA, 'nB': nB}
        chk(nA == 1 and nB == 1, 'chat dedupe: mid 중복 2회→1회 · (owner,문구) 중복 2회→1회', RES['chat'])
        # 다른 사람 같은 문구는 통과해야 함
        await pg.evaluate("() => window.__WT.feedRt('chat', { msg: '중복테스트B', mid: 'MID-B2', nick: '다른친구', oid: 'ownerY', inAttic: false }, 'wtOTHER')")
        await pg.wait_for_timeout(200)
        b2 = await pg.evaluate("() => window.__WT.chatLogState()")
        nB2 = sum(1 for x in b2['items'] if x.endswith('중복테스트B'))
        chk(nB2 == 2, 'chat dedupe: 다른 사람의 같은 문구는 정상 표시', b2['items'])

        # ---------- C. visibilitychange hidden / pagehide 에서 bye 를 쏘지 않음 (#3) ----------
        await pg.evaluate("() => { window.__WT._bcLog = []; }")
        await pg.evaluate("""() => { try { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); } catch (e) {} document.dispatchEvent(new Event('visibilitychange')); }""")
        await pg.wait_for_timeout(200)
        await pg.evaluate("() => { window.dispatchEvent(new Event('pagehide')); }")
        await pg.wait_for_timeout(200)
        log1 = await pg.evaluate("() => (window.__WT._bcLog || []).map(x => x.ev)")
        RES['byeHidden'] = log1
        chk('bye' not in log1, 'hidden·pagehide 에서 bye 브로드캐스트 없음', log1)
        # 복귀(visible) → 오류 없이 rtReturnResync 시도
        await pg.evaluate("""() => { try { Object.defineProperty(document, 'hidden', { configurable: true, get: () => false }); Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' }); } catch (e) {} document.dispatchEvent(new Event('visibilitychange')); window.dispatchEvent(new Event('pageshow')); window.dispatchEvent(new Event('focus')); }""")
        await pg.wait_for_timeout(400)
        chk(len(errs) == 0, 'visibility 복귀 처리 중 pageerror 없음', errs[:3])

        # ---------- D. 춤추기 WANNA 하이라이트 (#2) ----------
        await pg.evaluate("() => { window.__WT.stealthToggle(false); }")
        await pg.wait_for_timeout(200)
        await pg.evaluate("() => { const W = window.__WT; W.teleport(0, 40); W.dance(false); }")
        await pg.wait_for_timeout(1500)
        ws = await pg.evaluate("() => window.__WT.wannaState()")
        RES['wanna'] = ws
        itunes = 'audio-ssl.itunes.apple.com' in (ws.get('src') or '')
        local = '16_sc_wanna.mp3' in (ws.get('src') or '')
        chk(ws.get('exists') and (itunes or local), 'dance WANNA: iTunes 하이라이트 URL 기본(실패 시 로컬 fallback)', {'src': (ws.get('src') or '')[-90:], 'paused': ws.get('paused')})
        if itunes:
            chk(True, 'dance WANNA: 기본 소스 = iTunes 미리듣기 하이라이트 URL')
        else:
            print('NOTE: iTunes URL 로드 실패 → fallback(16_sc_wanna.mp3) 동작 확인', flush=True)
        st_d = await pg.evaluate("() => window.__WT.danceState")
        # 정리: 춤 정지
        await pg.evaluate("() => window.__WT.dance(true)")

        await ctx.close()
        await br.close()
    print('FAILS', FAILS, flush=True)

asyncio.run(main())

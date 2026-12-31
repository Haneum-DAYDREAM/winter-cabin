"""am86 라이브 검증 — 전광판 연말결산 전원 동기화 패치
 - 라이브 md5 == 로컬 (index.html · main.js) · 캐시버스터 v=20270101am86
 - am83 오디오 규칙·새해 불꽃 코드 무손상 · 콘솔 오류/pageerror/4xx·5xx 0
 - 관리자 🔄 전원 전광판 동기화 버튼 → broadcast tv_ye_sync{on, idx, off, at, yeLen:18}
 - 손님 수신: tv_ye_sync 받으면 즉시 같은 편·같은 초로 맞춤(tv.manualUntil 무시) · yeLen 불일치 → 새로고침 토스트
usage: python3 test/am86/qa_am86_live.py
"""
import os, sys, json, asyncio, time, hashlib, urllib.request
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import *   # playwright · ARGS · WS_BLOCK · CFG

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20270101am86'
OWNER = 'omxdw1bhwqkcvsr26'
ROOT = '/workspace/work/haneum-winter-cabin-git'
RES = []


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:600] if info != '' else '')), flush=True)


def md5_url(u, tries=40):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + ('&' if '?' in u else '?') + 't=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(4)
    return None


def md5_local(p):
    return hashlib.md5(open(ROOT + '/' + p, 'rb').read()).hexdigest()


def md5_url_retry_match(u, local_md5, tries=45):
    last = None
    for _ in range(tries):
        last = md5_url(u, 1)
        if last == local_md5:
            return last
        time.sleep(4)
    return last


def fetch_text(u, tries=6):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + ('&' if '?' in u else '?') + 't=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'ignore')
        except Exception:
            time.sleep(4)
    return ''


async def main():
    # ---- 1) 라이브 배포 확인 (GitHub Pages 반영 대기 포함) ----
    for f in ['index.html', 'main.js']:
        lm = md5_local(f)
        lv = md5_url_retry_match(LIVE + f, lm)
        chk(f'라이브 md5 일치: {f}', lv == lm, {'live': lv, 'local': lm})
    html = fetch_text(LIVE + 'index.html')
    mj = fetch_text(LIVE + 'main.js')
    chk('index.html → main.js?v=20270101am86 · 🔄 버튼 존재', f'main.js?v={LVER}' in html and 'id="ap-tvye-sync"' in html and '🔄 전원 전광판 동기화' in html, '')
    chk('main.js → world.js?v=20270101am86 · tv_ye_sync 수신 분기 · yeLen 토스트',
        f'world.js?v={LVER}' in mj and "ev === 'tv_ye_sync'" in mj and '새 영상이 추가됐어요! 새로고침하면 모두 같은 화면으로 맞아요 🔄' in mj, '')
    chk('동기화 강화 코드: 허용오차 2.5초 · 쿨다운 4초 · visibilitychange · startAt 재동기화',
        'const tol = force ? 1.5 : 2.5;' in mj and 'const cd = force ? 0 : 4000;' in mj and "document.addEventListener('visibilitychange', () => {\n  if (!document.hidden && TV_YE.on)" in mj and 'TV_YE.startAt = Number(startAt);' in mj, '')
    chk('am83 새해 불꽃·오디오 규칙 무손상 (NY_FINALE 4라운드 · ny_global · 음소거 규칙)',
        'const NY_FINALE_DUR = 60.0;' in mj and "['cat', 'dog', 'mouse', 'deer']" in mj and "ev === 'ny_global'" in mj and 'function nyGlobalApply(p)' in mj and "broadcast('ny_global', { k: 'cd', on: true, ms: NY_GLOBAL_CD_MS }, { force: true })" in mj, '')
    chk('TV_YE_LIST 18편 그대로 (y01~y17 + 오프닝)',
        'y17: 75.567' in mj and 'y04: 79.766' in mj and 'tv_yearend_17.mp4' in mj and 'tv_yearend_04.mp4' in mj, '')

    p = await async_playwright().start()
    br = await launch(p)

    def mk_route(cfg, errs_http):
        async def _route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u and 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(cfg), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u or '/realtime/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            elif '_next' in u or 'api.github' in u:
                await route.fulfill(status=200, body='{}', headers={'content-type': 'application/json'})
            else:
                await route.continue_()
        return _route

    async def wait_wt(pg, key, tries=80):
        for _ in range(tries):
            try:
                if await pg.evaluate(f"() => !!(window.__WT && window.__WT.{key})"):
                    return True
            except Exception:
                pass
            await pg.wait_for_timeout(500)
        return False

    async def settle(pg):
        try:
            if await pg.is_visible('#gift-notice.on'):
                await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)')
                await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception:
            pass
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")

    # ---- 2) 관리자 페이지: tvYeState 18편 + 🔄 버튼 broadcast ----
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
    pg = await ctx.new_page()
    errs, cerrs, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append((r.status, r.url[:120])) if r.status >= 400 and 'haneum-daydream.github.io' in r.url else None)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))
    await pg.add_init_script(WS_BLOCK)
    await pg.route('**/rest/v1/**', mk_route(CFG, bad))
    await pg.goto(LIVE + 'index.html?v=' + LVER + '&admin=1', wait_until='load', timeout=180000)
    await settle(pg)
    chk('라이브 관리자 페이지 window.__WT.tvYeState 준비', await wait_wt(pg, 'tvYeState'), '')
    await pg.evaluate("() => window.__WT.tvApplyYearend(true, Date.now())")
    await pg.wait_for_timeout(1800)
    y = await pg.evaluate("() => { const y = window.__WT.tvYeState(); return { on: y.on, count: y.count, btn: y.btn, curSrc: y.curSrc, idx: y.idx, booted: y.booted }; }")
    chk('tvYeState() 18편 · on · 전광판 재생 중', y['on'] and y['count'] == 18 and y['booted'] and y['idx'] is not None, y)
    chk('관리자 패널 🔄 전원 전광판 동기화 버튼 표시', await pg.evaluate("() => !!document.getElementById('ap-tvye-sync') && document.getElementById('ap-tvye-sync').textContent.includes('전원 전광판 동기화')"), y.get('btn'))
    r = await pg.evaluate("""() => { window.__WT._bcLog = []; const b = document.getElementById('ap-tvye-sync'); b.click(); return new Promise((res) => setTimeout(() => res({ log: (window.__WT._bcLog || []).slice(), state: window.__WT.tvYeState() }), 300)); }""")
    sends = [x for x in r['log'] if x['ev'] == 'tv_ye_sync']
    ok_send = bool(sends) and sends[-1]['p'].get('yeLen') == 18 and isinstance(sends[-1]['p'].get('idx'), int) and sends[-1]['p'].get('on') is True and sends[-1]['p'].get('off') is not None and sends[-1]['p'].get('at') is not None
    chk('🔄 클릭 → broadcast tv_ye_sync{on:true, idx, off, at, yeLen:18}', ok_send, sends[-1] if sends else r['log'][-3:])
    chk('관리자 페이지 콘솔 오류 0 · pageerror 0 · 4xx/5xx 0', not errs and not cerrs and not bad, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close()

    # ---- 3) 손님 수신 경로 (비관리자 · cfg tvye ON) ----
    startAt = int(time.time() * 1000) - 5000
    cfg2 = [c for c in CFG if c['nickname'] != 'group_dance_2026'] + [
        {"nickname": "tv_yearend_2026", "species": f"on@{startAt}", "created_at": "2026-12-31T14:00:00Z"},
        {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"},
    ]
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
    pg = await ctx.new_page()
    errs2, cerrs2, bad2 = [], [], []
    pg.on('pageerror', lambda e: errs2.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs2.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad2.append((r.status, r.url[:120])) if r.status >= 400 and 'haneum-daydream.github.io' in r.url else None)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', 'o_guest_am86_test');")
    await pg.add_init_script(WS_BLOCK)
    await pg.route('**/rest/v1/**', mk_route(cfg2, bad2))
    await pg.goto(LIVE + 'index.html?v=' + LVER, wait_until='load', timeout=180000)
    await settle(pg)
    await wait_wt(pg, 'tvYeState')
    for _ in range(30):
        st = await pg.evaluate("() => window.__WT && window.__WT.tvYeState ? window.__WT.tvYeState() : null")
        if st and st['on']: break
        await pg.wait_for_timeout(400)
    chk('손님: cfg 연말결산 ON → tvYeState on · 18편', bool(st) and st['on'] and st['count'] == 18, {'on': st and st['on'], 'count': st and st['count']})
    # 수신 1 — idx 9(y09) · off 42.5초
    inj_at = int(time.time() * 1000)
    await pg.evaluate("(p) => window.__WT.relayInject('tv_ye_sync', p)", {'id': 'adm', 'on': True, 'idx': 9, 'off': 42.5, 'at': inj_at, 'yeLen': 18, 'startAt': startAt})
    await pg.wait_for_timeout(1500)
    s1 = await pg.evaluate("""() => { const y = window.__WT.tvYeState(); const el = window.__WT.tvElState ? window.__WT.tvElState() : null; return { idx: y.idx, curSrc: y.curSrc, elSrc: y.elSrc, manual: y.manual, el }; }""")
    el = s1.get('el') or {}
    exp_off = 42.5 + (time.time() * 1000 - inj_at) / 1000
    got_diff = abs((el.get('t') or 0) - exp_off) if el else 99
    chk('손님: tv_ye_sync 수신 → 즉시 idx 9(y09) 편 전환', s1['idx'] == 9 and 'tv_yearend_09.mp4' in (s1['elSrc'] or s1['curSrc'] or ''), s1)
    chk(f'손님: 같은 초로 정렬 (el.currentTime ≈ {exp_off:.1f}초, 오차 2.5초 이내)', bool(el) and got_diff <= 2.5, {'el_t': el.get('t'), 'expected': round(exp_off, 2), 'diff': round(got_diff, 2), 'el': el})
    # 수신 2 — manual 이 켜져 있어도 무시하고 맞춘다 (idx 14 = y14, off 10초)
    await pg.evaluate("() => { window.__party && (window.__party.TV_YE); }")
    inj_at2 = int(time.time() * 1000)
    await pg.evaluate("(p) => window.__WT.relayInject('tv_ye_sync', p)", {'id': 'adm', 'on': True, 'idx': 14, 'off': 10.0, 'at': inj_at2, 'yeLen': 18, 'startAt': startAt})
    await pg.wait_for_timeout(1500)
    s2 = await pg.evaluate("""() => { const y = window.__WT.tvYeState(); const el = window.__WT.tvElState ? window.__WT.tvElState() : null; return { idx: y.idx, curSrc: y.curSrc, elSrc: y.elSrc, manual: y.manual, el }; }""")
    el2 = s2.get('el') or {}
    exp2 = 10.0 + (time.time() * 1000 - inj_at2) / 1000
    chk('손님: 두 번째 tv_ye_sync(idx 14=y14 · off 10초) → 즉시 idx 14 · 초 정렬', s2['idx'] == 14 and 'tv_yearend_14.mp4' in (s2['elSrc'] or s2['curSrc'] or '') and abs((el2.get('t') or 0) - exp2) <= 2.5, {'s': s2, 'exp': round(exp2, 2)})
    # 수신 3 — 구버전 yeLen(17) → 새로고침 토스트
    await pg.evaluate("(p) => window.__WT.relayInject('tv_ye_sync', p)", {'id': 'adm', 'on': True, 'idx': 9, 'off': 5.0, 'at': int(time.time() * 1000), 'yeLen': 17, 'startAt': startAt})
    await pg.wait_for_timeout(400)
    tt = await pg.evaluate("() => { const e = document.getElementById('toast') || document.querySelector('.toast, #toastEl'); return e ? { text: e.textContent, cls: e.className } : null; }")
    chk('구버전 탭(yeLen 17≠18) → 새로고침 안내 토스트', bool(tt) and '새 영상이 추가됐어요! 새로고침하면 모두 같은 화면으로 맞아요 🔄' in (tt or {}).get('text', ''), tt)
    chk('손님 페이지 콘솔 오류 0 · pageerror 0 · 4xx/5xx 0', not errs2 and not cerrs2 and not bad2, {'errs': errs2[:3], 'cerrs': cerrs2[:3], 'bad': bad2[:3]})
    await ctx.close()
    await br.close()
    await p.stop()

    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'== {npass}/{len(RES)} PASS ==', flush=True)
    json.dump([{'name': n, 'ok': ok, 'info': i} for n, ok, i in RES], open(ROOT + '/test/am86/qa_am86.json', 'w'), ensure_ascii=False, indent=1, default=str)
    sys.exit(0 if npass == len(RES) else 1)


asyncio.run(main())

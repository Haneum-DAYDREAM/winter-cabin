"""am88 라이브 검증 — NPC 장한음 크리스마스 멘트 제거 + 전광판 01:00 KST 자동 복귀 + 🎬 연말결산 첫 탭
usage: python3 test/am88/qa_am88_live.py
"""
import os, sys, json, asyncio, time, hashlib, urllib.request, datetime, re
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import *   # playwright · ARGS · WS_BLOCK · CFG

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20270101am88'
ROOT = '/workspace/work/haneum-winter-cabin-git'
RES = []
KST = datetime.timezone(datetime.timedelta(hours=9))
T_005959 = int(datetime.datetime(2027, 1, 1, 0, 59, 59, tzinfo=KST).timestamp() * 1000)
T_010001 = int(datetime.datetime(2027, 1, 1, 1, 0, 1, tzinfo=KST).timestamp() * 1000)
YE_START = T_005959 - 2 * 3600 * 1000


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:700] if info != '' else '')), flush=True)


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


def md5_url_retry_match(u, local_md5, tries=60):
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


def clock_frozen(t):
    return "window.__MOCK_NOW = %d; Date.now = () => window.__MOCK_NOW;" % t


CFG_YE = [c for c in CFG if c['nickname'] not in ('group_dance_2026', 'birthday_2026')] + [
    {"nickname": "birthday_2026", "species": "off", "created_at": "2026-12-19T03:20:32Z"},
    {"nickname": "tv_yearend_2026", "species": f"on@{YE_START}", "created_at": "2026-12-31T14:00:00Z"},
    {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"},
]


async def mk_page(br, cfg, clock_init, owner, mobile=False, admin=False):
    vp = {'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}
    ctx = await br.new_context(viewport=vp, timezone_id='Asia/Seoul', is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page()
    errs, cerrs, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append((r.status, r.url[:120])) if r.status >= 400 and 'haneum-daydream.github.io' in r.url else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(cfg), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()

    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script(clock_init)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    await pg.goto(LIVE + 'index.html?v=' + LVER + ('&admin=1' if admin else ''), wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2400)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
            break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    return ctx, pg, errs, cerrs, bad


async def main():
    # ---- 1) 라이브 배포 확인 ----
    for f in ['index.html', 'main.js']:
        lm = md5_local(f)
        lv = md5_url_retry_match(LIVE + f, lm)
        chk(f'라이브 md5 일치: {f}', lv == lm, {'live': lv, 'local': lm})
    html = fetch_text(LIVE + 'index.html')
    mj = fetch_text(LIVE + 'main.js')
    chk(f'캐시버스터 v={LVER}: index.html→main.js · main.js→world.js',
        f'main.js?v={LVER}' in html and f'world.js?v={LVER}' in mj, '')
    chk('라이브 main.js: 자동 복귀 01:00 KST · 연말결산 첫 탭 · NPC 새해 멘트 반영',
        "const TV_YE_AUTO_OFF_AT = Date.parse('2027-01-01T01:00:00+09:00');" in mj
        and 'data-tv-tab="yearend"' in html and '🎬 연말결산 <span class="tk-cnt">(${yeCnt})</span>' in mj
        and '새해 복 많이 받자요!!' in mj and '해피뉴이어! 선물 받아~ 🎁' in mj
        and "['메리크리스마스!!'" not in mj, '')
    chk('TV_YE_LIST 18편 그대로 · am86/87 동기화 로직 유지 · am83 새해 불꽃 유지',
        'tv_yearend_17.mp4' in mj and 'tv_yearend_04.mp4' in mj and 'const tol = force ? 2.0 : 6.5;' in mj and 'const NY_FINALE_DUR = 60.0;' in mj, '')

    p = await async_playwright().start()
    br = await launch(p)

    # ---- 2) 게스트: 00:59:59 KST → 전용 모드 유지 → 01:00:01 자동 복귀 → 연말결산 첫 탭 ----
    ctx, pg, errs, cerrs, bad = await mk_page(br, CFG_YE, clock_frozen(T_005959), 'o_guest_am88_live_a')
    await pg.evaluate("() => window.__WT.openTvSheet()")
    await pg.wait_for_timeout(1000)
    st = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('00:59:59 KST — TV_YE.on 유지(true) · 연말결산 18편 · 탭 숨김', st['on'] is True and st['count'] == 18 and st['tabHidden'] is True and st['autoOffAt'] == T_010001 - 1000, {'on': st['on'], 'count': st['count'], 'tabHidden': st['tabHidden'], 'autoOffAt': st['autoOffAt']})

    await pg.evaluate("(t) => { window.__MOCK_NOW = t; }", T_010001)
    await pg.wait_for_timeout(2800)
    st2 = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('01:00:01 KST — TV_YE.on 자동 false · 원래 전체 목록(47+39=86) 복귀', st2['on'] is False and st2['channels'] == st2['base'] + 39 and st2['count'] == 86, {'on': st2['on'], 'channels': st2['channels'], 'count': st2['count'], 'base': st2['base']})
    chk('01:00:01 KST — #tk-tabs 첫 번째 탭 = 🎬 연말결산 (18) · 순서 연말결산→음악방송→팬콘→자컨 브이로그',
        st2['tabKeys'] == ['yearend', 'music', 'edit', 'vlog'] and '연말결산 (18)' in st2['tabLabels'][0], {'keys': st2['tabKeys'], 'labels': st2['tabLabels']})

    await pg.click('#tk-tabs [data-tv-tab="yearend"]')
    await pg.wait_for_timeout(700)
    y = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('연말결산 탭 클릭 → 오프닝+17편 = 18편 목록 (CH 01 오프닝 ~ CH 18)', len(y['rows']) == 18 and '오프닝' in y['rows'][0] and y['rowNums'][17] == 'CH 18', {'n': len(y['rows']), 'first': y['rows'][0], 'last': y['rows'][-1]})

    await pg.click('#tk-list .tk-row:nth-child(1)')
    await pg.wait_for_timeout(2400)
    y2 = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('연말결산 첫 줄 클릭 → 오프닝 영상 재생(on · local · idx 0)', y2['on'] is True and y2.get('local') is True and y2['idx'] == 0 and 'yearend_opening' in (y2['curSrc'] or ''), {'on': y2['on'], 'local': y2.get('local'), 'idx': y2['idx'], 'curSrc': y2['curSrc'], 'elSrc': y2['elSrc']})
    chk('로컬 연말결산 재생 중에도 4탭 그대로 (연말결산 활성)', y2['tabHidden'] is False and y2['tab'] == 'yearend' and y2['tabKeys'] == ['yearend', 'music', 'edit', 'vlog'], {'tab': y2.get('tab'), 'keys': y2.get('tabKeys')})

    await pg.click('#tk-list .tk-row:nth-child(18)')
    await pg.wait_for_timeout(2400)
    y3 = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('연말결산 18번째 줄 클릭 → idx 17 (승이 연말결산) 재생', y3['idx'] == 17 and 'yearend_17' in (y3['curSrc'] or ''), {'idx': y3['idx'], 'curSrc': y3['curSrc'], 'elSrc': y3['elSrc']})

    await pg.click('#tk-tabs [data-tv-tab="music"]')
    await pg.wait_for_timeout(1600)
    y4 = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('음악방송 탭 → 로컬 연말결산 종료 · 원래 음악방송 32편 목록', y4['on'] is False and y4['channels'] == 86 and y4['tab'] == 'music' and len(y4['rows']) == 32, {'on': y4['on'], 'count': y4['count'], 'rows': len(y4['rows']), 'tab': y4.get('tab')})

    lay = await pg.evaluate("""() => { const t = document.getElementById('tk-tabs');
      const btns = Array.from(t.querySelectorAll('[data-tv-tab]')).filter((b) => !b.hidden && b.style.display !== 'none');
      const p = document.getElementById('tk-panel').getBoundingClientRect();
      return { bar: { sw: t.scrollWidth, cw: t.clientWidth }, panelR: Math.round(p.right),
        tabs: btns.map((b) => ({ k: b.dataset.tvTab, sw: b.scrollWidth, cw: b.clientWidth, right: Math.round(b.getBoundingClientRect().right), fits: b.scrollWidth <= b.clientWidth + 1 })) }; }""")
    chk('데스크톱 라이브: 4탭 가로 넘침·잘림 없음', lay['bar']['sw'] <= lay['bar']['cw'] + 1 and all(x['fits'] and x['right'] <= lay['panelR'] for x in lay['tabs']), lay)
    chk('게스트 라이브: 콘솔 오류 0 · pageerror 0 · 4xx/5xx 0', not errs and not cerrs and not bad, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close()

    # ---- 3) 게스트 새로고침(01:00:01 KST): 바로 일반 목록 · 연말결산 첫 탭 ----
    ctx, pg, errs, cerrs, bad = await mk_page(br, CFG_YE, clock_frozen(T_010001), 'o_guest_am88_live_b', mobile=True)
    await pg.evaluate("() => window.__WT.openTvSheet()")
    await pg.wait_for_timeout(900)
    stm = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('01:00:01 KST 모바일 새로고침 — 바로 일반 목록(86) · 연말결산 첫 탭', stm['on'] is False and stm['count'] == 86 and stm['tabKeys'][0] == 'yearend' and '연말결산 (18)' in stm['tabLabels'][0], {'on': stm['on'], 'count': stm['count'], 'keys': stm['tabKeys'], 'labels': stm['tabLabels']})
    laym = await pg.evaluate("""() => { const t = document.getElementById('tk-tabs');
      const btns = Array.from(t.querySelectorAll('[data-tv-tab]')).filter((b) => !b.hidden && b.style.display !== 'none');
      const p = document.getElementById('tk-panel').getBoundingClientRect();
      return { bar: { sw: t.scrollWidth, cw: t.clientWidth }, panelR: Math.round(p.right),
        tabs: btns.map((b) => ({ k: b.dataset.tvTab, sw: b.scrollWidth, cw: b.clientWidth, right: Math.round(b.getBoundingClientRect().right), fits: b.scrollWidth <= b.clientWidth + 1 })) }; }""")
    chk('모바일 라이브(390): 4탭 가로 넘침·잘림 없음', laym['bar']['sw'] <= laym['bar']['cw'] + 1 and all(x['fits'] and x['right'] <= laym['panelR'] for x in laym['tabs']), laym)
    chk('모바일 라이브: 콘솔 오류 0 · pageerror 0 · 4xx/5xx 0', not errs and not cerrs and not bad, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await pg.screenshot(path=ROOT + '/test/am88/am88_live_mobile.png')
    await ctx.close()

    # ---- 4) 01:00 이후 관리자가 새로 켠 ON(startAt ≥ 01:00)은 유지 ----
    cfg_on_after = [c for c in CFG if c['nickname'] not in ('group_dance_2026', 'birthday_2026', 'tv_yearend_2026')] + [
        {"nickname": "birthday_2026", "species": "off", "created_at": "2026-12-19T03:20:32Z"},
        {"nickname": "tv_yearend_2026", "species": f"on@{T_010001 + 60000}", "created_at": "2027-01-01T00:00:00Z"}]
    ctx, pg, errs, cerrs, bad = await mk_page(br, cfg_on_after, clock_frozen(T_010001), 'o_guest_am88_live_c')
    await pg.wait_for_timeout(1500)
    stc = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('01:00 이후 관리자 수동 ON(on@01:01) — TV_YE.on 유지 · 자동 복귀 안 함', stc['on'] is True and stc['local'] is False and stc['count'] == 18, {'on': stc['on'], 'local': stc.get('local'), 'count': stc['count']})
    chk('관리자 수동 ON 라이브 페이지: 콘솔 오류 0 · pageerror 0', not errs and not cerrs, {'errs': errs[:3], 'cerrs': cerrs[:3]})
    await ctx.close()

    await br.close()
    await p.stop()

    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'== {npass}/{len(RES)} PASS ==', flush=True)
    json.dump([{'name': n, 'ok': ok, 'info': i} for n, ok, i in RES], open(ROOT + '/test/am88/qa_am88_live.json', 'w'), ensure_ascii=False, indent=1, default=str)
    sys.exit(0 if npass == len(RES) else 1)


asyncio.run(main())

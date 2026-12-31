"""am88 로컬 검증 — NPC 장한음 크리스마스 멘트 제거 + 전광판 02:00 KST 자동 복귀 + 🎬 연말결산 첫 탭
usage: python3 test/am88/qa_am88_local.py
"""
import os, sys, json, asyncio, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import *   # playwright · ARGS · WS_BLOCK · CFG · serve · launch · PORT

ROOT = '/workspace/work/haneum-winter-cabin-git'
RES = []
T_005959 = int(time.mktime((2027, 1, 1, 1, 59, 59, 0, 0, -1)) - time.timezone) * 1000
# 안전하게 ISO 로 계산 (KST)
import datetime
T_005959 = int(datetime.datetime(2027, 1, 1, 0, 59, 59, tzinfo=datetime.timezone(datetime.timedelta(hours=9))).timestamp() * 1000)
T_010001 = int(datetime.datetime(2027, 1, 1, 1, 0, 1, tzinfo=datetime.timezone(datetime.timedelta(hours=9))).timestamp() * 1000)
YE_START = T_005959 - 3600 * 1000 * 2   # 2시간 전 시작(00:00 이전) — 02:00 이전에 켠 ON


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:600] if info != '' else '')), flush=True)


CFG_YE = [c for c in CFG if c['nickname'] not in ('group_dance_2026', 'birthday_2026')] + [
    {"nickname": "birthday_2026", "species": "off", "created_at": "2026-12-19T03:20:32Z"},
    {"nickname": "tv_yearend_2026", "species": f"on@{YE_START}", "created_at": "2026-12-31T14:00:00Z"},
    {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"},
]

def clock_frozen(t):
    return "window.__MOCK_NOW = %d; Date.now = () => window.__MOCK_NOW;" % t


CLOCK_INIT = clock_frozen(T_005959)


async def mk_page(br, cfg, clock_init, owner, mobile=False):
    vp = {'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}
    ctx = await br.new_context(viewport=vp, timezone_id='Asia/Seoul', is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page()
    errs, cerrs, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append((r.status, r.url[:120])) if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)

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
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270101am88', wait_until='load', timeout=180000)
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
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)

    # ---------- 1) 00:59:59 KST: 연말결산 전용 모드 유지 · 탭 숨김 ----------
    ctx, pg, errs, cerrs, bad = await mk_page(br, CFG_YE, CLOCK_INIT, 'o_guest_am88_a')
    await pg.evaluate("() => window.__WT.openTvSheet()")
    await pg.wait_for_timeout(900)
    st = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('00:59:59 KST — TV_YE.on 유지(true) · 18편 재생목록 · 탭 숨김', st['on'] is True and st['count'] == 18 and st['tabHidden'] is True, {'on': st['on'], 'count': st['count'], 'tabHidden': st['tabHidden'], 'autoOffAt': st['autoOffAt']})
    chk('TV_YE_AUTO_OFF_AT == 2027-01-01T01:00:00+09:00', st['autoOffAt'] == T_010001 - 1000, {'autoOffAt': st['autoOffAt'], 'want': T_010001 - 1000})
    chk('00:59:59 시점 tvYeAutoOffTick() 은 아무것도 안 함', await pg.evaluate("() => window.__party.tvYeAutoOffTick()") is False, '')

    # ---------- 2) 시계를 01:00:01 로: 1초 타이머가 자동 복귀 ----------
    await pg.evaluate("(t) => { window.__MOCK_NOW = t; }", T_010001)
    await pg.wait_for_timeout(2600)
    st2 = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('01:00:01 KST — TV_YE.on 자동 false · 원래 전체 목록(46+8) 복귀', st2['on'] is False and st2['channels'] == st2['base'] + 39, {'on': st2['on'], 'channels': st2['channels'], 'base': st2['base'], 'local': st2.get('local')})
    chk('01:00:01 KST — 탭 보임 · 첫 번째 탭 = 🎬 연말결산 (18)', st2['tabHidden'] is False and st2['tabKeys'][:1] == ['yearend'] and '연말결산 (18)' in (st2['tabLabels'][0] if st2['tabLabels'] else ''), {'keys': st2['tabKeys'], 'labels': st2['tabLabels']})

    # 전광판 시트 열기 (탭 렌더 확인)
    await pg.evaluate("() => window.__WT.openTvSheet()")
    await pg.wait_for_timeout(900)
    info = await pg.evaluate("""() => { const t = document.getElementById('tk-tabs');
      const btns = Array.from(t.querySelectorAll('[data-tv-tab]')).filter((b) => !b.hidden && b.style.display !== 'none');
      return { order: btns.map((b) => b.dataset.tvTab), labels: btns.map((b) => b.textContent.trim()),
        on: btns.filter((b) => b.classList.contains('on')).map((b) => b.dataset.tvTab),
        open: document.getElementById('tiktok-modal').style.display,
        overflow: btns.map((b) => ({ k: b.dataset.tvTab, sw: b.scrollWidth, cw: b.clientWidth, fits: b.scrollWidth <= b.clientWidth + 1 })),
        tabbar: { sw: t.scrollWidth, cw: t.clientWidth } }; }""")
    chk('전광판 시트 탭 순서: 연말결산 → 음악방송 → 팬콘 → 자컨 브이로그', info['order'] == ['yearend', 'music', 'edit', 'vlog'], info['order'])
    chk('탭 라벨: 🎬 연말결산 (18)', '연말결산 (18)' in info['labels'][0], info['labels'])

    # ---------- 3) 연말결산 탭 클릭 → 18편 목록 ----------
    await pg.click('#tk-tabs [data-tv-tab="yearend"]')
    await pg.wait_for_timeout(600)
    y = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('연말결산 탭 클릭 → 18편 목록(오프닝 + 17편) · CH 01 첫 줄', len(y['rows']) == 18 and '오프닝' in y['rows'][0] and y['rowNums'][0] == 'CH 01' and y['rowNums'][17] == 'CH 18', {'n': len(y['rows']), 'first': y['rows'][0], 'last': y['rows'][-1]})

    # ---------- 4) 첫 줄 클릭 → 재생 ----------
    await pg.click('#tk-list .tk-row:nth-child(1)')
    await pg.wait_for_timeout(2200)
    y2 = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('연말결산 첫 줄 클릭 → 로컬 연말결산 재생(on · local · idx 0 · 오프닝 영상)', y2['on'] is True and y2.get('local') is True and y2['idx'] == 0 and 'yearend_opening' in (y2['curSrc'] or ''), {'on': y2['on'], 'local': y2.get('local'), 'idx': y2['idx'], 'curSrc': y2['curSrc'], 'elSrc': y2['elSrc']})
    chk('로컬 재생 중에도 탭 유지(연말결산 활성)', y2['tabHidden'] is False and y2['tab'] == 'yearend', {'tab': y2.get('tab'), 'keys': y2.get('tabKeys')})

    # 다른 편(예: 5번째) 클릭 → 그 편 재생
    await pg.click('#tk-list .tk-row:nth-child(5)')
    await pg.wait_for_timeout(2200)
    y3 = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('연말결산 5번째 줄 클릭 → idx 4 (모몽이 사쿠란보) 재생', y3['idx'] == 4 and 'yearend_04' in (y3['curSrc'] or ''), {'idx': y3['idx'], 'curSrc': y3['curSrc'], 'elSrc': y3['elSrc']})

    # ---------- 5) 음악방송 탭 클릭 → 로컬 연말결산 종료 + 원래 목록 ----------
    await pg.click('#tk-tabs [data-tv-tab="music"]')
    await pg.wait_for_timeout(1500)
    y4 = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('음악방송 탭 → 연말결산 재생 종료(TV_YE.on false · 기본 목록 복귀)', y4['on'] is False and y4['channels'] == y4['base'] + 39 and y4['tab'] == 'music' and len(y4['rows']) == 32, {'on': y4['on'], 'count': y4['count'], 'rows': len(y4['rows']), 'tab': y4.get('tab')})
    chk('00:59~01:00 시나리오 페이지 콘솔 오류 0 · pageerror 0 · 4xx 0', not errs and not cerrs and not bad, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})

    # 레이아웃 측정(데스크톱 1280)
    lay = await pg.evaluate("""() => { const t = document.getElementById('tk-tabs');
      const btns = Array.from(t.querySelectorAll('[data-tv-tab]')).filter((b) => !b.hidden && b.style.display !== 'none');
      const p = document.getElementById('tk-panel').getBoundingClientRect();
      return { panelL: Math.round(p.left), panelR: Math.round(p.right), panelW: Math.round(p.width), bar: { sw: t.scrollWidth, cw: t.clientWidth },
        tabs: btns.map((b) => ({ k: b.dataset.tvTab, sw: b.scrollWidth, cw: b.clientWidth, w: Math.round(b.getBoundingClientRect().width), right: Math.round(b.getBoundingClientRect().right), fits: b.scrollWidth <= b.clientWidth + 1 })) }; }""")
    chk('데스크톱: 4탭 가로 넘침·잘림 없음', lay['bar']['sw'] <= lay['bar']['cw'] + 1 and all(x['fits'] and x['right'] <= lay['panelR'] for x in lay['tabs']), lay)
    await pg.screenshot(path=ROOT + '/test/am88/am88_sheet_desktop.png')
    await ctx.close()

    # ---------- 6) 모바일 390px 레이아웃 ----------
    ctx, pg, errs, cerrs, bad = await mk_page(br, CFG_YE, clock_frozen(T_010001), 'o_guest_am88_b', mobile=True)
    await pg.evaluate("() => window.__WT.openTvSheet()")
    await pg.wait_for_timeout(900)
    laym = await pg.evaluate("""() => { const t = document.getElementById('tk-tabs');
      const btns = Array.from(t.querySelectorAll('[data-tv-tab]')).filter((b) => !b.hidden && b.style.display !== 'none');
      const p = document.getElementById('tk-panel').getBoundingClientRect();
      return { panelL: Math.round(p.left), panelR: Math.round(p.right), panelW: Math.round(p.width), bar: { sw: t.scrollWidth, cw: t.clientWidth },
        tabs: btns.map((b) => ({ k: b.dataset.tvTab, sw: b.scrollWidth, cw: b.clientWidth, w: Math.round(b.getBoundingClientRect().width), right: Math.round(b.getBoundingClientRect().right), fs: getComputedStyle(b).fontSize, fits: b.scrollWidth <= b.clientWidth + 1 })) }; }""")
    chk('모바일(390): 4탭 가로 넘침·잘림 없음', laym['bar']['sw'] <= laym['bar']['cw'] + 1 and all(x['fits'] and x['right'] <= laym['panelR'] for x in laym['tabs']), laym)
    chk('01:00:01 새로고침 — 바로 일반 목록(자동 복귀) · 연말결산 첫 탭', await pg.evaluate("() => { const s = window.__WT.tvYeState(); return s.on === false && s.tabKeys[0] === 'yearend' && s.count === s.base + 39; }"), '')
    await pg.screenshot(path=ROOT + '/test/am88/am88_sheet_mobile.png')
    await ctx.close()

    # ---------- 7) 02:00 이후 관리자가 새로 켠 ON(startAt ≥ 02:00)은 유지 ----------
    cfg_on_after = [c for c in CFG if c['nickname'] not in ('group_dance_2026', 'tv_yearend_2026')] + [
        {"nickname": "tv_yearend_2026", "species": f"on@{T_010001 + 60000}", "created_at": "2027-01-01T00:00:00Z"}]
    ctx, pg, errs, cerrs, bad = await mk_page(br, cfg_on_after, clock_frozen(T_010001), 'o_guest_am88_c')
    await pg.wait_for_timeout(1500)
    stc = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('02:00 이후 관리자 수동 ON(on@02:01) — TV_YE.on 유지 · 자동 복귀 안 함', stc['on'] is True and stc['local'] is False and stc['count'] == 18, {'on': stc['on'], 'local': stc.get('local'), 'count': stc['count']})
    chk('관리자 수동 ON 페이지 콘솔 오류 0 · pageerror 0', not errs and not cerrs, {'errs': errs[:2], 'cerrs': cerrs[:2]})
    await ctx.close()

    # ---------- 8) NPC 장한음 크리스마스 멘트 제거 (소스 + 라이브 동작) ----------
    mj = open(ROOT + '/main.js', encoding='utf-8').read()
    chk('NPC 인사 반응 풀: 새해 멘트 5종 · 메리/크리스마스/산타 없음',
        "['새해 복 많이 받자요!!', '2027년도 함께해서 넘 좋다!', '올해도 같이 잘 달려 보자아!', '행복한 새해 보내자~', '오늘도 놀러 와 줘서 고마워!']" in mj
        and "['메리크리스마스!!'" not in mj, '')
    chk('선물 답멘트 6줄: 새해 선물 같아서 / 새해 복 많이 받아 / 해피뉴이어 · 메리/산타 없음',
        "'새해 선물 같아서 넘 좋다!'" in mj and "'고마워어! {name} 새해 복 많이 받아'" in mj and "'{nameDo} 해피뉴이어!'" in mj
        and '산타가 준 선물같아' not in mj and '메리크리스마스' not in mj, '')
    import re as _re
    gm = _re.search(r'const SANTA_GIFT_MSGS = \[(.*?)\];', mj, _re.S)
    txt = gm.group(1) if gm else ''
    nlines = len(_re.findall(r"'[^']*'", txt))
    chk('한음이→나 선물 멘트 7줄: 해피뉴이어/새해 · 메리/산타 문구 없음',
        nlines == 7 and '해피뉴이어! 선물 받아~ 🎁' in txt and '한음이가 새해 선물 가져왔어! 행복만 가득해 🎉' in txt and '{name} 새해 복 많이 받아! 🎆' in txt
        and ('메리' not in txt) and ('크리스마스' not in txt) and ('산타' not in txt), {'n': nlines, 'txt': txt[:300]})
    chk('NPC 토스트: 한음이가 새해 선물을 건넸어요 / 전했어요', '한음이가 새해 선물을 건넸어요!' in mj and '한음이에게 새해 선물을 전했어요!' in mj and '한음이에게 크리스마스 선물' not in mj, '')

    await br.close()
    await p.stop()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'== {npass}/{len(RES)} PASS ==', flush=True)
    json.dump([{'name': n, 'ok': ok, 'info': i} for n, ok, i in RES], open(ROOT + '/test/am88/qa_am88_local.json', 'w'), ensure_ascii=False, indent=1, default=str)
    sys.exit(0 if npass == len(RES) else 1)


asyncio.run(main())

"""am90 검증 — 🔀 전광판 자동 순환: 연말결산 포함 전체 편 + 고정 시드 완전 랜덤 순서(전원 동기화 유지)
usage: python3 test/am90/qa_am90.py [local|live]
- REST(Supabase) 전부 mock → 실 DB 저장 0건
"""
import os, sys, json, asyncio, time, datetime, hashlib, urllib.request
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import *   # playwright · ARGS · WS_BLOCK · CFG · serve · launch · PORT

ROOT = '/workspace/work/haneum-winter-cabin-git'
KST = datetime.timezone(datetime.timedelta(hours=9))
LVER = '20270101am90'
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
SEED = 18567
# am90 — 고정 시드 18567 셔플의 앞 15편(로컬 실행으로 확인한 기대 순서)
EXP_FIRST15 = [
    ('vlog', 'tv_ch20_1.mp4'), ('edit', 'tv_fancon_27.mp4'), ('yearend', 'tv_yearend_15.mp4'),
    ('vlog', 'tv_ch27_1.mp4'), ('edit', 'tv_fancon_14.mp4'), ('edit', 'tv_fancon_19.mp4'),
    ('edit', 'tv_fancon_25.mp4'), ('music', 'tv_ch01.mp4'), ('music', 'tv_ch33.mp4'),
    ('edit', 'tv_fancon_13.mp4'), ('vlog', 'tv_ch28_1.mp4'), ('yearend', 'tv_yearend_05.mp4'),
    ('music', 'tv_ch15.mp4'), ('music', 'tv_theshow_ii.mp4'), ('yearend', 'tv_yearend_08.mp4'),
]

def ms(*a):
    return int(datetime.datetime(*a, tzinfo=KST).timestamp() * 1000)

T_A = ms(2027, 1, 1, 3, 0, 24)

RES = []

def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:700] if info != '' else '')), flush=True)

# 실제 DB(winter_snow_creations · kind=config) 읽기 전용 스냅샷과 동일 (am89 + 01:00 자동 해제 상태)
CFG_REAL = [
    {'id': 'config_popcorn_2026_1798730749647', 'nickname': 'popcorn_2026', 'species': 'off', 'created_at': '2026-12-31T15:25:49Z'},
    {'id': 'config_tv_yearend_2026_1798726891704', 'nickname': 'tv_yearend_2026', 'species': 'on@1798726891482', 'created_at': '2026-12-31T14:21:31Z'},
    {'id': 'config_group_dance_2026_1798389891077', 'nickname': 'group_dance_2026', 'species': 'off', 'created_at': '2026-12-27T16:44:53Z'},
    {'id': 'config_edit_public_2026_1797942660073', 'nickname': 'edit_public_2026', 'species': 'on', 'created_at': '2026-12-22T12:31:00Z'},
    {'id': 'cfg_concert_2026', 'nickname': 'concert_2026', 'species': 'on', 'created_at': '2026-12-21T16:52:26Z'},
    {'id': 'cfg_tv_sync_state', 'nickname': 'tv_sync_state', 'species': '1797864974237', 'created_at': '2026-12-21T14:56:14Z'},
    {'id': 'config_anon_ball_2026_1797852726455', 'nickname': 'anon_ball_2026', 'species': 'off@2026-12-21', 'created_at': '2026-12-21T11:32:06Z'},
    {'id': 'config_birthday_2026_1797650432426', 'nickname': 'birthday_2026', 'species': 'on', 'created_at': '2026-12-19T03:20:32Z'},
]
CFG_EDIT_OFF = [dict(c) for c in CFG_REAL]
for c in CFG_EDIT_OFF:
    if c['nickname'] == 'edit_public_2026':
        c['species'] = 'off'
CFG_KEYS = ('birthday_2026', 'concert_2026', 'popcorn_2026', 'anon_ball_2026', 'group_dance_2026', 'edit_public_2026', 'tv_yearend_2026')

def clock_frozen(t):
    return "window.__MOCK_NOW = %d; Date.now = () => window.__MOCK_NOW;" % t

STATE_JS = """() => {
  const P = window.__party;
  const list = P.TV_CHANNELS.map((c, i) => ({ i, cat: P.tvChannelCat(c), title: c.title, src: String(c.src || '').split('/').pop(),
    autoDur: +P.tvAutoDurOf(c).toFixed(2), oi: (c.am90oi != null ? c.am90oi : -1), kind: c.am90src || '' }));
  return { seed: P.TV_SHUFFLE_SEED, n: list.length, list, info: window.__WT.tvSyncInfo(), ye: window.__WT.tvYeState() };
}"""

TABS_JS = """() => {
  const W = window.__WT, P = window.__party;
  const rows = (sel) => Array.from(document.querySelectorAll(sel));
  const cur = () => {
    const num = rows('#tk-list .tk-row').map(r => ({ i: +r.dataset.tvI, ye: r.dataset.tvYe === '1',
      num: (r.querySelector('.tk-num') || {}).textContent || '', name: (r.querySelector('.tk-name') || {}).textContent || '',
      src: (P.TV_CHANNELS[+r.dataset.tvI] || {}).src ? String(P.TV_CHANNELS[+r.dataset.tvI].src).split('/').pop() : null }));
    return num;
  };
  const tabs = Array.from(document.querySelectorAll('#tk-tabs [data-tv-tab]')).filter(b => !b.hidden && b.style.display !== 'none')
    .map(b => ({ key: b.dataset.tvTab, label: b.textContent.trim(), on: b.classList.contains('on') }));
  const orig = P.TV_ALL_ORIG.map((c, k) => ({ k, cat: P.tvChannelCat(c), title: c.title, kind: c.am90src, oi: c.am90oi, newest: !!c.newest, bundle: c.bundle || null, src: String(c.src || '').split('/').pop(), dur: c.dur || 0 }));
  return { tabs, rows: cur(), tab: (() => { const b = document.querySelector('#tk-tabs .tk-tab.on'); return b ? b.dataset.tvTab : null; })(), orig,
    yeList: P.TV_YE_LIST.map(c => ({ title: c.title, src: String(c.src || '').split('/').pop() })) };
}"""

def static_checks(files_text):
    ij, mj = files_text['index.html'], files_text['main.js']
    chk(f'static · 캐시버스터 v={LVER}: index.html→main.js · main.js→world.js (am89 흔적 없음)',
        f'main.js?v={LVER}' in ij and f"world.js?v={LVER}" in mj and '20270101am89' not in ij and '20270101am89' not in mj)
    chk('static · 고정 시드 mulberry32 Fisher-Yates 셔플 (seed 18567) · 전역 rng(Math.random) 미사용',
        'const TV_SHUFFLE_SEED = 18567;' in mj and 'function tvMulberry32(seed)' in mj and 'function tvSeededShuffle(list, seed)' in mj
        and 'const TV_ALL_SHUFFLED = tvSeededShuffle(TV_ALL_ORIG, TV_SHUFFLE_SEED);' in mj)
    chk('static · 원본 = TV_BASE_LIST + TV_YE_LIST(17) + TV_EDIT_CHANNELS(39) 전부 포함',
        "...TV_BASE_LIST.map((ch, i) => ({ ...ch, am90src: 'base', am90oi: i }))," in mj
        and "...TV_YE_LIST.map((ch, i) => ({ ...ch, am90src: 'ye', am90oi: i }))," in mj
        and "...TV_EDIT_CHANNELS.map((ch, i) => ({ ...ch, am90src: 'edit', am90oi: i }))," in mj)
    chk('static · 자동 순환 UTC 시계 = tvAutoClockAt(TV_CHANNELS) · 옛 팬콘 전용 루프(clockLoopAt(TV_EDIT_CHANNELS)) 제거',
        'const c = tvAutoClockAt(TV_CHANNELS);' in mj and 'clockLoopAt(TV_EDIT_CHANNELS)' not in mj and 'tvAutoClockAt(TV_CHANNELS)' in mj)
    chk("static · 탭 내부 순서는 원래 순서(am90oi) 정렬 유지", 'items.sort((a, b) => ((a.ch.am90oi != null ? a.ch.am90oi : a.i) - (b.ch.am90oi != null ? b.ch.am90oi : b.i)));' in mj)
    chk('static · am89/am88/am83 유지 (연말결산 17편·오프닝 제외·01:00 자동 복귀·새해 멘트·불꽃·오디오 tol 6.5)',
        mj.count("cat: 'yearend'") == 17 and "src: TV_MEDIA + 'bambiz_yearend_opening_v3.mp4'" not in mj
        and "const TV_YE_AUTO_OFF_AT = Date.parse('2027-01-01T01:00:00+09:00');" in mj
        and '새해 복 많이 받자요!!' in mj and "['메리크리스마스!!'" not in mj
        and 'const NY_FINALE_DUR = 60.0;' in mj and 'const tol = force ? 2.0 : 6.5;' in mj
        and '`🎬 자컨 <span class="tk-cnt">(${vlogCnt})</span>`' in mj and '>🎬 자컨</button>' in ij and '🎬 자컨 브이로그' not in mj)
    chk('static · 연말결산 전용 모드(tv_yearend_2026 · TV_YE_LIST 17편) 유지', 'tvApplyYearend' in mj and 'if (want) TV_CHANNELS.push(...TV_YE_LIST); else tvBuildBasePlaylist();' in mj)
    chk('static · DB cfg 읽기/쓰기 코드 그대로', 'async function cfgLoad()' in mj and 'async function cfgSave(key, on)' in mj)


async def mk_page(br, base, cfg, clock_init, owner, mobile=False, admin=False):
    vp = {'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}
    ctx = await br.new_context(viewport=vp, timezone_id='Asia/Seoul', is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page()
    errs, cerrs, bad, cfgw, tvw = [], [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append((r.status, r.url[:120])) if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            body = request.post_data or ''
            if ('nickname=eq' in u) or any(k in body for k in CFG_KEYS) or '"kind":"config"' in body:
                cfgw.append((mt, u[:100], body[:120]))
            else:
                tvw.append((mt, u[:80], body[:80]))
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
    url = base + 'index.html?v=' + LVER
    if admin:
        url += '&admin=1'
        await pg.add_init_script("localStorage.setItem('wc_admin', 'seung');")
    await pg.goto(url, wait_until='load', timeout=180000)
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
    await pg.wait_for_timeout(2600)
    return ctx, pg, errs, cerrs, bad, cfgw, tvw


def maxrun(cats):
    per = {}
    best = 1; cur = 1
    for k in range(1, len(cats)):
        cur = cur + 1 if cats[k] == cats[k - 1] else 1
        best = max(best, cur)
        per[cats[k]] = max(per.get(cats[k], 1), cur)
    if cats:
        per[cats[0]] = max(per.get(cats[0], 1), 1)
    return best, per


def expected_tabs_js():
    # 페이지 안에서 기대 탭 목록(원래 순서)을 계산하는 헬퍼 — TV_ALL_ORIG 기준
    return """(tab) => {
  const P = window.__party; const orig = P.TV_ALL_ORIG;
  const cat = (c) => P.tvChannelCat(c);
  if (tab === 'yearend') return P.TV_YE_LIST.map(c => c.title);
  if (tab === 'edit') return orig.filter(c => c.am90src === 'edit').sort((a,b) => a.am90oi - b.am90oi).map(c => c.title);
  const base = orig.filter(c => c.am90src === 'base' && cat(c) === tab).sort((a,b) => a.am90oi - b.am90oi);
  if (tab === 'music') { const nw = base.filter(c => c.newest); const rest = base.filter(c => !c.newest); return [...nw, ...rest].map(c => c.title); }
  if (tab === 'vlog') {
    const units = []; const by = new Map();
    for (const c of base) { if (c.bundle) { let a = by.get(c.bundle); if (!a) { a = []; by.set(c.bundle, a); units.push(a); } a.push(c); } else units.push([c]); }
    const out = []; for (const u of units.slice().reverse()) out.push(...u);
    return out.map(c => c.title);
  }
  return [];
}"""


async def main():
    if MODE == 'local':
        files_text = {f: open(ROOT + '/' + f, encoding='utf-8').read() for f in ('index.html', 'main.js')}
        static_checks(files_text)
        serve(PORT)
        base = f'http://127.0.0.1:{PORT}/'
    else:
        base = LIVE
        def md5_url(u, tries=45):
            for _ in range(tries):
                try:
                    req = urllib.request.Request(u + ('&' if '?' in u else '?') + 't=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
                    return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
                except Exception:
                    time.sleep(4)
            return None
        for f in ('index.html', 'main.js'):
            lm = hashlib.md5(open(ROOT + '/' + f, 'rb').read()).hexdigest()
            lv = None
            for _ in range(50):
                lv = md5_url(LIVE + f, 1)
                if lv == lm:
                    break
                time.sleep(4)
            chk(f'라이브 md5 일치: {f}', lv == lm, {'live': lv, 'local': lm})
        def ftxt(u):
            return urllib.request.urlopen(u + '?t=' + str(int(time.time())), timeout=30).read().decode('utf-8', 'ignore')
        lhtml = ftxt(LIVE + 'index.html'); lmain = ftxt(LIVE + 'main.js')
        chk(f'라이브 캐시버스터 v={LVER}: index.html→main.js · main.js→world.js',
            f'main.js?v={LVER}' in lhtml and f"world.js?v={LVER}" in lmain and '20270101am89' not in lhtml and '20270101am89' not in lmain)
        chk('라이브 반영: 고정 시드 18567 셔플 · TV_YE_LIST 포함 · tvAutoClockAt(TV_CHANNELS)',
            'const TV_SHUFFLE_SEED = 18567;' in lmain and 'tvSeededShuffle(TV_ALL_ORIG, TV_SHUFFLE_SEED)' in lmain
            and '...TV_YE_LIST.map((ch, i) => ({ ...ch, am90src:' in lmain and 'const c = tvAutoClockAt(TV_CHANNELS);' in lmain)

    p = await async_playwright().start()
    br = await launch(p)

    # ---------- 1) 로컬/라이브: 03:00:24 KST · EDIT_PUB ON (실제 설정) ----------
    ctxA, pgA, errsA, cerrsA, badA, cfgwA, tvwA = await mk_page(br, base, CFG_REAL, clock_frozen(T_A), 'o_guest_am90_a')
    st = await pgA.evaluate(STATE_JS)
    lst = st['list']; cats = [x['cat'] for x in lst]
    from collections import Counter
    cnt = Counter(cats)
    chk('① TV_CHANNELS.length === 103 (admin/EDIT_PUB ON) — 음악 32 + 자컨 15 + 팬콘 39 + 연말결산 17',
        st['n'] == 103 and cnt.get('music') == 32 and cnt.get('vlog') == 15 and cnt.get('edit') == 39 and cnt.get('yearend') == 17,
        {'n': st['n'], 'cats': dict(cnt), 'seed': st['seed']})
    first15 = [(x['cat'], x['src']) for x in lst[:15]]
    chk('③ 앞 15편 = 고정 시드 18567 기대 순서와 정확히 일치 (연말결산 포함 랜덤)',
        first15 == EXP_FIRST15, [x['src'] for x in lst[:15]])
    mr, per = maxrun(cats)
    chk('③ 최대 연속 같은 카테고리 3편 이하 · 연말결산 연속 0(최대 1) · 앞 15편에 4개 카테고리 모두 등장',
        mr <= 3 and per.get('yearend', 1) == 1 and len(set(cats[:15])) == 4, {'maxrun': mr, 'perCat': per})
    ye_pos = [k + 1 for k, c in enumerate(cats) if c == 'yearend']
    gaps = [b - a for a, b in zip([0] + ye_pos, ye_pos + [104])]
    chk('③ 연말결산 17편이 목록 전체에 2~9편 간격으로 골고루 섞임 (뒤에 몰리지 않음)',
        len(ye_pos) == 17 and max(gaps) <= 9 and min(gaps) >= 2, {'yePos': ye_pos, 'gaps': gaps})

    # ② 시드 재현성
    rep = await pgA.evaluate("""() => { const P = window.__party;
      const a = P.tvSeededShuffle(P.TV_ALL_ORIG, P.TV_SHUFFLE_SEED).map(c => String(c.src).split('/').pop()).join('|');
      const b = P.tvSeededShuffle(P.TV_ALL_ORIG, P.TV_SHUFFLE_SEED).map(c => String(c.src).split('/').pop()).join('|');
      const cur = P.TV_CHANNELS.map(c => String(c.src).split('/').pop()).join('|');
      return { same: a === b, eqCur: a === cur, len: a.split('|').length }; }""")
    chk('② 셔플 시드 재현성 — 두 번 계산이 완전히 동일하고 현재 TV_CHANNELS 순서와 일치', rep['same'] and rep['eqCur'] and rep['len'] == 103, rep)

    # 전원 동기화 — 지금 시각의 UTC 시계 목표와 내 채널이 일치
    clk = st['info']['clockIdx']; idx = st['info']['idx']
    chk('자동 순환 UTC 시계 — tvClockSync 목표 idx == 현재 tv.idx · 실제 영상도 그 편 (03:00:24 KST · 연말결산 편)',
        clk == idx and 0 <= idx < 103 and st['ye']['curSrc'] == lst[idx]['src'] and st['info']['manual'] is False,
        {'clockIdx': clk, 'idx': idx, 'cur': st['ye']['curSrc'], 'cat': lst[idx]['cat']})

    # ④ 탭 4개 — 라벨/개수/내부 원래 순서
    await pgA.evaluate("() => window.__WT.openTvSheet()")
    await pgA.wait_for_timeout(900)
    tb = await pgA.evaluate(TABS_JS)
    labels = [t['label'] for t in tb['tabs']]; keys = [t['key'] for t in tb['tabs']]
    chk('④ 탭 4개: 🎬 연말결산 (17) · 🎵 음악방송 (32) · 🎤 팬콘 (39) · 🎬 자컨 (15)',
        keys == ['yearend', 'music', 'edit', 'vlog'] and '연말결산 (17)' in labels[0] and '음악방송 (32)' in labels[1]
        and '팬콘 (39)' in labels[2] and '자컨 (15)' in labels[3] and not any('브이로그' in l for l in labels), labels)
    tab_ok = True; tab_info = {}
    for tab in ('yearend', 'music', 'edit', 'vlog'):
        await pgA.click(f'#tk-tabs [data-tv-tab="{tab}"]')
        await pgA.wait_for_timeout(650)
        t = await pgA.evaluate(TABS_JS)
        exp = await pgA.evaluate(expected_tabs_js(), tab)
        got = [r['name'] for r in t['rows']]
        ok = (t['tab'] == tab) and (got == exp) and len(got) == {'yearend': 17, 'music': 32, 'edit': 39, 'vlog': 15}[tab]
        tab_ok = tab_ok and ok
        tab_info[tab] = {'n': len(got), 'first': got[0] if got else None, 'ok': ok, 'chFirst': t['rows'][0]['num'] if t['rows'] else None}
        if tab == 'yearend':
            chk('④ 🎬 연말결산 탭 — TV_YE_LIST 17편 원래 순서(CH 01~17) · 오프닝 없음',
                ok and [r['num'] for r in t['rows']] == [f'CH {k:02d}' for k in range(1, 18)] and not any('오프닝' in r for r in got), tab_info[tab])
        elif tab == 'edit':
            chk('④ 🎤 팬콘 탭 — TV_EDIT_CHANNELS 39편 원래 순서 그대로 (셔플 전 순서) · 줄 수 39',
                ok, {'n': len(got), 'first': got[0], 'last': got[-1]})
        elif tab == 'music':
            chk('④ 🎵 음악방송 탭 — 32편 원래 순서(newest 맨 위 Santa tell me Cover → 원래 순서)',
                ok and got[0] == 'Santa tell me (Cover)', {'n': len(got), 'first': got[0], 'last': got[-1]})
        elif tab == 'vlog':
            chk('④ 🎬 자컨 탭 — 15편 원래 순서(묶음 역순 정렬 포함 기존 그대로)', ok, {'n': len(got), 'first': got[0], 'last': got[-1]})

    # 클릭 재생 — 각 탭의 줄을 누르면 그 영상이 정확히 재생 (섞인 index 기반)
    click_ok = True; click_info = {}
    for tab, rowsel in (('music', 3), ('edit', 5), ('vlog', 2)):
        await pgA.click(f'#tk-tabs [data-tv-tab="{tab}"]')
        await pgA.wait_for_timeout(500)
        rows = await pgA.evaluate("() => Array.from(document.querySelectorAll('#tk-list .tk-row')).map(r => ({ i: +r.dataset.tvI, name: (r.querySelector('.tk-name')||{}).textContent||'' }))")
        pick = rows[rowsel]
        await pgA.click(f'#tk-list .tk-row:nth-child({rowsel + 1})')
        await pgA.wait_for_timeout(1000)
        y = await pgA.evaluate("() => window.__WT.tvYeState()")
        expSrc = lst[pick['i']]['src']
        ok = (y['idx'] == pick['i']) and y['curSrc'] == expSrc and (not y['on'])
        click_ok = click_ok and ok
        click_info[tab] = {'i': pick['i'], 'src': y['curSrc'], 'ok': ok}
    chk('④ 각 탭에서 누른 영상이 정확히 재생됨 (음악방송·팬콘·자컨 — 섞인 index → 해당 영상)', click_ok, click_info)

    # 연말결산 탭 줄 클릭 → 로컬 연말결산 재생 → 다른 탭 누르면 섞인 전체 목록(103) 복원
    await pgA.click('#tk-tabs [data-tv-tab="yearend"]')
    await pgA.wait_for_timeout(600)
    await pgA.click('#tk-list .tk-row:nth-child(1)')
    await pgA.wait_for_timeout(1100)
    y1 = await pgA.evaluate("() => window.__WT.tvYeState()")
    chk('④ 연말결산 탭 첫 줄 클릭 → tv_yearend_01 재생 (local 모드 · 유지)',
        y1['on'] is True and y1.get('local') is True and y1['idx'] == 0 and 'tv_yearend_01' in (y1['curSrc'] or '') and y1['count'] == 17,
        {'on': y1['on'], 'local': y1.get('local'), 'idx': y1['idx'], 'curSrc': y1['curSrc'], 'count': y1['count']})
    await pgA.click('#tk-tabs [data-tv-tab="vlog"]')
    await pgA.wait_for_timeout(1200)
    y2 = await pgA.evaluate("() => window.__WT.tvYeState()")
    sig = lambda l: [x['src'] for x in l]
    chk('④ 로컬 연말결산에서 다른 탭으로 빠져나오면 섞인 전체 목록(103편) 그대로 복원 · 탭 정상',
        y2['on'] is False and y2['count'] == 103 and sig(y2['list']) == sig(lst) and y2['tab'] == 'vlog',
        {'on': y2['on'], 'count': y2['count'], 'tab': y2['tab']})

    # 연말결산 전역 전용 모드(tv_yearend_2026) 보존 확인 — ON 17편 / OFF 103편 복원
    yeon = await pgA.evaluate("""(t) => { const P = window.__party;
      P.tvApplyYearend(true, t - 60000); const on = { n: P.TV_CHANNELS.length, srcs: P.TV_CHANNELS.map(c => String(c.src).split('/').pop()), yeOn: !!P.TV_YE.on };
      P.tvApplyYearend(false, 0); const off = { n: P.TV_CHANNELS.length, srcs: P.TV_CHANNELS.map(c => String(c.src).split('/').pop()), yeOn: !!P.TV_YE.on };
      return { on, off }; }""", T_A)
    chk('전용 모드 tv_yearend_2026 보존 — ON: TV_YE_LIST 17편(y01~y17 원래 순서) · OFF: 셔플 103편 그대로 복원',
        yeon['on']['n'] == 17 and yeon['on']['yeOn'] and yeon['on']['srcs'][0] == 'tv_yearend_01.mp4' and yeon['on']['srcs'][16] == 'tv_yearend_17.mp4'
        and yeon['off']['n'] == 103 and not yeon['off']['yeOn'] and yeon['off']['srcs'] == sig(lst),
        {'onN': yeon['on']['n'], 'offN': yeon['off']['n'], 'offSame': yeon['off']['srcs'] == sig(lst)})

    # 자동 순환 시간 진행 — 다음 음악방송 편이 시계 목표가 되는 시각을 찾아, 그 시각에 새 페이지로 확인한다
    t2info = await pgA.evaluate("""(t0) => { const P = window.__party;
      for (let dt = 30000; dt < 3600000; dt += 15000) { const t = t0 + dt; const c = P.tvAutoClockAt(P.TV_CHANNELS, t); if (!c) continue;
        const ch = P.TV_CHANNELS[c.idx]; const cat = P.tvChannelCat(ch); if (cat === 'music' && c.off > 3) return { t, idx: c.idx, src: String(ch.src).split('/').pop(), cat }; }
      return null; }""", T_A)
    # 페이지 A 오류 스냅샷 (GPU 부하를 줄이려 다음 페이지 전에 A 를 닫는다)
    errsA0, cerrsA0, badA0, cfgwA0, tvwA0 = list(errsA), list(cerrsA), list(badA), list(cfgwA), list(tvwA)
    await ctxA.close()
    t2 = t2info['t'] if t2info else None
    # 페이지 B — 같은 시각(T_A) 새 브라우저 세션: 순서·채널·영상 동일(시드 고정 · 전원 동기화)
    ctxB, pgB, errsB, cerrsB, badB, cfgwB, tvwB = await mk_page(br, base, CFG_REAL, clock_frozen(T_A), 'o_guest_am90_b')
    stB = await pgB.evaluate(STATE_JS)
    chk('② 두 브라우저(다른 owner) 같은 시각 — 103편 순서 완전 동일 · 같은 채널·같은 영상 가리킴',
        [x['src'] for x in stB['list']] == sig(lst) and stB['info']['idx'] == idx and stB['ye']['curSrc'] == st['ye']['curSrc']
        and stB['info']['clockIdx'] == clk,
        {'idxA': idx, 'idxB': stB['info']['idx'], 'srcA': st['ye']['curSrc'], 'srcB': stB['ye']['curSrc'], 'clockB': stB['info']['clockIdx']})
    await ctxB.close()

    # T2 시각 새 페이지 — 시계 목표가 음악방송 편으로 바뀜 (자동 순환 카테고리 교차 확인)
    if t2info:
        ctxC, pgC, errsC, cerrsC, badC, cfgwC, tvwC = await mk_page(br, base, CFG_REAL, clock_frozen(t2info['t']), 'o_guest_am90_c')
        stC = await pgC.evaluate(STATE_JS)
        chk(f'자동 순환 시간 진행 — +{(t2info["t"] - T_A)//1000}s 뒤 UTC 시계 목표가 음악방송 편(idx {t2info["idx"]})으로 이동 · 새 접속자도 그 편 재생',
            stC['info']['idx'] == t2info['idx'] and stC['info']['clockIdx'] == t2info['idx'] and stC['ye']['curSrc'] == t2info['src'] and stC['list'][t2info['idx']]['cat'] == 'music',
            {'idx': stC['info']['idx'], 'clockIdx': stC['info']['clockIdx'], 'cur': stC['ye']['curSrc'], 'exp': t2info['src']})
        chk('T2 페이지 — 콘솔 0 · pageerror 0 · 4xx/5xx 0 · 설정 DB 쓰기 0', not errsC and not cerrsC and not badC and not cfgwC,
            {'errs': errsC[:3], 'cerrs': cerrsC[:3], 'bad': badC[:3], 'cfgw': cfgwC[:3]})
        await ctxC.close()

    # ---------- 2) EDIT_PUB OFF 손님 — 팬콘만 빠진 64편(같은 시드 순서 유지) ----------
    ctxD, pgD, errsD, cerrsD, badD, cfgwD, tvwD = await mk_page(br, base, CFG_EDIT_OFF, clock_frozen(T_A), 'o_guest_am90_d')
    stD = await pgD.evaluate(STATE_JS)
    exp64 = [x for x in lst if x['cat'] != 'edit']
    catsD = [x['cat'] for x in stD['list']]
    chk('EDIT_PUB OFF 손님 — 64편(음악 32 + 자컨 15 + 연말결산 17) · 같은 시드 순서에서 팬콘만 빠진 순서 그대로',
        stD['n'] == 64 and [x['src'] for x in stD['list']] == [x['src'] for x in exp64]
        and Counter(catsD) == Counter({'music': 32, 'vlog': 15, 'yearend': 17}),
        {'n': stD['n'], 'cats': dict(Counter(catsD)), 'first3': [x['src'] for x in stD['list'][:3]]})
    await pgD.evaluate("() => window.__WT.openTvSheet()")
    await pgD.wait_for_timeout(800)
    tD = await pgD.evaluate(TABS_JS)
    chk('EDIT_PUB OFF 손님 — 탭은 연말결산·음악방송·자컨 3개(팬콘 탭 숨김) · 라벨 개수 일치',
        [t['key'] for t in tD['tabs']] == ['yearend', 'music', 'vlog'] and '연말결산 (17)' in tD['tabs'][0]['label'] and '음악방송 (32)' in tD['tabs'][1]['label'],
        [t['label'] for t in tD['tabs']])
    chk('EDIT_PUB OFF 손님 — 자동 시계 목표와 내 채널 일치',
        stD['info']['clockIdx'] == stD['info']['idx'] and stD['ye']['curSrc'] == stD['list'][stD['info']['idx']]['src'],
        {'idx': stD['info']['idx'], 'clockIdx': stD['info']['clockIdx'], 'cur': stD['ye']['curSrc']})
    chk('EDIT_PUB OFF 손님 — 콘솔 0 · pageerror 0 · 4xx/5xx 0 · 설정 DB 쓰기 0', not errsD and not cerrsD and not badD and not cfgwD,
        {'errs': errsD[:3], 'cerrs': cerrsD[:3], 'bad': badD[:3], 'cfgw': cfgwD[:3]})
    await ctxD.close()

    # ---------- 3) 모바일 뷰포트 — 순서·탭 동일 ----------
    ctxM, pgM, errsM, cerrsM, badM, cfgwM, tvwM = await mk_page(br, base, CFG_REAL, clock_frozen(T_A), 'o_guest_am90_m', mobile=True)
    stM = await pgM.evaluate(STATE_JS)
    await pgM.evaluate("() => window.__WT.openTvSheet()")
    await pgM.wait_for_timeout(800)
    tM = await pgM.evaluate(TABS_JS)
    chk('모바일 — 103편 동일 순서 · 탭 라벨 🎬 연말결산 (17) · 🎵 음악방송 (32) · 🎤 팬콘 (39) · 🎬 자컨 (15)',
        stM['n'] == 103 and [x['src'] for x in stM['list']] == sig(lst)
        and [t['label'] for t in tM['tabs']] == labels, {'tabs': [t['label'] for t in tM['tabs']]})
    chk('모바일 — 콘솔 0 · pageerror 0 · 4xx/5xx 0 · 설정 DB 쓰기 0', not errsM and not cerrsM and not badM and not cfgwM,
        {'errs': errsM[:3], 'cerrs': cerrsM[:3], 'bad': badM[:3], 'cfgw': cfgwM[:3]})
    await ctxM.close()

    # ---------- 4) 페이지 A 오류·DB 쓰기 ----------
    chk('페이지 A — 콘솔 오류 0 · pageerror 0 · 4xx/5xx 0 · 설정 DB 쓰기 0 (REST 전부 mock)',
        not errsA0 and not cerrsA0 and not badA0 and not cfgwA0,
        {'errs': errsA0[:3], 'cerrs': cerrsA0[:3], 'bad': badA0[:3], 'cfgw': cfgwA0[:3], 'mockedTvSyncWrites': len(tvwA0)})
    chk('자동 순환 중 DB 쓰기 0 — 첫 로딩~탭 확인까지 tv_sync 쓰기는 수동 클릭(3편)에서만 발생, 설정(config) 쓰기 0',
        len(cfgwA0) == 0, {'tvSyncWrites(mocked)': len(tvwA0)})

    await br.close()
    await p.stop()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'== {npass}/{len(RES)} PASS ==', flush=True)
    out = ROOT + f'/test/am90/qa_am90_{MODE}.json'
    json.dump({'mode': MODE, 'seed': SEED, 'first15': [{'cat': c, 'src': s} for c, s in first15], 'maxrun': mr, 'perCat': per,
               'yePos': ye_pos, 'tabs': labels, 'results': [{'name': n, 'ok': ok, 'info': str(i)} for n, ok, i in RES]},
              open(out, 'w'), ensure_ascii=False, indent=1)
    sys.exit(0 if npass == len(RES) else 1)


asyncio.run(main())

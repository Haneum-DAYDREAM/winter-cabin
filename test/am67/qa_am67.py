import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am67')
from am67_util import *
from PIL import Image

MODE = sys.argv[1] if len(sys.argv) > 1 else 'all'     # desktop | guard | mobile | all
OWNER = 'omxdw1bhwqkcvsr26'      # 승이(테스트) 소유자
U_OWNER = 'o_am67_yunseul'       # 비-테스트 QA 사용자
U_NICK = '윤슬'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
RES = []
QT = '게임을 중단할까요?'
QSUB = '중단하면 현재 점수로 게임오버 처리되고 랭킹에 기록돼요.'
QSUB_SKIP = '중단하면 현재 점수로 게임오버 처리돼요. 테스트·투명 모드는 랭킹에 저장되지 않아요.'
LABEL = {'pacman': '팩맨', 'jump': '레트로 점프', 'galaga': '갤러그'}
GAMES = ['pacman', 'jump', 'galaga']
T0 = time.time()


def log(*a):
    print('[%6.1fs]' % (time.time() - T0), *a, flush=True)


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:700] if info != '' else ''), flush=True)


async def st(pg):
    return await pg.evaluate("() => window.__WT.arcade.state()")


async def open_g(pg, game, venue):
    await pg.evaluate("([g,v]) => window.__WT.arcade.open(g, { venue: v })", [game, venue])
    await pg.wait_for_timeout(380)
    return await st(pg)


def arc_rows(bodies):
    out = []
    for b in bodies:
        try:
            j = json.loads(b)
        except Exception:
            continue
        if isinstance(j, dict) and j.get('kind') == 'arcade_score':
            out.append(j)
    return out


async def play_get_score(pg, game, timeout=10):
    """실제 입력으로 플레이해서 점수 > 0 을 만든다."""
    t0 = time.time()
    if game == 'jump':
        await pg.keyboard.press('Space')
    elif game == 'pacman':
        await pg.keyboard.press('ArrowLeft')
    last = await st(pg)
    i = 0
    while time.time() - t0 < timeout:
        s = await st(pg)
        last = s
        if s['score'] > 0 and not s['over']:
            return s
        i += 1
        if game == 'jump':
            await pg.keyboard.press('Space')
            await pg.wait_for_timeout(180)
        elif game == 'pacman':
            await pg.keyboard.press('ArrowLeft' if i % 2 else 'ArrowDown')
            await pg.wait_for_timeout(180)
        else:   # galaga — 자동 발사, 좌우로 흔들어 명중률을 올린다
            key = 'ArrowLeft' if i % 4 < 2 else 'ArrowRight'
            await pg.keyboard.down(key)
            await pg.wait_for_timeout(230)
            await pg.keyboard.up(key)
    return last


async def canvas_url(pg):
    return await pg.evaluate("() => document.getElementById('arcade-canvas').toDataURL('image/png')")


async def card_clip(pg, pad=14):
    r = await pg.evaluate("() => { const r = document.getElementById('arcade-card').getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height, vw: innerWidth, vh: innerHeight }; }")
    x0 = max(0, r['x'] - pad); y0 = max(0, r['y'] - pad)
    x1 = min(r['vw'], r['x'] + r['w'] + pad); y1 = min(r['vh'], r['y'] + r['h'] + pad)
    return {'x': round(x0, 1), 'y': round(y0, 1), 'width': round(x1 - x0, 1), 'height': round(y1 - y0, 1)}


async def wait_submit(pg, timeout=4):
    s = None; t0 = time.time()
    while time.time() - t0 < timeout:
        s = await st(pg)
        ls = s.get('lastSubmit') or {}
        if ls.get('ok') is not None or ls.get('skipped'):
            return s, ls
        await pg.wait_for_timeout(150)
    return s, (s or {}).get('lastSubmit')


# ════════════════════════════════════════════════════════════════════════════
async def run_desktop_flow(pg, bodies, venue, game, shot_state):
    """비-테스트 사용자: 열기 → 실제 플레이 점수 → × → 확인 팝업·일시정지 → 계속하기 → × → 중단하기 → 게임오버·랭킹 저장 → × 닫기"""
    tag = ('1층' if venue == 'cabin' else '2층') + ' ' + LABEL[game]
    prefix = 'cabin_' if venue == 'cabin' else ''
    exp_game = prefix + game
    ls_key = 'wc_cabin_arcade_best_v1' if venue == 'cabin' else 'wc_arcade_best_v1'

    await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
    s0 = await open_g(pg, game, venue)
    chk(f'A[{tag}] 게임 열림 · playing=true · venue={venue} · rankKey={exp_game} · skipDb=false',
        s0['open'] and s0['playing'] and s0['venue'] == venue and s0['rankKey'] == exp_game and s0['skipDb'] is False and not s0['over'],
        {k: s0.get(k) for k in ('open', 'playing', 'venue', 'rankKey', 'skipDb', 'title')})

    s1 = await play_get_score(pg, game)
    chk(f'A[{tag}] 실제 플레이로 점수 획득 (score={s1["score"]} > 0)', s1['score'] > 0 and not s1['over'], {'score': s1['score'], 't': s1['t']})

    # ── × 클릭 → 확인 팝업 + 일시정지
    await pg.click('#arcade-close')
    await pg.wait_for_timeout(260)
    s2 = await st(pg)
    S1 = s2['score']          # 팝업이 뜬 순간의 현재 점수 (이후 이 값으로 게임오버 점수 비교)
    popup_ok = (s2['open'] and s2['quitConfirm'] and s2['quitShown'] and not s2['over'] and not s2['rankShown']
                and s2['quitTitle'] == QT and s2['quitSub'] == QSUB and s2['quitBtns'] == ['계속하기', '중단하기'] and S1 > 0)
    chk(f'A[{tag}] × 클릭 → 인앱 종료 확인 팝업 표시 · 제목 "{QT}" · 보조문구 · 버튼 [계속하기, 중단하기] · 모달은 열린 채 (점수 {S1})',
        popup_ok, {k: s2.get(k) for k in ('open', 'quitConfirm', 'quitShown', 'over', 'quitTitle', 'quitSub', 'quitBtns', 'score')})

    # ── 일시정지 검증: 캔버스가 0.8초 동안 완전히 동결 (프레임·점수·시계 변화 0)
    c0 = await canvas_url(pg)
    await pg.wait_for_timeout(800)
    s3 = await st(pg)
    c1 = await canvas_url(pg)
    paused_ok = (s3['t'] == s2['t'] and s3['score'] == S1 and c0 == c1 and s3['quitConfirm'] and not s3['over'])
    chk(f'A[{tag}] 일시정지: 0.8초 동안 게임 시계(t={s3["t"]})·점수({s3["score"]})·캔버스 프레임 완전 동결',
        paused_ok, {'t2': s2['t'], 't3': s3['t'], 'score': s3['score'], 'canvasSame': c0 == c1})

    # (확인샷 1/2 — 1층 팩맨)
    if venue == 'cabin' and game == 'pacman' and not shot_state['confirm']:
        clip = await card_clip(pg)
        await pg.screenshot(path=SH + 'shot_confirm.png', clip=clip)
        shot_state['confirm'] = True

    # ── 계속하기
    await pg.click('#arcade-quit-continue')
    await pg.wait_for_timeout(260)
    s4 = await st(pg)
    cont_ok = (s4['open'] and not s4['quitConfirm'] and not s4['quitShown'] and not s4['over'] and s4['score'] >= S1)
    if game == 'pacman':
        await pg.keyboard.press('ArrowRight')   # 계속 먹으러 오른쪽으로 (정지 해제 후 진행 확인)
    await pg.wait_for_timeout(750)
    s5 = await st(pg)
    c2 = await canvas_url(pg)
    resumed_ok = (s5['t'] > s4['t'] + 0.25 and c2 != c1 and s5['score'] >= S1 and not s5['over'])
    chk(f'A[{tag}] 계속하기 → 팝업 닫힘·일시정지 해제·게임 정상 재개 (t {s4["t"]}→{s5["t"]}, 점수 {S1}→{s5["score"]}, 프레임 재개)',
        cont_ok and resumed_ok, {'cont': cont_ok, 'resumed': resumed_ok, 't4': s4['t'], 't5': s5['t'], 'score4': s4['score'], 'score5': s5['score']})

    # ── 다시 × → 중단하기
    n_arc_before = len(arc_rows(bodies))
    await pg.click('#arcade-close')
    await pg.wait_for_timeout(260)
    s6 = await st(pg)
    S2 = s6['score']          # 중단 확정 시점의 현재 점수
    chk(f'A[{tag}] × 재클릭 → 확인 팝업 다시 표시 (계속 진행 중 · 점수 {S2})', s6['quitConfirm'] and s6['quitShown'] and not s6['over'] and S2 >= S1,
        {k: s6.get(k) for k in ('quitConfirm', 'quitShown', 'over', 'score')})
    await pg.click('#arcade-quit-stop')
    await pg.wait_for_timeout(320)
    s7 = await st(pg)
    s7, ls = await wait_submit(pg, 4)
    over_ok = (s7['open'] and not s7['quitConfirm'] and not s7['quitShown'] and s7['over'] and s7['overShown']
               and s7['score'] == S2 and s7['overScore'] == 'SCORE %06d' % S2 and s7['overTitle'] == '🏆 NEW BEST!')
    chk(f'A[{tag}] 중단하기 → 즉시 게임오버 화면 · 현재 점수 반영("{s7["overScore"]}") · 새 최고점수',
        over_ok, {k: s7.get(k) for k in ('over', 'overShown', 'overTitle', 'overScore', 'overBest', 'quitConfirm')})

    # localStorage 개인 최고점수 (장소 분리)
    ls_all = await pg.evaluate("() => ({ a: localStorage.getItem('wc_arcade_best_v1'), c: localStorage.getItem('wc_cabin_arcade_best_v1') })")
    mine = ls_all['c'] if venue == 'cabin' else ls_all['a']
    other = ls_all['a'] if venue == 'cabin' else ls_all['c']
    ls_ok = (mine is not None and json.loads(mine) == {game: S2} and other is None and s7['bestSaved'] == S2 and s7['lsKey'] == ls_key)
    chk(f'A[{tag}] localStorage 최고점수 저장: {ls_key} = {{"{game}": {S2}}} · 다른 장소 키는 비어 있음',
        ls_ok, {'mine': mine, 'other': other, 'lsKey': s7['lsKey'], 'bestSaved': s7['bestSaved']})

    # Supabase 저장 payload 검증 (장소 분리 키 포함)
    rows = arc_rows(bodies)
    row = rows[-1] if rows else None
    sp = json.loads(row['species']) if row else {}
    post_ok = (row is not None and len(rows) == n_arc_before + 1 and ls and ls.get('ok') is True and ls.get('status') == 201
               and row['kind'] == 'arcade_score' and row['id'].startswith('arcade_' + exp_game + '_')
               and sp.get('game') == exp_game and sp.get('venue') == venue and sp.get('score') == S2
               and row.get('scarf') == S2 and row.get('nickname') == U_NICK and row.get('owner_id') == U_OWNER)
    chk(f'A[{tag}] 랭킹 저장 payload: kind=arcade_score · id arcade_{exp_game}_* · species.game={exp_game} · venue={venue} · score={S2} · nickname={U_NICK} · POST 201',
        post_ok, {'ls': ls and {k: ls.get(k) for k in ('ok', 'status', 'reason')}, 'row': row})

    # ── 게임오버 화면에서 × → 확인 없이 바로 닫힘
    await pg.click('#arcade-close')
    await pg.wait_for_timeout(220)
    s8 = await st(pg)
    chk(f'A[{tag}] 게임오버 화면에서 × → 확인 팝업 없이 바로 닫힘',
        (not s8['open']) and (not s8['quitConfirm']) and (not s8['quitShown']),
        {k: s8.get(k) for k in ('open', 'quitConfirm', 'quitShown', 'over')})
    return S2


# ════════════════════════════════════════════════════════════════════════════
async def run_escape_backdrop_ranking(pg, bodies):
    # C — ESC · 배경 클릭 · ESC 재입력(계속) · 팝업 바깥 탭(계속) · 랭킹 화면은 확인 없이 닫기
    await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
    await open_g(pg, 'pacman', 'cabin')
    await play_get_score(pg, 'pacman')
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(260)
    s1 = await st(pg)
    chk('C1 ESC(플레이 중) → 확인 팝업 표시 · 일시정지',
        s1['quitConfirm'] and s1['quitShown'] and s1['open'] and not s1['over'] and s1['score'] > 0 and s1['quitTitle'] == QT,
        {k: s1.get(k) for k in ('open', 'quitConfirm', 'quitShown', 'quitTitle', 'score')})
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(260)
    s2 = await st(pg)
    if s2['quitConfirm']:
        await pg.click('#arcade-quit-continue')
        await pg.wait_for_timeout(200)
        s2 = await st(pg)
    await pg.keyboard.press('ArrowRight')
    await pg.wait_for_timeout(600)
    s3 = await st(pg)
    chk('C2 확인 팝업에서 ESC → 계속하기(팝업 닫힘·일시정지 해제·재개)',
        (not s2['quitConfirm']) and (not s2['quitShown']) and s3['t'] > s2['t'] + 0.2 and not s3['over'] and s3['open'],
        {'s2': {k: s2.get(k) for k in ('quitConfirm', 't')}, 't3': s3['t']})

    # 모달 바깥(오버레이 배경) 클릭
    await pg.mouse.click(45, 400)
    await pg.wait_for_timeout(260)
    s4 = await st(pg)
    chk('C3 모달 바깥(오버레이 배경) 클릭 → 확인 팝업 표시 (바로 닫히지 않음)',
        s4['open'] and s4['quitConfirm'] and s4['quitShown'] and not s4['over'], {k: s4.get(k) for k in ('open', 'quitConfirm', 'quitShown')})
    # 확인 팝업 바깥 탭 = 계속하기
    await pg.mouse.click(45, 400)
    await pg.wait_for_timeout(260)
    s5 = await st(pg)
    chk('C4 확인 팝업 바깥 탭 → 계속하기(팝업 닫힘·게임 유지)',
        s5['open'] and not s5['quitConfirm'] and not s5['quitShown'] and not s5['over'], {k: s5.get(k) for k in ('open', 'quitConfirm', 'quitShown')})

    # 팝업 표시 중 게임 키(스페이스·방향키) 입력 차단
    await pg.click('#arcade-close')
    await pg.wait_for_timeout(260)
    s6 = await st(pg)
    c0 = await canvas_url(pg)
    await pg.keyboard.press('ArrowUp')
    await pg.keyboard.press('Space')
    await pg.wait_for_timeout(500)
    s7 = await st(pg)
    c1 = await canvas_url(pg)
    chk('C5 확인 팝업 중 방향키·스페이스 입력은 게임에 전달되지 않음 (점수·시계·프레임 동결)',
        s6['quitConfirm'] and s7['t'] == s6['t'] and s7['score'] == s6['score'] and c0 == c1, {'t': s7['t'], 'score': s7['score'], 'same': c0 == c1})
    await pg.click('#arcade-quit-continue')
    await pg.wait_for_timeout(200)

    # 랭킹 화면: ESC 는 랭킹만 닫기(기존 그대로), × 는 확인 없이 모달 닫기
    await pg.click('#arcade-rank-btn')
    await pg.wait_for_timeout(450)
    s8 = await st(pg)
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(260)
    s9 = await st(pg)
    chk('C6 랭킹 화면: ESC → 랭킹만 닫힘(기존 동작 유지) · 게임 모달 유지 · 확인 팝업 없음',
        s8['rankShown'] and not s9['rankShown'] and s9['open'] and not s9['quitConfirm'] and not s9['over'],
        {'rank8': s8['rankShown'], 'rank9': s9['rankShown'], 'open9': s9['open']})
    await pg.click('#arcade-rank-btn')
    await pg.wait_for_timeout(450)
    s10 = await st(pg)
    await pg.click('#arcade-close')
    await pg.wait_for_timeout(240)
    s11 = await st(pg)
    chk('C7 랭킹 화면에서 × → 확인 없이 기존처럼 바로 닫힘',
        s10['rankShown'] and (not s11['open']) and (not s11['quitConfirm']) and (not s11['quitShown']),
        {'rank10': s10['rankShown'], 'open11': s11['open'], 'quit11': s11['quitConfirm']})


async def run_test_nick_guard(pg, bodies):
    # B — 승이(테스트) 닉네임: 3종 모두 종료 확인 → 중단 → 게임오버는 되지만 저장 생략 (POST 0건)
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    for game in GAMES:
        await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
        s0 = await open_g(pg, game, 'cabin')
        s1 = await play_get_score(pg, game)
        n_arc = len(arc_rows(bodies))
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(250)
        s2 = await st(pg)
        S = s2['score']
        pop_ok = s2['quitConfirm'] and s2['quitShown'] and s2['quitSub'] == QSUB_SKIP and s2['skipDb'] is True and S > 0
        await pg.click('#arcade-quit-stop')
        await pg.wait_for_timeout(300)
        s3, ls = await wait_submit(pg, 3)
        ls_all = await pg.evaluate("() => JSON.parse(localStorage.getItem('wc_cabin_arcade_best_v1') || '{}')")
        ok = (s0['skipDb'] is True and s1['score'] > 0 and pop_ok and s3['over'] and s3['overShown'] and s3['score'] == S
              and s3['overScore'] == 'SCORE %06d' % S and ls and ls.get('skipped') is True and ls.get('reason') == 'test_or_stealth'
              and len(arc_rows(bodies)) == n_arc and ls_all == {game: S})
        chk(f'B[{LABEL[game]}] 승이(테스트) 가드: 확인 팝업 표시(저장 생략 안내) → 중단하기 → 게임오버·점수 반영·localStorage 갱신 · arcade_score POST 0건',
            ok, {'score': S, 'ls': ls, 'arc_posts': len(arc_rows(bodies)), 'lsBest': ls_all, 'sub': s2['quitSub']})
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(200)

    # 투명 모드(관리자 모드) — skipDb true · 저장 생략 안내 · POST 0건
    await pg.evaluate("() => window.__WT.stealthToggle(true)")
    await pg.wait_for_timeout(250)
    st_on = await st(pg)
    await pg.evaluate("() => { localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
    await open_g(pg, 'jump', 'cabin')
    await play_get_score(pg, 'jump')
    n_arc = len(arc_rows(bodies))
    await pg.click('#arcade-close')
    await pg.wait_for_timeout(250)
    s4 = await st(pg)
    S4 = s4['score']
    await pg.click('#arcade-quit-stop')
    await pg.wait_for_timeout(300)
    s5, ls5 = await wait_submit(pg, 3)
    chk('B[투명 모드] skipDb=true · 확인 팝업 보조문구가 저장 생략 안내 · 중단하기 → 게임오버 · lastSubmit skipped(test_or_stealth) · arcade_score POST 0건',
        st_on['skipDb'] is True and s4['quitConfirm'] and s4['quitSub'] == QSUB_SKIP and s5['over'] and s5['overScore'] == 'SCORE %06d' % S4
        and ls5 and ls5.get('skipped') is True and ls5.get('reason') == 'test_or_stealth' and len(arc_rows(bodies)) == n_arc,
        {'sub': s4['quitSub'], 'ls': ls5, 'arc': len(arc_rows(bodies)) - n_arc, 'score': S4})
    await pg.click('#arcade-close')
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.wait_for_timeout(200)


async def run_mobile_flow(pg, venue, game, i):
    tag = ('1층' if venue == 'cabin' else '2층') + ' ' + LABEL[game]
    await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
    await open_g(pg, game, venue)
    s1 = await play_get_score(pg, game)
    await pg.tap('#arcade-close')
    await pg.wait_for_timeout(280)
    s2 = await st(pg)
    S1 = s2['score']
    geo = await pg.evaluate("""() => { const c = document.querySelector('#arcade-quit .aq-card'); const r = c.getBoundingClientRect();
      const bs = ['#arcade-quit-continue', '#arcade-quit-stop'].map((s) => { const b = document.querySelector(s).getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height), x: Math.round(b.left), r: Math.round(b.right) }; });
      return { x: r.left, y: r.top, right: r.right, bottom: r.bottom, w: r.width, h: r.height, vw: innerWidth, vh: innerHeight, btns: bs,
        title: document.getElementById('arcade-quit-title').textContent, sub: document.getElementById('arcade-quit-sub').textContent }; }""")
    fit = (geo['x'] >= 0 and geo['y'] >= 0 and geo['right'] <= geo['vw'] + 0.5 and geo['bottom'] <= geo['vh'] + 0.5
           and all(b['h'] >= 40 and b['w'] >= 90 and b['x'] >= 0 and b['r'] <= geo['vw'] + 0.5 for b in geo['btns'])
           and geo['title'] == QT and geo['sub'] == QSUB)
    chk(f'M{i}[{tag}] 모바일(402×874) 탭으로 × → 확인 팝업 표시 · 카드가 뷰포트 안에 들어옴 · 버튼 높이≥40px · 문구 정확 (점수 {S1})',
        s2['quitConfirm'] and s2['quitShown'] and s1['score'] > 0 and fit, {'score': S1, 'geo': geo})
    if i == 1:
        await pg.screenshot(path=SH + 'shot_mobile_confirm.png')
    c0 = await canvas_url(pg)
    await pg.wait_for_timeout(600)
    s3 = await st(pg)
    c1 = await canvas_url(pg)
    chk(f'M{i}[{tag}] 모바일 일시정지 (0.6초 시계·점수·캔버스 동결)', s3['t'] == s2['t'] and c0 == c1 and s3['score'] == S1, {'t': s3['t'], 'same': c0 == c1})
    await pg.tap('#arcade-quit-continue')
    await pg.wait_for_timeout(260)
    s4 = await st(pg)
    if game == 'pacman':
        await pg.keyboard.press('ArrowRight')
    await pg.wait_for_timeout(700)
    s5 = await st(pg)
    chk(f'M{i}[{tag}] 모바일 계속하기 → 팝업 닫힘·게임 재개', (not s4['quitConfirm']) and (not s4['quitShown']) and s5['t'] > s4['t'] + 0.2 and s5['score'] >= S1 and not s5['over'] and s5['open'],
        {'t4': s4['t'], 't5': s5['t'], 'score5': s5['score']})
    await pg.tap('#arcade-close')
    await pg.wait_for_timeout(260)
    s6 = await st(pg)
    S2 = s6['score']
    await pg.tap('#arcade-quit-stop')
    await pg.wait_for_timeout(320)
    s7, ls = await wait_submit(pg, 3)
    chk(f'M{i}[{tag}] 모바일 중단하기 → 게임오버 화면 · 점수 반영("SCORE {S2:06d}") · 저장 ok',
        s6['quitConfirm'] and s7['over'] and s7['overShown'] and s7['score'] == S2 and s7['overScore'] == 'SCORE %06d' % S2 and ls and ls.get('ok') is True,
        {'overScore': s7.get('overScore'), 'ls': ls and {k: ls.get(k) for k in ('ok', 'status')}})
    await pg.tap('#arcade-close')
    await pg.wait_for_timeout(220)
    s8 = await st(pg)
    chk(f'M{i}[{tag}] 모바일 게임오버 화면에서 × → 확인 없이 닫힘', (not s8['open']) and (not s8['quitConfirm']) and (not s8['quitShown']),
        {'open': s8['open'], 'quit': s8['quitConfirm']})


# ════════════════════════════════════════════════════════════════════════════
async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)

    if MODE in ('desktop', 'all'):
        log('desktop page load...')
        ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=U_OWNER, nick=U_NICK)
        log('desktop loaded')
        st0 = await st(pg)
        chk('A0 비-테스트 사용자(' + U_NICK + ') 페이지 로드 · arcade.state 정상 · skipDb=false · 콘솔/pageerror 0',
            st0['skipDb'] is False and len(errs) == 0 and len(cerrs) == 0, {'errors': errs[:3], 'cerrs': cerrs[:3], 'skipDb': st0['skipDb']})

        shot_state = {'confirm': False, 'over': False}
        for venue in ['cabin', 'attic']:
            for game in GAMES:
                await run_desktop_flow(pg, bodies, venue, game, shot_state)
        log('A flows done')

        # 확인샷 2/2 — 1층 팩맨 중단 후 게임오버 화면 (1/2 확인 팝업 컷과 같은 카드 크기)
        await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
        await open_g(pg, 'pacman', 'cabin')
        await play_get_score(pg, 'pacman')
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(260)
        await pg.click('#arcade-quit-stop')
        await pg.wait_for_timeout(420)
        await wait_submit(pg, 3)
        clip = await card_clip(pg)
        await pg.screenshot(path=SH + 'shot_over.png', clip=clip)
        shot_state['over'] = True
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(200)

        await run_escape_backdrop_ranking(pg, bodies)
        log('C flows done')
        chk('A/C 데스크톱 세션 콘솔 에러 0 · pageerror 0', len(errs) == 0 and len(cerrs) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3]})
        await ctx.close()

    if MODE in ('guard', 'all'):
        log('guard page load...')
        ctx2, pg2, errs2, cerrs2, bad2, posts2, bodies2 = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER, nick='승이(테스트)')
        log('guard loaded')
        await run_test_nick_guard(pg2, bodies2)
        chk('B 승이(테스트) 세션: arcade_score POST 총 0건 · 콘솔 에러 0 · pageerror 0',
            len(arc_rows(bodies2)) == 0 and len(errs2) == 0 and len(cerrs2) == 0, {'arc_posts': len(arc_rows(bodies2)), 'errs': errs2[:3], 'cerrs': cerrs2[:3]})
        await ctx2.close()

    if MODE in ('mobile', 'all'):
        log('mobile page load...')
        ctx3, pg3, errs3, cerrs3, bad3, posts3, bodies3 = await open_page(br, vp={'width': 402, 'height': 874}, mobile=True, owner='o_am67_mobile', nick='모바일별')
        log('mobile loaded')
        await run_mobile_flow(pg3, 'cabin', 'pacman', 1)
        await run_mobile_flow(pg3, 'attic', 'jump', 2)
        await run_mobile_flow(pg3, 'cabin', 'galaga', 3)
        chk('M 모바일 세션: 콘솔 에러 0 · pageerror 0', len(errs3) == 0 and len(cerrs3) == 0, {'errs': errs3[:3], 'cerrs': cerrs3[:3]})
        await ctx3.close()

    await br.close()
    await p.stop()

    # ── 확인샷 2패널 합본
    if os.path.exists(SH + 'shot_confirm.png') and os.path.exists(SH + 'shot_over.png'):
        hcat([SH + 'shot_confirm.png', SH + 'shot_over.png'], DL + 'am67_arcade_quit_confirm.png', pad=14, bg=(22, 24, 34))
        log('SHOT composed', DL + 'am67_arcade_quit_confirm.png')

    npass = sum(1 for _, ok, _ in RES if ok)
    print('==== am67 QA [%s] %d/%d PASS ====' % (MODE, npass, len(RES)), flush=True)
    for name, ok, _ in RES:
        if not ok:
            print('FAILED:', name, flush=True)
    json.dump([{'name': n, 'ok': o, 'info': str(i)[:1200]} for n, o, i in RES], open(TMP + 'qa_am67_%s.json' % MODE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

asyncio.run(main())

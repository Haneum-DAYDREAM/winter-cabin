"""am75 QA — 1층/2층 오락기 종료·전환 확인 동일화 + 점수 0패딩 제거 + 광장 전광판↔콘서트장 독립
usage: python3 test/am75/qa_am75.py [cabin|attic|guard|mobile|indep|tap|static]
로컬 127.0.0.1 서버 · REST(Supabase) 전부 mock → 실 DB 저장 0건
"""
import sys, asyncio, json, os, time, re
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *
from PIL import Image

MODE = sys.argv[1] if len(sys.argv) > 1 else 'cabin'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
DL = '/workspace/downloads/'
RES = []
QT = '게임을 중단할까요?'
QSUB = '중단하면 현재 점수로 게임오버 처리되고 랭킹에 기록돼요.'
QSUB_SKIP = '중단하면 현재 점수로 게임오버 처리돼요. 테스트·투명 모드는 랭킹에 저장되지 않아요.'
LABEL = {'pacman': '팩맨', 'jump': '레트로 점프', 'galaga': '갤러그'}
GAMES = ['pacman', 'jump', 'galaga']
OWNER_TEST = 'omxdw1bhwqkcvsr26'
U_OWNER = 'o_am75_yunseul'
U_NICK = '윤슬'
T0 = time.time()


def log(*a):
    print('[%6.1fs]' % (time.time() - T0), *a, flush=True)


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:600] if info != '' else ''), flush=True)


def no_pad(s):
    """점수 문자열에 앞자리 0 패딩이 없는지 (0 자체는 허용 · 천 단위 콤마는 무시)"""
    t = re.sub(r'[^0-9]', '', str(s))
    return re.match(r'^(0|[1-9][0-9]*)$', t) is not None


async def st(pg):
    return await pg.evaluate("() => window.__WT.arcade.state()")


async def open_g(pg, game, venue):
    await pg.evaluate("([g,v]) => window.__WT.arcade.open(g, { venue: v })", [game, venue])
    await pg.wait_for_timeout(380)
    return await st(pg)


def arc_rows(bodies):
    out = []
    for b in bodies:
        try: j = json.loads(b)
        except Exception: continue
        if isinstance(j, dict) and j.get('kind') == 'arcade_score': out.append(j)
    return out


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


async def play_get_score(pg, game, timeout=9):
    """실제 입력으로 점수 > 0 을 만든다."""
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
            await pg.keyboard.press('Space'); await pg.wait_for_timeout(180)
        elif game == 'pacman':
            await pg.keyboard.press('ArrowLeft' if i % 2 else 'ArrowDown'); await pg.wait_for_timeout(180)
        else:
            key = 'ArrowLeft' if i % 4 < 2 else 'ArrowRight'
            await pg.keyboard.down(key); await pg.wait_for_timeout(230); await pg.keyboard.up(key)
    return last


# ════════════════════════════════════════════════════════════════════════════
def static_checks():
    mj = open(ROOT + '/main.js', encoding='utf-8').read()
    ij = open(ROOT + '/index.html', encoding='utf-8').read()
    wj = open(ROOT + '/world.js', encoding='utf-8').read()
    chk('static · 캐시버스터 am75 (index→main→world)', 'main.js?v=20261231am75' in ij and "world.js?v=20261231am75" in mj)
    i0 = mj.index('function arcadeFmt'); seg = mj[i0:i0 + 300]
    chk('static · arcadeFmt 에 padStart 제거 (천 단위 콤마 형식)', 'padStart' not in seg and "replace(/" in seg, seg[:160])
    chk('static · index.html 점수 자리표시 0 패딩 제거 (arcade-score/best/over-score)', '>000000<' not in ij and 'SCORE 000000' not in ij and 'id="arcade-score">0<' in ij and 'id="arcade-best">0<' in ij and 'id="arcade-over-score">SCORE 0<' in ij)
    chk('static · world.js 오락기 3D 화면 1UP 점수 padStart 제거', '1UP \' + Math.floor(score), 4, 10' in wj and 'padStart(5' not in wj and 'String(score).padStart' not in wj)
    chk('static · am75 종료 확인 팝업에 pendingSwitch(다른 게임 탭 클릭 확인) 로직', 'pendingSwitch = gameId' in mj and 'function arcadeSwitchGame' in mj)
    chk('static · 광장 전광판↔콘서트장 상호 음소거 제거 (tvSetSound·tvSelect·stageSoundTakeover·toggleConcertSoundTop)', 'world.concertScreen.setMuted(true);\n      paintConcertTvUI();' not in mj)
    chk('static · 전광판 음소거 규칙에 audiblyPreferStage 제거 (tvApplyMute)', 'const m = !!tv.muted || tvIsFar() || prioAudioOn() || songPreviewActive;' in mj and 'audiblyPreferStage' in mj)
    chk('static · 진행 중 탭 클릭 → 확인 팝업 (arcadeIsPlaying)', 'if (ARCADE.open && arcadeIsPlaying()) {\n    ARCADE.pendingSwitch = gameId;' in mj)
    chk('static · am72 자동재생 차단 소리 복구(③-b) 유지', 'tv.autoplayBlocked && tv.muted && !tv.soundByUser' in mj and 'tvSetSound(true); AUDIO_HEALTH.tvFixes++' in mj)


# ════════════════════════════════════════════════════════════════════════════
async def run_venue(pg, bodies, venue):
    def fmt(n):
        return '{:,}'.format(int(n))
    for game in GAMES:
        tag = ('1층' if venue == 'cabin' else '2층') + ' ' + LABEL[game]
        prefix = 'cabin_' if venue == 'cabin' else ''
        exp_game = prefix + game
        ls_key = 'wc_cabin_arcade_best_v1' if venue == 'cabin' else 'wc_arcade_best_v1'
        ls_name = '1층 오두막 오락기' if venue == 'cabin' else '2층 다락방 오락실'

        await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
        s0 = await open_g(pg, game, venue)
        chk(f'[{tag}] 열림 · playing · venue={venue} · rankKey={exp_game} · skipDb=false · 헤더 "{ls_name} · {LABEL[game]}"',
            s0['open'] and s0['playing'] and s0['venue'] == venue and s0['rankKey'] == exp_game and s0['skipDb'] is False and not s0['over']
            and s0['title'] == ('🕹️ ' + ls_name + ' · ' + LABEL[game]),
            {k: s0.get(k) for k in ('open', 'playing', 'venue', 'rankKey', 'title', 'skipDb')})

        s1 = await play_get_score(pg, game)
        chk(f'[{tag}] 실제 입력으로 점수 획득 (score={s1["score"]} > 0)', s1['score'] > 0 and not s1['over'], {'score': s1['score']})

        # 점수 0 패딩 제거 — HUD 에 콤마 표기 · 앞자리 0 없음
        await pg.evaluate("() => window.__WT.arcade.setScore(12450)")
        await pg.wait_for_timeout(120)
        s2 = await st(pg)
        hsc, hbe = s2['hud']['score'], s2['hud']['best']
        chk(f'[{tag}] 점수 표기 0 패딩 제거: HUD SCORE "{hsc}" · BEST "{hbe}" (콤마 · 앞자리 0 없음)',
            re.match(r'^[1-9][0-9]{0,2}(,[0-9]{3})+$', hsc) is not None and hsc == hbe and no_pad(hsc) and s2['score'] >= 12450,
            {'hud': s2['hud'], 'score': s2['score']})

        # ── × → 확인 팝업 + 일시정지
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(280)
        s3 = await st(pg)
        S = s3['score']
        pop_ok = (s3['open'] and s3['quitConfirm'] and s3['quitShown'] and not s3['over'] and not s3['rankingOpen']
                  and s3['quitTitle'] == QT and s3['quitSub'] == QSUB and s3['quitBtns'] == ['계속하기', '중단하기']
                  and s3['pendingSwitch'] is None and S >= 12450)
        chk(f'[{tag}] × → 확인 팝업 "{QT}" · 버튼 [계속하기, 중단하기] · 일시정지(quitConfirm) · pendingSwitch 없음 (점수 {S})',
            pop_ok, {k: s3.get(k) for k in ('open', 'quitConfirm', 'quitShown', 'over', 'quitTitle', 'quitSub', 'quitBtns', 'pendingSwitch', 'score')})

        c0 = await canvas_url(pg); t0 = (await st(pg))['t']
        tick_during = await pg.evaluate("() => window.__WT.arcade.tick(0.02, 30)")
        await pg.wait_for_timeout(500)
        s4 = await st(pg); c1 = await canvas_url(pg)
        chk(f'[{tag}] 팝업 중 완전 일시정지: tick()=0 (t {t0}→{s4["t"]}) · 점수 {S} 유지 · 캔버스 프레임 동결',
            tick_during == 0 and s4['t'] == t0 and s4['score'] == S and c0 == c1 and s4['quitConfirm'],
            {'tick': tick_during, 't0': t0, 't4': s4['t'], 'canvasSame': c0 == c1})

        await pg.click('#arcade-quit-continue')
        await pg.wait_for_timeout(250)
        s5 = await st(pg)
        cont_ok = (s5['open'] and not s5['quitConfirm'] and not s5['quitShown'] and not s5['over'] and s5['playing']
                   and s5['pendingSwitch'] is None and s5['game'] == game and s5['score'] >= S)
        t_after = await pg.evaluate("() => window.__WT.arcade.tick(0.02, 10)")
        s6 = await st(pg)
        chk(f'[{tag}] 계속하기 → 팝업 닫힘·일시정지 해제·같은 게임 재개 (tick 후 t {round(t_after, 2)} > t5 {s5["t"]}, 점수 {S}→{s6["score"]})',
            cont_ok and t_after > s5['t'], {'cont': cont_ok, 'tick_after': round(t_after, 3), 't5': s5['t'], 'game': s6['game'], 'score': s6['score']})

        # ── ESC → 팝업, ESC → 계속하기
        await pg.keyboard.press('Escape')
        await pg.wait_for_timeout(260)
        s7 = await st(pg)
        await pg.keyboard.press('Escape')
        await pg.wait_for_timeout(260)
        s8 = await st(pg)
        chk(f'[{tag}] ESC(플레이 중) → 확인 팝업 · ESC 재입력 = 계속하기 (팝업 닫힘·게임 유지)',
            s7['quitConfirm'] and s7['quitShown'] and s7['quitTitle'] == QT
            and (not s8['quitConfirm']) and (not s8['quitShown']) and s8['open'] and not s8['over'] and s8['game'] == game and s8['pendingSwitch'] is None,
            {'s7': {k: s7.get(k) for k in ('quitConfirm', 'quitShown')}, 's8': {k: s8.get(k) for k in ('quitConfirm', 'quitShown', 'open', 'game')}})

        # ── 모달 바깥(배경) 클릭 → 팝업, 바깥 다시 클릭 = 계속하기
        await pg.mouse.click(40, 400)
        await pg.wait_for_timeout(260)
        s9 = await st(pg)
        await pg.mouse.click(40, 400)
        await pg.wait_for_timeout(260)
        s10 = await st(pg)
        chk(f'[{tag}] 바깥 탭 → 확인 팝업 · 팝업 바깥 탭 = 계속하기',
            s9['quitConfirm'] and s9['quitShown'] and s9['open'] and not s9['over']
            and (not s10['quitConfirm']) and (not s10['quitShown']) and s10['open'] and not s10['over'] and s10['game'] == game,
            {'s9': {k: s9.get(k) for k in ('quitConfirm', 'quitShown', 'open')}, 's10': {k: s10.get(k) for k in ('quitConfirm', 'quitShown', 'open', 'game')}})

        # ── 다른 게임 탭 클릭(진행 중) → 확인 팝업 → 계속하기 = 전환 안 함
        other = [g for g in GAMES if g != game][0]
        await pg.click(f'#arcade-tabs .arc-tab[data-game="{other}"]')
        await pg.wait_for_timeout(300)
        s11 = await st(pg)
        S2 = s11['score']
        tab_pop_ok = (s11['open'] and s11['quitConfirm'] and s11['quitShown'] and not s11['over']
                      and s11['quitTitle'] == QT and s11['quitSub'] == QSUB and s11['quitBtns'] == ['계속하기', '중단하기']
                      and s11['pendingSwitch'] == other and s11['game'] == game and S2 >= S and s11['tab'] == game)
        chk(f'[{tag}] 진행 중 다른 게임 탭({LABEL[other]}) 클릭 → 같은 종료 확인 팝업 · 일시정지 · pendingSwitch={other} · 아직 현재 게임/탭 유지 (점수 {S2})',
            tab_pop_ok, {k: s11.get(k) for k in ('quitConfirm', 'quitShown', 'quitTitle', 'quitSub', 'quitBtns', 'pendingSwitch', 'game', 'score', 'tab')})
        tick_tab = await pg.evaluate("() => window.__WT.arcade.tick(0.02, 20)")
        await pg.click('#arcade-quit-continue')
        await pg.wait_for_timeout(280)
        s12 = await st(pg)
        chk(f'[{tag}] 탭 전환 확인에서 계속하기 → 전환 취소 · 현재 게임 그대로 재개 (tick={tick_tab} 0)',
            tick_tab == 0 and s12['open'] and (not s12['quitConfirm']) and s12['pendingSwitch'] is None and s12['game'] == game and s12['playing'] and not s12['over'],
            {k: s12.get(k) for k in ('open', 'quitConfirm', 'pendingSwitch', 'game', 'playing', 'over', 'tab')})

        # ── 다시 탭 클릭 → 중단하기 → 현재 게임 즉시 게임오버 + 저장
        n_before = len(arc_rows(bodies))
        await pg.click(f'#arcade-tabs .arc-tab[data-game="{other}"]')
        await pg.wait_for_timeout(280)
        S3 = (await st(pg))['score']
        await pg.click('#arcade-quit-stop')
        await pg.wait_for_timeout(350)
        s13, ls_sub = await wait_submit(pg, 4)
        over_ok = (s13['open'] and not s13['quitConfirm'] and not s13['quitShown'] and s13['over'] and s13['overShown']
                   and s13['game'] == game and s13['score'] == S3 and s13['overScore'] == 'SCORE ' + fmt(S3) and s13['overTitle'] == '🏆 NEW BEST!'
                   and s13['pendingSwitch'] is None and no_pad(s13['overScore']))
        chk(f'[{tag}] 탭 전환 확인에서 중단하기 → 현재 게임 즉시 게임오버 화면 "{s13["overScore"]}" (0 패딩 없음 · 콤마) · "{s13["overBest"]}" · 탭은 아직 현재 게임',
            over_ok and s13['overBest'] == ('최고점수 0 → ' + fmt(S3) + ' 갱신! 🎉') and s13['tab'] == game,
            {k: s13.get(k) for k in ('over', 'overShown', 'overTitle', 'overScore', 'overBest', 'quitConfirm', 'game', 'tab', 'pendingSwitch')})

        ls_all = await pg.evaluate("() => ({ a: localStorage.getItem('wc_arcade_best_v1'), c: localStorage.getItem('wc_cabin_arcade_best_v1') })")
        mine = ls_all['c'] if venue == 'cabin' else ls_all['a']
        otherv = ls_all['a'] if venue == 'cabin' else ls_all['c']
        chk(f'[{tag}] localStorage 최고점수: {ls_key} = {{"{game}": {S3}}} · 다른 장소 키는 비어 있음 · bestSaved={s13["bestSaved"]}',
            mine is not None and json.loads(mine) == {game: S3} and otherv is None and s13['bestSaved'] == S3 and s13['lsKey'] == ls_key,
            {'mine': mine, 'other': otherv, 'bestSaved': s13['bestSaved'], 'lsKey': s13['lsKey']})

        rows = arc_rows(bodies)
        row = rows[-1] if rows else None
        sp = json.loads(row['species']) if row else {}
        post_ok = (row is not None and len(rows) == n_before + 1 and ls_sub and ls_sub.get('ok') is True and ls_sub.get('status') == 201
                   and row['kind'] == 'arcade_score' and row['id'].startswith('arcade_' + exp_game + '_')
                   and sp.get('game') == exp_game and sp.get('venue') == venue and sp.get('score') == S3
                   and row.get('scarf') == S3 and row.get('nickname') == U_NICK and row.get('owner_id') == U_OWNER)
        chk(f'[{tag}] 랭킹 저장 payload: kind=arcade_score · id arcade_{exp_game}_* · species.game={exp_game} · venue={venue} · score={S3} · nickname={U_NICK} · POST 201',
            post_ok, {'ls': ls_sub and {k: ls_sub.get(k) for k in ('ok', 'status', 'reason')}, 'row': row and {k: row.get(k) for k in ('id', 'species', 'scarf', 'nickname')}})

        # ── 게임오버 화면에서 다른 게임 탭 클릭 → 확인 없이 바로 전환 (같은 장소 유지)
        await pg.click(f'#arcade-tabs .arc-tab[data-game="{other}"]')
        await pg.wait_for_timeout(420)
        s14 = await st(pg)
        chk(f'[{tag}] 게임오버 화면에서 다른 게임 탭({LABEL[other]}) → 확인 팝업 없이 바로 전환 · 같은 장소({venue}) 유지 · rankKey={prefix + other}',
            s14['open'] and s14['game'] == other and s14['venue'] == venue and s14['rankKey'] == prefix + other and s14['playing']
            and (not s14['quitConfirm']) and (not s14['over']) and s14['pendingSwitch'] is None
            and s14['title'].endswith('· ' + LABEL[other]) and s14['tab'] == other,
            {k: s14.get(k) for k in ('open', 'game', 'venue', 'rankKey', 'quitConfirm', 'over', 'playing', 'pendingSwitch', 'tab', 'title')})

        # ── 전환된 게임: setScore(500) → × → 중단하기 → 게임오버 → 게임오버에서 ESC → 확인 없이 닫힘
        await pg.evaluate("() => window.__WT.arcade.setScore(500)")
        await pg.wait_for_timeout(120)
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(260)
        s15 = await st(pg)
        S4 = s15['score']
        await pg.click('#arcade-quit-stop')
        await pg.wait_for_timeout(400)
        s16, _ = await wait_submit(pg, 4)
        await pg.keyboard.press('Escape')
        await pg.wait_for_timeout(260)
        s17 = await st(pg)
        chk(f'[{tag}] 전환된 게임({LABEL[other]}) 점수 {S4} → × → 중단하기 → 게임오버 "{s16["overScore"]}" · 게임오버에서 ESC → 확인 없이 닫힘',
            s15['quitConfirm'] and s15['pendingSwitch'] is None and S4 >= 500 and s16['over'] and s16['overShown'] and s16['overScore'] == 'SCORE ' + fmt(S4) and no_pad(s16['overScore'])
            and (not s17['open']) and (not s17['quitConfirm']) and (not s17['quitShown']),
            {'s15': {k: s15.get(k) for k in ('quitConfirm', 'pendingSwitch', 'score')}, 'overScore': s16.get('overScore'), 's17': {k: s17.get(k) for k in ('open', 'quitConfirm', 'quitShown')}})

        last_saved = S4
        await pg.evaluate("() => window.__WT.arcade.close()")
        await pg.wait_for_timeout(120)

    # ── 랭킹 보드 점수 표기 (0 패딩 제거 · 장소 분리 유지)
    await pg.evaluate("() => window.__WT.arcade.open('galaga', { venue: '%s' })" % venue)
    await pg.wait_for_timeout(300)
    await pg.evaluate("([v]) => window.__WT.arcade.rank('galaga', { force: true, venue: v })", [venue])
    for _ in range(30):
        sR = await st(pg)
        if sR['rankShown'] and sR['rankRows'] > 0: break
        await pg.wait_for_timeout(200)
    rrows = await pg.evaluate("() => Array.from(document.querySelectorAll('#arcade-rk-list .arc-rk-row')).map(r => ({ nick: (r.querySelector('.arc-rk-nick')||{}).textContent||'', score: (r.querySelector('.arc-rk-score')||{}).textContent||'' }))")
    want_title = ('🏆 1층 오두막 오락기 · 갤러그 TOP 10' if venue == 'cabin' else '🏆 2층 다락방 오락실 · 갤러그 TOP 10')
    me_exp = '내 최고점수 ' + fmt(max(last_saved, 0))
    chk(f'[{"1층" if venue == "cabin" else "2층"} 갤러그] 랭킹 보드: 제목 "{sR["rankTitle"]}" · 점수 0 패딩 없음 (콤마 표기) · 내 최고점수 "{sR["rankMe"]}" · 1·2층 랭킹 분리 유지',
        sR['rankTitle'] == want_title and len(rrows) > 0 and all(no_pad(r['score']) and re.match(r'^[0-9]{1,3}(,[0-9]{3})*$', r['score']) for r in rrows)
        and (('48,200' in [r['score'] for r in rrows]) if venue == 'attic' else ('12,500' in [r['score'] for r in rrows]))
        and sR['rankMe'].startswith('내 최고점수 ') and re.match(r'^내 최고점수 [0-9]{1,3}(,[0-9]{3})*$', sR['rankMe']) is not None
        and int(sR['rankMe'].split(' ')[-1].replace(',', '')) >= 12450
        and (('한음이바라기' in [r['nick'] for r in rrows]) if venue == 'attic' else ('오두막갤러그왕' in [r['nick'] for r in rrows]))
        and (('오두막갤러그왕' not in [r['nick'] for r in rrows]) if venue == 'attic' else ('한음이바라기' not in [r['nick'] for r in rrows])),
        {'title': sR['rankTitle'], 'rows': rrows[:4], 'me': sR['rankMe']})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(150)


# ════════════════════════════════════════════════════════════════════════════
async def run_cabin_attic():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=U_OWNER, nick=U_NICK)
    st0 = await st(pg)
    chk('비-테스트 사용자(윤슬) 로드 · skipDb=false · 콘솔/pageerror 0', st0['skipDb'] is False and len(errs) == 0 and len(cerrs) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2]})
    venue = 'cabin' if MODE == 'cabin' else 'attic'
    await run_venue(pg, bodies, venue)
    chk(f'{MODE} 세션 콘솔 에러 0 · pageerror 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    finish()


# ════════════════════════════════════════════════════════════════════════════
async def run_guard():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER_TEST, nick='승이(테스트)')
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    fmt = lambda n: '{:,}'.format(int(n))
    for venue in ['cabin', 'attic']:
        for game in GAMES:
            tag = ('1층' if venue == 'cabin' else '2층') + ' ' + LABEL[game]
            await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
            s0 = await open_g(pg, game, venue)
            await pg.evaluate("() => window.__WT.arcade.setScore(3210)")
            await pg.wait_for_timeout(120)
            n_arc = len(arc_rows(bodies))
            await pg.click('#arcade-close')
            await pg.wait_for_timeout(260)
            s1 = await st(pg)
            S = s1['score']
            hud_ok = re.match(r'^[1-9][0-9]{0,2}(,[0-9]{3})+$', s1['hud']['score']) is not None and no_pad(s1['hud']['score'])
            pop_ok = s1['quitConfirm'] and s1['quitSub'] == QSUB_SKIP and s1['skipDb'] is True and s0['skipDb'] is True and hud_ok and S >= 3210
            # 탭 전환 확인도 같은 저장 생략 안내
            await pg.click('#arcade-quit-continue'); await pg.wait_for_timeout(230)
            other = [g for g in GAMES if g != game][0]
            await pg.click(f'#arcade-tabs .arc-tab[data-game="{other}"]'); await pg.wait_for_timeout(260)
            s1b = await st(pg)
            S = s1b['score']
            await pg.click('#arcade-quit-stop')
            await pg.wait_for_timeout(320)
            s2, ls = await wait_submit(pg, 3)
            ls_all = await pg.evaluate("() => JSON.parse((localStorage.getItem('wc_cabin_arcade_best_v1') || localStorage.getItem('wc_arcade_best_v1') || '{}'))")
            ok = (pop_ok and s1b['quitConfirm'] and s1b['quitSub'] == QSUB_SKIP and s1b['pendingSwitch'] == other
                  and s2['over'] and s2['overShown'] and s2['overScore'] == 'SCORE ' + fmt(S) and s2['overTitle'] == '🏆 NEW BEST!'
                  and ls and ls.get('skipped') is True and ls.get('reason') == 'test_or_stealth'
                  and len(arc_rows(bodies)) == n_arc and ls_all == {game: S}
                  and s2['bestSaved'] == S)
            chk(f'B[{tag}] 승이(테스트) 가드: × 팝업·탭 전환 팝업 모두 저장 생략 안내 → 중단하기 → 게임오버 "SCORE {fmt(S)}"·localStorage 갱신 · lastSubmit skipped(test_or_stealth) · arcade_score POST 0건',
                ok, {'sub': s1['quitSub'], 'subTab': s1b.get('quitSub'), 'ls': ls, 'lsBest': ls_all, 'posts': len(arc_rows(bodies)) - n_arc, 'overScore': s2.get('overScore'), 'hud': s1.get('hud')})
            await pg.evaluate("() => window.__WT.arcade.close()")
            await pg.wait_for_timeout(120)
    chk('B 승이(테스트) 세션: arcade_score POST 총 0건 · 콘솔 에러 0 · pageerror 0', len(arc_rows(bodies)) == 0 and len(errs) == 0 and len(cerrs) == 0, {'arc_posts': len(arc_rows(bodies)), 'errs': errs[:2], 'cerrs': cerrs[:2]})
    await ctx.close(); await br.close(); await p.stop()
    finish()


# ════════════════════════════════════════════════════════════════════════════
async def run_mobile():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner='o_am75_mobile', nick='모바일별')
    fmt = lambda n: '{:,}'.format(int(n))
    i = 0
    for venue in ['cabin', 'attic']:
        for game in GAMES:
            i += 1
            tag = ('1층' if venue == 'cabin' else '2층') + ' ' + LABEL[game]
            other = [g for g in GAMES if g != game][0]
            await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
            await open_g(pg, game, venue)
            await pg.evaluate("() => window.__WT.arcade.setScore(12450)")
            await pg.wait_for_timeout(150)
            await pg.tap('#arcade-close')
            await pg.wait_for_timeout(300)
            s1 = await st(pg)
            geo = await pg.evaluate("""() => { const c = document.querySelector('#arcade-quit .aq-card'); const r = c.getBoundingClientRect();
              const bs = ['#arcade-quit-continue', '#arcade-quit-stop'].map((s) => { const b = document.querySelector(s).getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height), x: Math.round(b.left), r: Math.round(b.right) }; });
              return { x: r.left, y: r.top, right: r.right, bottom: r.bottom, w: r.width, h: r.height, vw: innerWidth, vh: innerHeight, btns: bs,
                title: document.getElementById('arcade-quit-title').textContent, sub: document.getElementById('arcade-quit-sub').textContent, hud: document.getElementById('arcade-score').textContent }; }""")
            fit = (geo['x'] >= 0 and geo['y'] >= 0 and geo['right'] <= geo['vw'] + 0.5 and geo['bottom'] <= geo['vh'] + 0.5
                   and all(b['h'] >= 40 and b['w'] >= 90 and b['x'] >= 0 and b['r'] <= geo['vw'] + 0.5 for b in geo['btns'])
                   and geo['title'] == QT and geo['sub'] == QSUB
                   and re.match(r'^[1-9][0-9]{0,2}(,[0-9]{3})+$', geo['hud']) is not None and no_pad(geo['hud']))
            chk(f'M{i}[{tag}] 모바일 390×844 탭 × → 확인 팝업 표시 · 카드/버튼 뷰포트 안(높이≥40) · 문구 정확 · HUD "{geo["hud"]}" (0 패딩 없음)',
                s1['quitConfirm'] and s1['quitShown'] and fit, {'geo': geo})
            await pg.tap('#arcade-quit-continue')
            await pg.wait_for_timeout(250)
            s2 = await st(pg)
            await pg.tap(f'#arcade-tabs .arc-tab[data-game="{other}"]')
            await pg.wait_for_timeout(280)
            s3 = await st(pg)
            await pg.tap('#arcade-quit-continue')
            await pg.wait_for_timeout(230)
            s3b = await st(pg)
            chk(f'M{i}[{tag}] 계속하기 → 재개 · 다른 게임 탭({LABEL[other]}) → 확인 팝업(pendingSwitch) · 계속하기 → 현재 게임 유지',
                (not s2['quitConfirm']) and s2['playing'] and s2['game'] == game
                and s3['quitConfirm'] and s3['pendingSwitch'] == other and s3['game'] == game
                and (not s3b['quitConfirm']) and s3b['game'] == game and s3b['playing'],
                {'s2': {k: s2.get(k) for k in ('quitConfirm', 'playing', 'game')}, 's3': {k: s3.get(k) for k in ('quitConfirm', 'pendingSwitch', 'game')}, 's3b': {k: s3b.get(k) for k in ('quitConfirm', 'game', 'playing')}})
            await pg.tap(f'#arcade-tabs .arc-tab[data-game="{other}"]')
            await pg.wait_for_timeout(260)
            S = (await st(pg))['score']
            await pg.tap('#arcade-quit-stop')
            await pg.wait_for_timeout(320)
            s4, ls = await wait_submit(pg, 3)
            chk(f'M{i}[{tag}] 탭 전환 확인 → 중단하기 → 게임오버 "SCORE {fmt(S)}" · 저장 ok(201) · 탭은 현재 게임',
                s4['over'] and s4['overShown'] and s4['overScore'] == 'SCORE ' + fmt(S) and no_pad(s4['overScore']) and ls and ls.get('ok') is True and s4['game'] == game,
                {'overScore': s4.get('overScore'), 'ls': ls and {k: ls.get(k) for k in ('ok', 'status')}, 'game': s4.get('game')})
            await pg.tap(f'#arcade-tabs .arc-tab[data-game="{other}"]')
            await pg.wait_for_timeout(380)
            s5 = await st(pg)
            await pg.tap('#arcade-close')
            await pg.wait_for_timeout(260)
            s6 = await st(pg)
            await pg.tap('#arcade-quit-stop')
            await pg.wait_for_timeout(320)
            await wait_submit(pg, 3)
            await pg.tap('#arcade-close')
            await pg.wait_for_timeout(240)
            s7 = await st(pg)
            chk(f'M{i}[{tag}] 게임오버에서 탭({LABEL[other]}) → 확인 없이 전환(장소 {venue}) · ×→중단하기→× → 확인 없이 닫힘',
                s5['game'] == other and s5['venue'] == venue and s5['playing'] and (not s5['quitConfirm'])
                and s6['quitConfirm'] and (not s7['open']) and (not s7['quitConfirm']) and (not s7['quitShown']),
                {'s5': {k: s5.get(k) for k in ('game', 'venue', 'playing', 'quitConfirm')}, 's6': s6.get('quitConfirm'), 's7': {k: s7.get(k) for k in ('open', 'quitConfirm', 'quitShown')}})
            await pg.evaluate("() => window.__WT.arcade.close()")
            await pg.wait_for_timeout(100)
    chk('M 모바일 세션: 콘솔 에러 0 · pageerror 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2]})
    await ctx.close(); await br.close(); await p.stop()
    finish()


# ════════════════════════════════════════════════════════════════════════════
ST_J = """() => { const W = window.__WT; const s = W.tvState(); const scr = W.world.concertScreen; const v = scr && scr.video; const o = W.outdoorAudioState(); const g = W.audioGuardState();
  return { tvIdx: s.idx, tvStartedAt: s.startedAt, tvMuted: s.muted, tvSoundByUser: s.soundByUser, tvBlocked: s.autoplayBlocked, tvAudibleEls: s.audibleEls, tvPaused: s.paused, tvManual: s.manual,
    concIdx: scr ? scr.plIdx : null, concStartedAt: scr ? scr.startedAt : null, concMuted: scr ? !!scr.muted : null, concVmuted: v ? !!v.muted : null, concPaused: v ? !!v.paused : null,
    concSoundByUser: o.concSoundByUser, stageSounding: o.stageScreenSounding, tvAudibleNow: o.tvAudibleNow, winner: g.winner, audible: g.audible,
    bgm: o.bgm, tvBgmPaused: o.tvBgmPaused, boardNear: o.boardNear, boardDist: o.boardDist, inHall: o.inHall, inCabin: o.inCabin }; }"""


async def snap(pg):
    return await pg.evaluate(ST_J)


async def run_indep():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_indep', nick='윤슬')
    await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const ny = tb.group.rotation.y;
        const nx = Math.sin(ny), nz = Math.cos(ny); const p = tb.pos; let dir = 1;
        if (Math.hypot(p.x + nx * 4.2, p.z + nz * 4.2) > Math.hypot(p.x - nx * 4.2, p.z - nz * 4.2)) dir = -1;
        W.player.pos.x = p.x + nx * dir * 4.2; W.player.pos.z = p.z + nz * dir * 4.2;
        W.view.yaw = Math.atan2(-(p.x - W.player.pos.x), -(p.z - W.player.pos.z)); W.view.pitch = 0.0; W.view.dist = 9.0; }""")
    await pg.wait_for_timeout(1800)
    for _ in range(24):
        a = await snap(pg)
        if a['tvIdx'] is not None and a['concIdx'] is not None:
            break
        await pg.wait_for_timeout(500)
    chk('I0 기본 상태(야외): 콘서트장 무대 LED 소리 ON(concMuted=false) · 광장 전광판 기본 무음(tvMuted=true) · 가드 winner=stage · 둘 다 재생 중',
        a['concMuted'] is False and a['tvMuted'] is True and a['tvAudibleEls'] == 0 and a['winner'] == 'stage' and a['concPaused'] is False,
        {k: a.get(k) for k in ('tvIdx', 'tvMuted', 'concIdx', 'concMuted', 'concPaused', 'winner', 'audible')})

    # 1) 광장 전광판 소리 켜기 → 콘서트장 소리 상태 그대로 + 둘 다 동시에 소리
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(1500)
    b = await snap(pg)
    chk('I1 광장 전광판 소리 ON(전광판 근처) → tvMuted=false·전광판 소리 1 · 콘서트장 concMuted=false 그대로 · 가드 동시 허용(audible: stage + tv) · 광장 BGM 양보 유지',
        b['tvMuted'] is False and b['tvAudibleEls'] == 1 and b['concMuted'] is a['concMuted'] and b['concIdx'] == a['concIdx']
        and any(x.startswith('tv:') for x in b['audible']) and 'stage' in b['audible'] and b['tvAudibleNow'] is True and b['bgm']['paused'] is True,
        {k: b.get(k) for k in ('tvMuted', 'tvAudibleEls', 'concMuted', 'concIdx', 'winner', 'audible', 'tvAudibleNow', 'tvBgmPaused')})

    # 2) 광장 전광판 채널 전환 → 콘서트장 채널·재생 시점·소리 상태 불변
    await pg.evaluate("() => { const W = window.__WT; W.tvSelect((W.tvState().idx + 1) % W.tvState().channels.length); }")
    await pg.wait_for_timeout(1400)
    c = await snap(pg)
    chk('I2 광장 전광판 채널 전환 → tvIdx 변경 · 콘서트장 concIdx/concStartedAt/concMuted 불변 (콘서트장 무대 LED 영향 0)',
        c['tvIdx'] != b['tvIdx'] and c['concIdx'] == b['concIdx'] and c['concStartedAt'] == b['concStartedAt'] and c['concMuted'] is False,
        {'tvIdx': [b['tvIdx'], c['tvIdx']], 'concIdx': [b['concIdx'], c['concIdx']], 'concStarted': [b['concStartedAt'], c['concStartedAt']], 'concMuted': c['concMuted']})
    if c['tvBlocked'] or c['tvMuted']:
        await pg.mouse.click(640, 40)   # 자동재생 차단 폴백이면 다음 제스처로 복구(am72)
        await pg.wait_for_timeout(900)
        c = await snap(pg)
    chk('I2b 채널 전환 뒤 광장 전광판 소리 복구(제스처) → tvMuted=false·audible 에 tv 포함 · 콘서트장 여전히 무변화',
        c['tvMuted'] is False and any(x.startswith('tv:') for x in c['audible']) and c['concIdx'] == b['concIdx'] and c['concMuted'] is False and c['concStartedAt'] == b['concStartedAt'],
        {k: c.get(k) for k in ('tvIdx', 'tvMuted', 'tvBlocked', 'audible', 'concIdx', 'concStartedAt', 'concMuted')})

    # 3) 콘서트장 채널 전환(목록 행 클릭) → 광장 전광판 채널·시점·소리 상태 불변
    await pg.evaluate("() => document.getElementById('concert-tv-btn').click()")
    await pg.wait_for_timeout(400)
    rows = await pg.evaluate("() => document.querySelectorAll('#ctv-list .tk-row').length")
    # 현재 채널이 아닌 행(인덱스 (concIdx+1)%rows) 클릭
    tgt = (c['concIdx'] + 1) % rows if c['concIdx'] is not None else 0
    await pg.evaluate("(i) => document.querySelectorAll('#ctv-list .tk-row')[i].click()", tgt)
    await pg.wait_for_timeout(900)
    d = await snap(pg)
    await pg.evaluate("() => document.getElementById('ctv-close').click()")
    await pg.wait_for_timeout(200)
    chk('I3 콘서트장 무대 LED 채널 전환(목록 클릭) → concIdx 변경 · 광장 전광판 tvIdx/tvStartedAt/tvMuted 불변 · 전광판 소리 유지',
        rows > 1 and d['concIdx'] != c['concIdx'] and d['concIdx'] == tgt and d['tvIdx'] == c['tvIdx'] and d['tvStartedAt'] == c['tvStartedAt'] and d['tvMuted'] is False and d['concMuted'] is False,
        {'rows': rows, 'tgt': tgt, 'concIdx': [c['concIdx'], d['concIdx']], 'tvIdx': [c['tvIdx'], d['tvIdx']], 'tvMuted': d['tvMuted'], 'tvStarted': [c['tvStartedAt'], d['tvStartedAt']]})

    # 4) 상단 🔊 버튼(콘서트장 소리 OFF/ON) → 광장 전광판 소리 상태 불변
    title = await pg.evaluate("() => document.getElementById('btn-sound').title")
    await pg.evaluate("() => document.getElementById('btn-sound').click()")
    await pg.wait_for_timeout(1300)
    e = await snap(pg)
    chk(f'I4 상단 🔊({title}) 끄기 → 콘서트장 concMuted=true·concSoundByUser=true · 광장 전광판 tvMuted=false·tvSoundByUser=false·소리 유지(audible tv)',
        e['concMuted'] is True and e['concSoundByUser'] is True and e['tvMuted'] is False and e['tvSoundByUser'] is False
        and any(x.startswith('tv:') for x in e['audible']) and 'stage' not in e['audible'],
        {k: e.get(k) for k in ('concMuted', 'concSoundByUser', 'tvMuted', 'tvSoundByUser', 'audible', 'winner')})
    await pg.evaluate("() => document.getElementById('btn-sound').click()")
    await pg.wait_for_timeout(1300)
    f = await snap(pg)
    chk('I5 상단 🔊 다시 켜기 → 콘서트장 concMuted=false 복귀 · 광장 전광판 tvMuted=false 그대로(둘 다 소리)',
        f['concMuted'] is False and f['concSoundByUser'] is False and f['tvMuted'] is False and 'stage' in f['audible'] and any(x.startswith('tv:') for x in f['audible']),
        {k: f.get(k) for k in ('concMuted', 'concSoundByUser', 'tvMuted', 'audible', 'winner')})

    # 5) 콘서트장 채널 창 소리 버튼(ctv-sound) OFF → ON(stageSoundTakeover) → 광장 전광판 tvMuted 불변
    await pg.evaluate("() => document.getElementById('concert-tv-btn').click()")
    await pg.wait_for_timeout(350)
    await pg.evaluate("() => document.getElementById('ctv-sound').click()")
    await pg.wait_for_timeout(600)
    g1 = await snap(pg)
    await pg.evaluate("() => document.getElementById('ctv-sound').click()")
    await pg.wait_for_timeout(900)
    g2 = await snap(pg)
    await pg.evaluate("() => document.getElementById('ctv-close').click()")
    await pg.wait_for_timeout(200)
    chk('I6 콘서트장 채널 창 소리 OFF→ON(stageSoundTakeover) → 콘서트장만 토글 · 광장 전광판 tvMuted=false·tvSoundByUser=false 유지 · 전광판 계속 소리',
        g1['concMuted'] is True and g2['concMuted'] is False and g1['tvMuted'] is False and g2['tvMuted'] is False and g2['tvSoundByUser'] is False
        and any(x.startswith('tv:') for x in g2['audible']) and 'stage' in g2['audible'],
        {'off': {k: g1.get(k) for k in ('concMuted', 'tvMuted', 'audible')}, 'on': {k: g2.get(k) for k in ('concMuted', 'tvMuted', 'tvSoundByUser', 'audible')}})

    # 6) 광장 전광판 소리 끄기 → 콘서트장 소리 상태 그대로
    await pg.evaluate("() => window.__WT.tvSetSound(false)")
    await pg.wait_for_timeout(1300)
    h = await snap(pg)
    chk('I7 광장 전광판 소리 OFF → tvMuted=true·전광판 소리 0 · 콘서트장 concMuted=false·concSoundByUser=false 유지(무대 LED 계속 소리)',
        h['tvMuted'] is True and h['tvAudibleEls'] == 0 and h['tvSoundByUser'] is True and h['concMuted'] is False and h['concSoundByUser'] is False
        and h['audible'] == ['stage'],
        {k: h.get(k) for k in ('tvMuted', 'tvAudibleEls', 'concMuted', 'concSoundByUser', 'audible', 'winner')})

    # 7) 자동재생 차단 복구(am72 ③-b) 유지 — 차단 폴백 → 다음 제스처에 전광판 소리 복구
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(900)
    sim = await pg.evaluate("""async () => {
      const W = window.__WT;
      const orig = HTMLMediaElement.prototype.play;
      let once = true;
      HTMLMediaElement.prototype.play = function() { if (once && this.id && this.id.startsWith('tv-src-')) { once = false; return Promise.reject(new DOMException('blocked', 'NotAllowedError')); } return orig.apply(this, arguments); };
      try { W.tvJoin(W.tvState().idx, Date.now(), { paused: false }); } catch (e) {}
      await new Promise(r => setTimeout(r, 400));
      HTMLMediaElement.prototype.play = orig;
      const s = W.tvState();
      return { muted: s.muted, blocked: s.autoplayBlocked };
    }""")
    s_sim = await snap(pg)
    await pg.mouse.click(640, 40)
    await pg.wait_for_timeout(900)
    s_fix = await snap(pg)
    chk('I8 iOS 자동재생 차단 폴백(③-b) 유지: play 거절 → tvMuted=true·blocked=true → 다음 제스처 → muted=false 복구 · 그 사이 콘서트장 무대 LED 소리 영향 0(concMuted=false 유지)',
        sim['muted'] is True and sim['blocked'] is True and s_sim['concMuted'] is False
        and s_fix['tvMuted'] is False and s_fix['tvBlocked'] is False and s_fix['tvAudibleEls'] == 1 and s_fix['concMuted'] is False and any(x.startswith('tv:') for x in s_fix['audible']),
        {'sim': sim, 'after': {k: s_fix.get(k) for k in ('tvMuted', 'tvBlocked', 'tvAudibleEls', 'concMuted', 'audible')}})

    # 8) 콘서트장 입장/퇴장 → 콘서트장 소리 상태 유지 · 광장 전광판은 '사용자가 끈 것(tvSoundByUser)'으로 바꾸지 않고
    #    전광판 자신의 거리 규칙(멀어짐 자동 해제, am7)만 적용 (콘서트장이 전광판 소리를 끄는 게 아님)
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(1300)
    in_h = await snap(pg)
    hall_ok = (in_h['inHall'] is True and in_h['concMuted'] is False and in_h['concSoundByUser'] is False
               and in_h['tvSoundByUser'] is False and in_h['audible'] == ['stage'])
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1300)
    out_h = await snap(pg)
    chk('I9 콘서트장 입장/퇴장 → 콘서트장 소리 상태 유지(concMuted=false·concSoundByUser=false) · 광장 전광판은 tvSoundByUser=false 유지(사용자 끔 아님 · 거리 자동 해제만) · 무대 LED 계속 소리',
        hall_ok and out_h['inHall'] is False and out_h['concMuted'] is False and out_h['concSoundByUser'] is False
        and out_h['tvSoundByUser'] is False and out_h['audible'] == ['stage'],
        {'inHall': {k: in_h.get(k) for k in ('inHall', 'tvMuted', 'tvSoundByUser', 'concMuted', 'concSoundByUser', 'audible')},
         'out': {k: out_h.get(k) for k in ('inHall', 'tvMuted', 'tvSoundByUser', 'concMuted', 'concSoundByUser', 'tvAudibleEls', 'audible')}})
    # 8b) 퇴장 뒤 전광판 근처로 돌아가 소리를 다시 켜면 콘서트장 소리와 함께 둘 다 (독립 확인)
    await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const p = tb.pos; W.player.pos.x = p.x + 4.2; W.player.pos.z = p.z; }""")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(1300)
    back = await snap(pg)
    chk('I9b 퇴장 후 전광판 근처에서 전광판 소리 다시 ON → 전광판·무대 LED 둘 다 소리(audible stage+tv) · 콘서트장 소리 상태 무변화',
        back['inHall'] is False and back['tvMuted'] is False and back['concMuted'] is False and 'stage' in back['audible'] and any(x.startswith('tv:') for x in back['audible']),
        {k: back.get(k) for k in ('inHall', 'tvMuted', 'tvSoundByUser', 'concMuted', 'concSoundByUser', 'audible')})

    chk('I 독립 테스트 세션: 콘솔 에러 0 · pageerror 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    finish()


# ════════════════════════════════════════════════════════════════════════════
ATOM_TAP_JS = """([x,y,z]) => { const W = window.__WT; const v = W.player.pos.clone().set(x, y, z); v.project(W.camera);
  const sx = (v.x * 0.5 + 0.5) * window.innerWidth, sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
  W.tapAt(sx, sy); return { sx: +sx.toFixed(1), sy: +sy.toFixed(1) }; }"""
TAP_MON_JS = """(i) => {
  const W = window.__WT, w = W.world;
  const m = w.atticOfficeMonitors[i];
  m.scr.updateWorldMatrix(true, false);
  const e = m.scr.matrixWorld.elements;
  const tx = e[12], ty = e[13], tz = e[14];
  const c = W.camera;
  c.position.set(tx + m.faceX * 2.7, ty + 0.12, tz + m.faceZ * 2.7);
  c.lookAt(tx, ty, tz);
  c.updateMatrixWorld(true);
  const v = W.player.pos.clone().set(tx, ty, tz).project(c);
  const sx = (v.x * 0.5 + 0.5) * window.innerWidth, sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
  W.tapAt(sx, sy);
  return { sx: +sx.toFixed(1), sy: +sy.toFixed(1) };
}"""


async def run_tap():
    fmt = lambda n: '{:,}'.format(int(n))
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=U_OWNER, nick=U_NICK)
    # ── 1층 오두막 오락기 3대 3D 톡 → 실제 열림 → × → 확인 팝업 → 중단하기 → 게임오버 → × 닫힘
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2400)
    cabs = await pg.evaluate("() => window.__WT.world.cabinArcade.list.map(c => ({ kind: c.kind, x: c.x, z: c.z }))")
    OY = await pg.evaluate("() => window.__WT.world.roomOriginY")
    await pg.evaluate("([x,z]) => { const W=window.__WT; W.player.pos.set(x, 120.04, z); W.player.baseY = 120.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }", [6.1, 15.6])
    await pg.evaluate("() => { const W=window.__WT; W.player.yaw = 0; W.player.targetYaw = 0; W.view.yaw = Math.PI; W.view.pitch = 0.20; W.view.dist = 8.8; }")
    await pg.wait_for_timeout(1200)
    shot_done = False
    for c in cabs:
        s0 = None
        for attempt in range(4):
            await pg.evaluate("() => { const W=window.__WT; W.player.pos.set(6.1, 120.04, 15.6); W.player.baseY = 120.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); W.player.yaw = 0; W.player.targetYaw = 0; W.view.yaw = Math.PI; W.view.pitch = 0.20; W.view.dist = 8.8; }")
            await pg.wait_for_timeout(500)
            await pg.evaluate(ATOM_TAP_JS, [c['x'], OY + 1.5, 19.44])
            await pg.wait_for_timeout(500)
            s0 = await st(pg)
            if s0['open']:
                break
        ok_open = s0['open'] and s0['game'] == c['kind'] and s0['venue'] == 'cabin' and s0['playing']
        await pg.evaluate("() => window.__WT.arcade.tick(0.02, 30)")
        await pg.wait_for_timeout(200)
        await pg.evaluate("() => window.__WT.arcade.setScore(12450)")
        await pg.wait_for_timeout(160)
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(300)
        s1 = await st(pg)
        S1 = s1['score']
        if c['kind'] == 'pacman' and not shot_done:
            await pg.wait_for_timeout(800)   # 팝업 페이드·팝 애니메이션 완료 뒤 캡처
            await pg.screenshot(path=SH + 'shot_cabin_confirm.png', clip=await card_clip(pg), timeout=60000)
            shot_done = True
        await pg.click('#arcade-quit-stop')
        await pg.wait_for_timeout(500)
        s2, _ = await wait_submit(pg, 3)
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(220)
        s3 = await st(pg)
        chk(f'T1[{LABEL[c["kind"]]}] 1층 오락기 3D 톡 → 열림(venue=cabin) · × → 확인 팝업 · 중단하기 → 게임오버 "{s2["overScore"]}" · 게임오버에서 × → 닫힘',
            ok_open and s1['quitConfirm'] and s1['quitTitle'] == QT and S1 >= 12450 and s2['over'] and s2['overShown'] and s2['overScore'] == 'SCORE ' + fmt(S1) and no_pad(s2['overScore'])
            and (not s3['open']) and (not s3['quitConfirm']),
            {'open': {k: s0.get(k) for k in ('open', 'game', 'venue', 'playing')}, 'pop': s1.get('quitConfirm'), 'over': s2.get('overScore'), 'closed': not s3['open']})

    # ── 2층 다락방 직원 모니터 3대 3D 톡 → 실제 열림 → × → 확인 팝업 → 계속하기 → × → 중단하기 → 게임오버
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1800)
    await pg.evaluate("() => { try { if (window.__atticArcadeNotice && window.__atticArcadeNotice.isOpen()) window.__atticArcadeNotice.hide(); } catch (e) {} }")
    nmon = await pg.evaluate("() => window.__WT.world.atticOfficeMonitors.length")
    for i in range(nmon):
        kind = await pg.evaluate("(i) => window.__WT.world.atticOfficeMonitors[i].kind", i)
        s0 = None
        for attempt in range(4):
            await pg.evaluate(TAP_MON_JS, i)
            await pg.wait_for_timeout(500)
            s0 = await st(pg)
            if s0['open']:
                break
        ok_open = s0['open'] and s0['game'] == kind and s0['venue'] == 'attic' and s0['playing']
        await pg.evaluate("() => window.__WT.arcade.tick(0.02, 30)")
        await pg.wait_for_timeout(200)
        await pg.evaluate("() => window.__WT.arcade.setScore(12450)")
        await pg.wait_for_timeout(160)
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(300)
        s1 = await st(pg)
        if i == 0:
            await pg.wait_for_timeout(800)   # 팝업 페이드·팝 애니메이션 완료 뒤 캡처
            await pg.screenshot(path=SH + 'shot_attic_confirm.png', clip=await card_clip(pg), timeout=60000)
        await pg.click('#arcade-quit-continue')
        await pg.wait_for_timeout(220)
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(280)
        s1b = await st(pg)
        S2 = s1b['score']
        await pg.click('#arcade-quit-stop')
        await pg.wait_for_timeout(500)
        s2, _ = await wait_submit(pg, 3)
        await pg.click('#arcade-close')
        await pg.wait_for_timeout(220)
        s3 = await st(pg)
        chk(f'T2[{LABEL.get(kind, kind)}] 2층 모니터 3D 톡 → 열림(venue=attic) · × → 확인 팝업 → 계속하기 → × → 중단하기 → 게임오버 "{s2["overScore"]}" · × 닫힘',
            ok_open and s1['quitConfirm'] and s1['quitTitle'] == QT and s1b['quitConfirm'] and s1b['playing'] and S2 >= 12450 and s2['over'] and s2['overScore'] == 'SCORE ' + fmt(S2) and no_pad(s2['overScore'])
            and (not s3['open']),
            {'open': {k: s0.get(k) for k in ('open', 'game', 'venue', 'playing')}, 'pop': s1.get('quitConfirm'), 'over': s2.get('overScore'), 'closed': not s3['open']})

    # ── 게임오버 화면 확인샷: 1층·2층 각각 다시 열어 × → 중단하기 → 게임오버 캡처 (캔버스가 그려진 상태 확인)
    for venue in ['cabin', 'attic']:
        for attempt in range(3):
            await pg.evaluate("([v]) => window.__WT.arcade.open('pacman', { venue: v })", [venue])
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => window.__WT.arcade.tick(0.02, 40)")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => window.__WT.arcade.setScore(12450)")
            await pg.wait_for_timeout(160)
            await pg.click('#arcade-close'); await pg.wait_for_timeout(320)
            await pg.click('#arcade-quit-stop'); await pg.wait_for_timeout(700)
            await wait_submit(pg, 3)
            cw = await pg.evaluate("() => document.getElementById('arcade-canvas').toDataURL().length")
            if cw > 50000:
                await pg.screenshot(path=SH + f'shot_{venue}_over.png', clip=await card_clip(pg), timeout=60000)
                log('over shot', venue, 'attempt', attempt, 'canvasData', cw)
                break
            log('over shot retry', venue, attempt, 'canvasData', cw)
            await pg.click('#arcade-close'); await pg.wait_for_timeout(300)
        await pg.click('#arcade-close'); await pg.wait_for_timeout(200)

    # ── 스크린샷 합본: 1층 vs 2층 종료 확인 팝업 · 게임오버 나란히
    if os.path.exists(SH + 'shot_cabin_confirm.png') and os.path.exists(SH + 'shot_attic_confirm.png'):
        hcat([SH + 'shot_cabin_confirm.png', SH + 'shot_attic_confirm.png'], DL + 'am75_cabin_quit_confirm.png', pad=14, bg=(22, 24, 34))
        log('SHOT', DL + 'am75_cabin_quit_confirm.png')
    if os.path.exists(SH + 'shot_cabin_over.png') and os.path.exists(SH + 'shot_attic_over.png'):
        hcat([SH + 'shot_cabin_over.png', SH + 'shot_attic_over.png'], DL + 'am75_cabin_quit_gameover.png', pad=14, bg=(22, 24, 34))
        log('SHOT', DL + 'am75_cabin_quit_gameover.png')
    chk('T 탭 세션 콘솔 에러 0 · pageerror 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    finish()


def finish():
    npass = sum(1 for _, ok, _ in RES if ok)
    print('==== am75 QA [%s] %d/%d PASS ====' % (MODE, npass, len(RES)), flush=True)
    for name, ok, _ in RES:
        if not ok:
            print('FAILED:', name, flush=True)
    json.dump([{'name': n, 'ok': o, 'info': str(i)[:1500]} for n, o, i in RES], open(TMP + 'qa_am75_%s.json' % MODE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sys.exit(0 if npass == len(RES) else 1)


async def main():
    if MODE == 'static':
        static_checks(); finish()
    if MODE in ('cabin', 'attic'):
        await run_cabin_attic()
    elif MODE == 'guard':
        await run_guard()
    elif MODE == 'mobile':
        await run_mobile()
    elif MODE == 'indep':
        await run_indep()
    elif MODE == 'tap':
        await run_tap()

asyncio.run(main())

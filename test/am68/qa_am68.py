import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am68')
from am68_util import *

RES = []
def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:700] if info != '' else ''), flush=True)


async def wait_js(pg, js, timeout=10, step=0.12, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def state(pg):
    return await pg.evaluate("() => window.__WT.arcade.state()")


async def list_info(pg):
    return await pg.evaluate("""() => { const l = document.getElementById('arcade-rk-list');
      return { text: (l ? l.innerText : '').slice(0, 400), rows: document.querySelectorAll('#arcade-rk-list .arc-rk-row').length,
        rowNicks: Array.from(document.querySelectorAll('#arcade-rk-list .arc-rk-row')).map(r => (r.querySelector('.arc-rk-nick')||{}).textContent || ''),
        note: (document.querySelector('#arcade-rk-list .arc-rk-note')||{}).textContent || '', retry: !!document.getElementById('arcade-rk-retry'),
        loading: (l ? l.innerText.indexOf('불러오는 중') >= 0 : false) }; }""")


async def main():
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, mock = await open_page(br, vp={'width': 1280, 'height': 800})
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2500)

    # =============================================================== A. 회귀 (am66/am67 핵심 흐름)
    st = await pg.evaluate("() => { window.__WT.arcade.openCabin('galaga'); return window.__WT.arcade.state(); }")
    chk('A1 1층 갤러그 열기: venue=cabin · 제목 "🕹️ 1층 오두막 오락기 · 갤러그" · skipDb(승이(테스트))',
        st['open'] and st['game'] == 'galaga' and st['venue'] == 'cabin' and st['title'] == '🕹️ 1층 오두막 오락기 · 갤러그' and st['skipDb'] is True,
        {k: st.get(k) for k in ('open', 'game', 'venue', 'title', 'skipDb')})

    await pg.evaluate("() => window.__WT.arcade.rank('galaga', { force: true, venue: 'cabin' })")
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 8, 0.1)
    li = await list_info(pg)
    chk('A2 1층 갤러그 랭킹 정상 표시: 제목 "🏆 1층 오두막 오락기 · 갤러그 TOP 10" · cabin_galaga 4줄(오두막*만) · 내 최고점수+테스트 안내',
        bool(st) and st['rankTitle'] == '🏆 1층 오두막 오락기 · 갤러그 TOP 10' and li['rows'] == 4
        and any('오두막갤러그왕' in n for n in li['rowNicks']) and not any('한음이바라기' in n for n in li['rowNicks'])
        and '내 최고점수' in st['rankMe'] and '테스트 닉네임은 랭킹에 저장되지 않아요' in st['rankMe'],
        {'title': st and st['rankTitle'], 'rows': li['rows'], 'nicks': li['rowNicks'], 'me': st and st['rankMe'], 'note': li['note']})
    chk('A2b 최신 응답 후에는 stale 안내(🔄 최신 기록 확인 중…)가 사라짐', li['note'] == '' and not li['loading'], li['note'])

    await pg.evaluate("() => window.__WT.arcade.rank('galaga', { force: true, venue: 'attic' })")
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankTitle.indexOf('2층') >= 0 && s.rankRows > 0) ? s : null; }", 8, 0.1)
    li2 = await list_info(pg)
    chk('A3 2층 갤러그 랭킹 분리 유지: 제목 "🏆 2층 다락방 오락실 · 갤러그 TOP 10" · attic galaga 만(한음이바라기 1위) · 1층 닉 0',
        bool(st) and st['rankTitle'] == '🏆 2층 다락방 오락실 · 갤러그 TOP 10' and any('한음이바라기' in n for n in li2['rowNicks'])
        and not any('오두막' in n for n in li2['rowNicks']) and li2['rows'] == 10,
        {'title': st and st['rankTitle'], 'rows': li2['rows'], 'top': li2['rowNicks'][:2]})

    # venue 기본값(am68): 1층 오락기를 쓴 뒤 venue 없이 열면(2층 모니터 경로) attic 으로 열려야 한다
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.evaluate("() => window.openArcadeGame('galaga')")
    await pg.wait_for_timeout(300)
    st = await state(pg)
    chk('A4 venue 기본값 수정: 1층 오락기 사용 후에도 venue 없이 열면(2층 모니터 경로) venue=attic · "🕹️ 2층 다락방 오락실 · 갤러그" · rankKey=galaga',
        st['open'] and st['venue'] == 'attic' and st['title'] == '🕹️ 2층 다락방 오락실 · 갤러그' and st['rankKey'] == 'galaga',
        {k: st.get(k) for k in ('venue', 'title', 'rankKey')})
    # 1층 오락기 톡 경로는 명시적으로 cabin
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.evaluate("() => window.openCabinArcadeGame('galaga')")
    await pg.wait_for_timeout(200)
    st = await state(pg)
    chk('A4b 1층 오락기 경로(openCabinArcadeGame)는 여전히 venue=cabin · rankKey=cabin_galaga',
        st['venue'] == 'cabin' and st['rankKey'] == 'cabin_galaga' and st['title'] == '🕹️ 1층 오두막 오락기 · 갤러그', {k: st.get(k) for k in ('venue', 'rankKey', 'title')})

    # am67 종료 확인 팝업 회귀 (1층 팩맨)
    await pg.evaluate("() => { window.__WT.arcade.close(); window.__WT.arcade.open('pacman', { venue: 'cabin' }); }")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => document.getElementById('arcade-close').click()")
    await pg.wait_for_timeout(300)
    q = await state(pg)
    chk('A5 am67 종료 확인 유지: 1층 팩맨 플레이 중 × → "게임을 중단할까요?" 팝업(일시정지) · 계속하기/중단하기 · 승이(테스트) 안내',
        q['open'] and q['quitConfirm'] and q['quitShown'] and q['quitTitle'] == '게임을 중단할까요?'
        and q['quitBtns'] == ['계속하기', '중단하기'] and '테스트·투명 모드는 랭킹에 저장되지 않아요' in q['quitSub'],
        {k: q.get(k) for k in ('quitConfirm', 'quitShown', 'quitTitle', 'quitBtns', 'quitSub')})
    await pg.evaluate("() => document.getElementById('arcade-quit-continue').click()")
    await pg.wait_for_timeout(300)
    q2 = await state(pg)
    await pg.evaluate("() => document.getElementById('arcade-close').click()")
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => document.getElementById('arcade-quit-stop').click()")
    await pg.wait_for_timeout(400)
    q3 = await state(pg)
    chk('A5b am67: [계속하기] → 팝업 닫힘·게임 계속 · [중단하기] → 게임오버 화면 + 내 기록 승이(테스트) 저장 생략(POST 0)',
        (not q2['quitConfirm']) and q2['open'] and (not q2['over']) and q3['over'] and q3['overShown']
        and (q3.get('lastSubmit') or {}).get('skipped') is True and len(mock.posts) == 0,
        {'q2': {k: q2.get(k) for k in ('quitConfirm', 'over')}, 'q3': {k: q3.get(k) for k in ('over', 'overShown', 'lastSubmit')}, 'posts': len(mock.posts)})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(200)

    # =============================================================== B. am68 — 랭킹 로딩 방어
    # B1. 이번 세션 캐시 즉시 표시 + 백그라운드 갱신(stale 안내 후 사라짐)
    await pg.evaluate("() => window.__WT.arcade.openCabin('galaga')")
    await pg.wait_for_timeout(900)   # 프리페치 대기
    mock.mode = 'slow'; mock.delay = 0.9
    await pg.evaluate("() => { window.__WT.arcade.rank('galaga', { force: true, venue: 'cabin' }); }")
    await pg.wait_for_timeout(120)
    li = await list_info(pg)
    st = await state(pg)
    pre_ok = li['rows'] == 4 and '최신 기록 확인 중' in li['note'] and st['rankingLoading'] is True and li['loading'] is False
    chk('B1 캐시 즉시 표시(am68): 느린 응답(0.9s) 중에도 120ms 안에 4줄 + "🔄 최신 기록 확인 중…" 표시 · "불러오는 중…" 숨김', pre_ok,
        {'rows': li['rows'], 'note': li['note'], 'loading': li['loading'], 'rankingLoading': st.get('rankingLoading')})
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false && s.rankRows === 4) ? s : null; }", 6, 0.1)
    li = await list_info(pg)
    chk('B1b 갱신 완료 후: stale 안내 사라지고 rows 4 유지 · rankingLoading=false', bool(st) and li['note'] == '' and li['rows'] == 4 and st['rankingError'] is None,
        {'note': li['note'], 'rows': li['rows'], 'err': st and st.get('rankingError')})

    # B2. 빈 랭킹(성공했지만 0건) → "아직 기록이 없어요"
    mock.mode = 'empty'; mock.delay = 0
    await pg.evaluate("() => window.__WT.arcade.rank('galaga', { force: true, venue: 'cabin' })")
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false && s.rankingError === null) ? s : null; }", 6, 0.1)
    li = await list_info(pg)
    chk('B2 빈 랭킹(200 · 0건): "아직 기록이 없어요!" 정상 안내 · 로딩 문구 아님 · 오류 아님', '아직 기록이 없어요' in li['text'] and li['rows'] == 0 and (not li['loading']) and (not li['retry']) and st and st['rankingError'] is None,
        {'text': li['text'][:60], 'retry': li['retry'], 'err': st and st.get('rankingError')})

    # B3. 타임아웃(응답 없음) → 무한 로딩 방지 + 오류 안내 + 다시 시도
    mock.mode = 'stall'
    await pg.evaluate("() => { window.__WT.arcade.clearRankSnap(); window.__WT.arcade.clearRankCache(); window.__WT.arcade.rankTimeout(700); window.__WT.arcade.rank('galaga', { force: true, venue: 'cabin' }); }")
    await pg.wait_for_timeout(150)
    mid = await list_info(pg)
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false) ? s : null; }", 4, 0.1)
    li = await list_info(pg)
    chk('B3 무응답(stall) 700ms 타임아웃: 잠깐 "불러오는 중…" → 곧 "랭킹을 불러오지 못했어요"(응답이 너무 늦어요) + [🔄 다시 시도] · rankingLoading=false · rankingError=timeout',
        mid['loading'] is True and bool(st) and st['rankingError'] == 'timeout' and li['retry'] is True and ('랭킹을 불러오지 못했어요' in li['text']) and ('응답이 너무 늦어요' in li['text']) and (not li['loading']),
        {'mid': mid['loading'], 'err': st and st.get('rankingError'), 'text': li['text'][:120], 'retry': li['retry'], 'loading': li['loading']})

    # B4. [다시 시도] → 성공하면 목록 표시
    mock.mode = 'ok'
    await pg.evaluate("() => document.getElementById('arcade-rk-retry').click()")
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false && s.rankRows === 4) ? s : null; }", 6, 0.1)
    li = await list_info(pg)
    chk('B4 [🔄 다시 시도] 클릭 → 정상 응답이면 4줄 표시 · 오류/다시 시도 사라짐', bool(st) and li['rows'] == 4 and li['retry'] is False and li['note'] == '' and st['rankingError'] is None,
        {'rows': li['rows'], 'retry': li['retry'], 'note': li['note'], 'err': st and st.get('rankingError')})

    # B5. 스냅샷 폴백: 메모리 캐시를 비우고 응답 없음 → 스냅샷 즉시 표시 → 타임아웃 후 폴백 안내 + 다시 시도
    snap = await pg.evaluate("() => window.__WT.arcade.rankSnap('cabin_galaga')")
    chk('B5a 마지막 성공 스냅샷이 localStorage에 저장됨(랭킹 키 cabin_galaga 별도 · 4줄)', bool(snap) and snap['n'] == 4 and any('오두막갤러그왕' in r for r in snap['rows']),
        snap)
    mock.mode = 'stall'
    await pg.evaluate("() => { window.__WT.arcade.clearRankCache(); window.__WT.arcade.rank('galaga', { force: true, venue: 'cabin' }); }")
    await pg.wait_for_timeout(120)
    li = await list_info(pg)
    first = li['rows'] == 4 and '최신 기록 확인 중' in li['note'] and (not li['loading'])
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false) ? s : null; }", 4, 0.1)
    li = await list_info(pg)
    chk('B5b 타임아웃 시 스냅샷 폴백: 즉시 4줄(스냅샷) → 타임아웃 뒤에도 4줄 유지 + "최신 기록을 불러오지 못해 마지막으로 불러온 기록을 보여 드려요" + [다시 시도]',
        first and bool(st) and li['rows'] == 4 and ('불러오지 못해' in li['note']) and li['retry'] is True and st['rankingError'] == 'timeout' and (not li['loading']),
        {'first': first, 'rows': li['rows'], 'note': li['note'][:80], 'retry': li['retry'], 'err': st and st.get('rankingError')})

    # B6. HTTP 500 → "아직 기록이 없어요" 오안내가 아니라 오류 안내
    mock.mode = 'err500'
    await pg.evaluate("() => { window.__WT.arcade.clearRankSnap(); window.__WT.arcade.clearRankCache(); window.__WT.arcade.rank('galaga', { force: true, venue: 'cabin' }); }")
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false) ? s : null; }", 6, 0.1)
    li = await list_info(pg)
    chk('B6 HTTP 500: "랭킹을 불러오지 못했어요"(서버가 잠시 응답하지 않아요) + 다시 시도 · "아직 기록이 없어요" 오안내 0 · rankingError=http_500',
        bool(st) and st['rankingError'] == 'http_500' and '랭킹을 불러오지 못했어요' in li['text'] and ('아직 기록이 없어요' not in li['text']) and li['retry'] is True,
        {'err': st and st.get('rankingError'), 'text': li['text'][:120]})

    # B7. 네트워크 실패(abort) → 오류 안내
    mock.mode = 'abort'
    await pg.evaluate("() => window.__WT.arcade.rank('galaga', { force: true, venue: 'cabin' })")
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false) ? s : null; }", 6, 0.1)
    li = await list_info(pg)
    chk('B7 네트워크 실패(요청 중단): "랭킹을 불러오지 못했어요"(네트워크가 불안정해요) + 다시 시도 · rankingError=network',
        bool(st) and st['rankingError'] == 'network' and '랭킹을 불러오지 못했어요' in li['text'] and li['retry'] is True,
        {'err': st and st.get('rankingError'), 'text': li['text'][:100]})

    # B8. 더블탭 가드: 불러오는 중 랭킹 버튼을 두 번 눌러도 닫히지 않는다
    mock.mode = 'slow'; mock.delay = 0.9
    await pg.evaluate("() => { window.__WT.arcade.clearRankSnap(); window.__WT.arcade.clearRankCache(); window.__WT.arcade.rankTimeout(6000); window.__WT.arcade.closeRank(); }")
    await pg.wait_for_timeout(150)
    await pg.evaluate("() => document.getElementById('arcade-rank-btn').click()")
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => document.getElementById('arcade-rank-btn').click()")
    await pg.wait_for_timeout(150)
    st = await state(pg)
    li = await list_info(pg)
    stay = st['rankingOpen'] and st['rankShown'] and st['rankingLoading'] is True and li['loading'] is True
    st = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false && s.rankRows === 4) ? s : null; }", 6, 0.12)
    chk('B8 불러오는 중 더블탭 가드: 250ms 간격 두 번 탭 → 패널이 닫히지 않고 로딩 유지 → 응답 오면 4줄 표시', stay and bool(st) and st['rankingOpen'] and st['rankShown'],
        {'stay': stay, 'after': st and {k: st.get(k) for k in ('rankingOpen', 'rankShown', 'rankLoading', 'rankRows')}})

    # B9. 프리페치: 게임을 열면 미리 받아 둬서 랭킹 버튼을 누르면 바로 보인다
    mock.mode = 'ok'; mock.delay = 0
    await pg.evaluate("() => { window.__WT.arcade.close(); window.__WT.arcade.clearRankCache(); window.__WT.arcade.clearRankSnap(); }")
    await pg.wait_for_timeout(200)
    g0 = mock.gets
    await pg.evaluate("() => window.__WT.arcade.openCabin('galaga')")
    await pg.wait_for_timeout(700)
    pre_get = mock.gets - g0
    await pg.evaluate("() => document.getElementById('arcade-rank-btn').click()")
    await pg.wait_for_timeout(100)
    li = await list_info(pg)
    chk('B9 프리페치: 게임을 여는 순간 랭킹 GET 1회 미리 받기(gets +1) → 랭킹 버튼을 누르면 100ms 안에 4줄 즉시 표시',
        pre_get >= 1 and li['rows'] == 4 and not li['loading'], {'prefetched': pre_get, 'rows100ms': li['rows'], 'loading': li['loading'], 'note': li['note']})
    await pg.wait_for_timeout(700)
    st = await state(pg)
    chk('B9b 프리페치 후 랭킹 화면 최신 상태로 정착: stale 안내 사라지고 4줄', st['rankRows'] == 4 and st['rankNote'] == '' and st['rankingError'] is None,
        {k: st.get(k) for k in ('rankRows', 'rankNote', 'rankingError')})

    # B10. 스냅샷 1층/2층 분리 (cabin_galaga ↔ galaga)
    await pg.evaluate("() => window.__WT.arcade.rank('galaga', { force: true, venue: 'attic' })")
    await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false && s.rankingVenue === 'attic' && s.rankRows > 0) ? s : null; }", 6, 0.12)
    sn = await pg.evaluate("() => ({ cabin: window.__WT.arcade.rankSnap('cabin_galaga'), attic: window.__WT.arcade.rankSnap('galaga'), ls: (() => { try { return Object.keys(JSON.parse(localStorage.getItem('wc_arcade_rank_cache_v1') || '{}')); } catch (e) { return []; } })() })")
    chk('B10 스냅샷 1층/2층 분리: localStorage 키 cabin_galaga(오두막갤러그왕) ↔ galaga(한음이바라기) 가 서로 다른 목록 · 최고점수 LS도 wc_cabin_arcade_best_v1 ↔ wc_arcade_best_v1 분리 유지',
        bool(sn['cabin']) and bool(sn['attic']) and any('오두막갤러그왕' in r for r in sn['cabin']['rows']) and not any('한음이바라기' in r for r in sn['cabin']['rows'])
        and any('한음이바라기' in r for r in sn['attic']['rows']) and not any('오두막' in r for r in sn['attic']['rows'])
        and set(sn['ls']) >= {'cabin_galaga', 'galaga'},
        {'cabinTop': (sn['cabin'] or {}).get('rows', [])[:2], 'atticTop': (sn['attic'] or {}).get('rows', [])[:2], 'lsKeys': sn['ls']})

    # B11. 3종 모두 정상 (1층 3 + 2층 3)
    allok = {}
    for ven in ('cabin', 'attic'):
        for g in ('pacman', 'jump', 'galaga'):
            await pg.evaluate("([g, v]) => { window.__WT.arcade.clearRankCache(); window.__WT.arcade.rank(g, { force: true, venue: v }); }", [g, ven])
            s2 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false) ? s : null; }", 6, 0.1)
            l2 = await list_info(pg)
            allok[f'{ven}_{g}'] = (s2 and s2['rankingError'] is None and l2['rows'] > 0 and ('TOP 10' in s2['rankTitle']) and ((('1층 오두막 오락기' in s2['rankTitle']) if ven == 'cabin' else ('2층 다락방 오락실' in s2['rankTitle']))))
    chk('B11 6종 랭킹 모두 정상: 1층(cabin_pacman/jump/galaga) 3 + 2층(pacman/jump/galaga) 3 · 각자 제목·기록 표시 · 오류 0', all(allok.values()), allok)

    # 콘솔/페이지 오류 (의도적으로 만든 500/abort 테스트의 브라우저 네트워크 로그는 제외)
    real_cerrs = [c for c in cerrs if ('Failed to load resource' not in c and 'net::ERR_FAILED' not in c)]
    chk('B12 콘솔 error · pageerror 0 (의도된 500/abort 네트워크 로그 제외)', len(errs) == 0 and len(real_cerrs) == 0, {'pageerror': errs[:3], 'console': real_cerrs[:3]})
    chk('B13 arcade_score POST 0건 (닉네임 승이(테스트) → skipDb 저장 생략)', len(mock.posts) == 0, mock.posts[:3])

    await ctx.close()

    # =============================================================== M. 모바일 390×844
    mock2 = ArcadeMock()
    ctx2, pg2, errs2, cerrs2, bad2, mock2 = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, mock=mock2)
    await pg2.evaluate("() => window.__enterCabinForGame()")
    await pg2.wait_for_timeout(2500)

    await pg2.evaluate("() => window.__WT.arcade.openCabin('galaga')")
    await pg2.wait_for_timeout(800)
    await pg2.tap('#arcade-rank-btn')
    await pg2.wait_for_timeout(80)
    li = await list_info(pg2)
    st = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false && s.rankRows === 4) ? s : null; }", 6, 0.12)
    chk('M1 모바일 390×844 · 1층 갤러그 랭킹: 탭 → 4줄 표시 · 제목 "🏆 1층 오두막 오락기 · 갤러그 TOP 10" · 오류 0',
        bool(st) and st['rankTitle'] == '🏆 1층 오두막 오락기 · 갤러그 TOP 10' and st['rankRows'] == 4 and st['rankingError'] is None,
        {'title': st and st['rankTitle'], 'rows': st and st['rankRows'], 'err': st and st.get('rankingError'), 'rows80ms': li['rows']})

    # 모바일 타임아웃 → 오류 + 다시 시도 버튼이 화면 안에 보이고 눌러지는지
    mock2.mode = 'stall'
    await pg2.evaluate("() => { window.__WT.arcade.clearRankSnap(); window.__WT.arcade.clearRankCache(); window.__WT.arcade.rankTimeout(600); window.__WT.arcade.rank('galaga', { force: true, venue: 'cabin' }); }")
    st = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false) ? s : null; }", 5, 0.1)
    li = await list_info(pg2)
    box = await pg2.evaluate("""() => { const b = document.getElementById('arcade-rk-retry'); if (!b) return null; const r = b.getBoundingClientRect(); const s = document.getElementById('arcade-ranking').getBoundingClientRect();
      const l = document.getElementById('arcade-rk-list').getBoundingClientRect();
      return { btn: [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)], list: [Math.round(l.left), Math.round(l.top), Math.round(l.right), Math.round(l.bottom)], panel: [Math.round(s.left), Math.round(s.top), Math.round(s.right), Math.round(s.bottom)], vw: innerWidth, vh: innerHeight, hit: (() => { const e = document.elementFromPoint((r.left+r.right)/2, (r.top+r.bottom)/2); return e ? (e.id || e.tagName) : null; })() }; }""")
    chk('M2 모바일 타임아웃: 무한 로딩 없이 오류 안내 + [🔄 다시 시도] 버튼이 화면 안(list 영역)에 보이고 그 위치의 실제 요소가 버튼',
        bool(st) and st['rankingError'] == 'timeout' and li['retry'] is True and ('불러오지 못했어요' in li['text']) and bool(box)
        and box['btn'][0] >= box['list'][0] and box['btn'][2] <= box['list'][2] and box['btn'][1] >= box['list'][1] and box['btn'][3] <= box['list'][3] and box['hit'] == 'arcade-rk-retry',
        {'err': st and st.get('rankingError'), 'text': li['text'][:60], 'box': box})
    mock2.mode = 'ok'
    await pg2.tap('#arcade-rk-retry')
    st = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false && s.rankRows === 4) ? s : null; }", 6, 0.12)
    chk('M3 모바일 [다시 시도] 탭 → 정상 응답이면 4줄 표시', bool(st) and st['rankingError'] is None, st and {k: st.get(k) for k in ('rankRows', 'rankingError')})

    # 모바일 더블탭(터치)으로 로딩 중 닫히지 않는지
    mock2.mode = 'slow'; mock2.delay = 0.9
    await pg2.evaluate("() => { window.__WT.arcade.rankTimeout(6000); window.__WT.arcade.clearRankSnap(); window.__WT.arcade.clearRankCache(); window.__WT.arcade.closeRank(); }")
    await pg2.wait_for_timeout(150)
    await pg2.tap('#arcade-rank-btn'); await pg2.wait_for_timeout(230)
    await pg2.tap('#arcade-rank-btn'); await pg2.wait_for_timeout(150)
    st = await state(pg2)
    stay = st['rankingOpen'] and st['rankShown'] and st['rankingLoading'] is True
    st = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false && s.rankRows === 4) ? s : null; }", 6, 0.12)
    chk('M4 모바일 더블탭(터치 230ms 간격): 불러오는 중 두 번째 탭에 닫히지 않고 → 응답 오면 4줄', stay and bool(st) and st['rankingOpen'],
        {'stay': stay, 'after': st and {k: st.get(k) for k in ('rankingOpen', 'rankRows')}})

    # 모바일 am67 종료 확인 유지 + 게임오버 → 랭킹 보기
    mock2.mode = 'ok'; mock2.delay = 0
    await pg2.evaluate("() => { window.__WT.arcade.rankTimeout(6000); window.__WT.arcade.closeRank(); window.__WT.arcade.close(); window.__WT.arcade.open('galaga', { venue: 'cabin' }); }")
    await pg2.wait_for_timeout(400)
    await pg2.tap('#arcade-close'); await pg2.wait_for_timeout(350)
    q = await state(pg2)
    okq = q['quitConfirm'] and q['quitShown'] and q['quitTitle'] == '게임을 중단할까요?'
    await pg2.tap('#arcade-quit-stop'); await pg2.wait_for_timeout(400)
    q2 = await state(pg2)
    await pg2.tap('#arcade-over-rank'); await pg2.wait_for_timeout(300)
    st = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false && s.rankRows === 4) ? s : null; }", 6, 0.12)
    chk('M5 모바일 am67 유지: × → "게임을 중단할까요?" → [중단하기] → 게임오버 → [🏆 랭킹 보기] → 1층 갤러그 랭킹 4줄',
        okq and q2['over'] and bool(st) and st['rankTitle'] == '🏆 1층 오두막 오락기 · 갤러그 TOP 10',
        {'q': okq, 'over': q2['over'], 'title': st and st['rankTitle'], 'rows': st and st['rankRows']})

    real_c2 = [c for c in cerrs2 if ('Failed to load resource' not in c)]
    chk('M6 모바일 콘솔 error · pageerror 0', len(errs2) == 0 and len(real_c2) == 0 and len(bad2) == 0, {'pageerror': errs2[:3], 'console': real_c2[:3], 'bad': bad2[:3]})
    chk('M7 모바일 arcade_score POST 0건 (승이(테스트))', len(mock2.posts) == 0, mock2.posts[:3])

    await pg2.screenshot(path=TMP + 'qa_am68_mobile.png')
    await ctx2.close()
    await br.close(); await p.stop()

    ok = sum(1 for r in RES if r[1]); tot = len(RES)
    print(f'\n==== am68 QA 결과: {ok}/{tot} PASS ====', flush=True)
    for n, o, i in RES:
        if not o: print('  FAILED:', n, '|', str(i)[:300])
    return 0 if ok == tot else 1

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))

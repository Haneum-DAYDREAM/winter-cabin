import os, sys, json, asyncio, time, hashlib, urllib.request
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am68')
from am68_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20261230am68'
OWNER = 'omxdw1bhwqkcvsr26'
RES = []

def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:700] if info != '' else ''), flush=True)


def md5_url(u, tries=15):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + '?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(5)
    return None


def md5_file(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


async def wait_js(pg, js, timeout=12, step=0.1, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def live_page(br, vp, mobile=False):
    kw = dict(viewport=vp)
    if mobile:
        kw.update(device_scale_factor=2, is_mobile=True, has_touch=True,
                  user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page(); pg.set_default_timeout(120000)
    errs, cerrs, bad, reqs, rankreqs = [], [], [], [], []

    async def _route(route, request):
        try:
            u = request.url; mt = request.method
            if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u and 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
            elif '/realtime/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()
        except Exception:
            pass
    await pg.route('**/rest/v1/**', _route)
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url) if ('main.js' in r.url or 'world.js' in r.url) else None)
    pg.on('response', lambda r: rankreqs.append((r.status, round(r.request.timing.get('responseEnd', 0) - r.request.timing.get('requestStart', 0)) if r.request.timing else -1)) if 'kind=eq.arcade_score' in r.url else None)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))
    await pg.goto(LIVE + 'index.html?v=' + LVER, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
            break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(600)
    return ctx, pg, errs, cerrs, bad, reqs, rankreqs


async def main():
    local = '/workspace/work/haneum-winter-cabin-git/'
    for f in ['index.html', 'main.js', 'world.js']:
        lv = md5_url(LIVE + f); lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})

    p = await async_playwright().start()
    br = await launch(p)

    # ---------------- 데스크톱 1280×800 라이브
    ctx, pg, errs, cerrs, bad, reqs, rankreqs = await live_page(br, {'width': 1280, 'height': 800})
    chk('라이브 캐시버스트: main.js?v=' + LVER + ' → world.js?v=' + LVER + ' 로드',
        any('main.js?v=' + LVER in u for u in reqs) and any('world.js?v=' + LVER in u for u in reqs), reqs[:4])
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2500)

    # 1층 갤러그 열기 → 프리페치 → 랭킹 열기 (실서버 실데이터)
    g0 = len(rankreqs)
    await pg.evaluate("() => window.__WT.arcade.openCabin('galaga')")
    await pg.wait_for_timeout(900)
    pre = len(rankreqs) - g0
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브 1층 갤러그 열기: venue=cabin · "🕹️ 1층 오두막 오락기 · 갤러그" · rankKey=cabin_galaga · 게임 열 때 랭킹 미리 받기(GET ' + str(pre) + '회)',
        st['open'] and st['venue'] == 'cabin' and st['title'] == '🕹️ 1층 오두막 오락기 · 갤러그' and st['rankKey'] == 'cabin_galaga' and pre >= 1,
        {k: st.get(k) for k in ('open', 'venue', 'title', 'rankKey', 'skipDb')})

    t0 = time.time()
    await pg.evaluate("() => document.getElementById('arcade-rank-btn').click()")
    got = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0 && s.rankingLoading === false) ? s : null; }", 10, 0.08)
    dt = round((time.time() - t0) * 1000)
    li = await pg.evaluate("() => ({ rows: Array.from(document.querySelectorAll('#arcade-rk-list .arc-rk-row')).map(r => (r.querySelector('.arc-rk-nick')||{}).textContent + ' / ' + (r.querySelector('.arc-rk-sub')||{}).textContent + ' / ' + (r.querySelector('.arc-rk-score')||{}).textContent), text: (document.getElementById('arcade-rk-list').innerText||'').slice(0,200) })")
    chk('라이브 1층 갤러그 랭킹: "불러오는 중" 멈춤 없이 즉시 표시 · 제목 "🏆 1층 오두막 오락기 · 갤러그 TOP 10" · 실데이터(르나 132550 · WAVE 10) · 오류 0',
        bool(got) and got['rankTitle'] == '🏆 1층 오두막 오락기 · 갤러그 TOP 10' and got['rankingError'] is None
        and any('르나' in r and '132550' in r and 'WAVE 10' in r for r in li['rows'])
        and ('내 최고점수' in got['rankMe']) and ('테스트 닉네임은 랭킹에 저장되지 않아요' in got['rankMe']),
        {'ms': dt, 'title': got and got['rankTitle'], 'rows': li['rows'], 'me': got and got['rankMe'], 'err': got and got.get('rankingError')})
    chk('라이브 랭킹 표시까지 ' + str(dt) + 'ms (프리페치 캐시 즉시 표시 · 3초 이내)', dt <= 3000, dt)

    # 6종 모두 실서버로 확인
    six = {}
    for ven in ('cabin', 'attic'):
        for g in ('pacman', 'jump', 'galaga'):
            await pg.evaluate("([g, v]) => window.__WT.arcade.rank(g, { force: true, venue: v })", [g, ven])
            s2 = await wait_js(pg, "([g0]) => { const s = window.__WT.arcade.state(); return (s.rankingLoading === false && s.rankingVenue && s.rankShown) ? s : null; }", 10, 0.1)
            l2 = await pg.evaluate("() => ({ text: (document.getElementById('arcade-rk-list').innerText||'').slice(0,120), rows: document.querySelectorAll('#arcade-rk-list .arc-rk-row').length })")
            six[f'{ven}_{g}'] = {'title': s2 and s2['rankTitle'], 'rows': l2['rows'], 'err': s2 and s2.get('rankingError'), 'loading': s2 and s2.get('rankingLoading'), 'text': l2['text'][:60]}
            await pg.wait_for_timeout(200)
    ok6 = all((v['err'] is None) and (not v['loading']) and ('TOP 10' in (v['title'] or '')) and ('불러오는 중' not in v['text']) for v in six.values())
    chk('라이브 6종 랭킹(1층 3 + 2층 3) 실서버: 전부 오류 없음 · 로딩 멈춤 없음 · 제목/목록 정상', ok6, {k: (v['title'], v['rows'], v['err']) for k, v in six.items()})
    chk('라이브 1층/2층 분리: 1층 랭킹에 2층 닉네임 없음 · 2층 랭킹에 1층 닉네임 없음',
        ('승이' not in six['cabin_galaga']['text'] or '르나' in six['cabin_galaga']['text']) and ('르나' not in six['attic_galaga']['text']) and ('오두막' not in six['attic_galaga']['title']),
        {k: six[k]['text'] for k in ('cabin_galaga', 'attic_galaga')})

    # am67 종료 확인 유지(라이브)
    await pg.evaluate("() => { window.__WT.arcade.closeRank(); window.__WT.arcade.close(); window.__WT.arcade.open('galaga', { venue: 'cabin' }); }")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => document.getElementById('arcade-close').click()")
    await pg.wait_for_timeout(300)
    q = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브 am67 유지: 1층 갤러그 플레이 중 × → "게임을 중단할까요?" 확인 팝업(계속하기/중단하기) + 테스트 안내',
        q['quitConfirm'] and q['quitShown'] and q['quitTitle'] == '게임을 중단할까요?' and q['quitBtns'] == ['계속하기', '중단하기'] and '테스트·투명 모드는 랭킹에 저장되지 않아요' in q['quitSub'],
        {k: q.get(k) for k in ('quitConfirm', 'quitTitle', 'quitSub')})
    await pg.evaluate("() => document.getElementById('arcade-quit-continue').click()")
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(200)

    real_c = [c for c in cerrs if 'Failed to load resource' not in c]
    chk('라이브 데스크톱: pageerror 0 · console error 0 · 4xx/5xx 0 (arcade_score GET ' + str(len(rankreqs)) + '회 · ' + str(rankreqs[-3:]) + ')',
        len(errs) == 0 and len(real_c) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': real_c[:3], 'bad': bad[:5]})
    await ctx.close()

    # ---------------- 모바일 390×844 라이브 + 스크린샷
    ctx2, pg2, errs2, cerrs2, bad2, reqs2, rankreqs2 = await live_page(br, {'width': 390, 'height': 844}, mobile=True)
    await pg2.evaluate("() => window.__enterCabinForGame()")
    await pg2.wait_for_timeout(2500)
    await pg2.evaluate("() => window.__WT.arcade.openCabin('galaga')")
    await pg2.wait_for_timeout(900)
    await pg2.tap('#arcade-rank-btn')
    got2 = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0 && s.rankingLoading === false) ? s : null; }", 10, 0.08)
    li2 = await pg2.evaluate("() => ({ rows: Array.from(document.querySelectorAll('#arcade-rk-list .arc-rk-row')).map(r => (r.querySelector('.arc-rk-nick')||{}).textContent + ' / ' + (r.querySelector('.arc-rk-score')||{}).textContent), note: (document.querySelector('#arcade-rk-list .arc-rk-note')||{}).textContent || '' })")
    chk('라이브 모바일 390×844 · 1층 갤러그 랭킹 탭: 즉시 표시 · "🏆 1층 오두막 오락기 · 갤러그 TOP 10" · 르나 132550 · "불러오는 중" 아님',
        bool(got2) and got2['rankTitle'] == '🏆 1층 오두막 오락기 · 갤러그 TOP 10' and got2['rankingError'] is None
        and any('르나' in r and '132550' in r for r in li2['rows']) and li2['note'] == '' and got2['rankingLoading'] is False,
        {'title': got2 and got2['rankTitle'], 'rows': li2['rows'], 'note': li2['note']})
    await pg2.wait_for_timeout(500)
    os.makedirs(DL, exist_ok=True)
    await pg2.screenshot(path=DL + 'am68_cabin_galaga_fix.png')
    chk('라이브 스크린샷 저장: downloads/am68_cabin_galaga_fix.png', os.path.exists(DL + 'am68_cabin_galaga_fix.png') and os.path.getsize(DL + 'am68_cabin_galaga_fix.png') > 5000,
        os.path.getsize(DL + 'am68_cabin_galaga_fix.png') if os.path.exists(DL + 'am68_cabin_galaga_fix.png') else None)

    real_c2 = [c for c in cerrs2 if 'Failed to load resource' not in c]
    chk('라이브 모바일: pageerror 0 · console error 0 · 4xx/5xx 0', len(errs2) == 0 and len(real_c2) == 0 and len(bad2) == 0,
        {'errs': errs2[:3], 'cerrs': real_c2[:3], 'bad': bad2[:5]})
    await ctx2.close()

    await br.close(); await p.stop()
    ok = sum(1 for r in RES if r[1]); tot = len(RES)
    print(f'\n==== am68 LIVE 결과: {ok}/{tot} PASS ====', flush=True)
    for n, o, i in RES:
        if not o: print('  FAILED:', n, '|', str(i)[:300])
    return 0 if ok == tot else 1

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))

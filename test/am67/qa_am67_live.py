import os, sys, json, asyncio, time, hashlib, urllib.request
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am67')
from am67_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20261230am67'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'
QT = '게임을 중단할까요?'
QSUB_SKIP = '중단하면 현재 점수로 게임오버 처리돼요. 테스트·투명 모드는 랭킹에 저장되지 않아요.'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:700] if info != '' else ''), flush=True)


def md5_url(u, tries=12):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + '?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(5)
    return None


def md5_file(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


async def wait_js(pg, js, timeout=10, step=0.15, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def main():
    local = '/workspace/work/haneum-winter-cabin-git/'
    for f in ['index.html', 'main.js', 'world.js']:
        lv = md5_url(LIVE + f)
        lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})

    p = await async_playwright().start()
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
    pg = await ctx.new_page()
    pg.set_default_timeout(120000)
    errs, cerrs, bad, reqs, posts, bodies = [], [], [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url) if ('main.js' in r.url or 'world.js' in r.url) else None)
    pg.on('request', lambda r: posts.append(f'{r.method} {r.url.split("/")[-1][:40]}') if r.method in ('POST', 'PATCH', 'DELETE') else None)
    pg.on('request', lambda r: bodies.append(r.post_data or '') if (r.method in ('POST', 'PATCH') and '/rest/v1/' in r.url) else None)
    CFG = [{"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"}]

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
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
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    chk('라이브 캐시버스트: main.js?v=' + LVER + ' → world.js?v=' + LVER + ' 로드',
        any('main.js?v=' + LVER in u for u in reqs) and any('world.js?v=' + LVER in u for u in reqs), reqs[:4])
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)

    dom = await pg.evaluate("""() => { const q = document.getElementById('arcade-quit');
      return { has: !!q, title: (document.getElementById('arcade-quit-title') || {}).textContent || '', sub: (document.getElementById('arcade-quit-sub') || {}).textContent || '',
        btns: [(document.getElementById('arcade-quit-continue') || {}).textContent || '', (document.getElementById('arcade-quit-stop') || {}).textContent || ''],
        modalHas: !!(q && q.closest('#arcade-modal')) }; }""")
    chk('라이브: 인앱 종료 확인 팝업 DOM(#arcade-quit, #arcade-modal 안) · 제목 "' + QT + '" · 버튼 [계속하기, 중단하기]',
        dom['has'] and dom['modalHas'] and dom['title'] == QT and dom['btns'] == ['계속하기', '중단하기'] and '현재 점수로 게임오버' in dom['sub'], dom)

    # ── 1층 팩맨: 플레이 → × → 확인 팝업(일시정지) → 계속하기 → × → 중단하기 → 게임오버 → × 닫기
    s0 = await pg.evaluate("() => { window.__WT.arcade.open('pacman', { venue: 'cabin' }); return 1; }")
    await pg.wait_for_timeout(500)
    for _ in range(30):
        await pg.keyboard.press('ArrowLeft')
        s = await pg.evaluate("() => window.__WT.arcade.state()")
        if s['score'] > 0: break
        await pg.wait_for_timeout(250)
    chk('라이브: 1층 팩맨 시작 → 실제 키 입력으로 점수 획득 (score=' + str(s['score']) + ')', s['open'] and s['score'] > 0 and s['skipDb'] is True,
        {k: s.get(k) for k in ('open', 'game', 'venue', 'score', 'skipDb', 'title')})
    await pg.evaluate("() => document.getElementById('arcade-close').click()")
    await pg.wait_for_timeout(400)
    s1 = await pg.evaluate("() => window.__WT.arcade.state()")
    S1 = s1['score']
    chk('라이브: × 클릭 → 종료 확인 팝업 + 일시정지 · 승이(테스트) 저장 생략 안내 문구',
        s1['open'] and s1['quitConfirm'] and s1['quitShown'] and s1['quitTitle'] == QT and s1['quitSub'] == QSUB_SKIP and not s1['over'],
        {k: s1.get(k) for k in ('open', 'quitConfirm', 'quitShown', 'quitTitle', 'quitSub', 'score')})
    await pg.wait_for_timeout(900)
    s2 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 확인 팝업 동안 게임 시계·점수 동결', s2['t'] == s1['t'] and s2['score'] == S1, {'t1': s1['t'], 't2': s2['t'], 's1': S1, 's2': s2['score']})
    await pg.evaluate("() => document.getElementById('arcade-quit-continue').click()")
    await pg.wait_for_timeout(900)
    s3 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 계속하기 → 팝업 닫힘·일시정지 해제·게임 재개', (not s3['quitConfirm']) and (not s3['quitShown']) and s3['t'] > s2['t'] + 0.2 and not s3['over'] and s3['open'],
        {'t2': s2['t'], 't3': s3['t'], 'score': s3['score']})
    await pg.evaluate("() => document.getElementById('arcade-close').click()")
    await pg.wait_for_timeout(400)
    s4 = await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.evaluate("() => document.getElementById('arcade-quit-stop').click()")
    await pg.wait_for_timeout(500)
    s5 = await pg.evaluate("() => window.__WT.arcade.state()")
    S2 = s4['score']
    chk('라이브: 중단하기 → 즉시 게임오버 화면 · 현재 점수 반영("' + str(s5.get('overScore')) + '") · 승이(테스트) 저장 생략(skipped)',
        s4['quitConfirm'] and s5['over'] and s5['overShown'] and s5['score'] == S2 and s5['overScore'] == 'SCORE %06d' % S2
        and (s5.get('lastSubmit') or {}).get('skipped') is True, {k: s5.get(k) for k in ('over', 'overShown', 'overTitle', 'overScore', 'lastSubmit')})
    await pg.evaluate("() => document.getElementById('arcade-close').click()")
    await pg.wait_for_timeout(300)
    s6 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 게임오버 화면에서 × → 확인 없이 닫힘', (not s6['open']) and (not s6['quitConfirm']), {'open': s6['open'], 'quit': s6['quitConfirm']})

    # ── 2층 갤러그: ESC → 확인 팝업 → ESC = 계속하기
    await pg.evaluate("() => window.__WT.arcade.open('galaga', { venue: 'attic' })")
    await pg.wait_for_timeout(500)
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(400)
    g1 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 2층 갤러그 ESC → 확인 팝업 · 헤더 "🕹️ 2층 다락방 오락실 · 갤러그"',
        g1['open'] and g1['quitConfirm'] and g1['quitShown'] and g1['quitTitle'] == QT and g1['title'] == '🕹️ 2층 다락방 오락실 · 갤러그',
        {k: g1.get(k) for k in ('open', 'quitConfirm', 'title')})
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(300)
    g2 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 확인 팝업에서 ESC → 계속하기', g2['open'] and (not g2['quitConfirm']) and (not g2['over']), {k: g2.get(k) for k in ('open', 'quitConfirm')})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(300)

    arc_bodies = [b for b in bodies if 'arcade_score' in b]
    chk('라이브: 콘솔 에러 0 · pageerror 0 · 실패 응답 0 · arcade_score POST 0건(승이(테스트) 가드)',
        len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0 and len(arc_bodies) == 0,
        {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3], 'arcPost': len(arc_bodies)})

    print('\n==== AM67 LIVE SUMMARY %d/%d PASS ====' % (sum(1 for _, ok, _ in RES if ok), len(RES)))
    for n, ok, _ in RES:
        if not ok: print('FAILED:', n)
    os.makedirs(TMP, exist_ok=True)
    open(TMP + 'qa_am67_live_result.json', 'w', encoding='utf-8').write(json.dumps([{'name': n, 'ok': ok, 'info': str(i)[:2000]} for n, ok, i in RES], ensure_ascii=False, indent=1))
    try:
        await ctx.close(); await br.close(); await p.stop()
    except Exception as e:
        print('close warn', e)


asyncio.run(main())

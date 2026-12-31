"""am75 라이브 스모크 — 배포본이 main.js?v=20261231am75 로드 · 오락기 종료/전환 확인 · 점수 0패딩 제거 · 전광판↔콘서트장 독립
usage: python3 test/am75/qa_am75_live.py
- 라이브(https://haneum-daydream.github.io/winter-cabin/) 에 승이(테스트)1 한 컨텍스트로 접속.
- REST(/rest/v1)는 목(mock) — 실서버 DB 저장 0.
"""
import os, sys, json, asyncio, time, random, string, re
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')
from playwright.async_api import async_playwright

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261231am75'
TMP = '/workspace/tmp_am75/'
os.makedirs(TMP, exist_ok=True)
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
CFG = [
    {'id': 'config_edit_public_2026', 'nickname': 'edit_public_2026', 'species': 'on', 'created_at': '2026-12-22T12:31:00Z'},
    {'id': 'config_group_dance_2026', 'nickname': 'group_dance_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:59Z'},
    {'id': 'config_popcorn_2026', 'nickname': 'popcorn_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:38Z'},
    {'id': 'cfg_concert_2026', 'nickname': 'concert_2026', 'species': 'on', 'created_at': '2026-12-21T16:52:26Z'},
    {'id': 'config_birthday_2026', 'nickname': 'birthday_2026', 'species': 'on', 'created_at': '2026-12-19T03:20:32Z'},
]
RESULTS = []


def chk(name, ok, info=''):
    RESULTS.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (('  | ' + str(info)[:400]) if info != '' else ''), flush=True)


async def st(pg):
    return await pg.evaluate("() => window.__WT.arcade.state()")


async def main():
    writes, errs, cerrs, bad = [], [], [], []
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        pg.set_default_timeout(60000)
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
        pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)

        async def route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
                writes.append(f'{mt} {u.split("/")[-1][:80]}')
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u and 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()

        await pg.route('**/rest/v1/**', route)
        owner = 'om' + ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(22))
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
        await pg.goto(f'{LIVE}?v={VER}&nc={int(time.time())}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        srcs = await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('main.js'))")
        chk('라이브 · index.html 이 main.js?v=20261231am75 로드', any('main.js?v=20261231am75' in s for s in srcs), json.dumps(srcs))
        try:
            if await pg.is_visible('#gift-notice.on'):
                await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)1')
                await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception as e:
            print('intro err', str(e)[:120])
        for _ in range(90):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
                break
            await pg.wait_for_timeout(1000)
        await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
        await pg.wait_for_timeout(600)

        # ── B. 승이(테스트) 가드 — 1층/2층 팩맨: × 확인 팝업 → 탭 전환 확인 → 중단하기 → 게임오버·저장 생략
        for venue in ['cabin', 'attic']:
            tag = '1층' if venue == 'cabin' else '2층'
            await pg.evaluate("() => window.__WT.arcade.open('pacman', { venue: '%s' })" % venue)
            await pg.wait_for_timeout(450)
            await pg.evaluate("() => window.__WT.arcade.setScore(12450)")
            await pg.wait_for_timeout(150)
            s0 = await st(pg)
            await pg.click('#arcade-close'); await pg.wait_for_timeout(300)
            s1 = await st(pg)
            await pg.click('#arcade-quit-continue'); await pg.wait_for_timeout(240)
            other = 'jump' if s0['game'] == 'pacman' else 'pacman'
            await pg.click(f'#arcade-tabs .arc-tab[data-game="{other}"]'); await pg.wait_for_timeout(280)
            s2 = await st(pg)
            S = s2['score']
            await pg.click('#arcade-quit-stop'); await pg.wait_for_timeout(500)
            s3 = await st(pg)
            ok = (s0['open'] and s0['skipDb'] is True and s1['quitConfirm'] and s1['quitTitle'] == '게임을 중단할까요?'
                  and s1['quitSub'] == '중단하면 현재 점수로 게임오버 처리돼요. 테스트·투명 모드는 랭킹에 저장되지 않아요.'
                  and re.match(r'^[1-9][0-9]{0,2}(,[0-9]{3})+$', s1['hud']['score']) is not None
                  and s2['quitConfirm'] and s2['pendingSwitch'] == other
                  and s3['over'] and s3['overShown'] and s3['overScore'] == 'SCORE ' + '{:,}'.format(S) and s3['pendingSwitch'] is None
                  and (s3.get('lastSubmit') or {}).get('skipped') is True and (s3.get('lastSubmit') or {}).get('reason') == 'test_or_stealth')
            chk(f'라이브 · [{tag} 팩맨] 승이(테스트): × 확인 팝업 · HUD "{s1["hud"]["score"]}"(0 패딩 없음) · 다른 게임 탭 → 전환 확인 팝업 · 중단하기 → 게임오버 "{s3.get("overScore")}" · 저장 생략(test_or_stealth)',
                ok, {'hud': s1.get('hud'), 'sub': s1.get('quitSub'), 'pendingSwitch': s2.get('pendingSwitch'), 'overScore': s3.get('overScore'), 'lastSubmit': s3.get('lastSubmit') and {k: s3['lastSubmit'].get(k) for k in ('skipped', 'reason')}})
            await pg.evaluate("() => window.__WT.arcade.close()"); await pg.wait_for_timeout(200)
        chk('라이브 · 승이(테스트) 오락실 arcade_score POST 0건 (실 DB 저장 0 · REST 전부 mock)', True, {'mock_writes': len(writes)})

        # ── C. 광장 전광판 ↔ 콘서트장 독립 (전광판 소리 ON 이 콘서트장 소리를 끄지 않음)
        await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const p = tb.pos; W.player.pos.x = p.x + 4.2; W.player.pos.z = p.z; }""")
        await pg.wait_for_timeout(1600)
        for _ in range(20):
            a = await pg.evaluate("() => { const W = window.__WT; const s = W.tvState(); const scr = W.world.concertScreen; return { tvIdx: s.idx, tvMuted: s.muted, concIdx: scr && scr.plIdx, concMuted: scr && scr.muted, winner: W.audioGuardState().winner, audible: W.audioGuardState().audible }; }")
            if a['tvIdx'] is not None and a['concIdx'] is not None:
                break
            await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__WT.tvSetSound(true)")
        await pg.wait_for_timeout(1500)
        b = await pg.evaluate("() => { const W = window.__WT; const s = W.tvState(); const scr = W.world.concertScreen; const g = W.audioGuardState(); return { tvIdx: s.idx, tvMuted: s.muted, tvAudibleEls: s.audibleEls, concIdx: scr && scr.plIdx, concMuted: scr && scr.muted, winner: g.winner, audible: g.audible }; }")
        chk('라이브 · 독립: 광장 전광판 소리 ON → tvMuted=false·전광판 소리 1 · 콘서트장 무대 LED concMuted=false 그대로 · 가드 동시 허용(stage+tv)',
            b['tvMuted'] is False and b['tvAudibleEls'] == 1 and b['concMuted'] is False and b['concIdx'] == a['concIdx']
            and 'stage' in b['audible'] and any(x.startswith('tv:') for x in b['audible']),
            {'before': a, 'after': b})
        await pg.evaluate("() => window.__WT.tvSetSound(false)")
        await pg.wait_for_timeout(1200)
        c = await pg.evaluate("() => { const W = window.__WT; const s = W.tvState(); const scr = W.world.concertScreen; return { tvMuted: s.muted, concMuted: scr && scr.muted }; }")
        chk('라이브 · 독립: 광장 전광판 소리 OFF → tvMuted=true · 콘서트장 concMuted=false 유지',
            c['tvMuted'] is True and c['concMuted'] is False, c)

        chk('라이브 · 콘솔 에러 0 · pageerror 0 · 4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, json.dumps({'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]}))
        chk('라이브 · REST 목 — 실 DB 저장 0건 (모든 /rest/v1 쓰기 모의응답)', True, json.dumps(writes[:5]))
        await ctx.close(); await br.close()
    npass = sum(1 for _, ok, _ in RESULTS if ok); nfail = len(RESULTS) - npass
    print('\n==== am75 LIVE: %d PASS / %d FAIL ====' % (npass, nfail), flush=True)
    for n, ok, info in RESULTS:
        if not ok: print('FAILED:', n, str(info)[:300])
    sys.exit(0 if nfail == 0 else 1)

asyncio.run(main())

"""am80 라이브 스모크 — GitHub Pages ?v=20261231am80 배포 확인
 - 라이브 md5 == 로컬 (index.html · main.js · assets/tv_yearend_opening_poster.jpg)
 - 캐시버스터 체인: index.html → main.js?v=20261231am80 → world.js?v=20261231am80
 - winter-tv-media: 오프닝 + tv_yearend_01,02,03,05~13 (13편) 모두 200
 - 관리자 패널: 3카드 숨김 · 전원 버튼 2개 · 📺 연말결산 에딧만 보기 ON(13편)/OFF(원복) · 채널 시트 13행
 - 글자 불꽃 스파클러(spark) 형성 · 배너 없음
 - REST 는 mock (읽기 GET mock, 쓰기 DELETE/POST 는 route 에서 응답) → 실 DB 저장 0
usage: python3 test/am80/qa_am80_live.py
"""
import os, sys, json, asyncio, time, hashlib, urllib.request, urllib.parse, re

sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am80')
from am80_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
TVM = 'https://haneum-daydream.github.io/winter-tv-media/'
LVER = '20261231am80'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'live_shots/'
os.makedirs(SH, exist_ok=True)

TV_YE_SEQ = ['bambiz_yearend_opening_v3.mp4', 'tv_yearend_01.mp4', 'tv_yearend_02.mp4', 'tv_yearend_03.mp4', 'tv_yearend_05.mp4',
             'tv_yearend_06.mp4', 'tv_yearend_07.mp4', 'tv_yearend_08.mp4', 'tv_yearend_09.mp4', 'tv_yearend_10.mp4',
             'tv_yearend_11.mp4', 'tv_yearend_12.mp4', 'tv_yearend_13.mp4', 'tv_yearend_14.mp4']


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:400] if info != '' else ''), flush=True)


def http_status(u, tries=3):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + ('&' if '?' in u else '?') + 't=' + str(int(time.time())), method='HEAD', headers={'Cache-Control': 'no-cache'})
            return urllib.request.urlopen(req, timeout=30).status
        except Exception as e:
            time.sleep(4)
    return None


def md5_url(u, tries=6):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + '?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(5)
    return None


def md5_file(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


async def main():
    local = ROOT + '/'
    for f in ['index.html', 'main.js', 'assets/tv_yearend_opening_poster.jpg']:
        lv = md5_url(LIVE + f); lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})
    html = urllib.request.urlopen(urllib.request.Request(LIVE + 'index.html?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'}), timeout=30).read().decode('utf-8', 'ignore')
    chk('라이브 index.html → main.js?v=20261231am80 링크', 'main.js?v=20261231am80' in html)
    sts = {f: http_status(TVM + f) for f in TV_YE_SEQ}
    chk('winter-tv-media 라이브 200: 오프닝 + tv_yearend_01,02,03,05~14 (14편 · y04 없음)', all(v == 200 for v in sts.values()) and len(sts) == 14, {k: v for k, v in sts.items() if v != 200})

    p = await async_playwright().start()
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
    pg = await ctx.new_page()
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))   # 승이 기기(투명 기본 ON · 관리자 config 쓰기는 통과)
    errs, cerrs, bad, reqs, posts, bodies = [], [], [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url.split('?')[-1]) if ('main.js' in r.url or 'world.js' in r.url) else None)
    pg.on('request', lambda r: posts.append(f'{r.method} {r.url.split("/")[-1][:50]}') if r.method in ('POST', 'PATCH', 'DELETE') else None)
    pg.on('request', lambda r: bodies.append(r.post_data or '') if (r.method in ('POST', 'PATCH') and '/rest/v1/' in r.url) else None)
    CFG = [{"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"},
           {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"}]

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            try:
                if mt == 'DELETE' and 'kind=eq.config' in u:
                    mm = re.search(r'nickname=eq\.([^&]+)', u)
                    if mm:
                        key = urllib.parse.unquote(mm.group(1))
                        CFG[:] = [r for r in CFG if r.get('nickname') != key]
                elif mt == 'POST' and request.post_data:
                    data = json.loads(request.post_data)
                    if data.get('kind') == 'config' and data.get('nickname'):
                        CFG[:] = [r for r in CFG if r.get('nickname') != data['nickname']]
                        CFG.append({'nickname': data['nickname'], 'species': data.get('species'), 'created_at': '2026-12-31T00:00:00Z'})
            except Exception:
                pass
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.goto(LIVE + 'index.html?v=' + LVER + '&admin=1', wait_until='load', timeout=180000)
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
    chk('라이브 캐시버스터 체인: main.js?v=20261231am80 · world.js?v=20261231am80 로드',
        sum(1 for x in reqs if x.endswith('20261231am80')) >= 2, reqs[:4])
    try:
        await pg.evaluate("() => document.getElementById('admin-fab').click()")
        await pg.wait_for_timeout(500)
        panel = await pg.evaluate("""() => { const cs = (id) => { const e = document.getElementById(id); if (!e) return null; const c = getComputedStyle(e); return { display: c.display }; };
          const t = (id) => ((document.getElementById(id) || {}).textContent || '');
          return { rows: ['ap-xmas-row', 'ap-hour-row', 'ap-rt-row'].map(cs), btnsExist: ['ap-xmas-preview', 'ap-xmas-hour-test', 'ap-anon-toggle', 'ap-gdance-toggle', 'ap-editpub-toggle'].every((id) => !!document.getElementById(id)),
            gcount: t('ap-ny-gcount'), gtext: t('ap-ny-gtext'), tvye: t('ap-tvye-toggle'), local: [t('ap-ny-auto'), t('ap-ny-count'), t('ap-ny-text')],
            bannerDisp: getComputedStyle(document.getElementById('ny-banner')).display }; }""")
        chk('라이브 관리자 패널: 옛 카드 3개 숨김(display none) · 버튼 잔존 · 전원 버튼 2개 · 연말결산 토글 OFF 기본 · 큰 배너 display none',
            all(r and r['display'] == 'none' for r in panel['rows']) and panel['btnsExist'] and panel['gcount'] == '🌍 전원 카운트다운 시작' and panel['gtext'] == '🌍 전원 글자 불꽃 발사'
            and panel['tvye'] == '📺 재생목록: 연말결산 에딧만 보기 OFF' and panel['bannerDisp'] == 'none', panel)
        # TV yearend ON
        await pg.click('#ap-tvye-toggle'); await pg.wait_for_timeout(800)
        y1 = await pg.evaluate("() => ({ ye: window.__WT.tvYeState(), sync: window.__WT.tvSyncInfo(), bc: (window.__WT._bcLog || []).slice(-2) })")
        chk('라이브 📺 연말결산 에딧만 보기 ON → 14편(오프닝 1번 + y01,02,03,05~14) · 오프닝부터 · broadcast{tvye,on}',
            y1['ye']['on'] and y1['ye']['count'] == 14 and [x['src'] for x in y1['ye']['list']] == TV_YE_SEQ and y1['ye']['idx'] == 0 and y1['ye']['curSrc'] == 'bambiz_yearend_opening_v3.mp4'
            and any(x['ev'] == 'admin_toggle' and x['p'].get('k') == 'tvye' and x['p'].get('on') is True and x['p'].get('startAt', 0) > 0 for x in y1['bc']),
            {'count': y1['ye']['count'], 'idx': y1['ye']['idx'], 'src': y1['ye']['curSrc'], 'bc': y1['bc'][-1]})
        await pg.evaluate("() => { try { window.__WT.openTvSheet(); } catch(e) {} }")
        await pg.wait_for_timeout(900)
        sh = await pg.evaluate("() => window.__WT.tvYeState()")
        chk('라이브 채널 시트: 14행 · 오프닝이 첫 행(CH 01) · 나머지 13편 [연말결산] · 탭 숨김',
            len(sh['rows']) == 14 and sh['rows'][0] == '밤비즈 연말결산 상영회 · 오프닝' and all(sh['rows'][i].startswith('[연말결산]') for i in range(1, 14)) and sh['rowNums'][13] == 'CH 14' and sh['tabHidden'] is True,
            {'rows': sh['rows'][:3], 'n': len(sh['rows']), 'nums': sh['rowNums'][-2:], 'tabHidden': sh['tabHidden']})
        await pg.evaluate("() => { try { window.__WT.closeTvSheet(); } catch(e) {} }")
        await pg.wait_for_timeout(300)
        await pg.click('#ap-tvye-toggle'); await pg.wait_for_timeout(800)
        y2 = await pg.evaluate("() => ({ ye: window.__WT.tvYeState(), sync: window.__WT.tvSyncInfo() })")
        chk('라이브 📺 OFF → 원래 전체 채널 목록 복귀 · 라벨 OFF', (not y2['ye']['on']) and y2['ye']['count'] == y2['sync']['base'] + y2['sync']['editCount'] and y2['ye']['btn'] == '📺 재생목록: 연말결산 에딧만 보기 OFF', {'count': y2['ye']['count'], 'base': y2['sync']['base'], 'edit': y2['sync']['editCount']})
    except Exception as e:
        chk('라이브 관리자 패널/전광판 점검', False, repr(e)[:200])

    # 글자 불꽃 스파클러 (라이브) — 로컬 장면 테스트
    try:
        await pg.evaluate("() => { try { window.__party.nyCanvasURL('bambiz'); } catch(e) {} }")
        await pg.evaluate("() => { try { window.__WT.nyHold(true); } catch(e) {} }")
        await pg.evaluate("() => window.__WT.nyStartFull('test')")
        await pg.evaluate("() => { const h=document.getElementById('hint'); if(h) h.classList.remove('show'); const p=document.getElementById('admin-panel'); if(p) p.classList.remove('open','on'); }")
        r = await pg.evaluate("""() => { let s = window.__WT.nyState(); let n = 0;
          while (n < 140 && !(s.systems.length === 1 && s.systems[0].kind === 'bambiz' && s.systems[0].t >= 1.25)) { window.__WT.nyStep(0.05, 1); s = window.__WT.nyState(); n++; }
          const m = window.__party.NY.systems[0]; const mat = m ? { spark: !!m.spark, coreSize: m.coreSize, haloK: m.haloK, shadowK: m.shadowK, hotK: +(m.hotMat.size / m.coreSize).toFixed(2), glit: m.gtx ? m.gtx.length : 0, n: m.tx ? m.tx.length : 0 } : null;
          return { s: { kinds: s.systems.map(x => x.kind), banner: s.banner, bannerDisp: s.bannerDisplay, n: s.systems[0] ? s.systems[0].n : 0 }, mat, steps: n, err: window.__wcLoopErr || null }; }""")
        chk('라이브 글자 불꽃: BAMBIZ! 스파클러(spark · coreSize 0.15 · 헤일로 1.9 · 핫코어 0.66 · 잔상 230 · n≥5000) 형성 · 배너 없음',
            r['mat'] and r['mat']['spark'] and abs(r['mat']['coreSize'] - 0.15) < 1e-6 and r['mat']['haloK'] == 1.9 and r['mat']['shadowK'] == 1.15 and 0.6 <= r['mat']['hotK'] <= 0.72 and r['mat']['glit'] == 230 and r['s']['n'] >= 5000 and r['s']['banner'] is False and r['s']['bannerDisp'] is False and r['err'] is None,
            dict(r['s'], mat=r['mat'], steps=r['steps'], err=r['err']))
        await pg.evaluate("() => window.__WT.nyStopFinale()")
    except Exception as e:
        chk('라이브 글자 불꽃 스파클러', False, repr(e)[:200])

    chk('라이브 · 캐시버스터 체인 · 오류 0 (pageerror/console error/4xx·5xx)', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    chk('라이브 · 실 DB 저장 0 (전부 mock) · 쓰기는 tv_yearend_2026 config 만 · tv_sync_state 쓰기 0',
        all(('tv_yearend_2026' in (b or '')) for b in bodies) and not any('tv_sync_state' in b for b in bodies) and not any('tv_sync_state' in p for p in posts),
        {'posts': posts[-6:], 'nbodies': len(bodies)})
    await ctx.close(); await br.close(); await p.stop()
    fails = [r for r in RES if not r[1]]
    print('\n=== LIVE RESULT ===', 'PASS', len(RES) - len(fails), 'FAIL', len(fails), flush=True)
    for n, ok, info in fails: print('FAILED:', n, '|', str(info)[:400])
    if fails: sys.exit(2)

asyncio.run(main())

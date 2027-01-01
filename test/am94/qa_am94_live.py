"""am95? no — am94 라이브 스모크 QA (GitHub Pages 실주소)
usage: python3 test/am94/qa_am94_live.py
- 실 DB 쓰기 0: /rest/v1/** 는 local 과 같은 mock 으로 가로챈다
- 라이브에서 기본 상태(광장 BGM 19곡 재생·전광판/콘서트장 소리 OFF) · 미니 필 · 세로TV 16편 · 소원 비번 UI 확인
"""
import os, sys, json, asyncio, hashlib, urllib.request
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import launch, WS_BLOCK
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'
LVER = '20270101am94'
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
OUT = ROOT + '/test/am94/'
SHOT = '/workspace/work/_am94/shots/'
RES = []
def chk(name, ok, info=''):
    RES.append((name, bool(ok), str(info)[:900]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:500] if info != '' else ''), flush=True)

def head(u):
    try:
        rq = urllib.request.Request(u, method='HEAD', headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(rq, timeout=20) as r: return r.status
    except Exception as e: return str(e)[:60]

async def _mock(route, request):
    u = request.url; mt = request.method
    if '/rest/v1/' not in u: await route.continue_(); return
    if 'kind=eq.config' in u:
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'}); return
    await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})

async def main():
    # 정적 파일 / 미디어 200
    for f in ('index.html', 'main.js', 'world.js'):
        rq = urllib.request.Request(f'{LIVE}{f}?v={LVER}', headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(rq, timeout=30) as r: remote = hashlib.md5(r.read()).hexdigest()
        loc = hashlib.md5(open(os.path.join(ROOT, f), 'rb').read()).hexdigest()
        chk(f'라이브 md5 일치: {f}', loc == remote, f'local={loc[:10]} remote={remote[:10]}')
    ok = 0; bad = []
    for fn in sorted(os.listdir(os.path.join(ROOT, 'assets/bgm_album'))):
        if fn.endswith('.mp3'):
            s = head(f'{LIVE}assets/bgm_album/{fn}')
            if s == 200: ok += 1
            else: bad.append((fn, s))
    chk('라이브 HTTP 200: bgm_album 19곡', ok == 19, bad)
    ok = 0; bad = []
    for n in (13, 14, 15, 16):
        s1 = head(f'{LIVE}assets/tv_vertical_{n}_poster.jpg'); s2 = head(f'https://haneum-daydream.github.io/winter-tv-media/tv_vertical_{n}.mp4')
        if s1 == 200 and s2 == 200: ok += 1
        else: bad.append((n, s1, s2))
    chk('라이브 HTTP 200: tv_vertical_13~16 포스터 + 영상(winter-tv-media)', ok == 4, bad)
    # 라이브 브라우저
    async with async_playwright() as p:
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        errs, cerrs, badr = [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
        pg.on('response', lambda r: badr.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '127.0.0.1' in r.url) else None)
        await pg.route('**/rest/v1/**', _mock)
        await pg.add_init_script(WS_BLOCK)
        await pg.goto(f'{LIVE}?v={LVER}', wait_until='domcontentloaded', timeout=180000)
        await pg.wait_for_timeout(3200)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception as e:
            print('intro err', e)
        await pg.wait_for_timeout(2600)
        try:
            if await pg.is_visible('#update-notice-modal.open'): await pg.click('#un-close'); await pg.wait_for_timeout(300)
        except Exception: pass
        good = 0
        for i in range(70):
            s = await pg.evaluate("() => window.__wcBgm ? window.__wcBgm.state() : null")
            if s and s['musicOn'] and s['paused'] is False and s['muted'] is False: good += 1
            else: good = 0
            if good >= 3: break
            await pg.wait_for_timeout(300)
        await pg.wait_for_timeout(700)
        st = await pg.evaluate("""() => ({ bgm: window.__wcBgm.state(), radio: window.__wcBgm.radio(), order: window.__wcBgm.orderCheck(),
            audio: window.__WT.outdoorAudioState(), guard: window.__WT.audioGuardState(),
            pill: (() => { const el = document.getElementById('bgm-now-pill'); const r = el.getBoundingClientRect(); return { hidden: el.hidden, title: document.getElementById('bgm-now-title').textContent, x: r.x, y: r.y, w: r.width, h: r.height }; })(),
            vtv: window.__WT.verticalTvList().length, vtvLast: window.__WT.verticalTvList()[15],
            pw: (() => { const el = document.getElementById('wish-pw'); return el ? { type: el.type, hint: (document.querySelector('.wish-pwhint') || {}).textContent || '' } : null; })(),
            sheet: window.__wcBgm.sourceTracks().length })""")
        b, a = st['bgm'], st['audio']
        chk('라이브1: 광장 BGM 19곡 재생 중(기본 ON)', b['musicOn'] and b['paused'] is False and b['muted'] is False and str(b['src']).startswith('bgm_album/') and st['sheet'] == 19, f"{b['title']} {b['src']} ct={b['currentTime']}")
        chk('라이브2: 19곡 셔플 라디오 동기화(라디오 total 3414.87)', st['order']['n'] == 19 and st['order']['unique'] == 19 and st['order']['sameSet'] and st['radio']['sync'] is True and abs(st['radio']['totalSec'] - 3414.87) < 0.2, st['order'])
        chk('라이브3: 전광판·콘서트장 소리 기본 OFF · source bgm', a['tvMuted'] is True and a['concMuted'] is True and a['concSoundUserOn'] is False and a['source'] == 'bgm' and st['guard']['winner'] == 'bgm', {'tvMuted': a['tvMuted'], 'concMuted': a['concMuted'], 'source': a['source']})
        chk('라이브4: 미니 필 표시 · 현재 곡 제목 일치', st['pill']['hidden'] is False and st['pill']['title'] == b['title'], st['pill'])
        chk('라이브5: 실제 소리 요소 1개(겹침 0)', len(st['guard']['audible']) <= 1, st['guard']['audible'])
        chk('라이브6: 세로형 TV 목록 16편(13~16 포함)', st['vtv'] == 16 and st['vtvLast']['title'].startswith('2026 무대 연말결산'), st['vtvLast'])
        chk('라이브7: 소원 비번 입력칸(password·안내 문구) 존재', st['pw'] and st['pw']['type'] == 'password' and '수정·삭제 시 사용 / 소원은 모두에게 공개돼요' in st['pw']['hint'], st['pw'])
        await pg.screenshot(path=SHOT + 'live_default.png')
        chk('라이브8: pageerror 0 · console error 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(badr) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': badr[:3]})
        await ctx.close(); await br.close()
    ok = sum(1 for _, o, _ in RES if o)
    print(f'\n=== RESULT am94 live: {ok}/{len(RES)} PASS ===')
    json.dump([{'name': n, 'ok': o, 'info': i} for n, o, i in RES], open(OUT + 'qa_am94_live.json', 'w'), ensure_ascii=False, indent=1)

asyncio.run(main())

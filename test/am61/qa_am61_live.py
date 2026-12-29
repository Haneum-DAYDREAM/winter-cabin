import os, sys, json, asyncio, time, hashlib, urllib.request
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am61')
from am61_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261230am61'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'
IPHONE_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1'
VOL_LOCK_JS = "(() => { try { Object.defineProperty(HTMLMediaElement.prototype, 'volume', { get() { return 1; }, set(v) {}, configurable: true }); window.__volLockEmu = true; } catch (e) {} })();"


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:500] if info != '' else ''), flush=True)


def md5_url(u, tries=8):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + '?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(5)
    return None


def md5_file(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def all_locked(els):
    return bool(els) and all(e.get('rate') == 1 and e.get('def') == 1 and e.get('pp') is True for e in els)


async def main():
    local = '/workspace/work/haneum-winter-cabin-git/'
    for f in ['index.html', 'main.js', 'world.js']:
        lv = md5_url(LIVE + f)
        lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})

    p = await async_playwright().start()
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=IPHONE_UA)
    pg = await ctx.new_page()
    errs, cerrs, bad, reqs = [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url) if ('main.js' in r.url or 'world.js' in r.url) else None)
    CFG = [{"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"}]

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script(VOL_LOCK_JS)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))
    await pg.goto(LIVE + 'index.html?v=' + VER, wait_until='load', timeout=180000)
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
    chk('라이브 캐시버스트: index.html → main.js?v=20261230am61 → world.js?v=20261230am61 로드',
        any('main.js?v=20261230am61' in u for u in reqs) and any('world.js?v=20261230am61' in u for u in reqs), reqs[:4])

    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.evaluate("() => window.__WT.audioUnlockPulse(true)")
    await pg.wait_for_timeout(1200)

    # A. 피치 잠금 · 컨텍스트
    st = await pg.evaluate("() => window.__WT.am61State()")
    chk('라이브 am61: 아이폰 UA(volume 잠금) · sfxCtx running · metaRate == sampleRate',
        st['ios'] is True and st['iphoneVolLocked'] is True and st['ctx'] and st['ctx']['state'] == 'running' and st['ctx']['rate'] == st['ctx']['metaRate'], st['ctx'])
    chk('라이브 am61: 모든 DOM video/audio 및 추적 미디어가 playbackRate 1 · defaultPlaybackRate 1 · preservesPitch true',
        all_locked(st['els']) and all_locked(st['trackedEls']) and st['tracked'] >= 3,
        {'n': len(st['els']), 'tracked': st['tracked'], 'bad': [e for e in st['els'] if not (e['rate'] == 1 and e['def'] == 1 and e['pp'] is True)][:3]})

    # B. 배속 오염 복구
    await pg.evaluate("() => { const a = window.__WT.carolEl(); a.playbackRate = 1.4; a.defaultPlaybackRate = 1.25; a.preservesPitch = false; }")
    await pg.wait_for_timeout(600)
    b1 = await pg.evaluate("() => { const a = window.__WT.carolEl(); return { rate: a.playbackRate, def: a.defaultPlaybackRate, pp: a.preservesPitch }; }")
    chk('라이브 am61: 캐럴 <audio> 배속/피치 오염 → 즉시 1/1/true 복구', b1['rate'] == 1 and b1['def'] == 1 and b1['pp'] is True, b1)

    # C. 샘플레이트 변화 → 컨텍스트 + 무대 LED 재구성
    cv = None
    for _ in range(40):
        cv = await pg.evaluate("() => { const s = window.__WT.world.concertScreen; const v = s && s.video; return v ? { has: true, rs: v.readyState, paused: v.paused, src: String(v.src).split('/').pop() } : { has: false }; }")
        if cv and cv.get('has') and cv.get('rs', 0) >= 1: break
        await pg.wait_for_timeout(500)
    chk('라이브 am61: 무대 전광판 <video> 준비됨', bool(cv and cv.get('has')), cv)
    await pg.evaluate("() => { window.__WT.world.concertScreen.video.__t = 'before'; window.__WT.carolEl().__t = 'before'; }")
    st0 = await pg.evaluate("() => window.__WT.am61State()")
    alt = 48000 if st0['ctx']['metaRate'] == 44100 else 44100
    r = await pg.evaluate("(nr) => window.__WT.am61SimulateRateChange(nr)", alt)
    await pg.wait_for_timeout(900)
    st1 = await pg.evaluate("() => window.__WT.am61State()")
    cv2 = await pg.evaluate("() => { const s = window.__WT.world.concertScreen; const v = s && s.video; return v ? { tag: v.__t || null, src: String(v.src).split('/').pop(), paused: v.paused, rate: v.playbackRate, pp: v.preservesPitch } : null; }")
    chk('라이브 am61: 샘플레이트 변화 감지 → 컨텍스트 재생성(ctxRef 변경 · rebuilds +1) · 무대 LED 새 엘리먼트 교체',
        r is True and st1['rebuilds'] == st0['rebuilds'] + 1 and st1['ctxRef'] != st0['ctxRef'] and cv2 and cv2['tag'] is None and cv2['rate'] == 1 and cv2['pp'] is True and cv2['src'] == cv['src'],
        {'r': r, 'reason': st1['lastRebuildReason'], 'ctx': st1['ctx'], 'cv2': cv2})
    cs2 = None
    for _ in range(40):
        cs2 = await pg.evaluate("() => { const c = window.__WT.concAudioState(); const v = window.__WT.world.concertScreen.video; return { ...c, vpaused: v ? v.paused : null }; }")
        if cs2 and cs2.get('attached') and cs2.get('sharedCtx'): break
        await pg.wait_for_timeout(300)
    chk('라이브 am61: 새 전광판 <video> 가 새 sfxCtx 에 다시 묶이고 gain 유지 · 이어 재생 · 콘솔 오류 0',
        cs2.get('attached') is True and cs2.get('sharedCtx') is True and cs2.get('vpaused') is False and not errs and not cerrs,
        {'attached': cs2.get('attached'), 'gain': cs2.get('gain'), 'muted': cs2.get('muted'), 'errs': errs[:2], 'cerrs': cerrs[:2]})

    # D. 다락방 캐롤: 재구성 + 이어 재생 + GainNode 유지
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1500)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(3000)
    cd = await pg.evaluate("() => ({ s: window.__WT.atticCarolState(), d: window.__WT.carolDuckState() })")
    chk('라이브 am61: 다락방 캐롤 재생 · GainNode(MediaElementSource) 묶임 · gain > 0',
        cd['s']['paused'] is False and cd['d']['gainAttached'] is True and cd['d']['gainCtx'] == 'running' and (cd['d']['gain'] or 0) > 0.02,
        {'s': cd['s'], 'd': {k: cd['d'].get(k) for k in ('gainAttached', 'gainCtx', 'gain')}})
    st2 = await pg.evaluate("() => window.__WT.am61State()")
    alt2 = 48000 if st2['ctx']['metaRate'] == 44100 else 44100
    await pg.evaluate("(nr) => window.__WT.am61SimulateRateChange(nr)", alt2)
    ok2 = None
    for _ in range(40):
        await pg.wait_for_timeout(300)
        ok2 = await pg.evaluate("() => { const s = window.__WT.atticCarolState(); const d = window.__WT.carolDuckState(); const el = window.__WT.carolEl(); return { paused: s.paused, t: s.t, idx: s.idx, gainAttached: d.gainAttached, gain: d.gain, tag: el.__t || null, rate: el.playbackRate, pp: el.preservesPitch }; }")
        if ok2['paused'] is False and ok2['t'] > 0.8 and ok2['gainAttached']: break
    chk('라이브 am61: 다락방 재구성 뒤에도 캐롤 새 엘리먼트로 이어 재생 · GainNode 유지 · 1/true',
        ok2['paused'] is False and ok2['gainAttached'] is True and (ok2['gain'] or 0) > 0.02 and ok2['rate'] == 1 and ok2['pp'] is True and ok2['tag'] is None, ok2)
    chk('라이브 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'\n==== am61 LIVE: {npass}/{len(RES)} PASS ====', flush=True)
    for n, ok, info in RES:
        if not ok: print('FAILED:', n, '|', str(info)[:300], flush=True)

asyncio.run(main())

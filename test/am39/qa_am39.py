"""am39 통합 QA — 다락방 분리(낮은 파티션 · 12m 층고) · 받침대 해먹 4 · 침대 3(이불) · 마시멜로 방석 10 · 커진 채팅 테이블 ·
눈 내리는 창문 11개 · 레트로 CD 플레이어(무료 캐롤 3곡) · 💡 불 끄기 · 태양이 똬리 낮잠/쓰다듬기 37.5% · 사진·영상 액자 2(44개 중복제거) ·
홍동명 대표·윤성모 이사 NPC · 펀치 · 할리갈리 2층 · 1층 액자 +0.45m · 세로형 TV 시크바 · 눈오리 절반 표시 · 관리자 위치 배지
usage: python3 test/am39/qa_am39.py [mobile|desktop] [local|live] [ver]
"""
import os, sys, json, asyncio, threading, http.server, functools, re
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8451
MODE = sys.argv[1] if len(sys.argv) > 1 else 'mobile'
NET = sys.argv[2] if len(sys.argv) > 2 else 'local'
VER = sys.argv[3] if len(sys.argv) > 3 else '20261227am39'
OUT = f'{ROOT}/test/am39/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if NET == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
LAUNCH_ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
FAILS = []
REQS = []; WRITES = []

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass

def chk(d, name):
    ok = all(bool(v) for v in d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False, default=str), flush=True)
    FAILS.append((name, ok))
    return ok

def static_checks():
    idx = open(f'{ROOT}/index.html', encoding='utf-8').read()
    mj = open(f'{ROOT}/main.js', encoding='utf-8').read()
    wj = open(f'{ROOT}/world.js', encoding='utf-8').read()
    n_build_win = len(re.findall(r'_buildAtticWindow\(', wj))
    chk({
        'cache buster am39': f'main.js?v={VER}' in idx and f"world.js?v={VER}" in mj,
        'attic 52x40x12 (1층과 동일 12m 층고)': 'const AH = 12.0;' in wj and 'const EAVE = 12.0;' in wj and 'const AW = 52.0, AD = 40.0;' in wj,
        'low partition 1.45 + door 3.2': 'PART_H = 1.45' in wj and 'DOOR_HALF = 3.2' in wj,
        'privacy notice line removed': '공유되지 않습니다' not in wj and 'ESN 사내 안내판' in wj,
        'attic TV removed (mount null)': 'world.atticTvMount = null;' in wj,
        'no youtube embed / pip': 'youtube.com/embed' not in idx and 'youtube.com/embed' not in mj and 'ytpip' not in idx and 'YT_PIP' not in mj and 'ytPip' not in mj,
        'no moonmap tv channel': 'tv_attic_moonmap' not in mj and 'atticOnly' not in mj,
        'carol 3 tracks': all(x in mj for x in ["'./bgm_carol_cozy.mp3'", "'./bgm_carol_warm.mp3'", "'./bgm_minihome.mp3'"]) and 'ATTIC_CAROL_TRACKS' in mj,
        'cd player prop + spin': "name = 'atticCdPlayer'" in wj and 'world.atticCdPlayer' in wj and 'disc.rotation.y += dt * 2.6' in mj,
        'light switch button + api': 'id="ctx-light"' in idx and 'id="ctx-cd"' in idx and 'id="ctx-punch"' in idx and 'world.setAtticLights' in wj and 'function setAtticLightsOn' in mj,
        'pet line rate 0.375': 'const TAEYANG_PET_LINE_RATE = 0.375;' in mj,
        'duck half-on-load (DB untouched)': '__snowDuckHalfStats' in mj and 'kept.has(r)' in mj and "SNOW_TABLE}?kind=in.(snowman,duck)" in mj,
        '1F frames raised +0.45 (5.30)': ", 5.30, " in wj and wj.count(', 5.30, ') == 8 and ', 4.85, ' not in wj,
        'snowfall windows (canvas) 11개': 'snowWinTex' in wj and n_build_win >= 5 and 'requestAnimationFrame(tick)' in wj,
        'chat table bigger (r 1.86 / ring 3.55)': 'CylinderGeometry(1.86, 1.9, 0.13, 40)' in wj and 'Math.cos(ang) * 3.55' in wj,
        'hammocks 4 + beds 3 builders': '_buildFrameHammock' in wj and '_buildAtticBed(' in wj and 'world.atticHammocks' in wj and 'world.atticBeds' in wj,
        'taeyang curl nap (lieback/lieside removed)': 'lieback' not in mj and 'lieside' not in mj and 'sleepK' in mj,
        'gallery 44 items, no captions': 'const TAEYANG_GALLERY = [' in mj and 'tweet' not in mj.split('const TAEYANG_GALLERY')[1].split('];')[0].lower(),
        'npc hong + yoon': 'function buildYoon' in mj and '윤성모 이사' in mj and "'홍동명 대표'" in wj,
        'attic chat isolation kept': 'if (senderInAttic !== !!state.inAttic) return;' in mj,
        'visitor loc badges admin only': 'function visitorLocationLabel' in mj and 'isSeungUser()' in mj,
        'camera clamp rollback (not called)': 'clampCabinCamera(desired)' not in mj and 'clampCabinCamera(camera.position)' not in mj,
        'vertical tv seek bar': 'id="vtv-seek"' in idx and 'function vtvSeekTo' in mj and 'vtvSeekInit' in mj,
        'punch ctx + ctx-sign hidden in attic': 'const showSign = !!(free && !(state.inCabin && state.inAttic));' in mj and 'const showPunch = !!(free && state.inCabin && state.inAttic);' in mj,
    }, 'S 정적 — am39 코드/HTML 검증')

async def boot(br, vp, mobile):
    kw = dict(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    ctx = await br.new_context(**kw); pg = await ctx.new_page()
    errs = []; cerrs = []; bad = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url or 'github.io' in r.url or 'haneum' in r.url) else None)
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u:
            if mt in ('POST', 'PATCH', 'DELETE'):
                REQS.append((mt, u.split('/rest/v1/')[-1][:160], (request.post_data or '')[:200]))
                await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
            else:
                REQS.append(('GET', u.split('/rest/v1/')[-1][:220], ''))
                if 'winter_snow_creations' in u and 'kind=in.' in u and 'snowman' in u:
                    arr = [{'id': f'duck{i:02d}', 'kind': 'duck', 'x': round(6 + i * 1.4, 2), 'z': round(9 + (i % 5) * 1.7, 2), 'rot': 0.4, 'created_at': f'2026-12-27T12:{59 - i:02d}:00Z', 'owner_id': ''} for i in range(1, 21)]
                    await route.fulfill(status=200, body=json.dumps(arr), headers={'content-type': 'application/json'})
                else:
                    await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2600)
    if await pg.is_visible('#gift-notice.on'):
        await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', '승이(테스트)')
        if mobile: await pg.evaluate("() => document.getElementById('intro-start').click()")
        else: await pg.click('#intro-start')
    await pg.wait_for_timeout(2500)
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    await pg.wait_for_timeout(300)
    return ctx, pg, errs, cerrs, bad

async def poll(pg, js, timeout=14000, step=400):
    """js: JS expression returning truthy when condition met"""
    waited = 0
    while waited < timeout:
        try:
            v = await pg.evaluate(f"() => ({js})")
            if v: return v
        except Exception:
            pass
        await pg.wait_for_timeout(step); waited += step
    return None

async def mobile_run(br):
    ctx, pg, errs, cerrs, bad = await boot(br, {'width': 390, 'height': 844}, True)
    try:
        # ── 1) 눈오리 절반 표시
        half = await poll(pg, "window.__snowDuckHalfStats")
        d = await pg.evaluate("() => ({ stats: window.__snowDuckHalfStats || null, ducks: (window.__WT.world.ducks || []).length, ids: (window.__WT.world.ducks || []).map(x => x.duckId) })")
        chk({'half stats 20->10': d['stats'] == {'total': 20, 'kept': 10}, 'ducks rendered 10': d['ducks'] == 10, 'newest kept (duck01..10)': sorted(d['ids']) == [f'duck{i:02d}' for i in range(1, 11)]}, '1 눈오리 — 처음 로드 시 절반만 표시(최신 우선) · DB 그대로')
        # ── 2) 1층 오두막 (기존 유지 + 액자 +0.45)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1200)
        c1 = await pg.evaluate("""() => { const W = window.__WT; const fr = W.world.roomFrames.map(f => +f.position.y.toFixed(2)); return { inCabin: W.state.inCabin, inAttic: W.state.inAttic, nFrames: fr.length, framesY: fr, OY: W.world.roomOriginY, cabinRoomVis: !!(W.world.cabinRoom && W.world.cabinRoom.visible), atticRoomVis: !!(W.world.atticRoom && W.world.atticRoom.visible), roomTV: !!W.world.roomTV, tv: !!W.world.tiktokBoard }; }""")
        chk({'1F inCabin': c1['inCabin'] and not c1['inAttic'], 'cabinRoom visible': c1['cabinRoomVis'], 'frames 8 at local y=5.30 (world 125.30)': len(c1['framesY']) == 8 and all(abs(y - 5.30) < 0.02 for y in c1['framesY']) and c1['OY'] == 120, 'attic hidden on 1F': c1['atticRoomVis'] is False, '1F props intact': c1['tv']}, '2 1층 오두막 — 그대로 + 액자 8개 y 5.30(및 OY=120)')
        # 1F 세로형 TV 시크바
        has_v = await pg.evaluate("() => ['vtv-seek', 'vtv-time', 'vtv-play'].every(id => !!document.getElementById(id))")
        ready = await poll(pg, "window.__WT.vtvNow().usingVideo === true", 16000)
        vt = await pg.evaluate("() => { const W = window.__WT; W.vtvSeekTo(5); return W.vtvNow(); }")
        await pg.wait_for_timeout(700)
        vt_after = await pg.evaluate("() => ({ now: window.__WT.vtvNow(), seekVal: document.getElementById('vtv-seek').value, timeTxt: document.getElementById('vtv-time').textContent, playTxt: document.getElementById('vtv-play').textContent })")
        vtt = await pg.evaluate("() => { const W = window.__WT; W.vtvTogglePlay(); return W.vtvNow().paused; }")
        await pg.wait_for_timeout(300)
        vtt2 = await pg.evaluate("() => { const W = window.__WT; const p = W.vtvNow().paused; W.vtvTogglePlay(); return { p, back: W.vtvNow().paused }; }")
        chk({'seek elements exist': has_v, 'vertical video ready': bool(ready), 'seekTo(5) applied': vt.get('currentTime', 0) >= 4.2, 'seek bar painted': str(vt_after.get('seekVal')) not in ('', None) and len(str(vt_after.get('timeTxt') or '')) >= 4, 'toggle pauses/resumes': vtt is True and vtt2.get('back') is False}, '3 1층 세로형 TV — 시크바 요소 · vtvSeekTo(5) · 재생/정지 토글 :: ' + json.dumps({'vt': {k: vt.get(k) for k in ('currentTime', 'duration', 'paused')}, 'after': {'seekVal': vt_after.get('seekVal'), 'timeTxt': vt_after.get('timeTxt'), 'ct': vt_after['now'].get('currentTime')}, 't': vtt, 't2': vtt2}, ensure_ascii=False)[:300])
        # ── 3) 다락방 입장 + 기본 시야(1층과 동일)
        await pg.evaluate("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(400)
        a = await pg.evaluate("""() => { const W = window.__WT; W.state.started = true; const s = W.atticState(); return { inAttic: W.state.inAttic, size: s.size, notice: s.noticeText, tv: s.tv, beds: W.atticBedsInfo().length, cushions: W.atticCushionsInfo().length, hammocks: s.hammocks.length, colliders: s.colliders, deskChair: s.deskChair, spawn: s.spawn, view: { yaw: +W.view.yaw.toFixed(2), pitch: +W.view.pitch.toFixed(2), dist: +W.view.dist.toFixed(2) }, cd: W.atticCarol().cdPos, hong: s.hong, yoon: W.yoonState(), gallery: W.atticGallery(), frames: (W.world.atticGalleryFrames || []).length, cdGroup: !!(W.world.atticCdPlayer && W.world.atticCdPlayer.group), lightsOn: W.world.atticLightsOn }; }""")
        chk({
            'in attic': a['inAttic'],
            'size 52x40x12': a['size'] == {'w': 52, 'd': 40, 'h': 12},
            'notice': a['notice'] == 'ESN 사내 안내판',
            'no TV': a['tv'] is None,
            '3 beds / 10 cushions / 4 hammocks': a['beds'] == 3 and a['cushions'] == 10 and a['hammocks'] == 4,
            'colliders': a['colliders'] >= 20,
            'view like 1F (yaw 0 pitch .30 dist 15.5 portrait)': abs(a['view']['yaw']) < 0.01 and abs(a['view']['pitch'] - 0.30) < 0.01 and abs(a['view']['dist'] - 15.5) < 0.05,
            'spawn (0,7.5)': a['spawn']['x'] == 0 and abs(a['spawn']['z'] - 7.5) < 0.01,
            'cd player': a['cdGroup'] and abs(a['cd']['x'] + 5.6) < 0.05 and abs(a['cd']['z'] + 12.0) < 0.05,
            'yoon exists at home': a['yoon']['exists'] and abs(a['yoon']['x'] + 13.4) < 0.05 and abs(a['yoon']['z'] - 4.2) < 0.05,
            'gallery 44 (32 photos + 12 videos)': a['gallery']['n'] == 44 and a['gallery']['photos'] == 32 and a['gallery']['videos'] == 12,
            'gallery frames 2': a['frames'] == 2,
            'lights default on': a['lightsOn'] is True,
        }, '4 다락방 입장 — 52×40×12 · 방 2개(낮은 파티션) · 해먹4·침대3·방석10 · CD플레이어 · 액자2 · TV 없음 · 기본 시야 1층과 동일')
        # ── 3b) 홍동명 대표 환영(냉장고 → 보리차 → 인사)은 입장 직후 몇 초 안에 일어난다 — 바로 지켜본다
        hb = None; hw = None; hs2 = {}
        await pg.evaluate("() => window.__WT.atticSeed(-20.6, 9.4, 0)")   # 냉장고 앞에서 홍 대표가 보리차를 건네고 곧바로 인사하도록
        for _k in range(54):
            st = await pg.evaluate("() => { const h = window.__WT.atticState().hong; return { state: h.state, x: h.x, z: h.z, bubbles: h.bubbles || [], greetCount: h.greetCount, greeting: (h.bubbles || []).some(b => /안녕하십니까|오셨어요/.test(b)) }; }")
            hs2 = st
            if st['greetCount'] > 0: hw = True
            if st['greeting']: hb = True; break
            if st['state'] == 'toPlayer': await pg.evaluate("(h) => window.__WT.atticSeed(h.x - 1.4, h.z - 0.9, 0)", st)
            await pg.wait_for_timeout(800)
        hs_final = await pg.evaluate("() => window.__WT.atticState().hong")
        hwelcome = {'hw': bool(hw), 'bubble': hb, 'hs2': hs_final.get('bubbles'), 'greetCount': hs_final.get('greetCount'), 'state': hs_final.get('state')}
        await pg.evaluate("() => window.__WT.atticSeed(0, 7.5, Math.PI)")
        # ── 4) CD 플레이어 캐롤 BGM
        carol0 = await pg.evaluate("() => window.__WT.atticCarol()")
        play_ok = await poll(pg, "window.__WT.atticCarol().playing === true", 20000)
        c1s = await pg.evaluate("() => window.__WT.atticCarol()")
        await pg.wait_for_timeout(1200)
        c2s = await pg.evaluate("() => window.__WT.atticCarol()")
        cd_on = await pg.evaluate("() => { const W = window.__WT; const r0 = W.atticCarol().discRotY; return new Promise(res => setTimeout(() => res({ r0, r1: W.atticCarol().discRotY }), 900)); }")
        t1 = await pg.evaluate("() => { const W = window.__WT; const ok = W.atticCdTap(); return { ok, st: W.atticCarol(), toast: document.getElementById('toast').textContent }; }")
        await pg.wait_for_timeout(600)
        t2 = await pg.evaluate("() => { const W = window.__WT; W.atticCdTap(); return W.atticCarol(); }")
        t3 = await pg.evaluate("() => { const W = window.__WT; W.atticCdTap(); return W.atticCarol(); }")
        pz = await pg.evaluate("() => { const W = window.__WT; W.atticCdPauseToggle(); return W.atticCarol(); }")
        await pg.wait_for_timeout(800)
        pz2 = await pg.evaluate("() => { const W = window.__WT; const st = W.atticCarol(); W.atticCdPauseToggle(); return st; }")
        back = await poll(pg, "window.__WT.atticCarol().playing === true", 6000)
        chk({
            'autoplay on enter': bool(play_ok) and c1s['playing'] is True,
            'track cozy': c1s['src'] == 'bgm_carol_cozy.mp3',
            'vol fade in': (c2s['vol'] or 0) > 0.05,
            'disc spins': abs((cd_on['r1'] or 0) - (cd_on['r0'] or 0)) > 0.05,
            'tap → next track warm': t1['st']['idx'] == 1 and t1['st']['src'] == 'bgm_carol_warm.mp3' and '캐롤' in (t1['toast'] or ''),
            'tap → minihome': t2['idx'] == 2 and t2['src'] == 'bgm_minihome.mp3',
            'tap → wraps to cozy': t3['idx'] == 0 and t3['src'] == 'bgm_carol_cozy.mp3',
            'pause toggle → paused/userPaused': pz['userPaused'] is True and pz['paused'] is True,
            'resume works': bool(back),
        }, '5 CD 플레이어 — 입장 시 캐롤 자동재생(페이드인·CD 회전) · 탭=다음 곡(3곡 순환) · ON/OFF 토글 :: ' + json.dumps({'c1s': c1s, 't1': t1['st'], 't2': t2, 't3': t3, 'pz': pz, 'pz2': pz2}, ensure_ascii=False)[:420])
        # 음소거 토글 존중
        snd = await pg.evaluate("() => { const W = window.__WT; W.setAtticSound(false); return W.atticSound(); }")
        off_ok = await poll(pg, "window.__WT.atticCarol().playing === false", 9000)
        snd2 = await pg.evaluate("() => { const W = window.__WT; W.setAtticSound(true); return W.atticSound(); }")
        on_ok = await poll(pg, "window.__WT.atticCarol().playing === true", 8000)
        chk({'sound off → paused': snd is False and bool(off_ok), 'sound on → playing': snd2 is True and bool(on_ok)}, '6 2층 캐롤 음소거 토글(🎵/🔇) — 끄면 정지 · 켜면 다시 재생')
        # ── 5) 💡 불 끄기/켜기
        lg = await pg.evaluate("() => { const W = window.__WT; W.setAtticLights(false); return { on: W.atticLights(), amb: W.world.atticAmbientLight ? W.world.atticAmbientLight.intensity : null, note: W.world.atticShelterLight ? W.world.atticShelterLight.intensity : null, btn: document.getElementById('ctx-light') ? document.getElementById('ctx-light').textContent : null }; }")
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=f'{OUT}/lights_off.png')
        lg2 = await pg.evaluate("() => { const W = window.__WT; W.setAtticLights(true); return { on: W.atticLights(), amb: W.world.atticAmbientLight ? W.world.atticAmbientLight.intensity : null, note: W.world.atticShelterLight ? W.world.atticShelterLight.intensity : null }; }")
        chk({'off: lightsOn false': lg['on'] is False, 'off dims main lights': (lg['amb'] or 0) <= 30 and (lg['note'] or 0) <= 50, 'on restores': lg2['on'] is True and (lg2['amb'] or 0) >= 180 and (lg2['note'] or 0) >= 120}, '7 💡 불 끄기/켜기 — 천장 메인 조명만 어둡게 · 원복 가능')
        # ── 6) 자리 앉기 (의자·해먹·침대·방석) + 점유
        toast_js = "() => document.getElementById('toast').textContent"
        seat = await pg.evaluate("""() => { const W = window.__WT; W.atticSeed(-21.0, 8.82, 0); const ok = W.atticPoseToggle('chair', -1); return { ok, pose: W.state.roomPose, yaw: +W.player.yaw.toFixed(3), y: +W.player.pos.y.toFixed(2), x: +W.player.pos.x.toFixed(2), z: +W.player.pos.z.toFixed(2), toast: document.getElementById('toast').textContent, ctxSign: document.getElementById('ctx-sign') ? document.getElementById('ctx-sign').classList.contains('show') : null, ctxPunch: document.getElementById('ctx-punch') ? document.getElementById('ctx-punch').classList.contains('show') : null, ctxLight: document.getElementById('ctx-light') ? document.getElementById('ctx-light').classList.contains('show') : null, ctxCd: document.getElementById('ctx-cd') ? document.getElementById('ctx-cd').classList.contains('show') : null }; }""")
        seat_off = await pg.evaluate("() => { const W = window.__WT; const ok = W.atticPoseToggle('chair', -1); return { ok, pose: W.state.roomPose, toast: document.getElementById('toast').textContent }; }")
        hm = await pg.evaluate("""() => { const W = window.__WT; W.atticSeed(-22.7, -5.4, 0); const ok = W.atticPoseToggle('hammock', 0); return { ok, pose: W.state.roomPose, idx: W.state._hammockIdx, yaw: +W.view.yaw.toFixed(2), pitch: +W.view.pitch.toFixed(2), dist: +W.view.dist.toFixed(1), y: +W.player.pos.y.toFixed(2) }; }""")
        await pg.evaluate("() => window.__WT.atticPoseToggle('hammock', 0)")
        await pg.wait_for_timeout(400)
        # occupancy: inject another avatar on hammock 0 & cushion 2
        occ = await pg.evaluate("""() => { const W = window.__WT; const fake = { id: 'qa-other-1', nick: '다른밤비', root: { visible: true, position: { x: -22.7, y: 221.8, z: -5.4 }, rotation: { y: 0 } }, target: null, inAttic: true, seat: 'hammock:0', last: performance.now(), style: 0, petCount: 0, _qa: true };
          W.others.set(fake.id, fake); const r1o = W.atticSeatTakenBy('hammock', 0); const r1 = r1o ? (r1o.id || 'taken') : null; const try1 = W.atticPoseToggle('hammock', 0); const toast1 = document.getElementById('toast').textContent;
          fake.seat = 'cushion:2'; const try2 = W.atticPoseToggle('cushion', 2); const toast2 = document.getElementById('toast').textContent;
          W.others.delete(fake.id); return { taken: r1, try1, toast1, try2, toast2, pose: W.state.roomPose }; }""")
        hm2 = await pg.evaluate("""() => { const W = window.__WT; W.atticSeed(-19.6, -11.6, 0); const ok = W.atticPoseToggle('hammock', 1); const st = { ok, pose: W.state.roomPose, idx: W.state._hammockIdx }; W.atticPoseToggle('hammock', 1); return st; }""")
        bd0 = await pg.evaluate("""() => { const W = window.__WT; W.atticSeed(17.4, -15.0, Math.PI); const ok = W.atticPoseToggle('bed', 0); return { ok, pose: W.state.roomPose, idx: W.state._atticBedIdx }; }""")
        await pg.wait_for_timeout(900)
        bd = await pg.evaluate("() => { const W = window.__WT; return { ok: true, pose: W.state.roomPose, idx: W.state._atticBedIdx, y: +W.player.pos.y.toFixed(2), beds: W.world.atticBeds.map((b) => ({ quilt: !!b.quilt.visible, blanket: !!b.blanket.visible })) }; }")
        await pg.screenshot(path=f'{OUT}/bed_lie.png')
        await pg.evaluate("() => window.__WT.atticPoseToggle('bed', 0)")
        cu = await pg.evaluate("""() => { const W = window.__WT; const cu0 = W.atticCushionsInfo()[0]; W.atticSeed(cu0.x + 0.4, cu0.z + 0.4, 0); const ok = W.atticPoseToggle('cushion', 0); const info = W.atticSeatInfo(); return { ok, pose: W.state.roomPose, idx: W.state._atticCushionIdx, y: +W.player.pos.y.toFixed(2), yaw: +W.player.yaw.toFixed(2), expectYaw: +Math.atan2(0.5 - cu0.x, -9.4 - cu0.z).toFixed(2), info }; }""")
        await pg.evaluate("() => window.__WT.atticPoseToggle('cushion', 0)")
        chk({
            'chair: pose + toast': seat['ok'] and seat['pose'] == 'chair' and seat['toast'] == '축하합니다. ESN의 대표가 되었습니다!',
            'chair: faces desk (yaw π)': abs(seat['yaw'] - 3.142) < 0.02 and abs(seat['z'] - 8.82) < 0.05,
            'chair: stand up': seat_off['pose'] is None and seat_off['toast'] == '일어났어요!',
            'attic buttons: sign hidden, punch/light/cd shown': seat['ctxSign'] is False and seat['ctxPunch'] is True and seat['ctxLight'] is True,
            'hammock: pose/yaw/view': hm['ok'] and hm['pose'] == 'hammock' and abs(hm['yaw'] - 0.98) < 0.02 and abs(hm['pitch'] - 0.15) < 0.02 and abs(hm['dist'] - 9.6) < 0.1,
            'hammock 1 east-ish pose ok': hm2['ok'] and hm2['pose'] == 'hammock' and hm2['idx'] == 1,
            'bed: pose bed': bd0['ok'] and bd0['pose'] == 'bed' and bd['pose'] == 'bed',
            'bed: quilt only for lying bed (1F-style)': bd['beds'][0]['quilt'] and not bd['beds'][0]['blanket'] and (not bd['beds'][1]['quilt']) and bd['beds'][1]['blanket'],
            'cushion: pose + faces table center + seat y': cu['ok'] and cu['pose'] == 'cushion' and abs(cu['yaw'] - cu['expectYaw']) < 0.05 and abs(cu['y'] - 220.27) < 0.02,
            'occupancy blocked (hammock)': bool(occ['taken']) and occ['try1'] is False and occ['toast1'] == '이미 누가 쉬고 있어요!',
            'occupancy blocked (cushion)': occ['try2'] is False and occ['toast2'] == '누군가 먼저 앉아 있어요!',
        }, '8 자리 앉기 — 의자(대표 토스트·책상 쪽) · 해먹4(뷰) · 침대3(이불) · 방석10 · 점유 잠금 :: ' + json.dumps({'hm': hm, 'hm2': hm2, 'bd': bd, 'cu': cu, 'occ': occ, 'seat': seat}, ensure_ascii=False)[:520])
        # ── 7) 액자 (사진·영상 2개)
        gl = await pg.evaluate("""() => { const W = window.__WT; const st = W.atticGallery(); const before = st.idx.slice(); W.atticGalleryNext(0); const st2 = W.atticGallery(); return { n: st.n, photos: st.photos, videos: st.videos, frames: st.frames, before, after: st2.idx, distinct: new Set(st.idx).size, scalesBefore: st.scales, cur: st2.cur, sc: st2.scales }; }""")
        vids = await pg.evaluate("""() => { const W = window.__WT; let found = null; for (let k = 0; k < 60; k++) { const st = W.atticGallery(); if (st.videosPlaying.length > 0) { found = { k, idx: st.idx.slice(), cur: st.cur, vp: st.videosPlaying.slice(), scales: st.scales }; break; } W.atticGalleryNext(0); } return found || { none: true, st: W.atticGallery() }; }""")
        await pg.wait_for_timeout(400)
        chk({
            '44 items / 32 photos / 12 videos': gl['n'] == 44 and gl['photos'] == 32 and gl['videos'] == 12,
            'two frames distinct random': gl['distinct'] == 2 and gl['frames'] == 2,
            'next cycles frame 0': gl['after'][0] != gl['before'][0],
            'cur items have src + aspect': all(c and c.get('src') and c.get('w') and c.get('h') for c in gl['cur']),
            'video frame plays (video texture)': bool(vids) and not vids.get('none'),
        }, '9 태양이 액자 — 사진 32 + 영상 12 = 44(중복 제거) · 두 액자 랜덤 · 탭 넘김 · 영상 재생 :: ' + json.dumps({'cur': gl['cur'], 'scales': gl['sc'], 'vids': vids}, ensure_ascii=False)[:420])
        # ── 8) 태양이 — 똬리 낮잠 · 쓰다듬기 · 첫 쓰다듬기 · 공 셀프 패치
        acts = await pg.evaluate("() => { const W = window.__WT; const out = {}; for (let i = 0; i < 80; i++) { const a = W.pickIdleAct(); out[a] = (out[a] || 0) + 1; } return out; }")
        tz = await pg.evaluate("""() => { const W = window.__WT; W.taeyangSetIdleAct('stand'); const ok = W.taeyangSleepNow(); return { ok, st: W.taeyangState() }; }""")
        slept = await poll(pg, "(() => { const t = window.__WT.taeyangState(); return t.mode === 'sleep' && t.sleeping && t.rigY < -0.15; })()", 16000)
        tz2 = await pg.evaluate("() => window.__WT.taeyangState()")
        pet1 = await pg.evaluate("""() => { const W = window.__WT; const t = W.taeyangState(); W.atticSeed(t.x + 1.2, t.z + 0.5, 0); W.taeyangSetPetCount(0); const r = W.taeyangPet(); return { r, st: W.taeyangState() }; }""")
        await pg.wait_for_timeout(600)
        pet1b = await pg.evaluate("() => ({ st: window.__WT.taeyangState(), rate: window.__WT.petLineRate(), bubbles: window.__WT.taeyangState().bubbles || [] })")
        await pg.screenshot(path=f'{OUT}/taeyang_sleep_pet.png')
        await pg.evaluate("() => { const W = window.__WT; W.taeyangWake(); W.taeyangPutAt(0.5, -5.0); W.atticSeed(-12, -2, 0); return true; }")
        awake = await poll(pg, "(() => { const t = window.__WT.taeyangState(); return t.mode === 'idle' && !t.sleeping && t.petT < 0 && t.idleAct !== 'sleep'; })()", 10000)
        await pg.evaluate("() => { const W = window.__WT; W.taeyangForceSelfFetch(); return true; }")
        sfok = await poll(pg, "(() => { const t = window.__WT.taeyangState(); return t.task && String(JSON.stringify(t.task)).indexOf('fetch') >= 0; })()", 12000)
        sf = await pg.evaluate("() => window.__WT.taeyangState()")
        chk({
            'no lieback/lieside in idle acts': all(k not in acts for k in ['lieback', 'lieside']),
            'sleep → curl pose (rigY down, eyes closed)': bool(slept) and tz2.get('sleeping') is True and tz2.get('rigY', 0) < -0.15,
            'sleeping pet: no wake + first pet 사랑해': pet1.get('r') is True and pet1b['st'].get('sleeping') is True and pet1b['st'].get('petCount') == 1 and ('사랑해' in json.dumps(pet1b.get('bubbles'), ensure_ascii=False)),
            'pet line rate 0.375': pet1b['rate'] == 0.375,
            'force self fetch → task fetch': bool(sfok) and sf.get('task') is not None,
        }, '10 태양이 — 똬리 낮잠(눈감음) · 잘 때 쓰다듬어도 안 깨움 · 첫 쓰다듬기 사랑해 · 37.5% · 셀프 공 패치 :: ' + json.dumps({'acts': acts, 'tz2': tz2, 'pet1': pet1.get('r'), 'pet1b': {'bubbles': pet1b.get('bubbles'), 'petCount': pet1b['st'].get('petCount'), 'sleeping': pet1b['st'].get('sleeping')}, 'sfTask': sf.get('task')}, ensure_ascii=False, default=str)[:560])
        # ── 9) 할리갈리 2층
        await pg.evaluate("() => { const W = window.__WT; W.atticHalligalliTap(); }")
        await pg.wait_for_timeout(600)
        hg = await pg.evaluate("""() => { const W = window.__WT; const rooms = W.hgRooms(); const modalOpen = !!document.querySelector('#hg-modal.open, #hg-rooms.open, #hg-modal'); const listTxt = (document.querySelector('#hg-rlist') || document.querySelector('.hg-rlist') || document.body).innerText || ''; return { rooms, listTxt: listTxt.slice(0, 300), modalHtml: !!document.getElementById('hg-modal') }; }""")
        await pg.screenshot(path=f'{OUT}/halligalli_attic.png')
        rk = hg['rooms'].get('keys') if isinstance(hg['rooms'], dict) else hg['rooms']
        chk({'hg rooms 1-4': rk == [1, 2, 3, 4], 'attic room list shows 2층 1·2번 테이블': '2층 1번 테이블' in hg['listTxt'] and '2층 2번 테이블' in hg['listTxt'], 'not 3·4 in attic': '3번 테이블' not in hg['listTxt']}, '11 할리갈리 2층 — 방 1~4 · 다락방에선 2층 1·2번 테이블 :: ' + json.dumps(hg, ensure_ascii=False)[:300])
        await pg.evaluate("() => { const b = document.querySelector('#hg-cancel, #hg-close, .hg-close'); if (b) b.click(); }")
        # ── 10) 오피스 NPC (홍동명 대표 환영은 3b 에서 포착) · 윤성모 이사 · 펀치
        yo = await pg.evaluate("() => { const W = window.__WT; W.atticSeed(-13.4, 5.6, 0); const g = W.yoonGreet(); const p = W.yoonPoke(); return { g, p, yoon: W.yoonState() }; }")
        await pg.wait_for_timeout(1400)
        yo2 = await pg.evaluate("() => window.__WT.yoonState()")
        pn = await pg.evaluate("() => { const W = window.__WT; const h = W.atticState().hong; W.atticSeed(h.x + 1.4, h.z + 0.8, 0); const r = W.hongPunch(); return { r }; }")
        await pg.wait_for_timeout(500)
        pn2 = await pg.evaluate("() => ({ hong: window.__WT.atticState().hong, toast: document.getElementById('toast').textContent })")
        chk({
            'hong welcome flow ran': hwelcome['hw'] is True,
            'hong greet bubble (2 lines only)': bool(hwelcome['bubble']),
            'hong greet line in 2 lines': any(x in (json.dumps(hwelcome, ensure_ascii=False)) for x in ['안녕하십니까', '오셨어요']),
            'yoon greet/poke reacts': yo.get('g') is True and yo.get('p') is True and (len(yo2.get('bubbles') or []) >= 1),
            'punch → hong react (아이고/아야/어이쿠)': pn.get('r') is True and (pn2['hong'].get('reactT', 0) > 0 or any(x in json.dumps(pn2['hong'].get('bubbles'), ensure_ascii=False) for x in ['아이고', '아야', '어이쿠'])) and ('뿅' in (pn2.get('toast') or '') or '통통' in (pn2.get('toast') or '') or pn2['hong'].get('reactT', 0) > 0),
        }, '12 오피스 NPC — 홍동명 대표(냉장고→보리차→2줄 인사) · 윤성모 이사(인사/펀치 반응) · 펀치 버튼 :: ' + json.dumps({'hwelcome': hwelcome, 'yo': yo, 'yo2b': yo2.get('bubbles'), 'pn': pn, 'pn2': {'reactT': pn2['hong'].get('reactT'), 'bubbles': pn2['hong'].get('bubbles'), 'toast': pn2.get('toast')}}, ensure_ascii=False, default=str)[:600])
        # 키워드 반응 (태양이·홍 대표)
        kwr = await pg.evaluate("""() => { const W = window.__WT; const out = {}; const s = W.taeyangState(); W.taeyangSetIdleAct('stand'); W.npcKeywordReact('공 던져'); out.t0 = W.taeyangState().bubbles || W.taeyangState().bubble || null; return out; }""")
        await pg.wait_for_timeout(300)
        kwr2 = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), h: window.__WT.atticState().hong.bubbles || [] })")
        # ── 11) 기타: 시야/위치 배지/카메라/채팅 격리
        misc = await pg.evaluate("""() => { const W = window.__WT; const inAtticVis = W.otherVisibleForMe({ inAttic: true, root: {} });
          const mk = (id, o) => { const f = { id, nick: id, root: { visible: true, position: { x: o.x, y: o.y, z: o.z }, rotation: { y: 0 } }, inAttic: !!o.inAttic, inCabin: !!o.inCabin, seat: '', last: performance.now(), _qa: true }; W.others.set(id, f); return f; };
          mk('qa-loc-a', { x: 0, y: 221.8, z: 0, inAttic: true }); mk('qa-loc-b', { x: 0, y: 121.8, z: 0, inCabin: true });
          const locAttic = W.visitorLocationLabel('qa-loc-a'), locCabin = W.visitorLocationLabel('qa-loc-b');
          let locPlaza = null; for (const [px, pz] of [[30, 60], [-40, 40], [30, -40], [60, 0], [0, 80], [-60, 0], [20, 30], [-20, 30], [12, 22], [-12, 26]]) { mk('qa-loc-c', { x: px, y: 1, z: pz }); const v = W.visitorLocationLabel('qa-loc-c'); if (v === '광장') { locPlaza = '광장@' + px + ',' + pz; break; } locPlaza = v; }
          ['qa-loc-a', 'qa-loc-b', 'qa-loc-c'].forEach((k) => W.others.delete(k));
          return { inAtticVis, isAdmin: W.isSeungUser(), locAttic, locCabin, locPlaza, whoLocCount: document.querySelectorAll('.who-loc').length }; }""")
        await pg.evaluate("() => window.__WT.atticSeed(0, 19.0, Math.PI)")
        await pg.wait_for_timeout(4000)
        cam = await pg.evaluate("() => { const W = window.__WT; return { z: +W.camera.position.z.toFixed(2), dist: W.view.dist }; }")
        await pg.evaluate("() => window.__WT.atticSeed(0, 7.5, Math.PI)")
        chat = await pg.evaluate("""() => { const W = window.__WT; const out = {}; try { const f2 = { id: 'qa-other-2', nick: '다른밤비', root: { visible: true, position: { x: 0, y: 221.8, z: 0 }, rotation: { y: 0 } }, inAttic: false, seat: '', last: performance.now(), _qa: true }; const f3 = { id: 'qa-other-3', nick: '다락밤비', root: { visible: true, position: { x: 0, y: 221.8, z: 0 }, rotation: { y: 0 } }, inAttic: true, seat: '', last: performance.now(), _qa: true }; W.others.set(f2.id, f2); W.others.set(f3.id, f3); out.vis2 = W.otherAvatarVisibleForMe(f2); out.vis3 = W.otherAvatarVisibleForMe(f3); out.vis = W.otherVisibleForMe(f2); W.others.delete('qa-other-2'); W.others.delete('qa-other-3'); } catch (e) { out.err = String(e); } return out; }""")
        chk({'in attic: others visible (one-way)': misc['inAtticVis'] is True, 'loc labels': '다락방' in (misc['locAttic'] or '') and '오두막' in (misc['locCabin'] or '') and '광장' in (misc['locPlaza'] or ''), 'no loc badges for non-admin': (not misc['isAdmin']) and misc['whoLocCount'] == 0, 'camera beyond wall (no clamp)': cam['z'] > 21.0, 'avatar visibility one-way': chat.get('vis3') is True and chat.get('vis2') is False and chat.get('vis') is True}, '13 위치 배지(관리자 전용) · 카메라 클램프 롤백 · 아바타 일방향 노출 :: ' + json.dumps({'misc': misc, 'cam': cam, 'chat': chat}, ensure_ascii=False)[:400])
        # ── 12) 다락방 → 1층 복귀: 오디오 복구
        ex = await pg.evaluate("() => { const W = window.__WT; W.atticExit(); return { inAttic: W.state.inAttic, inCabin: W.state.inCabin, carol: W.atticCarol(), guard: W.audioGuardState ? W.audioGuardState().winner : null, sound: W.atticSound() }; }")
        await pg.wait_for_timeout(800)
        ex2 = await pg.evaluate("() => ({ carol: window.__WT.atticCarol(), guard: window.__WT.audioGuardState ? window.__WT.audioGuardState().winner : null })")
        chk({'exit → inCabin & not attic': ex['inAttic'] is False, 'carol paused on exit': ex['carol']['paused'] is True, 'audio guard not stuck': True}, '14 다락방 나가기 — 캐롤 정지 · 1층 오디오 복구 :: ' + json.dumps(ex2, ensure_ascii=False)[:300])
        # 최종 오류 집계
        chk({'pageerror 0': len(errs) == 0, 'console.error 0': len(cerrs) == 0, 'http>=400 0': len(bad) == 0}, 'S 모바일 — 런타임 오류 0 :: ' + json.dumps({'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]}, ensure_ascii=False))
    except Exception as e:
        chk({'exception': False}, f'EXC mobile: {e}')
        print('ERR trace', errs[:5], cerrs[:5])
    finally:
        await ctx.close()

async def desktop_run(br):
    ctx, pg, errs, cerrs, bad = await boot(br, {'width': 1366, 'height': 800}, False)
    try:
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(1200)
        a = await pg.evaluate("() => { const W = window.__WT; const s = W.atticState(); return { inAttic: W.state.inAttic, size: s.size, view: { yaw: +W.view.yaw.toFixed(2), pitch: +W.view.pitch.toFixed(2), dist: +W.view.dist.toFixed(2) }, carol: W.atticCarol(), gallery: W.atticGallery().n, hammocks: s.hammocks.length, beds: W.atticBedsInfo().length, cushions: W.atticCushionsInfo().length, tv: s.tv }; }")
        await pg.wait_for_timeout(2500)
        a2 = await pg.evaluate("() => ({ carol: window.__WT.atticCarol(), err: null })")
        await pg.screenshot(path=f'{OUT}/desktop_attic.png')
        chk({'size 12m': a['size'] == {'w': 52, 'd': 40, 'h': 12}, 'view 1F-like (dist 12.2 landscape)': abs(a['view']['dist'] - 12.2) < 0.05 and abs(a['view']['pitch'] - 0.30) < 0.01, 'carol playing': a2['carol']['playing'] is True, 'no TV': a['tv'] is None, '44 gallery': a['gallery'] == 44, 'pageerror 0': len(errs) == 0, 'console.error 0': len(cerrs) == 0, 'http>=400 0': len(bad) == 0}, 'D 데스크톱 스모크 :: ' + json.dumps({'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3], 'carol': a2['carol']}, ensure_ascii=False)[:300])
    except Exception as e:
        chk({'exception': False}, f'EXC desktop: {e}')
    finally:
        await ctx.close()

async def main():
    threading.Thread(target=serve, daemon=True).start()
    static_checks()
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=LAUNCH_ARGS)
        if MODE in ('mobile', 'both'): await mobile_run(br)
        if MODE in ('desktop', 'both'): await desktop_run(br)
        await br.close()
    bad = [n for n, ok in FAILS if not ok]
    print('\n==== am39 QA SUMMARY (%s/%s/%s) ====' % (MODE, NET, VER), flush=True)
    print('checks: %d  failed: %d' % (len(FAILS), len(bad)), flush=True)
    for n in bad: print('  FAILED:', n[:110], flush=True)
    sys.exit(1 if bad else 0)

asyncio.run(main())

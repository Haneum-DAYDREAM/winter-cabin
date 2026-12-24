"""am19 QA — elv 직캠 14편 · Santa tell me 커버 · 오디오 겹침 하드 가드 · 한음시 보랏빛 하늘 복원 ·
산타 한음이 선물 브로드캐스트 · NPC UTC 좌표 일치 · 눈밭 1호/2호 확장 + 마스크 · 하트 도장·별 제거 ·
📸 사진 저장 = 폴라로이드 저장 · 닉네임 라벨 renderOrder
usage: python3 test/am19/qa_am19.py [local|live] [ver]
"""
import os, sys, json, asyncio, threading, http.server, functools, shutil, re
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8343
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261225am19'
OUT = f'{ROOT}/test/am19/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
CFG = [{"nickname":"concert_2026","species":"on"},{"nickname":"birthday_2026","species":"on"},{"nickname":"edit_public_2026","species":"on"},{"nickname":"popcorn_2026","species":"off"},{"nickname":"group_dance_2026","species":"off"},{"nickname":"anon_ball_2026","species":"off"}]

# 가짜 광장 릴레이(WebSocket) — rtJoined=true 로 만들어 broadcast() 송신을 가로채고, feedRt 로 수신을 흉내 낸다
FAKE_WS = """
(() => {
  const Real = window.WebSocket;
  const F = { sent: [], inst: null };
  window.__fakeWS = F;
  function Fake(url) {
    this.url = url; this.readyState = 0; F.inst = this;
    const self = this;
    setTimeout(() => {
      self.readyState = 1;
      if (self.onopen) { try { self.onopen({}); } catch (e) {} }
      setTimeout(() => {
        self._emit({ event: 'phx_reply', ref: 'join', payload: { status: 'ok', response: {} } });
        self._emit({ event: 'presence_state', payload: {} });
      }, 40);
    }, 20);
  }
  Fake.prototype.send = function (s) { try { const o = JSON.parse(s); if (o && o.event === 'broadcast' && o.payload && o.payload.event === 'pos') return; F.sent.push(o); if (F.sent.length > 200) F.sent.splice(0, F.sent.length - 200); } catch (e) {} };
  Fake.prototype.close = function () { this.readyState = 3; if (this.onclose) { try { this.onclose({}); } catch (e) {} } };
  Fake.prototype.addEventListener = function () {};
  Fake.prototype.removeEventListener = function () {};
  Fake.prototype._emit = function (m) { if (this.onmessage) { try { this.onmessage({ data: JSON.stringify(m) }); } catch (e) {} } };
  window.WebSocket = function (url, proto) {
    if (String(url).indexOf('winter-rt-relay') >= 0) return new Fake(url);
    return proto === undefined ? new Real(url) : new Real(url, proto);
  };
  window.WebSocket.CONNECTING = 0; window.WebSocket.OPEN = 1; window.WebSocket.CLOSING = 2; window.WebSocket.CLOSED = 3;
})();
"""
STATE = {'writes': [], 'gets': []}
PTR_JS = """(a) => { const cv = document.getElementById('scene'); const t = a[0], id = a[1], x = a[2], y = a[3];
  const ev = new PointerEvent(t, { pointerId: id, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, bubbles: true, cancelable: true, button: 0, buttons: t === 'pointerup' ? 0 : 1 });
  cv.dispatchEvent(ev); }"""


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Q, directory=ROOT)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h) as httpd: httpd.serve_forever()
    except OSError: pass


def chk(d, name):
    ok = all(bool(v) for v in d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False))
    return ok


async def prep_page(ctx, nick='QA점검용', vp=None):
    pg = await ctx.new_page()
    errs, cerr = [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: cerr.append(m.text) if m.type == 'error' else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            STATE['writes'].append({'method': mt, 'url': u.split('/rest/v1/')[-1][:90]})
            await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
        elif 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            STATE['gets'].append(u.split('/rest/v1/')[-1][:80])
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(FAKE_WS)
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#gift-notice.on'):
        await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', nick)
        await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#update-notice-modal.open'):
        await pg.evaluate("() => document.getElementById('un-ok').click()")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    if await pg.is_visible('#xmas-hour-banner'):
        await pg.evaluate("() => window.__wcXmas.end('timer')"); await pg.wait_for_timeout(400)
    for _ in range(30):
        if await pg.evaluate("() => window.__WT.rt && window.__WT.rt().joined"): break
        await pg.wait_for_timeout(250)
    return pg, errs, cerr


async def shot(pg, path):
    for _ in range(3):
        try: await pg.screenshot(path=path, timeout=45000); return True
        except Exception as e: print('shot retry', str(e)[:60]); await pg.wait_for_timeout(600)
    return False


async def main():
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    res = {}; fails = []
    # 정적 확인 — main.js 두 재생목록에 elv 26~39 + Santa tell me 가 모두 들어갔나
    src = open(f'{ROOT}/main.js', encoding='utf-8').read()
    conc_block = src[src.index('const CONCERT_SCREEN_PLAYLIST = ['):src.index('const CONCERT_SCREEN_PLAYLIST_LEGACY')]
    edit_block = src[src.index('const TV_EDIT_CHANNELS = ['):src.index('/* 전광판 카테고리 자동 분류')]
    res['static'] = {
        'concert26to39': all(f"tv_fancon_{n}.mp4" in conc_block for n in range(26, 40)),
        'edit26to39': all(f"tv_fancon_{n}.mp4" in edit_block for n in range(26, 40)),
        'edit_count': edit_block.count("cat: 'edit'"),
        'santa_in_base': "tv_cover_santa_tell_me.mp4" in src and "title: 'Santa tell me (Cover)'" in src,
        'star_button_gone': 'data-stamp="star"' not in open(f'{ROOT}/index.html', encoding='utf-8').read(),
        'version': 'main.js?v=20261225am19' in open(f'{ROOT}/index.html', encoding='utf-8').read(),
    }
    print('STATIC', json.dumps(res['static'], ensure_ascii=False))
    fails.append(chk({'c': res['static']['concert26to39'], 'e': res['static']['edit26to39'], 'ec': res['static']['edit_count'] == 39,
                      'santa': res['static']['santa_in_base'], 'star': res['static']['star_button_gone'], 'ver': res['static']['version']},
                     'static: playlists 39 fancon + Santa tell me · star button removed · v=am19'))

    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])

        # ===================== PAGE 1 : 전광판 · 오디오 가드 · 한음시 하늘 · 산타 선물 =====================
        ctxA = await br.new_context(viewport={'width': 430, 'height': 932}, accept_downloads=True)
        pg, errs, cerr = await prep_page(ctxA, 'QA점검용')
        http_bad = []
        pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:120]}') if r.status >= 400 else None)

        chans = await pg.evaluate("() => window.__WT.tvState().channels")
        santa_i = next((i for i, c in enumerate(chans) if c['title'] == 'Santa tell me (Cover)'), -1)
        elv_is = [i for i, c in enumerate(chans) if c['title'].startswith('[팬콘] elv · 261220 팬콘 직캠 #')]
        fancon = [c for c in chans if str(c['title']).startswith('[팬콘]')]
        res['channels'] = {'total': len(chans), 'fancon': len(fancon), 'elvNew': len(elv_is), 'santaIdx': santa_i,
                           'santa': chans[santa_i] if santa_i >= 0 else None,
                           'elvFirst': chans[elv_is[0]] if elv_is else None, 'elvLast': chans[elv_is[-1]] if elv_is else None}
        print('CHANNELS', json.dumps(res['channels'], ensure_ascii=False))
        fails.append(chk({'santa': santa_i >= 0 and 'tv_cover_santa_tell_me.mp4' in (res['channels']['santa'] or {}).get('src', ''),
                          'santaPoster': 'tv_cover_santa_tell_me_poster.jpg' in (res['channels']['santa'] or {}).get('poster', ''),
                          'fancon39': len(fancon) == 39, 'elv14': len(elv_is) == 14,
                          'elvPoster': 'tv_fancon_26_poster.jpg' in res['channels']['elvFirst']['poster'] if elv_is else False,
                          'elvDurations': all('#39' in res['channels']['elvLast']['title'] for _ in [0])}, 'TV channels (39 fancon · 14 elv · Santa tell me)'))

        async def play_channel(idx, name):
            await pg.evaluate("(i) => window.__WT.tvSelect(i)", idx)
            st = None
            for _ in range(45):
                await pg.wait_for_timeout(750)
                st = await pg.evaluate("() => { const s = window.__WT.tvState(); return { idx: s.idx, readyState: s.readyState, cur: s.currentTime, vw: s.videoWidth, vh: s.videoHeight, paused: s.elPaused, title: s.channels[s.idx] && s.channels[s.idx].title, src: s.channels[s.idx] && s.channels[s.idx].src }; }")
                if st['idx'] == idx and (st['readyState'] or 0) >= 2 and st['vw']:
                    break
            c0 = st['cur']
            await pg.wait_for_timeout(1500)
            st2 = await pg.evaluate("() => { const s = window.__WT.tvState(); return { cur: s.currentTime, readyState: s.readyState, paused: s.elPaused }; }")
            st['advancing'] = (st2['cur'] is not None and c0 is not None and (st2['cur'] != c0 or st2['cur'] > 0))
            print('PLAY', name, json.dumps(st, ensure_ascii=False))
            return st

        res['playSanta'] = await play_channel(santa_i, 'santa')
        fails.append(chk({'idx': res['playSanta']['idx'] == santa_i, 'ready': (res['playSanta']['readyState'] or 0) >= 2,
                          'dims': res['playSanta'].get('vw') == 1280 and res['playSanta'].get('vh') == 720,
                          'playing': res['playSanta']['advancing'] and res['playSanta']['paused'] is False}, 'Santa tell me (Cover) plays (1280×720)'))
        res['playElv'] = await play_channel(elv_is[0], 'elv#26')
        fails.append(chk({'idx': res['playElv']['idx'] == elv_is[0], 'ready': (res['playElv']['readyState'] or 0) >= 2,
                          'dims': (res['playElv'].get('vw'), res['playElv'].get('vh')) == (960, 720),
                          'playing': res['playElv']['advancing'] and res['playElv']['paused'] is False}, 'elv fancam #26 plays (960×720)'))
        res['playElvLast'] = await play_channel(elv_is[-1], 'elv#39')
        fails.append(chk({'idx': res['playElvLast']['idx'] == elv_is[-1], 'ready': (res['playElvLast']['readyState'] or 0) >= 2}, 'elv fancam #39 ready'))
        await shot(pg, f'{OUT}/tv_elv39.png')

        # ---------- 3. 오디오 겹침 하드 가드 ----------
        await pg.wait_for_timeout(800)
        g0 = await pg.evaluate("() => window.__WT.audioGuardState()")
        res['guard0'] = g0
        fails.append(chk({'one': len(g0['audible']) <= 1}, 'audio guard: ≤1 audible after TV playback'))
        await pg.evaluate("""() => { window.dispatchEvent(new Event('focus')); window.dispatchEvent(new Event('pageshow'));
            document.dispatchEvent(new Event('visibilitychange')); window.dispatchEvent(new Event('pointerdown')); }""")
        await pg.wait_for_timeout(700)
        g1 = await pg.evaluate("() => window.__WT.audioGuardState()")
        res['guard1'] = g1
        fails.append(chk({'one': len(g1['audible']) <= 1, 'noStray': g1['strayKicks'] == 0}, 'audio guard: ≤1 after focus/pageshow/visibilitychange burst'))
        k0 = g1['kicks']
        bp = await pg.evaluate("() => ({ x: window.__WT.world.tiktokBoard.pos.x, z: window.__WT.world.tiktokBoard.pos.z })")
        await pg.evaluate("(p) => window.__WT.teleport(p.x, p.z + 3.0)", bp)
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => window.__WT.tvSetSound(true)")
        await pg.wait_for_timeout(900)
        g2 = await pg.evaluate("() => window.__WT.audioGuardState()")
        res['guard2'] = g2
        fails.append(chk({'one': len(g2['audible']) <= 1, 'tvOn': any(a.startswith('tv:') for a in g2['audible']), 'notStage': 'stage' not in g2['audible']}, 'audio guard: main board ON near board → stage OFF, only tv audible'))
        await pg.evaluate("(p) => window.__WT.teleport(p.x + 45, p.z + 45)", bp)
        await pg.wait_for_timeout(1500)
        g2b = await pg.evaluate("() => window.__WT.audioGuardState()")
        res['guard2b'] = g2b
        fails.append(chk({'one': len(g2b['audible']) <= 1, 'tvOff': not any(a.startswith('tv:') for a in g2b['audible'])}, 'audio guard: walked away (>27m) → board auto-off, stage back'))
        await pg.evaluate("() => window.__WT.teleport(8, 24)")
        await pg.wait_for_timeout(600)
        await pg.evaluate("""() => { const a = document.createElement('audio'); a.id = 'qa-stray'; a.src = './bgm_carol_cozy.mp3'; a.volume = 0.5; document.body.appendChild(a); a.play().catch(()=>{}); }""")
        await pg.wait_for_timeout(900)
        res['guard3'] = await pg.evaluate("() => { const a = document.getElementById('qa-stray'); const g = window.__WT.audioGuardState(); return { paused: a ? a.paused : null, muted: a ? a.muted : null, strayKicks: g.strayKicks, audible: g.audible }; }")
        print('GUARD_STRAY', json.dumps(res['guard3'], ensure_ascii=False))
        fails.append(chk({'strayOff': res['guard3']['paused'] is True and res['guard3']['muted'] is True, 'strayKicks': res['guard3']['strayKicks'] >= 1, 'one': len(res['guard3']['audible']) <= 1}, 'audio guard: stray duplicate <audio> silenced (strayKicks≥1)'))
        await pg.evaluate("() => { const a = document.getElementById('qa-stray'); if (a) a.remove(); }")
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1600)
        res['guardCabin'] = await pg.evaluate("() => window.__WT.audioGuardState()")
        fails.append(chk({'one': len(res['guardCabin']['audible']) <= 1, 'cabinOnly': all(a == 'roomTV' for a in res['guardCabin']['audible'])}, 'audio guard: in cabin only roomTV audible'))
        await pg.evaluate("() => window.__exitCabinForGame()")
        await pg.wait_for_timeout(1600)
        res['guardOut'] = await pg.evaluate("() => window.__WT.audioGuardState()")
        fails.append(chk({'one': len(res['guardOut']['audible']) <= 1}, 'audio guard: back outdoors ≤1'))
        await pg.evaluate("() => window.__WT.teleport(8, 24)"); await pg.wait_for_timeout(500)

        # ---------- 4. 한음시(HH:21) 보랏빛 하늘 복원 ----------
        await pg.evaluate("""() => { const W = window.__WT; W.teleport(8, 24); W.view.yaw = 0.0; W.view.pitch = 0.03; W.view.dist = 20; W.snapCamera(); }""")
        await pg.wait_for_timeout(900)
        sky0 = await pg.evaluate("() => ({ fog: window.__WT.scene.fog.color.getHexString(), sky: window.__WT.world.haneumSiSkyOn() })")
        await pg.evaluate("() => window.__WT.world.setHaneumSiSky(true)")
        await pg.wait_for_timeout(2500)
        sky1 = await pg.evaluate("() => ({ fog: window.__WT.scene.fog.color.getHexString(), dens: window.__WT.scene.fog.density, sky: window.__WT.world.haneumSiSkyOn(), shoot: typeof window.__WT.world.updateShootingStars, exp: window.__WT.renderer.toneMappingExposure })")
        await shot(pg, f'{OUT}/haneumsi_sky.png')
        res['haneumsi'] = {'before': sky0, 'purple': sky1}
        print('HANEUMSI', json.dumps(res['haneumsi'], ensure_ascii=False))
        fails.append(chk({'on': sky1['sky'] is True, 'fogPurple': sky1['fog'] == '7567ab', 'fogChanged': sky1['fog'] != sky0['fog'], 'shoot': sky1['shoot'] == 'function'}, '한음시 sky restored (purple fog #7567ab, shooting stars kept)'))
        await pg.evaluate("() => window.__WT.world.setHaneumSiSky(false)")
        await pg.wait_for_timeout(600)
        sky2 = await pg.evaluate("() => ({ fog: window.__WT.scene.fog.color.getHexString(), sky: window.__WT.world.haneumSiSkyOn() })")
        res['haneumsi']['after'] = sky2
        fails.append(chk({'off': sky2['sky'] is False, 'fogBack': sky2['fog'] != '7567ab'}, '한음시 sky restores normal after end'))
        pop = await pg.evaluate("() => { try { window.__wcSi.popup(); } catch (e) { return String(e); } return true; }")
        await pg.wait_for_timeout(800)
        popsky = await pg.evaluate("() => ({ sky: window.__WT.world.haneumSiSkyOn(), active: window.__wcSi.state().active })")
        await pg.evaluate("() => window.__wcSi.end('timer')")
        await pg.wait_for_timeout(600)
        res['haneumsi']['popup'] = {'ok': pop, **popsky}
        fails.append(chk({'popSky': popsky['sky'] is True or popsky['active'] is True}, '__wcSi.popup() drives haneumSi sky'))

        # ---------- 5. 산타 한음이 선물 + 말풍선 브로드캐스트 ----------
        npc0 = await pg.evaluate("() => window.__WT.npcState()")
        await pg.evaluate("(p) => window.__WT.teleport(p.x + 2.2, p.z + 2.2)", {'x': npc0['x'], 'z': npc0['z']})
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { window.__fakeWS.sent.length = 0; }")
        await pg.evaluate("() => window.__WT.giveGiftToHaneum()")
        await pg.wait_for_timeout(200)
        sent = await pg.evaluate("() => window.__fakeWS.sent.filter(m => m && m.event === 'broadcast' && m.payload && m.payload.event === 'santa_gift').map(m => m.payload.payload)")
        m0 = (sent[-1] or {}).get('msg', '')
        bubbles = []
        for _ in range(30):
            await pg.wait_for_timeout(500)
            bubbles = await pg.evaluate("() => window.__WT.santaGiftState().npcBubbles")
            if m0 and m0 in bubbles: break
        res['santaSend'] = {'sent': sent[-1] if sent else None, 'bubbles': bubbles}
        print('SANTA_SEND', json.dumps(res['santaSend'], ensure_ascii=False))
        fails.append(chk({'sent': len(sent) >= 1 and len(m0) > 0, 'nick': (sent[-1] or {}).get('nick') == 'QA점검용', 'bubble': m0 in bubbles}, 'santa_gift: local bubble + broadcast(santa_gift) with same msg'))
        await pg.evaluate("() => window.__WT.feedRt('santa_gift', { msg: '테스트 선물 메시지 🎁', nick: '친구' })")
        await pg.wait_for_timeout(250)
        st2 = await pg.evaluate("() => window.__WT.santaGiftState()")
        rb = []
        for _ in range(30):
            await pg.wait_for_timeout(500)
            st3 = await pg.evaluate("() => window.__WT.santaGiftState()")
            rb = st3['npcBubbles']
            if '테스트 선물 메시지 🎁' in rb: break
        res['santaRecv'] = {'during': st2['gifts'], 'bubblesAfter': rb}
        print('SANTA_RECV', json.dumps(res['santaRecv'], ensure_ascii=False))
        fails.append(chk({'giftArc': any(g.get('remote') and g.get('msg') == '테스트 선물 메시지 🎁' for g in st2['gifts']), 'bubble': '테스트 선물 메시지 🎁' in rb}, 'santa_gift: receiver shows gift arc + same bubble'))

        # ---------- pagehide/pageshow 가드 (렌더러 dispose 가 있어 이 페이지의 마지막에) ----------
        await pg.evaluate("() => window.dispatchEvent(new Event('pagehide'))")
        await pg.wait_for_timeout(300)
        res['guard4'] = await pg.evaluate("() => { const g = window.__WT.audioGuardState(); const media = [...document.querySelectorAll('video,audio')]; return { leftPage: g.leftPage, playing: media.filter(e => !e.paused).length, audible: g.audible }; }")
        fails.append(chk({'left': res['guard4']['leftPage'] is True, 'silent': res['guard4']['playing'] == 0}, 'audio guard: pagehide silences all media (no ghost audio)'))
        await pg.evaluate("() => { window.dispatchEvent(new Event('pageshow')); }")
        await pg.wait_for_timeout(900)
        res['guard5'] = await pg.evaluate("() => window.__WT.audioGuardState()")
        fails.append(chk({'one': len(res['guard5']['audible']) <= 1, 'leftCleared': res['guard5']['leftPage'] is False}, 'audio guard: pageshow → ≤1 again'))
        res['errorsA'] = {'pageerror': errs[:5], 'console': cerr[:5], 'http4xx': http_bad[:8]}
        fails.append(chk({'pageerror': len(errs) == 0, 'console': len(cerr) == 0, 'http4xx': len(http_bad) == 0}, 'page 1: no pageerror / console error / 4xx'))
        await pg.close(); await ctxA.close(); await br.close()
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])

        # ===================== PAGE 2/3 : NPC 두 브라우저 좌표 일치 =====================
        ctxB = await br.new_context(viewport={'width': 360, 'height': 640})
        pgB, errsB, cerrB = await prep_page(ctxB, 'QA친구')
        ctxA2 = await br.new_context(viewport={'width': 360, 'height': 640})
        pgA2, errsA2, cerrA2 = await prep_page(ctxA2, 'QA점검용B')
        await pgA2.evaluate("() => window.__WT.teleport(-60, 42)")     # NPC 순회 경로에서 멀리 — 근접 인사 반응 없이
        await pgB.evaluate("() => window.__WT.teleport(-60, 42)")

        async def wait_calm(max_s=40):
            t0 = asyncio.get_event_loop().time()
            while asyncio.get_event_loop().time() - t0 < max_s:
                ta, tb = await asyncio.gather(pgA2.evaluate("() => window.__WT.npcTourState()"), pgB.evaluate("() => window.__WT.npcTourState()"))
                if ta['override'] is False and ta['rejoin'] is None and tb['override'] is False and tb['rejoin'] is None:
                    return ta, tb
                await pgA2.wait_for_timeout(400)
            return ta, tb

        async def npc_pair(calm=True):
            if calm:
                ta, tb = await wait_calm()
            a, b = await asyncio.gather(
                pgA2.evaluate("() => ({ s: window.__WT.npcState(), t: window.__WT.npcTourState() })"),
                pgB.evaluate("() => ({ s: window.__WT.npcState(), t: window.__WT.npcTourState() })"),
            )
            return {'A': a, 'B': b, 'dx': round(abs(a['s']['x'] - b['s']['x']), 2), 'dz': round(abs(a['s']['z'] - b['s']['z']), 2),
                    'segA': a['t']['seg'], 'segB': b['t']['seg'], 'ovA': a['t']['override'], 'ovB': b['t']['override']}

        await pgA2.wait_for_timeout(1200)
        p1 = await npc_pair()
        res['npc1'] = {k: p1[k] for k in ('dx', 'dz', 'segA', 'segB', 'ovA', 'ovB')}
        res['npc1']['A'] = p1['A']['s']; res['npc1']['B'] = p1['B']['s']
        print('NPC1', json.dumps(res['npc1'], ensure_ascii=False))
        fails.append(chk({'dx': p1['dx'] <= 1.2, 'dz': p1['dz'] <= 1.2, 'sameSeg': p1['segA'] == p1['segB'], 'rideStayDur': p1['A']['t']['rideStayDur'] == 3}, 'NPC A/B same UTC position (baseline)'))
        await pgA2.evaluate("() => window.__party.enterConcertHall()")
        await pgA2.wait_for_timeout(2500)
        p2 = await npc_pair()
        concA = await pgA2.evaluate("() => window.__WT.npcConcertState()")
        res['npc2'] = {k: p2[k] for k in ('dx', 'dz', 'segA', 'segB')}; res['npc2'].update({'concOn': concA['on'], 'inHall': concA['inHall']})
        print('NPC2', json.dumps(res['npc2'], ensure_ascii=False))
        fails.append(chk({'inHall': concA['inHall'] is True, 'notFollowing': concA['on'] is False, 'dx': p2['dx'] <= 1.2, 'dz': p2['dz'] <= 1.2, 'sameSeg': p2['segA'] == p2['segB']}, 'NPC: in hall standing → UTC tour still followed identically by A/B'))
        await pgA2.evaluate("() => window.__party.leaveConcertHall()")
        await pgA2.wait_for_timeout(1200)
        npa = await pgA2.evaluate("() => window.__WT.npcState()")
        await pgA2.evaluate("(p) => window.__WT.teleport(p.x + 2.2, p.z + 2.2)", {'x': npa['x'], 'z': npa['z']})
        await pgA2.wait_for_timeout(600)
        await pgA2.evaluate("() => window.__WT.giveGiftToHaneum()")
        await pgA2.wait_for_timeout(600)
        mid = await pgA2.evaluate("() => ({ t: window.__WT.npcTourState(), s: window.__WT.npcState() })")
        p3 = await npc_pair()
        res['npc3'] = {k: p3[k] for k in ('dx', 'dz', 'segA', 'segB', 'ovA', 'ovB')}
        res['npc3'].update({'midOverride': mid['t']['override'], 'midRejoin': mid['t']['rejoin'], 'rejoinA': p3['A']['t']['rejoin'], 'rejoinB': p3['B']['t']['rejoin'], 'rideStayA': p3['A']['t']['rideStay']})
        print('NPC3', json.dumps(res['npc3'], ensure_ascii=False))
        fails.append(chk({'wasOverride': res['npc3']['midOverride'] is True or res['npc3']['midRejoin'] is not None,
                          'back': p3['dx'] <= 1.2 and p3['dz'] <= 1.2, 'sameSeg': p3['segA'] == p3['segB'], 'rejoinDone': p3['A']['t']['rejoin'] is None},
                         'NPC: after personal gift reaction → snaps back to UTC (A/B match again)'))
        print('ERRS_NPC', json.dumps({'B_c': cerrB[:3], 'B_p': errsB[:3], 'A2_c': cerrA2[:3], 'A2_p': errsA2[:3]}, ensure_ascii=False))
        fails.append(chk({'pageerrorB': len(errsB) == 0, 'consoleB': len(cerrB) == 0, 'pageerrorA2': len(errsA2) == 0, 'consoleA2': len(cerrA2) == 0}, 'NPC pages: no errors'))
        await pgB.close(); await pgA2.close()
        await br.close()                       # 앞 페이지들의 비디오 텍스처(스위프트셰이더)로 뒤 페이지 렌더가 죽지 않게 새 브라우저
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])

        # ===================== PAGE 4 : 눈밭 그리기 (확장·마스크·하트·폴라로이드·라벨) =====================
        ctxS = await br.new_context(viewport={'width': 430, 'height': 932}, accept_downloads=True)
        pgs, errsS, cerrS = await prep_page(ctxS, 'QA점검용S')
        slots = await pgs.evaluate("() => window.__WT.snowDrawSlots()")
        s0, s1 = slots[0], slots[1]
        res['slots'] = {'s0': s0, 's1': s1}
        print('SLOTS', json.dumps(res['slots'], ensure_ascii=False))
        fails.append(chk({'s0north': s0['z0'] <= -23.9 and s0['x0'] == 58 and s0['x1'] == 70 and s0['z1'] == -10.5,
                          's1big': s1['x0'] <= 35 and s1['x1'] >= 56 and s1['z0'] <= -68 and abs(s1['z1'] + 49.6) < 0.01}, 'slots expanded (1호 z -24~-10.5 · 2호 x35~56 z-68.5~-49.6)'))
        blk = await pgs.evaluate("""() => { const B = window.__WT.snowDrawBlockedAt;
            return { s0_cake: B(64, -23.75, 0), s0_stair: B(58, -22.0, 0), s0_freeN: B(64, -21.5, 0), s0_freeMid: B(64, -15, 0),
                     s1_free: B(45, -58, 0), s1_freeN: B(50, -67, 0), s1_freeW: B(36, -55, 0),
                     s1_cake: B(55, -50.0, 1), s1_freeNE: B(52, -62, 1), s1_treetest: B(33.5, -49.2, 1) }; }""")
        res['blocked'] = blk
        print('BLOCKED', json.dumps(res['blocked'], ensure_ascii=False))
        fails.append(chk({'cake': blk['s0_cake'] is True, 'stair': blk['s0_stair'] is True, 'freeN': blk['s0_freeN'] is False, 'freeMid': blk['s0_freeMid'] is False,
                          's1free': blk['s1_free'] is False, 's1cake': blk['s1_cake'] is True}, 'slot mask (cake collider · stairs blocked / extended north free)'))
        mstats = await pgs.evaluate("() => ({ s0: window.__WT.snowDrawMaskStats(0), s1: window.__WT.snowDrawMaskStats(1) })")
        res['maskStats'] = mstats
        print('MASKSTATS', json.dumps(mstats, ensure_ascii=False))
        fails.append(chk({'s0': mstats['s0']['hasMask'] and mstats['s0']['blocked'] > 100, 's1': mstats['s1']['hasMask'] and mstats['s1']['blocked'] > 100,
                          's0notAll': mstats['s0']['free'] > mstats['s0']['blocked'] * 10}, 'slot masks built (both slots have blocked+fade pixels)'))

        await pgs.evaluate("() => window.__WT.teleport(64, -12.0)")
        await pgs.wait_for_timeout(700)
        await pgs.evaluate("() => window.__WT.snowDrawEnter(0)")
        await pgs.wait_for_timeout(1200)
        e0 = await pgs.evaluate("""() => { const s = window.__WT.snowDrawState(); const top = document.querySelector('.sd-top').getBoundingClientRect();
            const done = document.getElementById('sd-done').getBoundingClientRect();
            return { active: s.active, cur: s.cur, cam: s.cam, player: s.player, top: { l: top.left, r: top.right, t: top.top, b: top.bottom },
              done: { l: done.left, r: done.right, t: done.top, b: done.bottom }, overlap: !(top.right <= done.left + 0.5 || top.bottom <= done.top + 0.5 || done.bottom <= top.top + 0.5),
              sub: document.querySelector('.sd-sub').textContent, uiOn: s.uiOn, loopErr: window.__wcLoopErr }; }""")
        res['enter0'] = e0
        print('ENTER0', json.dumps(e0, ensure_ascii=False))
        fails.append(chk({'active': e0['active'] and e0['cur'] == 0, 'bannerNoOverlap': e0['overlap'] is False, 'sub': '확대' in e0['sub'], 'loop': e0['loopErr'] is None}, 'slot0 enter · banner not overlapping [✕ 완료]'))
        await shot(pgs, f'{OUT}/slot0_enter.png')

        p_n = await pgs.evaluate("() => window.__WT.snowDrawUVToScreen(0.35, 0.06, 0)")
        p_n2 = await pgs.evaluate("() => window.__WT.snowDrawUVToScreen(0.65, 0.06, 0)")
        c_before = await pgs.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
        await pgs.evaluate(PTR_JS, ['pointerdown', 21, p_n['x'], p_n['y']])
        for k in range(1, 7):
            await pgs.evaluate(PTR_JS, ['pointermove', 21, p_n['x'] + (p_n2['x'] - p_n['x']) * k / 6, p_n['y'] + (p_n2['y'] - p_n['y']) * k / 6])
        await pgs.evaluate(PTR_JS, ['pointerup', 21, p_n2['x'], p_n2['y']])
        await pgs.wait_for_timeout(300)
        c_after = await pgs.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
        p_s = await pgs.evaluate("() => window.__WT.snowDrawUVToScreen(0.0 + (58 - 58) / 12, (-22 + 24) / 13.5, 0)")
        await pgs.evaluate(PTR_JS, ['pointerdown', 22, p_s['x'], p_s['y']])
        await pgs.evaluate(PTR_JS, ['pointerup', 22, p_s['x'], p_s['y']])
        await pgs.wait_for_timeout(300)
        c_after2 = await pgs.evaluate("() => window.__WT.snowDrawState().heightStats.carved")
        res['northDraw'] = {'before': c_before, 'afterNorth': c_after, 'afterBlocked': c_after2, 'blockedPt': p_s}
        print('NORTHDRAW', json.dumps(res['northDraw']))
        fails.append(chk({'north': c_after > c_before, 'blocked': c_after2 == c_after and p_s is not None}, 'slot0: draws in new north band; blocked stair area ignores pointer'))
        await pgs.evaluate("() => { const cv = document.getElementById('scene'); const r = cv.getBoundingClientRect(); cv.dispatchEvent(new WheelEvent('wheel', { deltaY: 6000, clientX: r.left + 215, clientY: r.top + 400, bubbles: true, cancelable: true })); }")
        await pgs.wait_for_timeout(200)
        zmax = await pgs.evaluate("() => window.__WT.snowDrawState().cam.dist")
        res['zoomMax'] = zmax
        fails.append(chk({'max60': abs(zmax - 60) < 0.05}, 'snow draw zoom-out clamp raised to 60'))
        await shot(pgs, f'{OUT}/slot0_north_draw.png')
        await pgs.evaluate("() => window.__WT.snowDrawExit()")
        await pgs.wait_for_timeout(600)

        # 2호 입장
        await pgs.evaluate("() => window.__WT.teleport(45.5, -50.5)")
        await pgs.wait_for_timeout(700)
        await pgs.evaluate("() => window.__WT.snowDrawEnter(1)")
        await pgs.wait_for_timeout(1400)
        e1 = await pgs.evaluate("""() => { const s = window.__WT.snowDrawState(); return { active: s.active, cur: s.cur, cam: s.cam, patch: s.patch,
            stamps: [...document.querySelectorAll('.sd-stamp')].map(b => b.dataset.stamp), stampTexts: [...document.querySelectorAll('.sd-stamp')].map(b => b.textContent.trim()) }; }""")
        res['enter1'] = e1
        print('ENTER1', json.dumps(e1, ensure_ascii=False))
        fails.append(chk({'active': e1['active'] and e1['cur'] == 1, 'camFits': 25 <= e1['cam']['dist'] <= 60,
                          'stamps4': e1['stamps'] == ['hoof', 'cat', 'dog', 'heart'], 'noStar': all('별' not in t for t in e1['stampTexts'])},
                         'slot1 enter (initial cam fits 21×18.9) · toolbar 4 stamps, no ⭐'))
        await shot(pgs, f'{OUT}/slot1_enter.png')
        fb = await pgs.evaluate("() => { window.__WT.snowDrawSetTool('stamp', 'star'); return window.__WT.snowDrawState().stamp; }")
        res['starFallback'] = fb
        fails.append(chk({'fallback': fb == 'hoof'}, 'sdSetTool(star) falls back to hoof'))
        await pgs.evaluate("() => window.__WT.snowDrawSetTool('stamp', 'heart')")
        await pgs.evaluate("() => window.__WT.snowDrawStampAt('heart', 0.5, 0.5, 0)")
        await pgs.wait_for_timeout(400)
        heart = await pgs.evaluate("""() => { const W = window.__WT;
            const N = 81, u0 = 0.5, v0 = 0.5, du = 0.048, dv = 0.056;
            const D = [];
            for (let j = 0; j < N; j++) { const row = []; for (let i = 0; i < N; i++) {
              const u = u0 - du + (2 * du) * i / (N - 1), v = v0 - dv + (2 * dv) * j / (N - 1);
              row.push(1 - W.snowDrawPixel(u, v));
            } D.push(row); }
            const car = (j, i) => D[j][i] > 0.16;
            let cnt = 0, minJ = N, maxJ = -1, minI = N, maxI = -1;
            for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) if (car(j, i)) { cnt++; minJ = Math.min(minJ, j); maxJ = Math.max(maxJ, j); minI = Math.min(minI, i); maxI = Math.max(maxI, i); }
            const rowRuns = (j) => { let runs = [], inr = false, a = 0; for (let i = 0; i < N; i++) { const c = car(j, i); if (c && !inr) { inr = true; a = i; } else if (!c && inr) { inr = false; runs.push([a, i - 1]); } } if (inr) runs.push([a, N - 1]); return runs; };
            const wj = []; for (let j = 0; j < N; j++) { const rs = rowRuns(j); wj.push(rs.reduce((s, r) => s + (r[1] - r[0] + 1), 0)); }
            const span = Math.max(1, maxJ - minJ);
            const jTop = minJ + Math.round(span * 0.04), jMid = minJ + Math.round(span * 0.5), jBot = maxJ - Math.round(span * 0.07);
            let symErr = 0, symN = 0;
            for (let j = minJ; j <= maxJ; j++) for (let i = minI; i <= maxI; i++) { const mi = (minI + maxI) - i; symErr += Math.abs(D[j][i] - D[j][mi]); symN++; }
            const maxW = Math.max.apply(null, wj); const maxWJrel = (wj.indexOf(maxW) - minJ) / span;
            return { cnt, bbox: [minI, maxI, minJ, maxJ], span,
              topRuns: rowRuns(jTop), midRuns: rowRuns(jMid), bottomRuns: rowRuns(jBot),
              topWidth: wj[jTop], midWidth: wj[jMid], bottomWidth: wj[jBot], maxWidth: maxW, maxWRrel: +maxWJrel.toFixed(2),
              symAvg: +(symErr / symN).toFixed(4), cxRel: +(((minI + maxI) / 2) / (N - 1)).toFixed(3), cyRel: +(((minJ + maxJ) / 2) / (N - 1)).toFixed(3) }; }""")
        res['heart'] = heart
        print('HEART', json.dumps(heart, ensure_ascii=False))
        tipc = (heart['bottomRuns'][0][0] + heart['bottomRuns'][0][1]) / 2 if len(heart['bottomRuns']) == 1 else -99
        fails.append(chk({'carved': heart['cnt'] > 250,
                          'twoLobesTop': len(heart['topRuns']) == 2,
                          'oneTipBottom': len(heart['bottomRuns']) == 1,
                          'centeredTip': abs(tipc - 40) <= 3,
                          'wideMid': heart['midWidth'] >= heart['topWidth'] and heart['midWidth'] >= heart['bottomWidth'] * 1.4,
                          'widestMid': 0.2 <= heart['maxWRrel'] <= 0.72,
                          'symmetric': heart['symAvg'] < 0.03,
                          'center': abs(heart['cxRel'] - 0.5) < 0.02}, '❤️ heart stamp: upright (2 lobes top, pointed tip bottom), symmetric, plump'))
        # 하트 확대 캡처
        await pgs.evaluate("() => { const W = window.__WT; W.view.dist = 13; W.snapCamera(); }")
        await pgs.wait_for_timeout(700)
        await shot(pgs, f'{OUT}/heart_stamp.png')
        await pgs.evaluate("() => { const W = window.__WT; W.view.dist = 52; W.snapCamera(); }")
        await pgs.wait_for_timeout(300)

        # ---------- 9. 📸 사진 저장 → 폴라로이드 저장 파이프라인 ----------
        await pgs.evaluate("() => document.getElementById('sd-photo').click()")
        await pgs.wait_for_timeout(1600)
        ph = await pgs.evaluate("""() => { const el = document.getElementById('photo'); const img = document.getElementById('photo-img');
            return { open: el.classList.contains('open'), cls: el.className, title: document.getElementById('photo-title').textContent,
              srcLen: (img.src || '').length, srcHead: (img.src || '').slice(0, 22), zPhoto: getComputedStyle(el).zIndex,
              zSd: getComputedStyle(document.getElementById('snow-draw-ui')).zIndex, hasSave: !!document.getElementById('photo-save'),
              hasShare: !!document.getElementById('photo-share'), memo: !!document.getElementById('photo-memo'),
              tip: document.querySelector('.photo-tip').textContent, saveDisabled: document.getElementById('photo-save').disabled }; }""")
        res['polaroid'] = ph
        print('POLAROID', json.dumps(ph, ensure_ascii=False))
        fails.append(chk({'open': ph['open'] and 'sd-photo' in ph['cls'], 'title': '눈밭' in ph['title'], 'img': ph['srcLen'] > 20000 and ph['srcHead'].startswith('data:image/png'),
                          'above': int(ph['zPhoto']) > int(ph['zSd']), 'btns': ph['hasSave'] and ph['hasShare'] and ph['memo'], 'longPress': '눌러' in ph['tip']},
                         '📸 사진 저장 → polaroid preview modal (frame/date/memo · save/share · iOS long-press tip)'))
        await shot(pgs, f'{OUT}/polaroid_modal.png')
        try:
            async with pgs.expect_download(timeout=20000) as dl_info:
                await pgs.evaluate("() => document.getElementById('photo-save').click()")
            dl = await dl_info.value
            dp = f'{OUT}/polaroid_saved.png'
            try: await dl.save_as(dp)
            except Exception: pass
            res['download'] = {'name': dl.suggested_filename}
            print('DOWNLOAD', res['download'])
            fails.append(chk({'name': dl.suggested_filename.startswith('winter-daydream-snowfield-') and dl.suggested_filename.endswith('.png')}, 'polaroid 💾 사진 저장 downloads snowfield polaroid PNG'))
        except Exception as e:
            res['download'] = {'err': str(e)[:120]}
            print('DOWNLOAD_ERR', res['download'])
            fails.append(chk({'dl': False}, 'polaroid 💾 사진 저장 downloads snowfield polaroid PNG'))
        await pgs.evaluate("() => document.getElementById('photo-close').click()")
        await pgs.wait_for_timeout(500)
        await pgs.evaluate("() => window.__WT.snowDrawExit()")
        await pgs.wait_for_timeout(600)

        lab = await pgs.evaluate("() => window.__WT.deer.root.children.filter(c => c.isSprite).map(c => ({ ro: c.renderOrder, vis: c.visible }))")
        res['labels'] = lab
        fails.append(chk({'order': any(l['ro'] >= 8 for l in lab)}, 'nick label sprite renderOrder ≥ 8 (drawn above snow patch)'))

        res['errorsS'] = {'pageerror': errsS[:5], 'console': cerrS[:5], 'loopErr': await pgs.evaluate("() => window.__wcLoopErr")}
        fails.append(chk({'pageerror': len(errsS) == 0, 'console': len(cerrS) == 0, 'loopErr': res['errorsS']['loopErr'] is None}, 'snow-draw page: no pageerror / console error / loop error'))
        res['pass'] = all(fails)
        open(f'{OUT}/result.json', 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1))
        print('RESULT', MODE, 'PASS' if res['pass'] else 'FAIL', f'({sum(fails)}/{len(fails)})')
        await br.close()

    if res.get('pass'):
        pre = 'am19_' if MODE == 'local' else 'am19_live_'
        for src_p, dst in [(f'{OUT}/haneumsi_sky.png', f'{DL}/{pre}haneumsi_sky.png'), (f'{OUT}/heart_stamp.png', f'{DL}/{pre}heart_stamp.png'),
                           (f'{OUT}/slot0_enter.png', f'{DL}/{pre}slot0_enter.png'), (f'{OUT}/slot0_north_draw.png', f'{DL}/{pre}slot0_north_draw.png'),
                           (f'{OUT}/slot1_enter.png', f'{DL}/{pre}slot1_enter.png'), (f'{OUT}/polaroid_modal.png', f'{DL}/{pre}polaroid_modal.png'),
                           (f'{OUT}/polaroid_saved.png', f'{DL}/{pre}polaroid_saved.png'), (f'{OUT}/tv_elv39.png', f'{DL}/{pre}tv_elv39.png')]:
            try: shutil.copyfile(src_p, dst)
            except Exception as e: print('copy fail', e)
    return 0 if res.get('pass') else 1


sys.exit(asyncio.run(main()))

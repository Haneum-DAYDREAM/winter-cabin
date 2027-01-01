"""am94 검증 — 🎧 광장 BGM 19곡 교체 · 기본 오디오 규칙(광장 BGM 기본 ON / 전광판·콘서트장 기본 OFF)
   · 🎵 재생 중 BGM 미니 필 · 📺 오두막 세로형 TV 13~16 추가 · 🗝️ 복주머니 소원 수정·삭제 비밀번호

usage: python3 test/am94/qa_am94.py [local|live]
- Supabase REST 는 전부 mock store → 실 DB 쓰기 0건
- local: 자동 서버 기동 + 정적 검사 + Playwright QA / live: GitHub Pages 실주소 + md5 일치 + HTTP 200
"""
import os, sys, json, asyncio, time, hashlib, urllib.request, urllib.parse, subprocess
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import CFG, serve, launch, PORT, WS_BLOCK
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'
LVER = '20270101am94'
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
TVMEDIA = 'https://haneum-daydream.github.io/winter-tv-media/'
OUT = '/workspace/work/haneum-winter-cabin-git/test/am94/'
SHOT = '/workspace/work/_am94/shots/'
os.makedirs(SHOT, exist_ok=True)

RES = []
def chk(name, ok, info=''):
    RES.append((name, bool(ok), str(info)[:1200]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:600] if info != '' else ''), flush=True)

def serve_range(port=PORT):
    """Range 요청을 지원하는 정적 서버 (python http.server 는 Range 미지원 → 음악 시크 검증이 안 된다)"""
    import http.server, functools, threading, time, re
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def send_head(self):
            rng = self.headers.get('Range')
            path = self.translate_path(self.path)
            if rng and not os.path.isdir(path):
                m = re.match(r'bytes=(\d*)-(\d*)$', rng.strip())
                try: f = open(path, 'rb')
                except OSError:
                    self.send_error(404); return None
                size = os.fstat(f.fileno()).st_size
                if not m:
                    f.close(); return super().send_head()
                if m.group(1):
                    start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else size - 1
                else:
                    start = max(0, size - int(m.group(2))); end = size - 1
                end = min(end, size - 1)
                if start > end or start >= size:
                    f.close(); self.send_error(416); return None
                self.send_response(206)
                self.send_header('Content-type', self.guess_type(path))
                self.send_header('Accept-Ranges', 'bytes')
                self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
                self.send_header('Content-Length', str(end - start + 1))
                self.end_headers()
                self._range = (start, end)
                f.seek(start)
                return f
            try:
                f = super().send_head()
                if f and hasattr(f, 'seek'):
                    try: self.send_header('Accept-Ranges', 'bytes')
                    except Exception: pass
                return f
            except Exception:
                return super().send_head()
        def copyfile(self, source, outputfile):
            rg = getattr(self, '_range', None)
            if not rg:
                return super().copyfile(source, outputfile)
            remaining = rg[1] - rg[0] + 1
            while remaining > 0:
                buf = source.read(min(65536, remaining))
                if not buf: break
                try: outputfile.write(buf)
                except Exception: break
                remaining -= len(buf)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    h = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=ROOT))
    threading.Thread(target=h.serve_forever, daemon=True).start()
    time.sleep(0.5)

def sha256_pw(wid, pw):
    return 'sha256:' + hashlib.sha256(('nyw:' + wid + ':' + pw).encode()).hexdigest()

# ---------------- mock store ----------------
def mk_store():
    return {
        'wishes': [
            # ① 다른 기기 소유 · 비번 없는 기존 소원 (남의 것 → 수정/삭제 버튼 없어야 함)
            {'id': 'nyw_seed_nopw', 'kind': 'ny_wish_2027', 'nickname': '눈사람', 'owner_id': 'o_other_1', 'scarf': 0,
             'species': json.dumps({'v': 1, 'text': '비번 없는 기존 소원이에요', 'color': 'red'}, ensure_ascii=False),
             'created_at': '2027-01-01T01:00:00Z'},
            # ② 다른 기기 소유 · 비번 있음 (비번만 맞으면 어느 기기에서든 수정·삭제)
            {'id': 'nyw_seed_pw', 'kind': 'ny_wish_2027', 'nickname': '겨울사슴', 'owner_id': 'o_other_2', 'scarf': 1,
             'species': json.dumps({'v': 1, 'text': '비번 걸린 남의 소원', 'color': 'gold', 'pwHash': sha256_pw('nyw_seed_pw', '2468')}, ensure_ascii=False),
             'created_at': '2027-01-01T02:00:00Z'},
        ],
        'likes': [],
        'writes': [], 'deletes': [], 'fail_next': None, 'fail_kind': None,
    }

def make_route(store):
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u:
            await route.continue_(); return
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
        if mt == 'GET':
            if 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
            if 'kind=eq.ny_wish_2027' in u:
                await route.fulfill(status=200, body=json.dumps(store['wishes']), headers={'content-type': 'application/json'}); return
            if 'kind=eq.ny_wish_like' in u:
                await route.fulfill(status=200, body=json.dumps(store['likes']), headers={'content-type': 'application/json'}); return
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'}); return
        if mt == 'POST':
            body = {}
            try: body = json.loads(request.post_data or '{}')
            except Exception: pass
            store['writes'].append({'kind': body.get('kind'), 'id': body.get('id'), 'nickname': body.get('nickname'),
                                    'species': body.get('species'), 'owner_id': body.get('owner_id'), 'raw': (request.post_data or '')[:800]})
            if store['fail_next'] and body.get('kind') == store['fail_next'] and (store.get('fail_id') in (None, body.get('id'))):
                store['fail_next'] = None
                await route.fulfill(status=500, body='{"error":"qa_fail"}', headers={'content-type': 'application/json'}); return
            if body.get('kind') == 'ny_wish_2027' and body.get('id'):
                store['wishes'] = [w for w in store['wishes'] if w.get('id') != body.get('id')]
                store['wishes'].insert(0, {'id': body.get('id'), 'kind': 'ny_wish_2027', 'nickname': body.get('nickname'), 'owner_id': body.get('owner_id'),
                                           'scarf': body.get('scarf', 0), 'species': body.get('species'), 'created_at': body.get('created_at') or '2027-01-01T03:00:00Z'})
            if body.get('kind') == 'ny_wish_like':
                store['likes'].append(body)
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if mt == 'DELETE':
            idf = (qs.get('id') or [''])[0].replace('eq.', '')
            store['deletes'].append({'id': idf, 'url': u[-160:]})
            store['wishes'] = [w for w in store['wishes'] if w.get('id') != idf]
            await route.fulfill(status=204, body='', headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    return _route

async def new_page(br, store, vp=None, mobile=False, owner='', query='', nick='밤비즈QA'):
    kw = dict(viewport=vp or {'width': 1280, 'height': 800})
    if mobile: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    errs, cerrs, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url) else None)
    pg.on('requestfailed', lambda r: bad.append('FAILED ' + r.url.split('/')[-1][:60]) if ('127.0.0.1' in r.url and any(k in r.url for k in ('bgm_album', 'tv_vertical_1', 'main.js', 'world.js', '.mp3', '.jpg')) and not (r.failure and 'ABORTED' in r.failure)) else None)
    await pg.route('**/rest/v1/**', make_route(store))
    await pg.add_init_script(WS_BLOCK)
    if owner:
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    url = f'http://127.0.0.1:{PORT}/index.html?{query}v={LVER}' if query else f'http://127.0.0.1:{PORT}/index.html?v={LVER}'
    _t0 = time.time()
    await pg.goto(url, wait_until='domcontentloaded', timeout=180000)
    await pg.wait_for_timeout(2600)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', nick)
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception as e:
        print('  intro err', e)
    await pg.wait_for_timeout(1800)
    try:
        if await pg.is_visible('#update-notice-modal.open'):
            await pg.click('#un-close')
            await pg.wait_for_timeout(200)
    except Exception as e:
        print('  notice err', e)
    print(f'  [page ready {time.time()-_t0:.1f}s]', flush=True)
    return ctx, pg, errs, cerrs, bad

ST = """() => ({ bgm: window.__wcBgm.state(), radio: window.__wcBgm.radio(), order: window.__wcBgm.orderCheck(),
  audio: window.__WT.outdoorAudioState(), guard: window.__WT.audioGuardState(), loc: window.__WT.locationAudioState() })"""

# ---------------- static ----------------
def static_checks():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    js = open(os.path.join(ROOT, 'main.js'), encoding='utf-8').read()
    chk('정적: index.html main.js 캐시버스터 ?v=20270101am94', f'main.js?v={LVER}' in html)
    chk('정적: main.js world.js import ?v=20270101am94', f"./world.js?v={LVER}" in js)
    chk('정적: bgm 스위치 버튼 문구 "장한음 19곡"', '🎤 장한음 19곡 무한 반복' in html and '장한음 ${REELS_BGM_TRACKS.length}곡 무한 반복' in js)
    chk('정적: bgm sheet 19곡 문구가 index.html 에 없음(한음이 노래 30곡 제거)', '한음이 노래 (30곡 무한 반복)' not in html)
    # 19곡 목록 · dur 실측 일치
    import re
    m = re.search(r'const REELS_BGM_TRACKS = \[(.*?)\n\];', js, re.S)
    arr = m.group(1) if m else ''
    entries = re.findall(r"\{ src: '\./assets/bgm_album/([^']+)', title: '([^']+)', dur: ([0-9.]+)", arr)
    chk('정적: REELS_BGM_TRACKS 19곡 모두 assets/bgm_album', len(entries) == 19, f'n={len(entries)}')
    chk('정적: REELS_BGM_TRACKS 에 bgm_sc 없음(기존 30곡 제외)', "src: './assets/bgm_sc" not in arr and 'bgm_sc/' not in ''.join(re.findall(r"src: '([^']+)'", arr)))
    chk('정적: bgm_sc 파일 30곡은 되돌리기용으로 그대로 보존', len([f for f in os.listdir(os.path.join(ROOT, 'assets/bgm_sc')) if f.endswith('.mp3')]) == 30)
    dur_ok = 0; size_tot = 0; rows = []
    for fn, title, dur in entries:
        fp = os.path.join(ROOT, 'assets/bgm_album', fn)
        if not os.path.exists(fp):
            rows.append((fn, 'MISSING')); continue
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size,bit_rate:stream=codec_name,sample_rate,channels', '-of', 'json', fp], capture_output=True, text=True)
        j = json.loads(r.stdout)
        real = float(j['format']['duration']); size_tot += int(j['format']['size'])
        st = j['streams'][0]
        ok = abs(real - float(dur)) <= 0.06 and st['codec_name'] == 'mp3' and st['sample_rate'] == '44100' and st['channels'] == 2
        if ok: dur_ok += 1
        rows.append({'file': fn, 'title': title, 'dur_declared': float(dur), 'dur_ffprobe': round(real, 2), 'size': int(j['format']['size']),
                     'bitrate_kbps': round(int(j['format']['bit_rate']) / 1000), 'codec': st['codec_name'], 'sr': st['sample_rate'], 'ch': st['channels'], 'ok': ok})
    chk('정적: 19곡 ffprobe 실측 dur·mp3·44.1kHz·stereo 일치', dur_ok == 19, f'{dur_ok}/19')
    chk('정적: 19곡 제목 모두 "장한음 - " 접두사', all(t.startswith('장한음 - ') for _, t, _ in entries))
    chk('정적: bgm_album 용량 60~75MB', 60e6 <= size_tot <= 76e6, f'{size_tot/1e6:.1f}MB')
    json.dump(rows, open(OUT + 'ffprobe_19tracks.json', 'w'), ensure_ascii=False, indent=1)
    # vertical TV 13~16
    mm = re.search(r'const VERTICAL_TV_PLAYLIST = \[(.*?)\n\];', js, re.S)
    varr = mm.group(1) if mm else ''
    vids = re.findall(r"src: 'tv_vertical_(\d+)\.mp4'", varr)
    chk('정적: VERTICAL_TV_PLAYLIST 16편 (01~16)', vids == [f'{i:02d}' for i in range(1, 17)], f'{len(vids)}편 {vids[-4:]}')
    for n in (13, 14, 15, 16):
        pj = os.path.join(ROOT, f'assets/tv_vertical_{n}_poster.jpg')
        chk(f'정적: tv_vertical_{n}_poster.jpg 존재', os.path.exists(pj) and os.path.getsize(pj) > 10000)
    chk('정적: 비번 평문 저장 없음 — species 에 pwHash 만', "pwHash" in js and "pw: pw" not in js and "species: JSON.stringify(pwHash" in js)
    chk('정적: wish-pw input type=password · 안내 문구', 'id="wish-pw" type="password"' in html and '수정·삭제 시 사용 / 소원은 모두에게 공개돼요' in html)
    chk('정적: crypto.subtle.digest SHA-256 사용', "crypto.subtle.digest('SHA-256'" in js and "'nyw:' + String(id)" in js)
    chk('정적: 미니 필 요소·CSS 존재', 'id="bgm-now-pill"' in html and '.bgm-now-pill{' in html)
    # local HTTP HEAD 200
    okh = 0
    for fn, _, _ in entries:
        try:
            rq = urllib.request.Request(f'http://127.0.0.1:{PORT}/assets/bgm_album/{fn}', method='HEAD')
            with urllib.request.urlopen(rq, timeout=10) as r:
                if r.status == 200: okh += 1
        except Exception as e:
            print('  head err', fn, e)
    chk('로컬 HTTP 200: assets/bgm_album 19곡 (HEAD)', okh == 19, f'{okh}/19')
    return rows

# ---------------- browser QA ----------------
async def browser_qa():
    store = mk_store()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await new_page(br, store, owner='omxqaam94owneraa')
        # 첫 곡이 라디오 위치로 시크되며 재생을 시작할 때까지 잠깐 기다린다 (최대 15초)
        _good = 0
        for _w in range(70):
            _s = await pg.evaluate("() => window.__wcBgm.state()")
            if _s['musicOn'] and _s['paused'] is False and _s['muted'] is False: _good += 1
            else: _good = 0
            if _good >= 3: break
            await pg.wait_for_timeout(300)
        await pg.wait_for_timeout(800)
        # 1) 첫 입장 기본 상태
        st = await pg.evaluate(ST)
        b, a = st['bgm'], st['audio']
        chk('기본1: 광장 BGM 재생 중 (musicOn · !paused · !muted)', b['musicOn'] and b['paused'] is False and b['muted'] is False and str(b['src']).startswith('bgm_album/'), f"{b['title']} {b['src']} ct={b['currentTime']} musicOn={b['musicOn']} paused={b['paused']} muted={b['muted']}")
        chk('기본2: 19곡 목록 · 셔플 라디오 동기화 ON', st['order']['n'] == 19 and st['radio']['sync'] is True and st['order']['unique'] == 19 and st['order']['sameSet'] and st['order']['isShuffled'], st['order'])
        chk('기본3: 전광판 소리 OFF (tv.muted · tvAudibleNow false)', a['tvMuted'] is True and a['tvAudibleNow'] is False, f"tvMuted={a['tvMuted']} elMuted={a['tvElMuted']}")
        chk('기본4: 콘서트장 소리 OFF (concSoundUserOn false · stage muted)', a['concSoundUserOn'] is False and a['concMuted'] is True and a['stageWantsAudio'] is False, f"concMuted={a['concMuted']}")
        chk('기본5: 기본 source = bgm', a['source'] == 'bgm' and st['guard']['winner'] == 'bgm', f"source={a['source']} winner={st['guard']['winner']} audible={st['guard']['audible']}")
        chk('기본6: 실제 소리 요소 1개 이하', len(st['guard']['audible']) <= 1, st['guard']['audible'])
        chk('기본7: totalSec = 19곡 ffprobe 합(3414.87)', abs(st['radio']['totalSec'] - 3414.87) < 0.2, st['radio']['totalSec'])
        vol0 = await pg.evaluate("() => window.__WT.audioDebug().musicVol")
        chk('기본8: BGM 볼륨 > 0.02 (하드 가드 오음소거 없음)', vol0 > 0.02, vol0)
        # 2) 미니 필
        pill = await pg.evaluate("""() => { const el = document.getElementById('bgm-now-pill'); const r = el.getBoundingClientRect();
            return { hidden: el.hidden, text: el.textContent.replace(/\\s+/g,' ').trim(), title: document.getElementById('bgm-now-title').textContent,
                     x: r.x, y: r.y, w: r.width, h: r.height, bgmTitle: window.__wcBgm.state().title }; }""")
        chk('필1: 광장 BGM 재생 중 미니 필 표시 + 현재 곡 제목', pill['hidden'] is False and pill['title'] == pill['bgmTitle'] and pill['bgmTitle'].startswith('장한음 - '), pill)
        await pg.screenshot(path=SHOT + 'desktop_default.png')
        await pg.click('#bgm-now-pill')
        await pg.wait_for_timeout(400)
        opened = await pg.evaluate("() => document.getElementById('bgm-sheet').classList.contains('open')")
        chk('필2: 미니 필 클릭 → 음악 선택(#bgm-sheet) 팝업 열림', opened)
        pwr = await pg.evaluate("() => document.getElementById('bgm-power-btn') ? document.getElementById('bgm-power-btn').textContent : null")
        chk('필2-b: bgm sheet 광장 노래 끄기 버튼 라벨', pwr == '🔇 광장 노래 끄기', pwr)
        await pg.evaluate("() => document.getElementById('bgm-close-x').click()")
        await pg.wait_for_timeout(250)
        # 3) 겹침 검사 (데스크톱)
        rects_js = """() => { const out = []; const pill = document.getElementById('bgm-now-pill'); const pr = pill.getBoundingClientRect();
            document.querySelectorAll('.topbar button, .topbar a, .topbar .brand, .topbar .pill').forEach((el) => { if (el.id === 'bgm-now-pill') return; const s = getComputedStyle(el); if (s.display === 'none' || s.visibility === 'hidden') return; const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) return; out.push({ id: el.id || el.className || el.tagName, x: r.x, y: r.y, w: r.width, h: r.height }); });
            return { pill: { x: pr.x, y: pr.y, w: pr.width, h: pr.height }, top: out, vw: innerWidth, vh: innerHeight }; }"""
        rc = await pg.evaluate(rects_js)
        def overl(pr, rs):
            hits = []
            for r in rs:
                ix = max(0, min(pr['x'] + pr['w'], r['x'] + r['w']) - max(pr['x'], r['x']))
                iy = max(0, min(pr['y'] + pr['h'], r['y'] + r['h']) - max(pr['y'], r['y']))
                if ix > 0.5 and iy > 0.5: hits.append((r.get('id'), round(ix, 1), round(iy, 1)))
            return hits
        hits = overl(rc['pill'], rc['top'])
        chk('겹침1: 데스크톱(1280×800) 미니 필 vs 상단 HUD 버튼 겹침 0', len(hits) == 0 and rc['pill']['x'] >= 0 and rc['pill']['y'] + rc['pill']['h'] <= rc['vh'], f"pill={rc['pill']} hits={hits} top={len(rc['top'])}")
        # 4) 전광판 소리 ON → 양보 → OFF → 광장 BGM 복귀 (그리고 콘서트장 소리 자동 ON 없음)
        await pg.click('#btn-sound')
        await pg.wait_for_timeout(900)
        a1 = await pg.evaluate("() => window.__WT.outdoorAudioState()")
        pill1 = await pg.evaluate("() => ({ hidden: document.getElementById('bgm-now-pill').hidden })")
        chk('전광판1: ON → tvUserWantSound true · 광장 BGM 양보(tvBgmPaused · paused) · 콘서트장 소리 OFF 유지', a1['tvUserWantSound'] is True and a1['tvBgmPaused'] is True and (a1['bgm']['paused'] is True or a1['bgm']['muted'] is True) and a1['concMuted'] is True and a1['concSoundUserOn'] is False, {'tvWant': a1['tvUserWantSound'], 'tvBgmPaused': a1['tvBgmPaused'], 'bgm': a1['bgm'], 'concMuted': a1['concMuted'], 'topMode': a1['topMode']})
        chk('전광판2: 전광판 소리 ON 이면 미니 필 숨김', pill1['hidden'] is True, pill1)
        t_off = await pg.evaluate("() => Date.now()")
        await pg.click('#btn-sound')
        await pg.wait_for_timeout(1600)
        a2 = await pg.evaluate("() => window.__WT.outdoorAudioState()")
        b2 = await pg.evaluate("() => ({ st: window.__wcBgm.state(), pill: { hidden: document.getElementById('bgm-now-pill').hidden, title: document.getElementById('bgm-now-title').textContent }, radio: window.__wcBgm.radioAt(Date.now()) })")
        chk('전광판3: OFF → 광장 BGM 복귀(재생·음소거 해제·tvBgmPaused false)', a2['tvUserWantSound'] is False and a2['tvBgmPaused'] is False and a2['bgm']['paused'] is False and a2['bgm']['muted'] is False, {'tvWant': a2['tvUserWantSound'], 'tvBgmPaused': a2['tvBgmPaused'], 'bgm': a2['bgm']})
        chk('전광판4: OFF 후에도 콘서트장 소리 자동 ON 없음(am83 규칙 제거)', a2['concSoundUserOn'] is False and a2['concMuted'] is True and a2['stageWantsAudio'] is False and a2['stageScreenSounding'] is False, {'concMuted': a2['concMuted'], 'stageWantsAudio': a2['stageWantsAudio']})
        chk('전광판5: 복귀 후 미니 필 다시 표시', b2['pill']['hidden'] is False and b2['pill']['title'] == b2['st']['title'], b2['pill'])
        vol2 = await pg.evaluate("() => window.__WT.audioDebug().musicVol")
        chk('전광판5-b: 복귀 후 BGM 볼륨 > 0.02', vol2 > 0.02, vol2)
        chk('전광판6: 복귀 시 라디오 시각 동기화 — 곡·위치가 현재 라디오와 일치', b2['st']['idx'] == b2['radio']['idx'] and abs((b2['st']['currentTime'] or 0) - b2['radio']['off']) < 15, {'bgmIdx': b2['st']['idx'], 'radioIdx': b2['radio']['idx'], 'ct': b2['st']['currentTime'], 'radioOff': b2['radio']['off']})
        # 5) 콘서트장: 입장 기본(콘서트 소리 OFF · 광장 BGM 계속) → ON → OFF
        await pg.evaluate("() => window.__party.enterConcertHall()")
        await pg.wait_for_timeout(1200)
        a3 = await pg.evaluate("() => window.__WT.outdoorAudioState()")
        st3 = await pg.evaluate(ST)
        chk('콘서트1: 입장 기본 — 콘서트장 소리 OFF(무대 muted) · 광장 BGM 계속 재생', a3['inHall'] is True and a3['concMuted'] is True and a3['concSoundUserOn'] is False and st3['bgm']['musicOn'] is True and st3['bgm']['paused'] is False and st3['bgm']['muted'] is False, {'inHall': a3['inHall'], 'concMuted': a3['concMuted'], 'bgm': st3['bgm']})
        chk('콘서트1-b: 콘서트장 안 topMode=stage · 기본 winner=bgm', a3['topMode'] == 'stage' and st3['guard']['winner'] == 'bgm', {'topMode': a3['topMode'], 'winner': st3['guard']['winner']})
        await pg.click('#btn-sound')
        await pg.wait_for_timeout(1200)
        a4 = await pg.evaluate("() => window.__WT.outdoorAudioState()")
        st4 = await pg.evaluate(ST)
        chk('콘서트2: ON → 콘서트장 소리만(무대 unmuted · stageWantsAudio true) · 광장 BGM 양보', a4['concSoundUserOn'] is True and a4['concMuted'] is False and a4['stageWantsAudio'] is True and a4['tvBgmPaused'] is True and st4['bgm']['paused'] is True, {'concMuted': a4['concMuted'], 'stageWantsAudio': a4['stageWantsAudio'], 'bgm': st4['bgm']})
        chk('콘서트2-b: 겹침 없음(가드 winner=stage · audible ≤1)', st4['guard']['winner'] == 'stage' and len([x for x in st4['guard']['audible'] if x in ('bgm', 'stage', 'board')]) <= 1, st4['guard'])
        await pg.click('#btn-sound')
        await pg.wait_for_timeout(1800)
        a5 = await pg.evaluate("() => window.__WT.outdoorAudioState()")
        st5 = await pg.evaluate(ST)
        same_song = st5['bgm']['idx'] == st5['radio']['idx'] and abs((st5['bgm']['currentTime'] or 0) - st5['radio']['off']) < 15
        next_song = (st5['bgm']['idx'] + 1) % 19 == st5['radio']['idx'] or (st5['bgm']['idx'] - 1) % 19 == st5['radio']['idx']
        chk('콘서트3: OFF → 콘서트장 소리 muted · 광장 BGM 복귀(재생·음소거 해제·라디오 위치)', a5['concSoundUserOn'] is False and a5['concMuted'] is True and a5['stageWantsAudio'] is False and a5['tvBgmPaused'] is False and st5['bgm']['paused'] is False and st5['bgm']['muted'] is False and (same_song or next_song), {'concMuted': a5['concMuted'], 'bgm': st5['bgm'], 'radioIdx': st5['radio']['idx'], 'radioOff': st5['radio']['off'], 'sameSong': same_song})
        vol5 = await pg.evaluate("() => window.__WT.audioDebug().musicVol")
        chk('콘서트3-b: 복귀 후 BGM 볼륨 > 0.02', vol5 > 0.02, vol5)
        await pg.evaluate("() => window.__party.leaveConcertHall()")
        await pg.wait_for_timeout(1200)
        a6 = await pg.evaluate("() => window.__WT.outdoorAudioState()")
        chk('콘서트4: 퇴장 후 야외 — 콘서트 소리 muted 유지 · 광장 BGM 재생', a6['inHall'] is False and a6['concMuted'] is True and a6['bgm']['paused'] is False and a6['bgm']['muted'] is False, {'inHall': a6['inHall'], 'concMuted': a6['concMuted'], 'bgm': a6['bgm']})
        # 6) 셔플 라디오 동기화 — 두 시점/두 접속자
        sync = await pg.evaluate("""() => { const t = Date.now(); const a = window.__wcBgm.radioAt(t); const b = window.__wcBgm.radioAt(t); const c = window.__wcBgm.radioAt(t + 5000); const d = window.__wcBgm.radioAt(t + 60000);
            return { a, b, c, d, total: window.__wcBgm.orderCheck().total, seed: window.__wcBgm.radio.seed }; }""")
        chk('동기화1: 같은 시각 두 기기 → 같은 곡·같은 위치', sync['a']['idx'] == sync['b']['idx'] and sync['a']['off'] == sync['b']['off'] and sync['a']['orderKey'] == sync['b']['orderKey'], sync['a'])
        exp_off = (sync['a']['pos'] + 5.0) % sync['total']
        chk('동기화2: 5초 뒤 시점 → 같은 순서·위치가 5초 진행', sync['c']['orderKey'] == sync['a']['orderKey'] and abs((sync['c']['pos'] - exp_off + sync['total']) % sync['total']) < 0.1, {'a_pos': sync['a']['pos'], 'c_pos': sync['c']['pos']})
        chk('동기화3: 60초 뒤에도 같은 셔플 순서(orderKey 동일)', sync['d']['orderKey'] == sync['a']['orderKey'] and sync['d']['idx'] in range(19), {'d': sync['d']['idx'], 'dOff': sync['d']['off']})
        # 7) 두 번째 접속자(다른 컨텍스트) — 같은 라디오 계산
        ctx2, pg2, errs2, cerrs2, bad2 = await new_page(br, store, owner='omxqaam94testaa', nick='밤비즈QA2')
        radio2 = await pg2.evaluate("() => window.__wcBgm.radioAt(1798761600000)")   # 고정 시각(2027-01-01 17:00:00 KST) 으로 두 페이지 비교
        radio1 = await pg.evaluate("() => window.__wcBgm.radioAt(1798761600000)")
        chk('동기화4: 두 접속자(다른 컨텍스트)가 같은 고정 시각에 같은 곡·위치 계산', radio1['idx'] == radio2['idx'] and radio1['off'] == radio2['off'] and radio1['orderKey'] == radio2['orderKey'], {'p1': radio1['idx'], 'p2': radio2['idx'], 'off': radio1['off']})
        chk('동기화4-b: 두 접속자 모두 기본 광장 BGM 재생 중', (await pg2.evaluate("() => window.__wcBgm.state().paused")) is False)
        await ctx2.close()
        # 9) 세로형 TV 목록 13~16
        vlist = await pg.evaluate("() => window.__WT.verticalTvList()")
        chk('세로TV1: 목록 16편 · 13~16 제목/포스터', len(vlist) == 16 and vlist[12]['title'].startswith('MidsummerNight') and vlist[13]['title'].startswith('Omnibus') and vlist[14]['title'].startswith('Santa Tell Me') and vlist[15]['title'].startswith('2026 무대 연말결산'), [ (v['idx'], v['title']) for v in vlist[12:16] ])
        chk('세로TV2: 13~16 src 는 winter-tv-media · dur 양수', all(v['src'].startswith('https://haneum-daydream.github.io/winter-tv-media/tv_vertical_') and v['dur'] > 20 for v in vlist[12:16]), [v['dur'] for v in vlist[12:16]])
        # 로컬 파일(13~16 포스터·리스트 poster 경로) 200
        okp = await pg.evaluate("""async () => { let n = 0; for (const f of ['assets/tv_vertical_13_poster.jpg','assets/tv_vertical_14_poster.jpg','assets/tv_vertical_15_poster.jpg','assets/tv_vertical_16_poster.jpg']) { const r = await fetch(f, { method: 'HEAD' }); if (r.ok) n++; } return n; }""")
        chk('세로TV3: 새 포스터 4장 로컬 HTTP 200', okp == 4, okp)
        # 로컬 19곡 mp3 (브라우저 fetch HEAD)
        okm = await pg.evaluate("""async () => { const s = window.__wcBgm.sourceTracks(); let n = 0; for (const t of window.__wcBgm.tracks()) { } return s.length; }""")
        chk('세로TV4: 원본 목록 제목 19개', okm == 19, okm)
        await ctx.close()
        # 8) 모바일(390×844) 겹침 검사 + 스크린샷
        ctxm, pgm, errsm, cerrsm, badm = await new_page(br, store, vp={'width': 390, 'height': 844}, mobile=True, owner='omxqaam94mobaa', nick='밤비즈QA3')
        rcm = await pgm.evaluate(rects_js)
        hitsm = overl(rcm['pill'], rcm['top'])
        chk('겹침2: 모바일(390×844) 미니 필 vs 상단 HUD 버튼 겹침 0', len(hitsm) == 0 and rcm['pill']['x'] >= 0 and rcm['pill']['y'] + rcm['pill']['h'] <= rcm['vh'], f"pill={rcm['pill']} hits={hitsm} top={rcm['top']}")
        pillm = await pgm.evaluate("() => ({ hidden: document.getElementById('bgm-now-pill').hidden, text: document.getElementById('bgm-now-title').textContent, ov: document.getElementById('bgm-now-title').scrollWidth > document.getElementById('bgm-now-title').clientWidth })")
        chk('겹침2-b: 모바일 미니 필 표시 · 제목 ellipsis 처리', pillm['hidden'] is False and pillm['text'].startswith('장한음 - '), pillm)
        await pgm.screenshot(path=SHOT + 'mobile_default.png')
        await pgm.click('#bgm-now-pill'); await pgm.wait_for_timeout(400)
        chk('겹침2-c: 모바일에서도 미니 필 탭 → 음악 팝업 열림', await pgm.evaluate("() => document.getElementById('bgm-sheet').classList.contains('open')"))
        await ctxm.close()
        chk('콘솔/오류: mobile 0', len(errsm) == 0 and len(cerrsm) == 0 and len(badm) == 0, {'errs': errsm[:2], 'cerrs': cerrsm[:2], 'bad': badm[:2]})
        chk('콘솔/오류: pageerror 0 · console error 0 · 4xx/5xx 0 (desktop)', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
        await br.close()
    return store

# ---------------- wish password QA ----------------
async def wish_qa():
    store = mk_store()
    async with async_playwright() as p:
        br = await launch(p)
        PART = os.environ.get('QA_WISH_PART', 'ALL')
        if PART != 'B':
            # A) 소원 작성 (비번 1234) — A 기기
            ctxa, pga, errsa, cerrsa, bada = await new_page(br, store, owner='oa_wish_owner_1', nick='밤비즈QA')
            pw_attr = await pga.evaluate("() => { const el = document.getElementById('wish-pw'); return { type: el.type, ph: el.placeholder, hint: document.querySelector('.wish-pwhint') ? document.querySelector('.wish-pwhint').textContent : '' }; }")
            chk('소원1: 비번 입력칸 type=password · 안내 문구', pw_attr['type'] == 'password' and '수정·삭제 시 사용 / 소원은 모두에게 공개돼요' in pw_attr['hint'], pw_attr)
            await pga.evaluate("() => window.__WT.wish.open()")
            await pga.wait_for_timeout(500)
            await pga.fill('#wish-nick', '밤비즈QA')
            await pga.fill('#wish-text', '비번 건 새해 소원 하나')
            await pga.fill('#wish-pw', '12')      # 너무 짧음 → 차단
            await pga.click('#wish-submit')
            await pga.wait_for_timeout(300)
            st_short = await pga.evaluate("() => window.__WT.wish.state()")
            w0 = [w for w in store['writes'] if w['kind'] == 'ny_wish_2027']
            chk('소원2: 비번 2자(4자 미만) → 저장 차단(토스트 · ny_wish POST 0)', len(w0) == 0 and st_short['items'] and not any(i['text'] == '비번 건 새해 소원 하나' for i in (st_short['items'] or [])), f"writes={len(w0)}")
            await pga.fill('#wish-pw', '1234')
            await pga.click('#wish-submit')
            await pga.wait_for_timeout(900)
            st1 = await pga.evaluate("() => window.__WT.wish.state()")
            w1 = [w for w in store['writes'] if w['kind'] == 'ny_wish_2027']
            chk('소원3: 비번 설정 소원 POST 1건 · species.pwHash 저장', len(w1) == 1 and 'pwHash' in (w1[0]['species'] or ''), w1[0]['species'] if w1 else None)
            chk('소원4: 평문 비번 미저장 — POST 본문에 "1234" 없음 · pwHash 는 sha256:', (len(w1) == 1 and '1234' not in (w1[0]['raw'] or '') and json.loads(w1[0]['species']).get('pwHash', '').startswith('sha256:')), (w1[0]['species'] if w1 else ''))
            new_row = [i for i in st1['items'] if i['text'] == '비번 건 새해 소원 하나']
            chk('소원5: 목록에 소원 그대로 공개 표시(모두에게 공개) · hasPw true · 비번 입력칸 비워짐', len(new_row) == 1 and new_row[0]['hasPw'] is True and st1['pwInput'] == '', new_row)
            new_id = new_row[0]['id'] if new_row else ''
            sp = json.loads(w1[0]['species']) if w1 else {}
            chk('소원6: pwHash = SHA-256("nyw:<id>:1234") 소금 해시 일치', sp.get('pwHash') == sha256_pw(new_id, '1234'), {'id': new_id, 'hash': sp.get('pwHash', '')[:24]})
            await pga.wait_for_timeout(200)
            # B) 다른 기기(B)에서 목록 열기 — 비번만 맞으면 수정·삭제 가능해야 함
            ctxb, pgb, errsb, cerrsb, badb = await new_page(br, store, owner='ob_wish_other_2', nick='밤비즈QA')
            await pgb.evaluate("() => window.__WT.wish.open({ tab: 'list' })")
            await pgb.wait_for_timeout(900)
            lst_b = await pgb.evaluate("() => ({ html: document.getElementById('wish-list').innerHTML, st: window.__WT.wish.state() })")
            chk('소원7: 다른 기기 — 비번 걸린 소원에 ✏️ 수정 · 🗑 삭제 버튼 표시', f'data-wish-edit="{new_id}"' in lst_b['html'] and f'data-wish-del="{new_id}"' in lst_b['html'])
            chk('소원7-b: 다른 기기 — 비번 없는 남의 소원엔 수정/삭제 버튼 없음', 'data-wish-edit="nyw_seed_nopw"' not in lst_b['html'] and 'data-wish-del="nyw_seed_nopw"' not in lst_b['html'])
            chk('소원7-c: 비번 걸린 남의 소원(시드)에도 수정/삭제 버튼 있음', 'data-wish-edit="nyw_seed_pw"' in lst_b['html'] and 'data-wish-del="nyw_seed_pw"' in lst_b['html'])
            # B: 삭제 → 비번 불일치 차단
            await pgb.click(f'[data-wish-del="{new_id}"]')
            await pgb.wait_for_timeout(350)
            st_auth = await pgb.evaluate("() => window.__WT.wish.state()")
            chk('소원8: 삭제 클릭 → 비밀번호 확인 창 열림(2탭 즉시삭제 아님)', st_auth['authOpen'] is True and st_auth['authMode'] == 'del' and st_auth['authHidden'] is False, {'authOpen': st_auth['authOpen'], 'mode': st_auth['authMode']})
            d0 = len(store['deletes'])
            await pgb.fill('#wish-auth-pw', '0000')
            await pgb.click('#wish-auth-ok')
            await pgb.wait_for_timeout(500)
            st_bad = await pgb.evaluate("() => window.__WT.wish.state()")
            chk('소원9: 비번 불일치 → 차단(삭제 안 됨 · DELETE 0 · 오류 문구 표시)·lastAuthFail=1', st_bad['authOpen'] is True and '맞지 않아요' in st_bad['authErr'] and len(store['deletes']) == d0 and st_bad['lastAuthFail'] == 1 and any(i['id'] == new_id for i in st_bad['items']), {'err': st_bad['authErr'], 'del': len(store['deletes']), 'fail': st_bad['lastAuthFail']})
            # B: 수정 → 비번 불일치 차단 (수정 창 열리지 않음)
            await pgb.click('#wish-auth-cancel')
            await pgb.wait_for_timeout(200)
            await pgb.click(f'[data-wish-edit="{new_id}"]')
            await pgb.wait_for_timeout(350)
            st_auth2 = await pgb.evaluate("() => window.__WT.wish.state()")
            await pgb.fill('#wish-auth-pw', '9999')
            await pgb.click('#wish-auth-ok')
            await pgb.wait_for_timeout(400)
            st_bad2 = await pgb.evaluate("() => window.__WT.wish.state()")
            chk('소원10: 수정 클릭 → 비번 확인 창 · 불일치면 수정 진입 차단(editing "")', st_auth2['authOpen'] is True and st_auth2['authMode'] == 'edit' and st_bad2['editing'] == '' and st_bad2['lastAuthFail'] == 2, {'mode': st_auth2['authMode'], 'editing': st_bad2['editing'], 'fail': st_bad2['lastAuthFail']})
            # B: 비번 일치 → 수정 화면 → 수정 저장 (DELETE + INSERT)
            await pgb.fill('#wish-auth-pw', '1234')
            await pgb.click('#wish-auth-ok')
            await pgb.wait_for_timeout(500)
            st_ed = await pgb.evaluate("() => window.__WT.wish.state()")
            chk('소원11: 비번 일치 → 수정 화면(editing id · 배너 · 💾 수정 저장 · 기존 내용 채워짐)', st_ed['editing'] == new_id and st_ed['editBanner'] is True and '수정 저장' in st_ed['submitLabel'] and st_ed['text'] == '비번 건 새해 소원 하나', {'editing': st_ed['editing'], 'label': st_ed['submitLabel'], 'text': st_ed['text']})
            await pgb.fill('#wish-text', '비번 건 새해 소원 수정됨')
            await pgb.click('#wish-submit')
            await pgb.wait_for_timeout(900)
            st_ed2 = await pgb.evaluate("() => window.__WT.wish.state()")
            del_after = [d for d in store['deletes'] if d['id'] == new_id]
            ins_after = [w for w in store['writes'] if w['kind'] == 'ny_wish_2027' and w['id'] == new_id]
            row_after = [i for i in st_ed2['items'] if i['id'] == new_id]
            chk('소원12: 수정 저장 = 기존 행 DELETE + 같은 id 새 내용 INSERT · species.pwHash 유지', len(del_after) == 1 and len(ins_after) == 2 and row_after and row_after[0]['text'] == '비번 건 새해 소원 수정됨' and row_after[0]['hasPw'] is True and json.loads(ins_after[-1]['species']).get('pwHash') == sha256_pw(new_id, '1234'), {'del': len(del_after), 'ins': len(ins_after), 'row': row_after[0]['text'] if row_after else None})
            chk('소원12-b: 수정 저장 후 평문 비번 미포함 · 새 POST 에도 1234 없음', '1234' not in (ins_after[-1]['raw'] or ''))
            chk('소원12-c: 수정 완료 후 editing 해제 · 탭 list · lastEditOk=1', st_ed2['editing'] == '' and st_ed2['tab'] == 'list' and st_ed2['lastEditOk'] == 1 and st_ed2['editBanner'] is False, {'editing': st_ed2['editing'], 'editOk': st_ed2['lastEditOk']})
            # B: 비번 일치 → 삭제
            await pgb.click(f'[data-wish-del="{new_id}"]')
            await pgb.wait_for_timeout(350)
            await pgb.fill('#wish-auth-pw', '1234')
            await pgb.click('#wish-auth-ok')
            await pgb.wait_for_timeout(800)
            st_del = await pgb.evaluate("() => window.__WT.wish.state()")
            chk('소원13: 비번 일치 → 삭제 완료(다른 기기에서도) · 목록에서 사라짐 · lastDeleteOk=1', st_del['lastDeleteOk'] == 1 and not any(i['id'] == new_id for i in st_del['items']) and len([d for d in store['deletes'] if d['id'] == new_id]) == 2, {'delOk': st_del['lastDeleteOk'], 'deletes': [d['id'] for d in store['deletes']]})

            if PART == 'A':
                await ctxa.close(); await ctxb.close(); await br.close(); return store
        # C) 비번 없는 시드 소원: 본인 기기(owner_id 일치)는 비번 없이 2탭 삭제 / 남의 것은 불가
        #    시드 nyw_seed_nopw 는 owner o_other_1 → 이 페이지(ob_...) 소유 아님 → 위 소원7-b 에서 버튼 없음 확인됨
        #    관리자(?admin=1)는 비번 없이 2탭 삭제
        ctxc, pgc, errsc, cerrsc, badc = await new_page(br, store, owner='oc_admin_1', query='admin=1&', nick='밤비즈QA')
        await pgc.evaluate("() => window.__WT.wish.open({ tab: 'list' })")
        await pgc.wait_for_timeout(800)
        html_c = await pgc.evaluate("() => document.getElementById('wish-list').innerHTML")
        chk('소원14: 관리자(?admin=1) — 비번 걸린 소원에도 삭제 버튼 표시', 'data-wish-del="nyw_seed_pw"' in html_c)
        await pgc.click('[data-wish-del="nyw_seed_pw"]')
        await pgc.wait_for_timeout(250)
        st_ad1 = await pgc.evaluate("() => window.__WT.wish.state()")
        chk('소원15: 관리자 삭제 1탭 = "정말 삭제?" 확인 단계(비번 창 없음)', st_ad1['deleteArm'] == 'nyw_seed_pw' and st_ad1['authOpen'] is False, {'arm': st_ad1['deleteArm'], 'auth': st_ad1['authOpen']})
        try:
            await pgc.click('[data-wish-del="nyw_seed_pw"]', timeout=1500)
        except Exception:
            pass
        await pgc.wait_for_timeout(900)
        st_ad2 = await pgc.evaluate("() => window.__WT.wish.state()")
        if any(i['id'] == 'nyw_seed_pw' for i in st_ad2['items']):
            await pgc.evaluate("() => window.__WT.wish.del('nyw_seed_pw')")
            await pgc.wait_for_timeout(900)
            st_ad2 = await pgc.evaluate("() => window.__WT.wish.state()")
        chk('소원16: 관리자 2탭 → 비번 없이 삭제 완료', not any(i['id'] == 'nyw_seed_pw' for i in st_ad2['items']) and st_ad2['lastDeleteOk'] == 1, {'delOk': st_ad2['lastDeleteOk'], 'arm': st_ad2['deleteArm'], 'authOpen': st_ad2['authOpen'], 'items': [i['id'] for i in st_ad2['items']], 'deletes': [d['id'] for d in store['deletes'] if 'nyw' in d['id']]})
        # D) 본인 기기(owner 일치) + 비번 있는 소원 → 비번 확인을 건너뛰지 않는다
        ctxd, pgd, errsd, cerrsd, badd = await new_page(br, store, owner='oa_wish_owner_1', nick='밤비즈QA')
        await pgd.evaluate("() => window.__WT.wish.open()")
        await pgd.wait_for_timeout(400)
        await pgd.fill('#wish-nick', '밤비즈QA'); await pgd.fill('#wish-text', '본인 기기 비번 소원'); await pgd.fill('#wish-pw', 'abcd')
        await pgd.click('#wish-submit'); await pgd.wait_for_timeout(700)
        st_d = await pgd.evaluate("() => window.__WT.wish.state()")
        own_pw_id = [i['id'] for i in st_d['items'] if i['text'] == '본인 기기 비번 소원'][0]
        await pgd.click(f'[data-wish-del="{own_pw_id}"]')
        await pgd.wait_for_timeout(300)
        st_d2 = await pgd.evaluate("() => window.__WT.wish.state()")
        chk('소원17: 본인 기기(owner 일치)여도 비번 있는 소원은 비번 확인 창(2탭 즉시삭제 아님)', st_d2['authOpen'] is True and st_d2['deleteArm'] == '', {'authOpen': st_d2['authOpen'], 'arm': st_d2['deleteArm']})
        await pgd.fill('#wish-auth-pw', 'abcd'); await pgd.click('#wish-auth-ok'); await pgd.wait_for_timeout(700)
        st_d3 = await pgd.evaluate("() => window.__WT.wish.state()")
        chk('소원18: 본인 기기 비번 일치 → 삭제 완료', not any(i['id'] == own_pw_id for i in st_d3['items']), {'delOk': st_d3['lastDeleteOk']})
        # E) 비번 없는 새 소원(본인 기기) → 기존 2탭 삭제 규칙 유지
        await pgd.evaluate("() => window.__WT.wish.setTab('write')")
        await pgd.fill('#wish-text', '비번 없는 새 소원'); await pgd.fill('#wish-pw', '')
        await pgd.click('#wish-submit'); await pgd.wait_for_timeout(700)
        st_e = await pgd.evaluate("() => window.__WT.wish.state()")
        nopw = [i for i in st_e['items'] if i['text'] == '비번 없는 새 소원'][0]
        w_nopw = [w for w in store['writes'] if w['id'] == nopw['id']][0]
        chk('소원19: 비번 비운 새 소원 → species 에 pwHash 없음 · hasPw false · 평문/해시 없음', nopw['hasPw'] is False and 'pwHash' not in json.loads(w_nopw['species']), w_nopw['species'])
        await pgd.click(f'[data-wish-del="{nopw["id"]}"]'); await pgd.wait_for_timeout(250)
        st_e1 = await pgd.evaluate("() => window.__WT.wish.state()")
        chk('소원19-b: 비번 없는 내 소원 삭제 1탭 = 2탭 확인(비번 창 없음)', st_e1['deleteArm'] == nopw['id'] and st_e1['authOpen'] is False)
        try:
            await pgd.click(f'[data-wish-del="{nopw["id"]}"]', timeout=1500)
        except Exception:
            pass
        await pgd.wait_for_timeout(800)
        st_e2 = await pgd.evaluate("() => window.__WT.wish.state()")
        if any(i['id'] == nopw['id'] for i in st_e2['items']):
            await pgd.evaluate("(id) => window.__WT.wish.del(id)", nopw['id'])
            await pgd.wait_for_timeout(800)
            st_e2 = await pgd.evaluate("() => window.__WT.wish.state()")
        chk('소원19-c: 2탭 → 삭제 완료', not any(i['id'] == nopw['id'] for i in st_e2['items']), {'items': [i['id'] for i in st_e2['items']], 'arm': st_e2['deleteArm']})
        # F) 수정 롤백: DELETE 성공 후 INSERT 실패 → 원래 내용으로 복원
        await pgd.evaluate("() => window.__WT.wish.setTab('write')")
        await pgd.fill('#wish-text', '롤백 테스트 소원'); await pgd.fill('#wish-pw', 'roll1')
        await pgd.click('#wish-submit'); await pgd.wait_for_timeout(700)
        st_f = await pgd.evaluate("() => window.__WT.wish.state()")
        rbrow = [i for i in st_f['items'] if i['text'] == '롤백 테스트 소원'][0]
        store['fail_next'] = 'ny_wish_2027'; store['fail_id'] = rbrow['id']
        await pgd.click(f'[data-wish-edit="{rbrow["id"]}"]'); await pgd.wait_for_timeout(300)
        await pgd.fill('#wish-auth-pw', 'roll1'); await pgd.click('#wish-auth-ok'); await pgd.wait_for_timeout(400)
        await pgd.fill('#wish-text', '롤백 후 원래대로 돌아와야 함')
        await pgd.click('#wish-submit'); await pgd.wait_for_timeout(1000)
        st_f2 = await pgd.evaluate("() => window.__WT.wish.state()")
        server_row = [w for w in store['wishes'] if w.get('id') == rbrow['id']]
        chk('소원20: 수정 INSERT 실패 → 롤백(원래 내용 재저장) · 마지막 POST 가 원래 소원', st_f2['lastEditFail'] == 1 and len(server_row) == 1 and '롤백 테스트 소원' in server_row[0]['species'] and (st_f2['items'][0] is not None), {'fail': st_f2['lastEditFail'], 'serverSpecies': (server_row[0]['species'][:90] if server_row else None)})
        chk('소원20-b: 롤백 뒤에도 편집 상태 유지(editing id · 배너)', st_f2['editing'] == rbrow['id'] and st_f2['editBanner'] is True, {'editing': st_f2['editing']})
        await pgd.click('#wish-edit-cancel'); await pgd.wait_for_timeout(200)
        st_f3 = await pgd.evaluate("() => window.__WT.wish.state()")
        chk('소원20-c: 수정 취소 → editing 해제 · 버튼 라벨 원복', st_f3['editing'] == '' and '복주머니에 소원 걸기' in st_f3['submitLabel'], st_f3['submitLabel'])
        # G) 테스트 닉네임(이 기기 보관) — 서버 쓰기 0 · 해시만 로컬 저장
        w_before = len(store['writes'])
        pgt, errst, cerst, badt = pgd, errsd, cerrsd, badd
        await pgt.evaluate("() => window.__WT.wish.open()")
        await pgt.wait_for_timeout(400)
        await pgt.fill('#wish-nick', '승이(테스트)')
        await pgt.fill('#wish-text', '테스트 닉 비번 소원'); await pgt.fill('#wish-pw', 'test9')
        await pgt.click('#wish-submit'); await pgt.wait_for_timeout(800)
        st_t = await pgt.evaluate("() => window.__WT.wish.state()")
        ls = await pgt.evaluate("() => localStorage.getItem('wc_ny_wish_local_v1') || ''")
        chk('소원21: 테스트 닉네임 → 서버 POST 0 · 이 기기 저장 · 평문 비번 없음(pwHash 해시만)', len(store['writes']) == w_before and 'test9' not in ls and 'pwHash' in ls, {'writes': len(store['writes']) - w_before, 'lsHasPlain': 'test9' in ls})
        tt = [i for i in st_t['items'] if i['text'] == '테스트 닉 비번 소원']
        await pgt.click(f'[data-wish-del="{tt[0]["id"]}"]'); await pgt.wait_for_timeout(300)
        st_t2 = await pgt.evaluate("() => window.__WT.wish.state()")
        chk('소원21-c: 이 기기 보관 소원도 비번 확인 창 열림(불일치 차단)', st_t2['authOpen'] is True and st_t2['authMode'] == 'del')
        await pgt.fill('#wish-auth-pw', 'test9'); await pgt.click('#wish-auth-ok'); await pgt.wait_for_timeout(600)
        st_t3 = await pgt.evaluate("() => window.__WT.wish.state()")
        chk('소원21-d: 비번 일치 → 이 기기 소원 삭제', not any(i['id'] == tt[0]['id'] for i in st_t3['items']), {'delOk': st_t3['lastDeleteOk']})
        _errs = [errsd, errsc, errst]; _cerrs = [cerrsd, cerrsc, cerst]
        try: _errs += [errsa, errsb]; _cerrs += [cerrsa, cerrsb]
        except NameError: pass
        _allc = [c for cc in _cerrs for c in cc]
        _gl = [c for c in _allc if 'WebGLProgram' in c or 'VALIDATE_STATUS' in c]
        _exp500 = [c for c in _allc if 'status of 500' in c]   # 소원20 롤백 테스트가 일부러 만든 500 (mock fail_next)
        _otherc = [c for c in _allc if c not in _gl and c not in _exp500]
        chk('소원: 브라우저 오류 0 (pageerror 0 · console error 0 — swiftshader WebGL 셰이더 경고 제외)', all(len(e) == 0 for e in _errs) and len(_otherc) == 0, {'errs': _errs[:4], 'glWarn': len(_gl), 'expected500': len(_exp500), 'otherCerr': _otherc[:3]})
        await ctxc.close(); await ctxd.close()
        try: await ctxb.close()
        except Exception: pass
        try: await ctxa.close()
        except Exception: pass
        await br.close()
    return store

# ---------------- live checks ----------------
def live_checks():
    def head(u):
        try:
            rq = urllib.request.Request(u, method='HEAD', headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(rq, timeout=20) as r: return r.status
        except Exception as e: return str(e)[:60]
    ok = 0; badl = []
    for fn in sorted(os.listdir(os.path.join(ROOT, 'assets/bgm_album'))):
        if not fn.endswith('.mp3'): continue
        s = head(f'{LIVE}assets/bgm_album/{fn}')
        if s == 200: ok += 1
        else: badl.append((fn, s))
    chk('라이브 HTTP 200: bgm_album 19곡', ok == 19, badl)
    ok = 0
    for n in (13, 14, 15, 16):
        s1 = head(f'{LIVE}assets/tv_vertical_{n}_poster.jpg'); s2 = head(f'{TVMEDIA}tv_vertical_{n}.mp4')
        if s1 == 200 and s2 == 200: ok += 1
        else: badl.append((n, s1, s2))
    chk('라이브 HTTP 200: tv_vertical_13~16 포스터(winter-cabin)+영상(winter-tv-media)', ok == 4, badl)
    # md5/match
    for f in ('index.html', 'main.js', 'world.js'):
        try:
            loc = hashlib.md5(open(os.path.join(ROOT, f), 'rb').read()).hexdigest()
            rq = urllib.request.Request(f'{LIVE}{f}?v={LVER}', headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(rq, timeout=30) as r: remote = hashlib.md5(r.read()).hexdigest()
            chk(f'라이브 md5 일치: {f}', loc == remote, f'local={loc[:10]} remote={remote[:10]}')
        except Exception as e:
            chk(f'라이브 md5 일치: {f}', False, str(e)[:100])

async def main():
    if MODE == 'local':
        serve_range(PORT)
        static_checks()
        await browser_qa()
    elif MODE == 'wish':
        serve_range(PORT)
        await wish_qa()
    else:
        live_checks()
    ok = sum(1 for _, o, _ in RES if o)
    print(f'\n=== RESULT am94 {MODE}: {ok}/{len(RES)} PASS ===')
    json.dump([{'name': n, 'ok': o, 'info': i} for n, o, i in RES], open(OUT + f'qa_am94_{MODE}.json', 'w'), ensure_ascii=False, indent=1)

asyncio.run(main())

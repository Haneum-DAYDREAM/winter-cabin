"""am91 검증 — 🎹 다락방 미니 작곡 피아노·다락방 악보함 / 🏢 ESN 신년 공지·새 반응 / 🐶 태양이 오늘의 기분
usage: python3 test/am91/qa_am91.py [local|live]
- Supabase REST 는 전부 mock → 실 DB 쓰기 0건
- 로컬(local) 은 서버 자동 기동 + 스크린샷 / 라이브(live) 는 GitHub Pages 실주소 + md5 일치 확인
"""
import os, sys, json, asyncio, time, datetime, hashlib, urllib.request, base64
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch, PORT, RENDER_JS
from PIL import Image

ROOT = '/workspace/work/haneum-winter-cabin-git'
DL = '/workspace/downloads/'
TMP = '/workspace/tmp_am91/'
os.makedirs(TMP, exist_ok=True)
LVER = '20270101am91'
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
PART = sys.argv[2] if len(sys.argv) > 2 else 'all'   # all | main | aux (한 번에 300초 제한을 넘기지 않게 나눠 실행)
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
QA_OWNER = 'omxqaam91owneraa'
OTHER_OWNER = 'omxqaam91otherbb'
SHOT_PREFIX = 'am91_live_' if MODE == 'live' else 'am91_'

RES = []
def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:900] if info != '' else '')), flush=True)

KST = datetime.timezone(datetime.timedelta(hours=9))
def today_kst():
    return datetime.datetime.now(KST).strftime('%Y-%m-%d')

def mk_rows():
    def row(id_, title, notes, dur, nick, owner, created):
        return {'id': id_, 'kind': 'attic_melody', 'nickname': nick,
                'species': json.dumps({'v': 1, 'title': title, 'dur': dur, 'notes': notes}, ensure_ascii=False),
                'owner_id': owner, 'scarf': len(notes), 'created_at': created}
    return [
        row('attic_melody_fix_mine', '내 새해 멜로디', [[0, 0], [4, 300], [7, 600]], 860, '밤비즈퀄', QA_OWNER, '2027-01-01T00:10:00Z'),
        row('attic_melody_fix_other', '눈 내리는 밤', [[2, 0], [5, 420], [9, 840], [12, 1200]], 1460, '겨울사슴', OTHER_OWNER, '2026-12-31T22:00:00Z'),
        {'id': 'attic_melody_broken', 'kind': 'attic_melody', 'nickname': '깨진행', 'species': '{not-json', 'owner_id': 'o_x', 'scarf': 1, 'created_at': '2026-12-30T00:00:00Z'},
    ]

def static_checks():
    ij = open(ROOT + '/index.html', encoding='utf-8').read()
    mj = open(ROOT + '/main.js', encoding='utf-8').read()
    wj = open(ROOT + '/world.js', encoding='utf-8').read()
    chk('static · 캐시버스터 v=20270101am91 (index.html→main.js·main.js→world.js, am90 잔재 없음)',
        f'main.js?v={LVER}' in ij and f"world.js?v={LVER}" in mj and '20270101am90' not in ij and '20270101am90' not in mj)
    # 피아노 모달 마크업
    modal = ij[ij.find('id="attic-piano-modal"'):ij.find('id="admin-mode-modal"')]
    chk('static · #attic-piano-modal — 탭 2개(연주·녹음 / 악보함) + 건반 컨테이너 + 녹음 4버튼 + 제목(max 20) + 공유 체크박스 + 악보함 2분류',
        'data-ap-tab="play"' in modal and 'data-ap-tab="lib"' in modal and 'id="ap-keys"' in modal
        and all(x in modal for x in ['id="ap-rec"', 'id="ap-preview"', 'id="ap-clear"', 'id="ap-save"', 'id="ap-title"'])
        and 'maxlength="20"' in modal and 'id="ap-share"' in modal and 'id="ap-lib-local"' in modal and 'id="ap-lib-shared"' in modal
        and '연주·녹음' in modal and '악보함' in modal)
    chk('static · 공유 기본값 OFF(체크 없음) + 안내 문구가 실제 동작과 일치',
        'id="ap-share"' in modal and 'checked' not in modal.split('id="ap-share"')[0].split('<input')[-1]
        and '이 기기에만 저장돼요 (다른 사람·운영자는 볼 수 없어요)' in mj
        and '다락방 악보함에 올라가 모두가 들을 수 있어요 (본인·관리자 삭제 가능)' in mj)
    chk('static · 포스트잇/메모 게시판 없음 (피아노 모달에 textarea·메모 입력 없음 · postit/sticky 코드 없음)',
        '<textarea' not in modal and '포스트잇' not in modal and 'memo' not in modal.lower()
        and 'postit' not in mj.lower() and 'sticky_note' not in mj.lower())
    # 피아노 모듈 구간
    p0 = mj.find("const PIANO_LS_LOCAL = 'wc_attic_piano_local_v1';")
    p1 = mj.find('/* 검증용 훅 */', p0)
    code = mj[p0:p1] if p0 > 0 and p1 > p0 else ''
    chk('static · 피아노 모듈 — 로컬 전용 LS(wc_attic_piano_local_v1) · kind=attic_melody · 120음표/30초/50건 제한',
        len(code) > 5000 and "const PIANO_KIND = 'attic_melody';" in code and 'PIANO_MAX_NOTES = 120;' in code
        and 'PIANO_MAX_MS = 30000;' in code and 'PIANO_LIB_MAX = 50;' in code
        and 'winter_snow_creations' in mj and "kind: PIANO_KIND" in code)
    chk('static · 이용 로그는 piano_open 카운트만 (피아노 모듈 안 trackCabinClick 호출 1회 · 키/저장 여부 기록 없음)',
        code.count('trackCabinClick(') == 1 and "trackCabinClick('piano_open')" in code
        and 'piano_key' not in code and 'piano_save' not in code and 'piano_share' not in code)
    chk('static · 투명인간/테스트 닉네임은 공유 DB 저장 생략(로컬 저장 + 안내)',
        'const skipShare = isStealthOn() || isTest;' in code and "String(myNick || '').includes('테스트')" in code
        and 'skippedShare: true' in code)
    chk('static · 건반 C4~E5 흰 10 + 검은 7 · 멀티터치 pointerId 추적 · touch-action none/manipulation',
        "['C4', 261.63, 'w']" in code and "['E5', 659.25, 'w']" in code
        and 'const PIANO_WHITE_IDX = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16];' in code
        and 'const PIANO_BLACK = [[1, 0], [3, 1], [6, 3], [8, 4], [10, 5], [13, 7], [15, 8]];' in code
        and 'PIANO.pointerKeys[pid]' in code and 'touch-action:none' in ij)
    chk('static · 악보함 삭제는 본인(owner_id)·관리자(IS_ADMIN)만 노출/허용 · 2탭 확인(정말 삭제?)',
        'const canDel = scope === \'local\' || r.mine || IS_ADMIN;' in code and "정말 삭제?" in code
        and "row.mine || IS_ADMIN" in code and "method: 'DELETE'" in code)
    chk('static · 3D 음악 코너(건반·통기타·악보 노트·라벨) + 충돌박스 + 태양이 회피 원 + tap/ctx 연결',
        "mg.name = 'atticMusicCorner'" in wj and "pg.name = 'atticPiano'" in wj and "gg.name = 'atticGuitar'" in wj
        and "sg2.name = 'atticSheetStand'" in wj and '피아노 치기' in wj and 'world.atticMusicCorner = {' in wj
        and 'if (world.atticMusicCorner) {\n          const mc = world.atticMusicCorner;' in wj
        and "world.atticMusicCorner.group" in mj and 'id="ctx-piano"' in ij and 'openAtticPianoModal()' in mj)
    chk('static · ESN 화이트보드 오늘의 사내 공지 — KST 날짜 시드 12종 + 기존 이달의 목표 3줄 유지 + 날짜 바뀌면 재그림',
        'WB_NOTICES' in wj and '오늘의 사내 공지' in wj and "wbHash('esn-notice:'" in wj
        and "'· 윤성모 이사 퇴사'" in wj and "'· 장한음 정년퇴직'" in wj and "'· 보리차 완판! 🍵'" in wj
        and 'if (wb.state.dayKey !== dk) wb.setDay(dk);' in wj and '보리차 1인 2컵 자율 배급 🍵' in wj
        and '오늘은 정시 퇴근 권장일!' in wj and '신년 럭키드로우: 전원 보리차' in wj)
    chk('static · ESN 새해 반응 — 홍동명·윤성모 인사/피격/가위바위보/아이스크림/결제 풀 확장(기존 대사 유지)',
        "HONG_GREET_LINES: ['{n} 님, 오셨습니까!', '{n} 님, 안녕하십니까!'," in mj
        and "GREET_LINES: ['{n} 님, 오셨습니까!', '{n} 님, 안녕하십니까!'," in mj
        and "const OFFICE_HIT_LINES = ['아야!', '아야!', '악!', '때리지 마세요!', '신고할게요!', '어이쿠!', '아이쿠!', '미.. 미안합니다!', '죄송합니다!'," in mj
        and "const ICE_HAGEN_LINES = ['하겐다즈 드신 건 아니죠?', '어! 거기 제 건데!', '그거 비싼 건데요?!', '대표님께 말씀드릴 겁니다!'," in mj
        and "win: ['이기셨네요! 여기 있습니다! 🍦'" in mj and "lose: ['제가 이겼습니다! 아쉽네요~'" in mj
        and "const ALBUM_DECLINE_LINES = ['삐빅- 한도 초과입니다.', '삐빅- 한도 초과입니다.'," in mj
        and "const ALBUM_SCOLD_LINES = ['무슨 짓입니까!', '무슨 짓입니까!'," in mj)
    chk('static · 태양이 오늘의 기분 생각 말풍선 6종 · 슬픈 표현 금지 · 발자국 스탬프 없음',
        'const TAEYANG_MOODS = [' in mj and 'TAEYANG_MOODS.length' in mj and "bubble: '💭 ☀️'" in mj
        and "bubble: '💭 💤'" in mj and "bubble: '💭 😤'" in mj and "bubble: '💭 💛'" in mj
        and '발자국 스탬프' not in mj and 'taeyang_stamp' not in mj and 'paw_stamp' not in mj
        and 'TAEYANG_STAMP' not in mj
        and not any(w in mj[mj.find('const TAEYANG_MOODS'):mj.find('const TAEYANG_MOODS') + 900] for w in ['슬퍼', '외로', '우울', '눈물', 'sad', 'lonely']))
    chk('static · 기존 am83/am88/am89/am90 자산 유지 (연말결산 17편·고정 시드 18567·새해 멘트·불꽃 60초·오디오 tol 6.5)',
        mj.count("cat: 'yearend'") == 17 and 'const TV_SHUFFLE_SEED = 18567;' in mj
        and "src: TV_MEDIA + 'bambiz_yearend_opening_v3.mp4'" not in mj
        and '새해 복 많이 받자요!!' in mj and 'const NY_FINALE_DUR = 60.0;' in mj
        and 'const tol = force ? 2.0 : 6.5;' in mj and ">🎬 자컨</button>" in ij and '🎬 자컨 브이로그' not in mj)


def make_route(info, rows_state):
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u or '/realtime/' in u:
            info['reqs'].append({'m': mt, 'u': u[:220], 'b': (request.post_data or '')[:4000]})
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            body = request.post_data or ''
            info['writes'].append({'m': mt, 'u': u[:220], 'b': body[:4000]})
            try:
                if mt == 'POST' and '"kind":"attic_melody"' in body:
                    j = json.loads(body); rows_state['rows'] = [j] + [r for r in rows_state['rows'] if r.get('id') != j.get('id')]
                elif mt == 'DELETE' and 'id=eq.' in u:
                    from urllib.parse import unquote
                    rid = unquote(u.split('id=eq.')[1].split('&')[0])
                    rows_state['rows'] = [r for r in rows_state['rows'] if r.get('id') != rid]
            except Exception:
                pass
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.attic_melody' in u:
            await route.fulfill(status=200, body=json.dumps(rows_state['rows'], ensure_ascii=False), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    return _route

STEALTH_GATE_MOCK = """(() => {
  try {
    const orig = crypto.subtle.digest.bind(crypto.subtle);
    crypto.subtle.digest = async (alg, data) => {
      try {
        const txt = new TextDecoder().decode(data);
        if (String(txt).indexOf('wd_gate_2026_v1:') === 0) {
          const b = new Uint8Array(32);
          b.set([0xc6, 0x82, 0x33, 0xfe, 0xb9, 0x96, 0x84, 0xb6, 0x0f, 0x27, 0x76, 0xa8]);
          return b.buffer;
        }
      } catch (e) {}
      return orig(alg, data);
    };
  } catch (e) {}
})();"""

async def mk_page(br, base, owner, nick='밤비즈퀄', admin=False, stealth_gate=False, mobile=False, rows_state=None, extra_init=''):
    vp = {'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}
    kw = dict(viewport=vp, timezone_id='Asia/Seoul')
    if mobile: kw.update(is_mobile=True, has_touch=True, device_scale_factor=2)
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    info = {'errs': [], 'cerrs': [], 'bad': [], 'writes': [], 'reqs': [], 'gpuNoise': []}
    pg.on('pageerror', lambda e: info['errs'].append(str(e)[:400]))
    def _on_console(m):
        if m.type != 'error': return
        t = m.text or ''
        # 헤드리스 SwiftShader(소프트웨어 GPU)에서 간헐적으로 찍히는 three.js 프로그램 검증 로그 — 앱 오류 아님(같은 실행 재시도 시 사라짐). 따로 기록.
        if t.startswith('THREE.WebGLProgram: Shader Error') and 'VALIDATE_STATUS' in t:
            info['gpuNoise'].append(t[:120]); return
        info['cerrs'].append(t[:400])
    pg.on('console', _on_console)
    pg.on('response', lambda r: info['bad'].append((r.status, r.url[:150])) if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url or 'haneum-daydream.github.io' in r.url) else None)
    rows_state = rows_state if rows_state is not None else {'rows': mk_rows()}
    await pg.route('**/rest/v1/**', make_route(info, rows_state))
    await pg.add_init_script(WS_BLOCK)
    if owner:
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    if stealth_gate:
        await pg.add_init_script(STEALTH_GATE_MOCK)
    if extra_init:
        await pg.add_init_script(extra_init)
    url = base + 'index.html?v=' + LVER
    if admin: url += '&admin=1'
    await pg.goto(url, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2600)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', nick)
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(1600)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(900)
    # 늦게 뜨는 공지/업데이트 모달이 남아 있으면 닫는다 (테스트 클릭 가로채기 방지)
    try:
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } const g = document.getElementById('gift-notice'); if (g && g.classList.contains('on')) { const x = document.getElementById('gift-notice-x'); if (x) x.click(); } }")
        await pg.wait_for_timeout(200)
    except Exception:
        pass
    return ctx, pg, info, rows_state

async def enter_attic(pg):
    await pg.evaluate("() => { if (window.__enterCabinForGame) window.__enterCabinForGame(); }")
    await pg.wait_for_timeout(900)
    ok = await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1300)
    await pg.evaluate("() => { try { window.__atticArcadeNotice && window.__atticArcadeNotice.hide(); } catch (e) {} }")
    await pg.wait_for_timeout(250)
    return ok

async def tp_attic(pg, x, z):
    await pg.evaluate("""([x, z]) => { const W = window.__WT; W.player.pos.set(x, 220.04, z); W.player.baseY = 220.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }""", [x, z])

async def tp_cabin(pg, x, z):
    await pg.evaluate("""([x, z]) => { const W = window.__WT; W.player.pos.set(x, 120.04, z); W.player.baseY = 120.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }""", [x, z])

async def shot_canvas(pg, path, a):
    url = await pg.evaluate(RENDER_JS, a)
    if not url or url.startswith('ERR'):
        print('SHOT ERR', path, url); return False
    open(path + '.raw', 'wb').write(base64.b64decode(url.split(',', 1)[1]))
    Image.open(path + '.raw').convert('RGB').save(path); os.remove(path + '.raw')
    print('shot', path, flush=True)
    return True

RENDER_NEXT_DAY_JS = """(a) => { const W = window.__WT; const wb = W.world.atticWhiteboard; wb.setDay(a.day);
  const cur = wb.current();
  const c = W.camera, r = W.renderer, s = W.scene;
  if (a.hideDeer) { try { W.deer.root.visible = false; } catch (e) {} }
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz); c.updateMatrixWorld(true);
  try { r.render(s, c); } catch (e) { return { err: String(e) }; }
  const url = r.domElement.toDataURL('image/png');
  if (a.hideDeer) { try { W.deer.root.visible = true; } catch (e) {} }
  return { url, notice: cur.notice, dayKey: cur.dayKey };
}"""

RENDER_TAEYANG_JS = """(a) => { const W = window.__WT; try { W.taeyangPut(a.tx, a.tz, a.ry || 0); } catch (e) {}
  const c = W.camera, r = W.renderer, s = W.scene;
  if (a.hideDeer) { try { W.deer.root.visible = false; } catch (e) {} }
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz); c.updateMatrixWorld(true);
  try { r.render(s, c); } catch (e) { return { err: String(e) }; }
  const url = r.domElement.toDataURL('image/png');
  if (a.hideDeer) { try { W.deer.root.visible = true; } catch (e) {} }
  return { url };
}"""

PSTATE = "() => window.__WT.atticPiano.state()"

async def press_key(pg, note, hold_ms=40):
    sel = f'#ap-keys .ap-wk[data-note="{note}"]' if '#' not in note else f'#ap-keys .ap-bk[data-note="{note}"]'
    el = pg.locator(sel)
    b = await el.bounding_box()
    await pg.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] * 0.85)
    await pg.mouse.down()
    await pg.wait_for_timeout(hold_ms)
    await pg.mouse.up()

async def wait_until(pg, js, timeout=4000, step=100):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        r = await pg.evaluate(js)
        if r: return r
        await pg.wait_for_timeout(step)
    return None

def box_overlap(a, b):
    return not (a['x1'] <= b['x0'] or b['x1'] <= a['x0'] or a['z1'] <= b['z0'] or b['z1'] <= a['z0'])
def circ_rect(c, r):
    nx = min(max(c['x'], r['x0']), r['x1']); nz = min(max(c['z'], r['z0']), r['z1'])
    return (c['x'] - nx) ** 2 + (c['z'] - nz) ** 2 < (c['r'] ** 2)
def rect_of(c):
    if c['type'] == 'box':
        return {'x0': c['x'] - c['hw'], 'x1': c['x'] + c['hw'], 'z0': c['z'] - c['hd'], 'z1': c['z'] + c['hd']}
    return None

async def safe_shot(pg, path, tries=3):
    for i in range(tries):
        try:
            await pg.screenshot(path=path, timeout=60000)
            print('shot', path, flush=True)
            return True
        except Exception as e:
            print('shot retry', i + 1, path, str(e)[:120], flush=True)
            await pg.wait_for_timeout(900)
    return False

async def run_main_desktop(br, base):
    rows_state = {'rows': mk_rows()}
    ctx, pg, info, _ = await mk_page(br, base, QA_OWNER, nick='밤비즈퀄', rows_state=rows_state)
    chk('desktop · 페이지 로드 (pageerror 0 · console error 0)', len(info['errs']) == 0 and len(info['cerrs']) == 0, {'errs': info['errs'][:2], 'cerrs': info['cerrs'][:2]})

    ok = await enter_attic(pg)
    chk('desktop · 2층 다락방 입장', ok and await pg.evaluate("() => !!(window.__WT.state.inCabin && window.__WT.state.inAttic && window.__WT.world.atticRoom.visible)"))

    today = today_kst()
    # ---- 3D 스크린샷(데스크톱) — 렌더러가 갓 준비된 상태에서 먼저 캡처 ----
    await shot_canvas(pg, DL + SHOT_PREFIX + 'attic_music_corner.png', {'tx': 19.6, 'ty': 220.85, 'tz': -24.6, 'yaw': -0.25, 'pitch': 0.16, 'dist': 6.6})
    await shot_canvas(pg, DL + SHOT_PREFIX + 'attic_music_corner_close.png', {'tx': 19.8, 'ty': 220.9, 'tz': -25.0, 'yaw': -0.12, 'pitch': 0.10, 'dist': 4.2})

    # ---- 🏢 ESN 화이트보드 오늘의 사내 공지 ----
    wb = await pg.evaluate("() => window.__WT.atticWhiteboardState()")
    today = today_kst()
    chk('ESN · 화이트보드 오늘의 사내 공지 — KST 오늘 날짜 시드로 12종 중 1종 표시 · 기존 이달의 목표 3줄 유지',
        wb and wb['dayKey'] == today and wb['notice'] and wb['notice'] in wb['notices'] and len(wb['notices']) == 12
        and wb['notice'] == (await pg.evaluate("(d) => window.__WT.atticWhiteboardNoticeFor(d)", today))
        and '보리차 1인 2컵 자율 배급 🍵' in wb['notices'] and '오늘은 정시 퇴근 권장일!' in wb['notices'],
        {'dayKey': wb['dayKey'], 'notice': wb['notice'], 'n': len(wb['notices'])})
    seq = await pg.evaluate("() => { const W = window.__WT; const out = {}; for (let i = 1; i <= 10; i++) { const k = '2027-01-' + String(i).padStart(2, '0'); out[k] = W.atticWhiteboardNoticeFor(k); } return out; }")
    chk('ESN · 날짜별 시드 — 연속 10일 공지가 매일 다양하게 교체(서로 다른 공지 5종 이상)',
        len(set(seq.values())) >= 5 and seq['2027-01-01'] == wb['notice'], {'distinct': len(set(seq.values())), '01': seq.get('2027-01-01'), '02': seq.get('2027-01-02')})
    sw = await pg.evaluate("""() => { const W = window.__WT; const wb = W.world.atticWhiteboard; const before = wb.current();
      wb.setDay('2027-01-02'); const mid = wb.current(); return { before, mid, want2: wb.noticeFor('2027-01-02') }; }""")
    await wait_until(pg, "() => window.__WT.atticWhiteboardState().dayKey === %r" % today, 6000, 120)
    await pg.wait_for_timeout(150)
    back = await pg.evaluate("() => window.__WT.atticWhiteboardState()")
    chk('ESN · 날짜가 바뀌면 그림이 교체되고(2027-01-02 공지로 재그림) · 실제 날짜와 달라지면 자동으로 오늘 공지로 되돌아옴',
        sw['mid']['dayKey'] == '2027-01-02' and sw['mid']['notice'] == sw['want2'] and sw['mid']['notice'] != sw['before']['notice']
        and sw['mid']['redraws'] >= sw['before']['redraws'] + 1 and back['dayKey'] == today and back['notice'] == wb['notice'],
        {'before': sw['before'], 'mid': sw['mid'], 'back': back['dayKey']})

    # 스크린샷 (오늘 + 내일 공지)
    wb_cam = {'tx': -2.2, 'ty': 225.5, 'tz': 19.9, 'yaw': 3.14159, 'pitch': 0.02, 'dist': 8.0, 'hideDeer': False}
    await shot_canvas(pg, DL + SHOT_PREFIX + 'esn_whiteboard.png', wb_cam)
    nd = await pg.evaluate(RENDER_NEXT_DAY_JS, dict(wb_cam, day='2027-01-02'))
    if nd and nd.get('url'):
        open(TMP + 'wb_next.raw', 'wb').write(base64.b64decode(nd['url'].split(',', 1)[1]))
        Image.open(TMP + 'wb_next.raw').convert('RGB').save(DL + SHOT_PREFIX + 'esn_whiteboard_nextday.png')
        os.remove(TMP + 'wb_next.raw'); print('shot', DL + SHOT_PREFIX + 'esn_whiteboard_nextday.png')
    await pg.wait_for_timeout(400)
    chk('ESN · 내일 공지 스크린샷 렌더(내용 교체 확인)', bool(nd and nd.get('notice') == sw['want2']), nd.get('notice') if nd else None)



    # ---- 3D 음악 코너 ----
    mc = await pg.evaluate("""() => { const w = window.__WT.world; const mc = w.atticMusicCorner; if (!mc) return null;
      const names = ['atticPiano', 'atticGuitar', 'atticSheetStand'];
      let meshes = 0; mc.group.traverse((o) => { if (o.isMesh) meshes++; });
      const cols = (w.atticColliders || []).filter((c) => (c.type === 'box' && Math.abs(c.x - mc.piano.x) < 0.02 && Math.abs(c.z - (mc.z + 0.3)) < 0.02)
        || (c.type === 'circle' && Math.abs(c.x - mc.guitar.x) < 0.02) || (c.type === 'circle' && Math.abs(c.x - mc.notebook.x) < 0.02));
      return { x: mc.x, z: mc.z, interact: mc.interact, names: names.map((n) => !!mc.group.getObjectByName(n)),
        label: !!mc.label && mc.label.isSprite, meshes, colliders: cols,
        all: (w.atticColliders || []).length, px: mc.piano.x, gx: mc.guitar.x, nx: mc.notebook.x }; }""")
    chk('3D · 다락방 구석 미니 작곡 코너 — 건반·통기타·악보 노트 + 3D 라벨 + 메시',
        bool(mc) and all(mc['names']) and mc['label'] and mc['meshes'] >= 40, {k: mc.get(k) for k in ('names', 'label', 'meshes')} if mc else mc)
    # 충돌 겹침 검증: 내 3개 콜라이더 vs 기존 콜라이더
    allc = await pg.evaluate("() => window.__WT.world.atticColliders")
    mine = mc['colliders'] if mc else []
    rest = [c for c in allc if c not in mine]
    overlaps = []
    for i, c in enumerate(mine):
        for j, o in enumerate(rest):
            hit = False
            if c['type'] == 'circle' and o['type'] == 'circle':
                hit = (c['x'] - o['x']) ** 2 + (c['z'] - o['z']) ** 2 < (c['r'] + o['r']) ** 2
            elif c['type'] == 'circle' and o['type'] == 'box':
                hit = circ_rect(c, rect_of(o))
            elif c['type'] == 'box' and o['type'] == 'circle':
                hit = circ_rect(o, rect_of(c))
            elif c['type'] == 'box' and o['type'] == 'box':
                hit = box_overlap(rect_of(c), rect_of(o))
            if hit: overlaps.append((i, j, o))
    chk('3D · 음악 코너 충돌박스 3개가 기존 가구·해먹·침대·코타츠와 겹치지 않음', len(mine) == 3 and len(overlaps) == 0, {'overlaps': overlaps[:3], 'mine': mine})

    # ---- ctx-piano ----
    await tp_attic(pg, 19.0, -22.4)
    shown = await wait_until(pg, "() => document.getElementById('ctx-piano').classList.contains('show')", 3000)
    lbl = await pg.evaluate("() => (document.querySelector('#ctx-piano .lbl') || {}).textContent || ''")
    chk('ctx · 음악 코너 근처에서 [🎹 피아노 치기] 버튼 노출', bool(shown) and lbl == '피아노 치기', {'shown': shown, 'label': lbl})
    await tp_attic(pg, 0.0, -9.0)
    hidden = await wait_until(pg, "() => !document.getElementById('ctx-piano').classList.contains('show')", 2500, 80)
    chk('ctx · 멀리 이동하면 [피아노 치기] 버튼 숨김', bool(hidden))

    # ---- 열기(실제 버튼 클릭) ----
    await tp_attic(pg, 19.0, -22.4)
    await wait_until(pg, "() => document.getElementById('ctx-piano').classList.contains('show')", 3000)
    await pg.evaluate("() => document.getElementById('ctx-piano').click()")
    await pg.wait_for_timeout(500)
    st = await pg.evaluate(PSTATE)
    chk('modal · [피아노 치기] 클릭 → #attic-piano-modal 열림 · 기본 탭 연주·녹음 · 건반 17개(흰 10/검 7) · 공유 OFF',
        st['open'] and st['modalOn'] and st['tab'] == 'play' and st['keyCount'] == 17 and st['whiteCount'] == 10 and st['blackCount'] == 7
        and st['share'] is False and st['titleMax'] == 20 and st['recLabel'] == '🔴 녹음', {k: st[k] for k in ('open', 'tab', 'keyCount', 'whiteCount', 'blackCount', 'share', 'titleMax')})
    chk('modal · 안내 문구(🔒 나만 듣기) · 이용 로그는 piano_open 카운트만',
        st['shareHint'] == '🔒 나만 듣기 — 이 기기에만 저장돼요 (다른 사람·운영자는 볼 수 없어요)'
        and (await pg.evaluate("() => (window.__clicks.piano_open || 0)")) == 1
        and (await pg.evaluate("() => Object.keys(window.__clicks).filter((k) => k.indexOf('piano') === 0)")) == ['piano_open'], {'hint': st['shareHint']})
    # 데스크톱 건반 레이아웃
    chk('modal · 데스크톱 건반이 모달 카드 안에 잘림·가로스크롤 없이 배치',
        st['rect'] and st['rect']['scrollW'] == st['rect']['clientW'] and st['rect']['keys'][0] >= 0
        and st['rect']['keys'][0] + st['rect']['keys'][2] <= st['rect']['vw']
        and st['rect']['card'][0] >= 0 and st['rect']['card'][0] + st['rect']['card'][2] <= st['rect']['vw'], st['rect'])
    await safe_shot(pg, DL + SHOT_PREFIX + 'piano_modal_desktop.png')

    # ---- 건반 연주(실제 포인터) + 멀티터치 ----
    b = await pg.locator('#ap-keys .ap-wk[data-note="C4"]').bounding_box()
    await pg.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] * 0.85)
    await pg.mouse.down()
    await pg.wait_for_timeout(120)
    st1 = await pg.evaluate(PSTATE)
    await pg.mouse.up()
    await pg.wait_for_timeout(80)
    st2 = await pg.evaluate(PSTATE)
    chk('keys · 흰건반 C4 누르는 동안 down 표시(1) → 떼면 0', st1['downKeys'] == 1 and st2['downKeys'] == 0, {'down1': st1['downKeys'], 'down2': st2['downKeys']})

    mt = await pg.evaluate("""() => { const els = [...document.querySelectorAll('#ap-keys .ap-wk')];
      els[0].dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, pointerId: 9001, pointerType: 'touch', isPrimary: true }));
      els[4].dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, pointerId: 9002, pointerType: 'touch' }));
      const s = window.__WT.atticPiano.state(); const down = document.querySelectorAll('#ap-keys .down').length;
      window.dispatchEvent(new PointerEvent('pointerup', { pointerId: 9001, bubbles: true }));
      window.dispatchEvent(new PointerEvent('pointerup', { pointerId: 9002, bubbles: true }));
      const s2 = window.__WT.atticPiano.state();
      return { down, after: s2.downKeys, notes: s2.recNotes }; }""")
    chk('keys · 멀티터치(두 손가락 동시 pointerId 2개) — 두 건반 동시 down → 둘 다 release',
        mt['down'] == 2 and mt['after'] == 0, mt)

    # ---- 녹음 → 정지 → 미리 듣기 ----
    await pg.click('#ap-rec')
    await pg.wait_for_timeout(100)
    s_rec = await pg.evaluate(PSTATE)
    await press_key(pg, 'C4', 40)
    await pg.wait_for_timeout(90)
    await press_key(pg, 'E4', 40)
    await pg.wait_for_timeout(90)
    await press_key(pg, 'G4', 40)
    await pg.wait_for_timeout(90)
    await pg.click('#ap-rec')
    await pg.wait_for_timeout(250)
    s_after = await pg.evaluate(PSTATE)
    chk('rec · 🔴 녹음 → 3음(C4·E4·G4) → ⏹ 정지 → 녹음된 멜로디 3음·길이·미리듣기 활성',
        s_rec['recOn'] is True and s_rec['recLabel'] == '⏹ 정지' and s_after['recOn'] is False
        and s_after['recorded'] and s_after['recorded']['n'] == 3 and s_after['recorded']['dur'] > 200
        and s_after['recLabel'] == '🔴 녹음' and '음표 3개' in s_after['recstat'], {'rec': s_rec['recOn'], 'after': s_after['recorded']})
    rec_notes = await pg.evaluate("() => window.__WT.atticPiano.state().recorded.notes")
    chk('rec · 음표는 경량 JSON [{k,t}] (건반인덱스·상대 ms) — C4(0)·E4(4)·G4(7) 순서',
        [n['k'] for n in rec_notes] == [0, 4, 7] and all(isinstance(n['t'], int) for n in rec_notes) and rec_notes[0]['t'] >= 0, rec_notes)
    # 미리 듣기
    await pg.click('#ap-preview')
    await pg.wait_for_timeout(120)
    sp = await pg.evaluate(PSTATE)
    pk = await wait_until(pg, "() => window.__WT.atticPiano.state().playingKeys > 0", 800, 40)
    done = await wait_until(pg, "() => !window.__WT.atticPiano.state().playing", 2500, 80)
    sp2 = await pg.evaluate(PSTATE)
    chk('rec · ▶ 미리 듣기 — 재생 중 재생표시 · 건반 하이라이트 · 끝나면 정지', bool(sp['playing']) and sp['playing']['scope'] == 'rec' and bool(pk) and bool(done) and (sp2['playing'] is None), {'playing': sp['playing'], 'pk': pk})

    # ---- 🔒 나만 듣기 저장 (기본) : 서버 전송 0 ----
    await pg.fill('#ap-title', '아주 긴 제목의 새해 멜로디 테스트입니다')
    await pg.wait_for_timeout(120)
    n_writes_before = len(info['writes'])
    await pg.click('#ap-save')
    await pg.wait_for_timeout(600)
    sl = await pg.evaluate(PSTATE)
    new_writes = info['writes'][n_writes_before:]
    leak = [w for w in new_writes if ('attic_melody' in w['b']) or ('아주 긴 제목' in w['b']) or ('"notes"' in w['b']) or ('attic_melody' in w['u'])]
    toast_txt = await pg.evaluate("() => (document.getElementById('toast') || {}).textContent || ''")
    chk('save(로컬) · 기본 🔒 나만 듣기 → localStorage 에만 저장 · 서버 POST 0 · 제목 20자 제한',
        sl['local'] and len(sl['local']) == 1 and sl['local'][0]['n'] == 3 and 0 < len(sl['local'][0]['title']) <= 20
        and '아주 긴 제목' in sl['lsRaw'] and len(leak) == 0 and sl['shareAttempts'] == 0 and '이 기기에만' in toast_txt,
        {'title': sl['local'][0]['title'] if sl['local'] else None, 'leak': leak[:2], 'toast': toast_txt})
    chk('save(로컬) · 다른 사람·운영자에게 전송되는 것 없음(요청 URL·본문에 제목/음표/attic_melody 0건)',
        all(('아주 긴 제목' not in r['u'] and '아주 긴 제목' not in r['b'] and 'attic_melody' not in r['u'] and 'attic_melody' not in r['b']) for r in info['reqs']))
    # 두 번째 로컬 저장(제목 비움 → 무제 멜로디)
    await pg.fill('#ap-title', '')
    await pg.click('#ap-save')
    await pg.wait_for_timeout(400)
    sl2 = await pg.evaluate(PSTATE)
    chk('save(로컬) · 제목을 비우면 "무제 멜로디" · 최신순 정렬(2건)',
        len(sl2['local']) == 2 and sl2['local'][0]['title'] == '무제 멜로디', [x['title'] for x in sl2['local']])

    # ---- 📜 악보함 탭: 🔒 내 악보 ----
    await pg.click('#attic-piano-modal [data-ap-tab="lib"]')
    await pg.wait_for_timeout(350)
    sv = await pg.evaluate(PSTATE)
    panes = await pg.evaluate("() => ({ play: document.getElementById('ap-pane-play').hidden, lib: document.getElementById('ap-pane-lib').hidden })")
    chk('lib · 📜 악보함 탭 전환 — 패널 교체 · 🔒 내 악보 2건(제목·음표 수·길이·날짜)',
        sv['tab'] == 'lib' and panes['lib'] is False and panes['play'] is True and sv['libTab'] == 'local'
        and len(sv['rows']) == 2 and '무제 멜로디' in sv['rows'][0]['title'] and '🔒 내 악보' in sv['rows'][0]['title']
        and '음표 3개' in sv['rows'][0]['meta'] and '초' in sv['rows'][0]['meta'] and sv['rows'][0]['play'] == '▶ 듣기' and sv['rows'][0]['del'] == '🗑 삭제',
        {'rows': sv['rows'][:2], 'panes': panes})
    # ▶ 듣기
    await pg.click('#ap-liblist .ap-row[data-ap-scope="local"] button.ap-play')
    await pg.wait_for_timeout(150)
    lp = await pg.evaluate(PSTATE)
    pk2 = await wait_until(pg, "() => window.__WT.atticPiano.state().playingKeys > 0", 900, 40)
    row_playing = await pg.evaluate("() => document.querySelector('#ap-liblist .ap-row.playing') !== null")
    done2 = await wait_until(pg, "() => !window.__WT.atticPiano.state().playing", 3000, 80)
    lp2 = await pg.evaluate(PSTATE)
    chk('lib · ▶ 듣기 — 저장된 음표 그대로 재생 + 건반 하이라이트 + ⏹ 정지 토글 · 끝나면 ▶ 듣기 복귀',
        lp['playing'] and str(lp['playing']['id']).startswith('local:') and bool(pk2) and row_playing and bool(done2)
        and lp2['playing'] is None and lp2['rows'][0]['play'] == '▶ 듣기', {'playing': lp['playing'], 'pk': pk2})
    # 삭제(2탭 확인)
    first_id = lp2['rows'][0]['id']
    await pg.click('#ap-liblist .ap-row[data-ap-scope="local"] button.ap-del')
    await pg.wait_for_timeout(200)
    arm = await pg.evaluate(PSTATE)
    await pg.click('#ap-liblist .ap-row[data-ap-scope="local"] button.ap-del')
    await pg.wait_for_timeout(450)
    dl = await pg.evaluate(PSTATE)
    chk('lib · 삭제 2탭 확인(정말 삭제? → 삭제) 내 악보에서 제거 + localStorage 반영',
        arm['deleteArm'] == first_id and arm['rows'][0]['del'] == '정말 삭제?' and len(arm['rows']) == 2
        and len(dl['local']) == 1 and len(dl['rows']) == 1 and '"무제 멜로디"' not in dl['lsRaw'] and '"아주 긴 제목' in dl['lsRaw'],
        {'armed': arm['rows'][0]['del'], 'left': len(dl['local'])})
    # 로컬 삭제도 DELETE/POST(서버) 0건 유지
    chk('lib · 로컬 악보 삭제는 서버 요청 0건 (완전 로컬)', all('attic_melody' not in w['u'] and 'attic_melody' not in w['b'] for w in info['writes']))

    # ---- 📜 다락방 악보함 (mock GET) ----
    await pg.click('#ap-lib-shared')
    loaded = await wait_until(pg, "() => window.__WT.atticPiano.state().sharedLoaded", 4000, 120)
    await pg.wait_for_timeout(250)
    ss = await pg.evaluate(PSTATE)
    mine_row = next((r for r in ss['rows'] if '내 새해 멜로디' in r['title']), None)
    other_row = next((r for r in ss['rows'] if '눈 내리는 밤' in r['title']), None)
    chk('lib · 📜 다락방 악보함 — GET 목록(최신순, 깨진 행 무시) · 내 글만 삭제 버튼(본인) · 남의 글 삭제 버튼 없음',
        bool(loaded) and ss['libTab'] == 'shared' and len(ss['shared']) == 2 and len(ss['rows']) == 2
        and mine_row and other_row and mine_row['del'] is not None and other_row['del'] is None
        and '밤비즈퀄' in mine_row['meta'] and '음표 3개' in mine_row['meta'] and '2027.01.01' in mine_row['meta'],
        {'rows': ss['rows'], 'shared': [x['title'] for x in ss['shared']]})
    # 남의 글은 삭제 불가(훅으로도 거부)
    other_id = next(x['id'] for x in ss['shared'] if x['title'] == '눈 내리는 밤')
    forb = await pg.evaluate("(id) => window.__WT.atticPiano.del('shared', id)", other_id)
    forb2 = await pg.evaluate("(id) => window.__WT.atticPiano.del('shared', id)", other_id)
    chk('lib · 남의 글 삭제 시도(비관리자)는 거부됨', isinstance(forb2, dict) and forb2.get('reason') == 'forbidden' and not any('attic_melody_fix_other' in w['u'] for w in info['writes']), {'forb2': forb2})

    # ---- 공유 저장 (mock POST 201) ----
    await pg.click('#attic-piano-modal [data-ap-tab="play"]')
    await pg.wait_for_timeout(200)
    await pg.click('#ap-share')
    await pg.wait_for_timeout(120)
    s_share = await pg.evaluate(PSTATE)
    chk('share · 체크박스 ON → 안내 문구가 공유 문구로 정확히 교체',
        s_share['share'] is True and s_share['shareHint'] == '📜 다락방 악보함에 공유 — 다락방 악보함에 올라가 모두가 들을 수 있어요 (본인·관리자 삭제 가능)', s_share['shareHint'])
    await pg.fill('#ap-title', '새해 첫 멜로디')
    await pg.wait_for_timeout(120)
    n_writes_before = len(info['writes'])
    await pg.click('#ap-save')
    await pg.wait_for_timeout(800)
    sa = await pg.evaluate(PSTATE)
    new_writes = [w for w in info['writes'][n_writes_before:] if '"kind":"attic_melody"' in w['b']]
    body = json.loads(new_writes[0]['b']) if new_writes else {}
    spobjs = json.loads(body.get('species', '{}')) if body else {}
    chk('share · 📜 공유 저장 → winter_snow_creations POST(kind=attic_melody · 제목·음표·길이 JSON · nickname·owner_id)',
        len(new_writes) == 1 and new_writes[0]['m'] == 'POST' and 'winter_snow_creations' in new_writes[0]['u']
        and body.get('kind') == 'attic_melody' and body.get('nickname') == '밤비즈퀄' and body.get('owner_id') == QA_OWNER
        and str(body.get('id', '')).startswith('attic_melody_') and body.get('scarf') == 3
        and spobjs.get('title') == '새해 첫 멜로디' and len(spobjs.get('notes', [])) == 3 and spobjs.get('dur', 0) > 200,
        {'body_keys': list(body.keys()), 'sp': spobjs})
    chk('share · 저장 후 다락방 악보함에 즉시 반영(3건 · 맨 위 새 멜로디 · 📜 공유 뱃지) + 토스트',
        sa['libTab'] == 'shared' and len(sa['shared']) == 3 and sa['shared'][0]['title'] == '새해 첫 멜로디'
        and len(sa['rows']) == 3 and '새해 첫 멜로디' in sa['rows'][0]['title'] and '📜 공유' in sa['rows'][0]['title']
        and '밤비즈퀄' in sa['rows'][0]['meta'] and '음표 3개' in sa['rows'][0]['meta'],
        {'rows': [r['title'] for r in sa['rows']], 'shared': [x['title'] for x in sa['shared']]})
    # 공유곡 듣기 (악보함 탭으로 이동해 목록을 보이게)
    await pg.click('#attic-piano-modal [data-ap-tab="lib"]')
    await pg.wait_for_timeout(350)
    sv2 = await pg.evaluate(PSTATE)
    chk('share · 저장 직후 악보함 탭 → 📜 다락방 악보함 하위 탭 활성 · 3건 노출', sv2['tab'] == 'lib' and sv2['libTab'] == 'shared' and len(sv2['rows']) == 3, {'libTab': sv2['libTab'], 'rows': len(sv2['rows'])})
    await pg.click('#ap-liblist .ap-row[data-ap-scope="shared"] button.ap-play')
    await pg.wait_for_timeout(150)
    shp = await pg.evaluate(PSTATE)
    pk3 = await wait_until(pg, "() => window.__WT.atticPiano.state().playingKeys > 0", 2600, 40)
    done3 = await wait_until(pg, "() => !window.__WT.atticPiano.state().playing", 4000, 80)
    chk('share · ▶ 듣기(공유곡) — 저장된 음표 재생 + 하이라이트 + 끝나면 정지',
        shp['playing'] and str(shp['playing']['id']).startswith('shared:') and bool(pk3) and bool(done3), {'playing': shp['playing'], 'pk': pk3})
    # 내 공유곡 삭제 (2탭) → DELETE
    n_writes_before = len(info['writes'])
    await pg.click('#ap-liblist .ap-row[data-ap-scope="shared"] button.ap-del')
    await pg.wait_for_timeout(200)
    await pg.click('#ap-liblist .ap-row[data-ap-scope="shared"] button.ap-del')
    await pg.wait_for_timeout(500)
    sd = await pg.evaluate(PSTATE)
    dels = [w for w in info['writes'][n_writes_before:] if w['m'] == 'DELETE' and 'attic_melody' in w['u']]
    chk('share · 본인 공유곡 삭제 → DELETE …/winter_snow_creations?id=eq.<id> → 목록에서 제거(2건)',
        len(dels) == 1 and sd['shared'] and sd['shared'][0]['title'] == '내 새해 멜로디' and len(sd['shared']) == 2 and len(sd['rows']) == 2,
        {'dels': [d['u'] for d in dels], 'left': [x['title'] for x in sd['shared']]})

    # 악보함 스크린샷 (로컬 + 공유 행 보이게) — 먼저 🔒 내 악보로
    await pg.click('#ap-lib-local')
    await pg.wait_for_timeout(300)
    await safe_shot(pg, DL + SHOT_PREFIX + 'piano_library_desktop.png')
    await pg.click('#ap-lib-shared')
    await pg.wait_for_timeout(300)
    await safe_shot(pg, DL + SHOT_PREFIX + 'piano_library_shared_desktop.png')

    # 🔄 지우기
    await pg.click('#attic-piano-modal [data-ap-tab="play"]')
    await pg.wait_for_timeout(200)
    await pg.click('#ap-clear')
    await pg.wait_for_timeout(250)
    cl = await pg.evaluate(PSTATE)
    chk('rec · 🔄 지우기 → 녹음·미리듣기 비움(버튼 비활성)', cl['recorded'] is None and cl['recNotes'] == 0 and cl['recLabel'] == '🔴 녹음', {'recstat': cl['recstat']})

    # ---- 모달 닫기(ESC) → 게임 키 차단 해제 확인 ----
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(250)
    cs = await pg.evaluate(PSTATE)
    chk('modal · ESC 닫기 → 모달 닫힘 · __ATTIC_PIANO_OPEN 해제', (cs['open'] is False) and (cs['modalOn'] is False) and (await pg.evaluate("() => window.__ATTIC_PIANO_OPEN")) is False)

    # ---- 🏢 ESN 새해 반응 대사 풀 ----
    ny = await pg.evaluate("() => window.__WT.ny27Lines()")
    rps_w = set(await pg.evaluate("() => { const W = window.__WT; const s = new Set(); for (let i = 0; i < 40; i++) s.add(W.rpsPickLine('win')); return [...s]; }"))
    rps_d = set(await pg.evaluate("() => { const W = window.__WT; const s = new Set(); for (let i = 0; i < 40; i++) s.add(W.rpsPickLine('draw')); return [...s]; }"))
    rps_l = set(await pg.evaluate("() => { const W = window.__WT; const s = new Set(); for (let i = 0; i < 40; i++) s.add(W.rpsPickLine('lose')); return [...s]; }"))
    hits_y = set(await pg.evaluate("() => { const W = window.__WT; const s = new Set(); for (let i = 0; i < 300; i++) s.add(W.officeNpcHitLine('yoon')); return [...s]; }"))
    hits_h = set(await pg.evaluate("() => { const W = window.__WT; const s = new Set(); for (let i = 0; i < 300; i++) s.add(W.officeNpcHitLine('hong')); return [...s]; }"))
    all_hits = set(ny['hit'])
    chk('ESN · 홍동명·윤성모 인사 풀 — 기존 2종 유지 + 새해 덕담·세뱃돈·보리차 드립 추가(각 6종)',
        len(ny['hongGreet']) == 6 and len(ny['yoonGreet']) == 6
        and ny['hongGreet'][:2] == ['{n} 님, 오셨습니까!', '{n} 님, 안녕하십니까!']
        and ny['yoonGreet'][:2] == ['{n} 님, 오셨습니까!', '{n} 님, 안녕하십니까!']
        and any('새해' in x for x in ny['hongGreet']) and any('세뱃돈' in x for x in ny['hongGreet']) and any('보리차' in x for x in ny['hongGreet'])
        and any('새해' in x for x in ny['yoonGreet']) and any('2027' in x for x in ny['yoonGreet']), {'hong': ny['hongGreet'], 'yoon': ny['yoonGreet']})
    chk('ESN · 클릭·펀치 피격 풀 — 기존 9종 유지 + 새해 반응 추가(공통 13종 · 윤성모 전용 4종)',
        ny['hit'][:9] == ['아야!', '아야!', '악!', '때리지 마세요!', '신고할게요!', '어이쿠!', '아이쿠!', '미.. 미안합니다!', '죄송합니다!']
        and len(ny['hit']) == 13 and hits_h.issubset(all_hits) and hits_h >= {'어라, 세뱃돈 봉투 떨어뜨렸나?'}
        and hits_y.issubset(all_hits | {'죄송합니다, 시정하겠습니다!', '새해부터 펀치라니, 세뱃돈은 못 받겠네요!', '이사님 간식 서랍은 열지 마세요!', '고소 공포증(고소할 공포)이 옵니다!', '연초부터 시정 신청 들어갑니다!'})
        and any('새해' in x for x in hits_y) and any('세뱃돈' in x for x in hits_y), {'h_h': sorted(hits_h), 'h_y': sorted(hits_y)[:6]})
    chk('ESN · 가위바위보 대사 — 승/무/패 기존 대사 유지 + 새해 반응 랜덤 혼합',
        '이기셨네요! 여기 있습니다! 🍦' in rps_w and '새해 첫 승리네요! 세뱃돈 대신 아이스크림! 🍦' in rps_w
        and '오, 비겼네요! 한 판 더?' in rps_d and len(rps_d) >= 3 and '제가 이겼습니다! 아쉽네요~' in rps_l and len(rps_l) >= 3,
        {'win': len(rps_w), 'draw': len(rps_d), 'lose': len(rps_l)})
    chk('ESN · 아이스크림 훔쳐먹기 풀(기존 4 + 새해 4) · 결제 풀(한도초과·무슨 짓입니까 기존 유지 + 새해 변형)',
        ny['hagen'][:4] == ['하겐다즈 드신 건 아니죠?', '어! 거기 제 건데!', '그거 비싼 건데요?!', '대표님께 말씀드릴 겁니다!']
        and len(ny['hagen']) == 8 and any('새해' in x for x in ny['hagen'])
        and ny['albumDecline'][:2] == ['삐빅- 한도 초과입니다.', '삐빅- 한도 초과입니다.'] and any('새해' in x for x in ny['albumDecline'])
        and ny['albumScold'][:2] == ['무슨 짓입니까!', '무슨 짓입니까!'] and any('새해' in x for x in ny['albumScold']), None)

    # ---- 🐶 태양이 오늘의 기분 (1층 오두막) ----
    await pg.evaluate("() => window.__WT.atticExit()")
    await pg.wait_for_timeout(900)
    md = await pg.evaluate("() => window.__WT.taeyangMoodState()")
    sad = ['슬퍼', '우울', '외로', '눈물', '시무룩', 'sad', 'lonely']
    chk('🐶 태양이 · 오늘의 기분 — KST 날짜 시드 6종 중 1종 · 생각 말풍선(💭 …) · 슬픈 표현 0',
        md['dayKey'] == today and len(md['moods']) == 6 and all(m['bubble'].startswith('💭') for m in md['moods'])
        and md['bubble'] == md['moods'][md['index']]['bubble'] and md['bubble'] in ('💭 💛', '💭 ☀️', '💭 🎾', '💭 🦴', '💭 💤', '💭 😤')
        and not any(w in (md['bubble'] + md['line'] + json.dumps(md['moods'], ensure_ascii=False)) for w in sad)
        and md['sprite'] is True and md['appliedDayKey'] == today and md['visible'] is True, {'today': md['bubble'], 'key': md['key']})
    mdseq = await pg.evaluate("() => { const W = window.__WT; const o = {}; for (let i = 1; i <= 12; i++) { const k = '2027-01-' + String(i).padStart(2, '0'); o[k] = W.taeyangMoodForDay(k).bubble; } return o; }")
    chk('🐶 태양이 · 날짜별 기분 — 12일 동안 여러 기분으로 바뀜(3종 이상) · 오늘 기분과 일치',
        len(set(mdseq.values())) >= 3 and mdseq[today] == md['bubble'], mdseq)
    mset = await pg.evaluate("() => { const W = window.__WT; W.taeyangMoodSetDay('2027-01-02'); const m = W.taeyangMoodState(); return { day: m.appliedDayKey, bubble: m.bubble, want: W.taeyangMoodForDay('2027-01-02').bubble }; }")
    await pg.wait_for_timeout(450)
    mback = await pg.evaluate("() => window.__WT.taeyangMoodState()")
    chk('🐶 태양이 · 기분 말풍선 날짜 교체(setDay) 후 실제 날짜와 다르면 자동으로 오늘 기분으로 복귀',
        mset['day'] == '2027-01-02' and mset['bubble'] == mset['want'] and mback['appliedDayKey'] == today and mback['bubble'] == md['bubble'],
        {'set': mset, 'back': mback['appliedDayKey']})
    # 쓰다듬기: 첫 쓰다듬기 '사랑해' 유지 + 생각 말풍선 콩콩(pulse)
    await pg.evaluate("() => { const W = window.__WT; W.taeyangPut(3.4, 5.2, 0.1); }")
    await tp_cabin(pg, 3.4, 7.2)
    await pg.wait_for_timeout(500)
    pet = await pg.evaluate("""() => { const W = window.__WT; const ok = W.petTaeyang(); const b = W.bubbleTexts(); const m = W.taeyangMoodState(); return { ok, b, pulse: m.pulse, n: W.taeyang ? null : null }; }""")
    chk('🐶 태양이 · 쓰다듬기 첫 멘트 "사랑해" 유지 + 오늘의 기분 생각 말풍선 콩콩(pulse>0)',
        pet['ok'] and '사랑해' in pet['b'], {'bubbles': pet['b'], 'pulse': pet['pulse']})
    chk('🐶 태양이 · 펄스(생각 말풍선 튐) 발생', pet['pulse'] > 0, pet['pulse'])
    # 발자국 스탬프 없음
    ls_keys = await pg.evaluate("() => Object.keys(localStorage)")
    toasts = await pg.evaluate("() => (document.getElementById('toast') || {}).textContent || ''")
    chk('🐶 태양이 · 발자국 스탬프(localStorage 누적·토스트) 없음', not any(('stamp' in k or 'paw_day' in k or 'foot' in k) for k in ls_keys) and '발자국' not in toasts and '누적' not in toasts, {'ls': ls_keys[:12], 'toast': toasts})

    # ---- 오류/네트워크 ----
    chk('desktop · 콘솔(pageerror/console error) 0건 · 4xx/5xx 0건 (헤드리스 GPU 노이즈 별도 기록)', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0,
        {'errs': info['errs'][:2], 'cerrs': info['cerrs'][:3], 'bad': info['bad'][:4], 'gpuNoise': len(info['gpuNoise'])})
    await ctx.close()


async def run_taeyang_shot(br, base):
    """🐶 태양이 생각 말풍선 스크린샷 — 새 페이지(깨끗한 렌더러)에서 1층 오두막으로 입장해 촬영"""
    rows_state = {'rows': mk_rows()}
    ctx, pg, info, _ = await mk_page(br, base, 'omxqaam91ty', nick='밤비즈퀄', rows_state=rows_state)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(1200)
    md = await pg.evaluate("() => window.__WT.taeyangMoodState()")
    chk('🐶 태양이(촬영 페이지) · 오두막에서 생각 말풍선 표시 · 오늘 기분', md['visible'] is True and md['sprite'] is True and md['bubble'] in ('💭 💛', '💭 ☀️', '💭 🎾', '💭 🦴', '💭 💤', '💭 😤'), {'bubble': md['bubble']})
    r = await pg.evaluate(RENDER_TAEYANG_JS, {'tx': 2.4, 'ty': 120.85, 'tz': 8.6, 'yaw': 0.30, 'pitch': 0.16, 'dist': 3.2, 'hideDeer': True, 'ry': 0.1})
    if r and r.get('url'):
        open(TMP + 'ty.raw', 'wb').write(base64.b64decode(r['url'].split(',', 1)[1]))
        Image.open(TMP + 'ty.raw').convert('RGB').save(DL + SHOT_PREFIX + 'taeyang_mood.png'); os.remove(TMP + 'ty.raw')
        print('shot', DL + SHOT_PREFIX + 'taeyang_mood.png')
        chk('🐶 태양이 · 생각 말풍선 스크린샷 저장', True)
    else:
        chk('🐶 태양이 · 생각 말풍선 스크린샷 저장', False, r)
    chk('🐶 태양이(촬영 페이지) · 오류 0', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0, {'e': info['errs'][:2], 'c': info['cerrs'][:2]})
    await ctx.close()

async def run_mobile(br, base):
    rows_state = {'rows': mk_rows()}
    ctx, pg, info, _ = await mk_page(br, base, 'omxqaam91mobile', nick='밤비즈퀄', mobile=True, rows_state=rows_state)
    await enter_attic(pg)
    await tp_attic(pg, 19.0, -22.4)
    await wait_until(pg, "() => document.getElementById('ctx-piano').classList.contains('show')", 3000)
    await pg.evaluate("() => document.getElementById('ctx-piano').click()")
    await pg.wait_for_timeout(550)
    st = await pg.evaluate(PSTATE)
    r = st['rect'] or {}
    keys = r.get('keys', [0, 0, 0, 0]); card = r.get('card', [0, 0, 0, 0])
    chk('mobile 390 · 피아노 모달 — 건반 17개(흰 10/검 7) · 가로 스크롤 없음 · 화면 밖 잘림 없음',
        st['modalOn'] and st['keyCount'] == 17 and r and r.get('scrollW') == r.get('clientW')
        and keys[0] >= 0 and keys[0] + keys[2] <= r['vw'] and card[0] >= 0 and card[0] + card[2] <= r['vw']
        and card[1] >= 0 and card[1] + card[3] <= r['vh'], r)
    # 건반 사이 겹침 없음: 흰건반 bounding box 순서
    wb_boxes = await pg.evaluate("""() => [...document.querySelectorAll('#ap-keys .ap-wk')].map((el) => { const b = el.getBoundingClientRect(); return [Math.round(b.left * 10) / 10, Math.round(b.right * 10) / 10, Math.round(b.width * 10) / 10, Math.round(b.height * 10) / 10]; })""")
    ok_seq = all(wb_boxes[i][1] <= wb_boxes[i + 1][0] + 0.5 for i in range(len(wb_boxes) - 1)) and len(wb_boxes) == 10 and min(b[2] for b in wb_boxes) >= 28
    chk('mobile 390 · 흰건반 10개가 겹침 없이 나란히 · 최소 터치 폭 28px 이상', ok_seq, {'first': wb_boxes[0], 'minw': min(b[2] for b in wb_boxes)})
    await safe_shot(pg, DL + SHOT_PREFIX + 'piano_modal_mobile.png')
    # 모바일에서도 실제 터치 탭 → 녹음 → 저장(로컬) 동작
    await pg.tap('#ap-rec')
    await pg.wait_for_timeout(120)
    for note in ('C4', 'G4', 'C5'):
        el = pg.locator(f'#ap-keys .ap-wk[data-note="{note}"]')
        b = await el.bounding_box()
        await pg.touchscreen.tap(b['x'] + b['width'] / 2, b['y'] + b['height'] * 0.85)
        await pg.wait_for_timeout(110)
    await pg.tap('#ap-rec')
    await pg.wait_for_timeout(250)
    sm = await pg.evaluate(PSTATE)
    await pg.fill('#ap-title', '모바일 멜로디')
    await pg.tap('#ap-save')
    await pg.wait_for_timeout(450)
    sm2 = await pg.evaluate(PSTATE)
    chk('mobile 390 · 터치로 녹음(3음) → 🔒 로컬 저장 (서버 attic_melody 요청 0)',
        sm['recorded'] and sm['recorded']['n'] == 3 and len(sm2['local']) == 1 and sm2['local'][0]['title'] == '모바일 멜로디'
        and not any('attic_melody' in w['u'] and w['m'] in ('POST', 'DELETE') for w in info['writes']), {'rec': sm['recorded'], 'local': [x['title'] for x in sm2['local']]})
    chk('mobile 390 · 오류 0 · 4xx 0', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0, {'e': info['errs'][:2], 'c': info['cerrs'][:3], 'b': info['bad'][:3]})
    await ctx.close()

async def run_test_nick_skip(br, base):
    rows_state = {'rows': mk_rows()}
    ctx, pg, info, _ = await mk_page(br, base, 'omxqaam91testnick', nick='승이(테스트)', rows_state=rows_state)
    await enter_attic(pg)
    await pg.evaluate("() => window.__WT.atticPiano.open()")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.atticPiano.forceRecord([[0, 0], [4, 200], [7, 400]])")
    await pg.click('#ap-share')
    await pg.fill('#ap-title', '테스트 멜로디')
    await pg.wait_for_timeout(150)
    await pg.click('#ap-save')
    await pg.wait_for_timeout(180)
    toast_txt = await pg.evaluate("() => (document.getElementById('toast') || {}).textContent || ''")
    await pg.wait_for_timeout(450)
    s = await pg.evaluate(PSTATE)
    chk('test-nick · "테스트" 닉네임 + 📜 공유 선택 → 실 DB 저장 생략(서버 POST 0) · 이 기기에만 저장 + 토스트 안내',
        s['share'] is True and s['shareAttempts'] == 0 and s['shareSkipped'] == 1 and len(s['local']) == 1
        and not any('attic_melody' in w['u'] or 'attic_melody' in w['b'] for w in info['writes']) and '이 기기에만' in toast_txt,
        {'skip': s['shareSkipped'], 'toast': toast_txt, 'local': len(s['local'])})
    chk('test-nick · 오류 0', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0, {'e': info['errs'][:2], 'c': info['cerrs'][:2]})
    await ctx.close()

async def run_stealth_skip(br, base):
    rows_state = {'rows': mk_rows()}
    ctx, pg, info, _ = await mk_page(br, base, 'omxqaam91stealth', nick='밤비즈유령', stealth_gate=True, rows_state=rows_state)
    stt = await pg.evaluate("() => window.__WT.stealthState()")
    await enter_attic(pg)
    await pg.evaluate("() => window.__WT.atticPiano.open()")
    await pg.wait_for_timeout(300)
    blocked_before = await pg.evaluate("() => window.__WT.stealthState().blockedDb")
    await pg.evaluate("() => window.__WT.atticPiano.forceRecord([[0, 0], [2, 220], [4, 440]])")
    await pg.click('#ap-share')
    await pg.fill('#ap-title', '유령 멜로디')
    await pg.wait_for_timeout(150)
    await pg.click('#ap-save')
    await pg.wait_for_timeout(180)
    toast_txt = await pg.evaluate("() => (document.getElementById('toast') || {}).textContent || ''")
    await pg.wait_for_timeout(450)
    s = await pg.evaluate(PSTATE)
    stt2 = await pg.evaluate("() => window.__WT.stealthState()")
    chk('stealth · 👻 투명인간 ON + 📜 공유 선택 → 실 DB 공유 생략(시도 0 · 차단된 DB쓰기 0) · 이 기기에만 저장 + 안내',
        stt['allowed'] and stt['on'] and s['share'] is True and s['shareAttempts'] == 0 and s['shareSkipped'] == 1 and len(s['local']) == 1
        and stt2['blockedDb'] == blocked_before and not any('attic_melody' in w['u'] or 'attic_melody' in w['b'] for w in info['writes']) and '이 기기에만' in toast_txt,
        {'stealth': [stt['allowed'], stt['on']], 'blocked': [blocked_before, stt2['blockedDb']], 'skip': s['shareSkipped'], 'toast': toast_txt})
    await ctx.close()

async def run_admin_delete(br, base):
    rows_state = {'rows': mk_rows()}
    ctx, pg, info, _ = await mk_page(br, base, 'omxqaam91admin', nick='승이관리자', admin=True, rows_state=rows_state)
    chk('admin · ?admin=1 로 관리자 모드 진입', await pg.evaluate("() => window.__party.isAdmin()") is True)
    await enter_attic(pg)
    await pg.evaluate("() => window.__WT.atticPiano.open()")
    await pg.wait_for_timeout(300)
    await pg.click('#attic-piano-modal [data-ap-tab="lib"]')
    await pg.wait_for_timeout(250)
    await pg.click('#ap-lib-shared')
    loaded = await wait_until(pg, "() => window.__WT.atticPiano.state().sharedLoaded", 4000, 120)
    await pg.wait_for_timeout(300)
    ss = await pg.evaluate(PSTATE)
    other = next((r for r in ss['rows'] if '눈 내리는 밤' in r['title']), None)
    chk('admin · 📜 다락방 악보함에서 남의 글에도 삭제 버튼 노출(관리자 IS_ADMIN)',
        bool(loaded) and other and other['del'] == '🗑 삭제' and len(ss['rows']) == 2, {'rows': ss['rows']})
    if other:
        nw = len(info['writes'])
        await pg.click(f'#ap-liblist .ap-row[data-ap-row="{other["id"]}"] button.ap-del')
        await pg.wait_for_timeout(200)
        await pg.click(f'#ap-liblist .ap-row[data-ap-row="{other["id"]}"] button.ap-del')
        await pg.wait_for_timeout(500)
        sd = await pg.evaluate(PSTATE)
        dels = [w for w in info['writes'][nw:] if w['m'] == 'DELETE']
        chk('admin · 남의 공유곡 삭제 → DELETE 요청 · 목록에서 제거(1건)',
            len(dels) == 1 and f'id=eq.{other["id"]}' in dels[0]['u'] and len(sd['shared']) == 1 and sd['shared'][0]['title'] == '내 새해 멜로디',
            {'dels': [d['u'][-60:] for d in dels], 'left': [x['title'] for x in sd['shared']]})
    chk('admin · 오류 0', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0, {'e': info['errs'][:2], 'c': info['cerrs'][:2], 'b': info['bad'][:3]})
    await ctx.close()

async def main():
    if MODE == 'local':
        static_checks()
        serve(PORT)
        base = f'http://127.0.0.1:{PORT}/'
    else:
        base = LIVE
        # md5 일치 확인 (index.html · main.js · world.js)
        def md5_url(u, tries=45):
            for _ in range(tries):
                try:
                    req = urllib.request.Request(u + ('&' if '?' in u else '?') + 't=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
                    return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
                except Exception:
                    time.sleep(4)
            return ''
        loc = {f: hashlib.md5(open(ROOT + '/' + f, 'rb').read()).hexdigest() for f in ('index.html', 'main.js', 'world.js')}
        live = {f: md5_url(f'{LIVE}{f}?v={LVER}') for f in ('index.html', 'main.js', 'world.js')}
        chk('live · md5 일치 (index.html·main.js·world.js = 로컬 빌드)', all(loc[f] == live[f] and len(live[f]) == 32 for f in loc),
            {'loc': {k: v[:8] for k, v in loc.items()}, 'live': {k: v[:8] for k, v in live.items()}})
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await launch(p)
        if PART in ('all', 'main'):
            await run_main_desktop(br, base)
            await run_taeyang_shot(br, base)
            await run_mobile(br, base)
        if PART in ('all', 'aux'):
            await run_test_nick_skip(br, base)
            await run_stealth_skip(br, base)
            await run_admin_delete(br, base)
        await br.close()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'\n==== {MODE.upper()} RESULT: {npass}/{len(RES)} PASS ====', flush=True)
    out = os.path.join(ROOT, 'test', 'am91', f'qa_am91_{MODE}' + ('' if PART == 'all' else '_' + PART) + '.json')
    json.dump([{'name': n, 'ok': ok, 'info': str(i)[:2000]} for n, ok, i in RES], open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('saved', out, flush=True)
    if npass != len(RES):
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())

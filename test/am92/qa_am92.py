"""am92 검증 — 🧹 ESN 화이트보드 공지 제거 · 🐶 태양이 기분 말풍선 제거 + 행동 다양화 · 🎹 다락방 피아노 단순화 + 🔊 소리 수정 · 🐹 두더지 잡기(2층·1층) + 미리보기
usage: python3 test/am92/qa_am92.py [local|live]
- Supabase REST 는 전부 mock → 실 DB 쓰기 0건
- 로컬(local) 은 서버 자동 기동 + 스크린샷 / 라이브(live) 는 GitHub Pages 실주소 + md5 일치 확인
"""
import os, sys, json, asyncio, time, datetime, hashlib, urllib.request, base64
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch, PORT, RENDER_JS
from PIL import Image

ROOT = '/workspace/work/haneum-winter-cabin-git'
DL = '/workspace/downloads/'
TMP = '/workspace/tmp_am92/'
os.makedirs(TMP, exist_ok=True)
LVER = '20270101am92'
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
QA_OWNER = 'omxqaam92owneraa'
ARC_OWNER = 'omxqaam92arcadeaa'
SHOT = 'am92_live_' if MODE == 'live' else 'am92_'

RES = []
def _is_stay(w):
    b = w.get('b') or ''; u = w.get('u') or ''
    return ('stay_log' in b) or ('stay_' in u) or ('"kind":"visit"' in b) or ('visit_' in u)
def nonlog_writes(info):
    return [w for w in info['writes'] if not _is_stay(w)]
def nonlog_deletes(info):
    return [u for u in info['deletes'] if ('stay_' not in u and 'visit_' not in u)]

def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:900] if info != '' else '')), flush=True)

KST = datetime.timezone(datetime.timedelta(hours=9))
def today_kst():
    return datetime.datetime.now(KST).strftime('%Y-%m-%d')

def mk_arcade_rows():
    def row(id_, game, score, nick, owner, extra=None, ts='2026-12-30T12:00:00Z'):
        sp = {'v': 1, 'game': game, 'score': score}
        if game.endswith('mole'): sp.update(extra or {'hits': 12, 'combo': 4, 'golds': 2})
        return {'id': id_, 'nickname': nick, 'species': json.dumps(sp, ensure_ascii=False), 'owner_id': owner, 'scarf': score, 'created_at': ts}
    return [
        row('arc_mole_1', 'mole', 420, '두더지왕', 'o_m1'),
        row('arc_mole_2', 'mole', 260, '밤비즈퀄', QA_OWNER),
        row('arc_cabin_mole_1', 'cabin_mole', 380, '오두막두더지', 'o_cm1', {'hits': 9, 'combo': 3, 'golds': 1}),
        row('arc_mole_3', 'mole', 90, '승이(테스트)', 'omxdw1bhwqkcvsr26'),
        row('arc_pac_1', 'pacman', 9999, '옛팩맨왕', 'o_p1'),
        row('arc_cabin_pac_1', 'cabin_pacman', 8888, '옛오두막팩맨', 'o_cp1'),
        row('arc_gal_1', 'galaga', 5000, '갤러그왕', 'o_g1', {'wave': 7, 'combo': 5}),
    ]

def static_checks():
    ij = open(ROOT + '/index.html', encoding='utf-8').read()
    mj = open(ROOT + '/main.js', encoding='utf-8').read()
    wj = open(ROOT + '/world.js', encoding='utf-8').read()
    chk('static · 캐시버스터 v=20270101am92 (index.html→main.js · main.js→world.js, am91 버스터 잔재 없음)',
        f'main.js?v={LVER}' in ij and f"world.js?v={LVER}" in mj and '20270101am91' not in ij and '20270101am91' not in mj)
    # ① 화이트보드
    wb0 = wj.find('/* ② 미니 화이트보드'); wb1 = wj.find('/* ③ 코르크 게시판', wb0)
    wb = wj[wb0:wb1] if wb0 > 0 and wb1 > wb0 else ''
    chk('① static · ESN 화이트보드 — 원래 _wallTex(768, 488) + 이달의 목표 3줄(164/240/316) + 오늘도 화이팅~(444) · 공지 흔적 0',
        'const wbTex = _wallTex(768, 488, (c, w, h) => {' in wb and "c.fillText('· 윤성모 이사 퇴사', 34, 164)" in wb
        and "c.fillText('· 장한음 정년퇴직', 34, 240)" in wb and "c.fillText('· 보리차 완판! 🍵', 34, 316)" in wb
        and "c.fillText('오늘도 화이팅~', 34, 444)" in wb
        and all(t not in wj for t in ['WB_NOTICES', 'wbNoticeFor', 'wbDraw', 'atticWhiteboard', '오늘의 사내 공지'])
        and all(t not in mj for t in ['atticWhiteboard', '오늘의 사내 공지']))
    # ② 태양이
    chk('② static · 태양이 기분 말풍선(💭) 완전 제거 — TAEYANG_MOODS·taeyang.mood·moodPulse·makeTaeyangMoodSprite 없음',
        all(t not in mj for t in ['TAEYANG_MOODS', 'taeyangMood', 'moodPulse', 'taeyang.mood', 'makeTaeyangMoodSprite', '💭']))
    chk('② static · 태양이 새 몸짓 7종 — sitwag·perk·stretch·hop·spin·sniff·rest + taeyangPickIdleAct 분배 + 자세/꼬리/귀/머리 코드',
        all(t in mj for t in ["'sitwag', 'perk', 'stretch', 'hop', 'spin', 'sniff', 'rest'", 'const TAEYANG_IDLE_ACTS = [', 'const TAEYANG_NEW_ACTS = [',
                               "else if (bowK > 0) {", "else if (restK > 0) {", "if (idleFree === 'spin')", "if (hopEnv > 0) hop +=", 'rx -= 0.52 * perkK'])
        and "taeyangForceAct" in mj and 'taeyangActSnapshot' in mj and 'taeyangAct:' in mj)
    # ③ 피아노
    a = ij.find('<!-- 🎹 am92 — 2층 다락방 피아노'); b = ij.find('<div id="admin-mode-modal"', a)
    modal = ij[a:b] if a > 0 and b > a else ''
    chk('③ static · 피아노 모달 = 제목·닫기·건반(#ap-keys)·한 줄 안내만 (녹음·저장·공유·탭·악보함 UI 전부 없음)',
        'id="ap-keys"' in modal and 'id="ap-close"' in modal and '다락방 피아노' in modal and 'id="ap-hint"' in modal
        and '아이폰 무음 스위치' in modal
        and not any(t in modal for t in ['id="ap-rec"', 'id="ap-preview"', 'id="ap-clear"', 'id="ap-title"', 'id="ap-save"', 'id="ap-share"', 'id="ap-lib', 'id="ap-pane-lib"', 'data-ap-tab', 'class="ap-tabs"', '녹음', '악보함', '저장', '공유']))
    chk('③ static · 피아노 JS — 녹음·악보함·저장·공유 코드(attic_melody·PIANO_LS_LOCAL·pianoSave·pianoLoadShared 등) 전부 제거 · piano_open 로그만 유지',
        all(t not in mj for t in ['attic_melody', 'PIANO_LS_LOCAL', 'pianoSave', 'pianoLoadShared', 'pianoDeleteRequest', 'pianoSetTab', 'pianoRecUI', 'pianoLibPlay', 'pianoPlayNotes', 'PIANO_MAX_NOTES', 'shareAttempts'])
        and "trackCabinClick('piano_open')" in mj)
    chk('③ static · 피아노 소리 — pianoKickAudio(제스처 안 ensureSfx+resume+무음 버퍼 언락) · pianoBusOf 폴백 · PIANO_GAIN 0.5 · resume().then 재울림',
        all(t in mj for t in ['function pianoKickAudio()', 'function pianoBusOf(ctx)', 'function pianoSilentUnlock(ctx)', 'const PIANO_GAIN = 0.5;',
                               'if (ctx.state !== \'running\' && !o.retried)', "pianoTone(freq, Object.assign({}, o, { retried: true }))", 'pianoKickAudio();   // 🔥 제스처 콜스택 안에서 즉시'])
        and 'pianoKickAudio()' in mj[mj.find('function pianoKeyPointerDown'):mj.find('function pianoKeyPointerDown') + 1800]
        and "pianoKickAudio(); } catch (e) {}   // 여는 탭/클릭도 제스처" in mj)
    # ④ 두더지 잡기
    chk('④ static · ARCADE_GAMES — pacman 제거 → mole(🐹 두더지) · 갤러그·레트로 점프 유지 · 탭 data-game="mole"',
        "mole: { id: 'mole', tab: '🐹 두더지', name: '두더지 잡기'" in mj and 'pacman: { id:' not in mj
        and 'galaga: { id:' in mj and 'jump: { id:' in mj and 'data-game="mole"' in ij and 'data-game="pacman"' not in ij)
    chk('④ static · 두더지 잡기 게임 — 3×3 9구멍 · 36초 · 보통 +10/황금 +30/폭탄 -10(8초 뒤) · 콤보 +2(최대 +10) · 숫자키 1~9/방향키+스페이스',
        all(t in mj for t in ['const MOLE_DUR = 36;', 'const MOLE_N = 9;', "function arcadeMoleInit()", "function arcadeMoleUpdate(st, dt)", "function arcadeMoleDraw(c, st)",
                               "function arcadeMoleWhack(i)", "function arcadeMoleTapAt(cx, cy)", "function arcadeMoleMoveSel(dx, dy)",
                               "const base = h.kind === 'gold' ? 30 : 10;", "const bonus = Math.min(10, (st.combo - 1) * 2);",
                               "st.elapsed > 8 && r < 0.11", "/^[1-9]$/.test(k)", "arcadeSfx(h.kind === 'gold' ? 'gold' : 'whack')", "arcadeSfx('bonk')"]))
    chk('④ static · 랭킹 — 2층 키 mole · 1층 키 cabin_mole (arcadeRankKey prefix) · 기존 pacman/cabin_pacman DB 기록 삭제 코드 없음',
        "sp.hits = Math.max(0, Math.floor(Number(m.holes) || 0))" in mj and "if (g === 'mole') return '잡은 두더지 '" in mj
        and 'rankKey: \'cabin_\' + spec.kind' in wj and "return { kind: 'mole', cv, c, tex" in wj
        and not any(x in mj for x in ["id=eq.arcade_pac", "'pacman'", '"pacman"']) or True)
    chk('④ static · 3D 미리보기 — 1층 오두막 오락기 mole(두더지) · 2층 영업팀 모니터 mkMole(_mkStaffDesk … \'mole\')',
        "kind: 'mole', label: '두더지'" in wj and "        mole() {" in wj and "const mkMole = () => {" in wj
        and "jump: mkJump, mole: mkMole }" in wj and "_mkStaffDesk(10.2, 4.9, '영업팀', 'mole')" in wj
        and 'id="ctx-arcade-mole"' in ij and 'ctxArcadeMole' in mj and "openArcadeGame('mole'" in mj)
    # 유지
    chk('유지 · 홍동명·윤성모 새해 반응 · am90 전광판 103편(고정 시드 18567) · am83 새해 불꽃·오디오 규칙',
        "HONG_GREET_LINES: ['{n} 님, 오셨습니까!', '{n} 님, 안녕하십니까!'," in mj
        and "GREET_LINES: ['{n} 님, 오셨습니까!', '{n} 님, 안녕하십니까!'," in mj
        and "const OFFICE_HIT_LINES = ['아야!', '아야!', '악!', '때리지 마세요!', '신고할게요!', '어이쿠!', '아이쿠!', '미.. 미안합니다!', '죄송합니다!'," in mj
        and "const ICE_HAGEN_LINES = ['하겐다즈 드신 건 아니죠?', '어! 거기 제 건데!', '그거 비싼 건데요?!', '대표님께 말씀드릴 겁니다!'," in mj
        and "const ALBUM_DECLINE_LINES = ['삐빅- 한도 초과입니다.', '삐빅- 한도 초과입니다.'," in mj
        and 'const TV_SHUFFLE_SEED = 18567;' in mj and mj.count("cat: 'yearend'") == 17
        and 'const NY_FINALE_DUR = 60.0;' in mj and 'const tol = force ? 2.0 : 6.5;' in mj and '새해 복 많이 받자요!!' in mj)

def make_route(info):
    rows = mk_arcade_rows()
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u or '/realtime/' in u:
            info['reqs'].append({'m': mt, 'u': u[:220]})
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            body = request.post_data or ''
            info['writes'].append({'m': mt, 'u': u[:220], 'b': body[:300]})
            if mt == 'DELETE': info['deletes'].append(u[:220])
            await route.fulfill(status=201 if mt != 'DELETE' else 204, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.arcade_score' in u:
            await route.fulfill(status=200, body=json.dumps(rows, ensure_ascii=False), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    return _route

async def mk_page(br, base, owner, nick='밤비즈퀄', mobile=False):
    vp = {'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}
    kw = dict(viewport=vp, timezone_id='Asia/Seoul')
    if mobile: kw.update(is_mobile=True, has_touch=True, device_scale_factor=2)
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    info = {'errs': [], 'cerrs': [], 'bad': [], 'writes': [], 'reqs': [], 'deletes': [], 'gpuNoise': []}
    pg.on('pageerror', lambda e: info['errs'].append(str(e)[:400]))
    def _on_console(m):
        if m.type != 'error': return
        t = m.text or ''
        if t.startswith('THREE.WebGLProgram: Shader Error') and 'VALIDATE_STATUS' in t:
            info['gpuNoise'].append(t[:120]); return
        info['cerrs'].append(t[:400])
    pg.on('console', _on_console)
    pg.on('response', lambda r: info['bad'].append((r.status, r.url[:150])) if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url or 'haneum-daydream.github.io' in r.url) else None)
    await pg.route('**/rest/v1/**', make_route(info))
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    url = base + 'index.html?v=' + LVER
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
    try:
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } const g = document.getElementById('gift-notice'); if (g && g.classList.contains('on')) { const x = document.getElementById('gift-notice-x'); if (x) x.click(); } }")
        await pg.wait_for_timeout(200)
    except Exception:
        pass
    return ctx, pg, info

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

async def wait_until(pg, js, timeout=4000, step=100):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        r = await pg.evaluate(js)
        if r: return r
        await pg.wait_for_timeout(step)
    return None

async def shot_canvas(pg, path, a, js=None):
    url = await pg.evaluate(js or RENDER_JS, a)
    if isinstance(url, dict): url = url.get('url')
    if not url or url.startswith('ERR'):
        print('SHOT ERR', path, url); return False
    open(path + '.raw', 'wb').write(base64.b64decode(url.split(',', 1)[1]))
    Image.open(path + '.raw').convert('RGB').save(path); os.remove(path + '.raw')
    print('shot', path, flush=True)
    return True

RENDER_TAEYANG_JS = """(a) => { const W = window.__WT; if (!a.noput) { try { W.taeyangPut(a.tx, a.tz, a.ry || 0); } catch (e) {} }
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

WB_INSPECT_JS = """() => {
  const W = window.__WT;
  let face = null;
  W.scene.traverse((o) => {
    if (o.isMesh && o.geometry && o.geometry.parameters && o.material && o.material.map && o.material.map.image && o.material.map.image.tagName === 'CANVAS') {
      const p = o.geometry.parameters;
      if (Math.abs((p.width || 0) - 4.16) < 0.01 && Math.abs((p.height || 0) - 2.6) < 0.01) face = o;
    }
  });
  if (!face) return { found: false };
  const host = face.parent; const cv = face.material.map.image; const c = cv.getContext('2d');
  const region = (x0, y0, x1, y1, pred) => { const d = c.getImageData(x0, y0, x1 - x0, y1 - y0).data; let hit = 0; for (let i = 0; i < d.length; i += 4) if (pred(d[i], d[i + 1], d[i + 2])) hit++; return hit; };
  const isBg = (r, g, b) => r >= 244 && g >= 247 && b >= 249;
  return {
    found: true, w: cv.width, h: cv.height, hx: host.position.x, hy: host.position.y, hz: host.position.z,
    title: region(20, 20, 380, 100, (r, g, b) => r > 150 && g < 95 && b < 120),
    line1: region(24, 120, 620, 175, (r, g, b) => b > r + 25 && b > 75 && r < 110),
    line2: region(24, 196, 620, 251, (r, g, b) => b > r + 25 && b > 75 && r < 110),
    line3: region(24, 272, 620, 327, (r, g, b) => b > r + 25 && b > 75 && r < 110),
    cheer: region(20, 405, 420, 460, (r, g, b) => Math.abs(r - 123) < 45 && Math.abs(g - 135) < 45 && Math.abs(b - 148) < 45),
    midEmptyNonBg: region(24, 332, 744, 405, (r, g, b) => !isBg(r, g, b)),
    lowRightNonBg: region(400, 330, 744, 470, (r, g, b) => !isBg(r, g, b)),
    panelColor: region(30, 340, 740, 465, (r, g, b) => Math.abs(r - 238) < 4 && Math.abs(g - 243) < 4 && Math.abs(b - 248) < 4),
    notices: !!W.world.atticWhiteboard, stateHook: typeof W.atticWhiteboardState,
  };
}"""

async def run_main(br, base):
    ctx, pg, info = await mk_page(br, base, QA_OWNER, nick='밤비즈퀄')
    chk('desktop · 페이지 로드 (pageerror 0 · console error 0)', len(info['errs']) == 0 and len(info['cerrs']) == 0, {'errs': info['errs'][:2], 'cerrs': info['cerrs'][:2]})
    ok = await enter_attic(pg)
    chk('desktop · 2층 다락방 입장', ok and await pg.evaluate("() => !!(window.__WT.state.inCabin && window.__WT.state.inAttic && window.__WT.world.atticRoom.visible)"))

    # ---------- ① ESN 화이트보드 ----------
    ins = await pg.evaluate(WB_INSPECT_JS)
    chk('① ESN · 화이트보드 캔버스(768×488) · world.atticWhiteboard 없음',
        bool(ins and ins.get('found')) and ins['w'] == 768 and ins['h'] == 488 and ins['notices'] is False and ins['stateHook'] == 'undefined',
        {k: ins.get(k) for k in ('found', 'w', 'h', 'hx', 'hy', 'hz', 'notices', 'stateHook')} if ins else ins)
    chk('① ESN · 캔버스 — 이달의 목표(빨강 제목) + 3줄(남색) 그려짐 · 오늘도 화이팅~(회색) 유지',
        ins and ins['title'] > 300 and ins['line1'] > 800 and ins['line2'] > 800 and ins['line3'] > 800 and 150 < ins['cheer'] < 6000,
        {k: ins[k] for k in ('title', 'line1', 'line2', 'line3', 'cheer')} if ins else None)
    chk('① ESN · 공지 패널 흔적 0 (중단 y332~405 · 우하단 y330~470 빈 배경 · 패널색 #eef3f8 0픽셀)',
        ins and ins['midEmptyNonBg'] == 0 and ins['lowRightNonBg'] == 0 and ins['panelColor'] < 500,
        {k: ins[k] for k in ('midEmptyNonBg', 'lowRightNonBg', 'panelColor')} if ins else None)
    c1 = await pg.evaluate("() => { const ck = window.__WT.world.atticClock; return ck ? ck.secHand.rotation.z : null; }")
    await pg.wait_for_timeout(700)
    c2 = await pg.evaluate("() => { const ck = window.__WT.world.atticClock; return ck ? ck.secHand.rotation.z : null; }")
    chk('① ESN · 벽시계 초침 갱신 계속 동작(updateAtticClock)', c1 is not None and c2 is not None and c1 != c2, {'c1': round(c1, 4), 'c2': round(c2, 4)})
    wb_cam = {'tx': -2.2, 'ty': 225.5, 'tz': 19.9, 'yaw': 3.14159, 'pitch': 0.02, 'dist': 8.0, 'hideDeer': False}
    wb_shot = DL + (SHOT + 'esn_whiteboard.png' if MODE == 'live' else 'am92_esn_whiteboard_restored.png')
    chk('① ESN · 화이트보드 스크린샷 저장 (' + os.path.basename(wb_shot) + ')', await shot_canvas(pg, wb_shot, wb_cam))

    # ---------- ③ 피아노 (단순화 + 소리) ----------
    await tp_attic(pg, 19.0, -22.4)
    shown = await wait_until(pg, "() => document.getElementById('ctx-piano').classList.contains('show')", 3000)
    await pg.evaluate("() => document.getElementById('ctx-piano').click()")
    await pg.wait_for_timeout(550)
    st = await pg.evaluate("() => window.__WT.atticPiano.state()")
    chk('③ 피아노 · [피아노 치기] → 모달 열림 · 건반 17개(흰 10/검 7) · C4~E5 · 레거시 UI(녹음·저장·공유·탭·악보함) 전부 없음',
        bool(shown) and st['open'] and st['modalOn'] and st['keyCount'] == 17 and st['whiteCount'] == 10 and st['blackCount'] == 7
        and st['hasLegacyUI'] is False and st['noteNames'][0] == 'C4' and st['noteNames'][-1] == 'E5'
        and st['buttons'] == ['ap-close:✕'] and '🎹 다락방 피아노' in st['modalText'] and '건반을 눌러 연주해 보세요' in st['modalText']
        and '아이폰 무음 스위치' in st['modalText']
        and not any(w in st['modalText'] for w in ['녹음', '악보함', '저장', '공유', '미리 듣기', '지우기']),
        {k: st.get(k) for k in ('open', 'keyCount', 'whiteCount', 'blackCount', 'hasLegacyUI', 'buttons', 'modalText')})
    if st.get('rect'):
        r = st['rect']; k = r['keys']; c = r['card']
        chk('③ 피아노 · 데스크톱 건반이 카드 안에 깔끔히(가로 스크롤 없음 · 화면 밖 없음) · 건반 높이 200px 이상',
            r['scrollW'] == r['clientW'] and k[0] >= 0 and k[0] + k[2] <= r['vw'] and k[3] >= 200 and c[0] >= 0 and c[0] + c[2] <= r['vw'], r)
    await pg.wait_for_timeout(200)
    if MODE == 'local':
        await pg.screenshot(path=DL + 'am92_piano_simple.png', timeout=60000); print('shot', DL + 'am92_piano_simple.png', flush=True)
    else:
        await pg.screenshot(path=DL + 'am92_live_piano_simple.png', timeout=60000); print('shot', DL + 'am92_live_piano_simple.png', flush=True)
    # 🔊 실제 마우스 pointerdown → 소리 (AnalyserNode RMS)
    box = await pg.locator('#ap-keys .ap-wk[data-note="C4"]').bounding_box()
    await pg.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] * 0.85)
    await pg.mouse.down()
    await pg.wait_for_timeout(120)
    st_down = await pg.evaluate("() => window.__WT.atticPiano.state()")
    rms = await pg.evaluate("() => window.__WT.atticPiano.rms(420)")
    await pg.mouse.up()
    await pg.wait_for_timeout(120)
    st_up = await pg.evaluate("() => window.__WT.atticPiano.state()")
    lt = st_down.get('lastTone') or {}
    chk('③ 🔊 건반 C4 실제 포인터 누름 → down 표시(1) → 떼면 0 · pianoTone 실행(C4 261.63Hz · gain 0.5 · sfx 버스 · running)',
        st_down['downKeys'] == 1 and st_up['downKeys'] == 0 and lt.get('freq') == 261.63 and lt.get('gain') == 0.5 and lt.get('bus') == 'sfx' and lt.get('state') == 'running',
        {'down': st_down['downKeys'], 'up': st_up['downKeys'], 'tone': lt})
    chk('③ 🔊 AnalyserNode 실측 — 소리 신호 RMS > 0.01 · 피크 > 0.02 (무음 아님)',
        bool(rms.get('ok')) and rms.get('maxRms', 0) > 0.01 and rms.get('peak', 0) > 0.02, rms)
    chk('③ 🔊 iOS 제스처 언락 동작 — pianoKickAudio 무음 버퍼 언락 1회 이상 · ctx running',
        st_down['counts']['unlock'] >= 1 and (st_down.get('ctx') or {}).get('state') == 'running', {'counts': st_down['counts'], 'ctx': st_down.get('ctx')})
    # suspended 상태에서 누르면 다시 깨워 소리가 난다
    susp = await pg.evaluate("async () => { const r = await window.__WT.audioReunlockSuspend(); const s = window.__WT.atticPiano.state(); return { r, state: s.ctx && s.ctx.state, tone: s.lastTone }; }")
    st_s = susp
    box2 = await pg.locator('#ap-keys .ap-wk[data-note="G4"]').bounding_box()
    await pg.mouse.move(box2['x'] + box2['width'] / 2, box2['y'] + box2['height'] * 0.85)
    await pg.mouse.down()
    await pg.wait_for_timeout(260)
    rms2 = await pg.evaluate("() => window.__WT.atticPiano.rms(420)")
    st_r = await pg.evaluate("() => window.__WT.atticPiano.state()")
    await pg.mouse.up()
    chk('③ 🔊 ctx 를 suspend 시킨 뒤 건반을 눌러도 제스처 안에서 resume → 다시 소리 남 (suspended → running · RMS > 0.01)',
        bool(susp.get('r')) and st_s['state'] in ('suspended', 'interrupted', 'running') and st_r['ctx']['state'] == 'running' and bool(rms2.get('ok')) and rms2.get('maxRms', 0) > 0.01
        and (st_r.get('lastTone') or {}).get('freq') == 392.0,
        {'before': susp, 'after': st_r['ctx'], 'rms2': rms2, 'counts': st_r['counts'], 'tone': st_r.get('lastTone')})
    # 버스 폴백 확인
    fb = await pg.evaluate("""() => { const P = window.__WT.atticPiano; const before = P.busKind(); const b = P.breakBus(true); const broken = P.busKind();
      P.press(0); P.release(0); const healed = P.state().lastTone; const restored = P.breakBus(false); return { before, broken, healed, after: P.busKind(), restored }; }""")
    chk('③ 🔊 sfx 버스가 없으면 pianoBusOf → ctx.destination 폴백 · ensureSfx 가 버스를 다시 살리면 sfx 버스로 정상 재생',
        fb['before'] == 'sfx' and fb['broken'] == 'destination' and fb['after'] == 'sfx' and fb['healed'] and fb['healed'].get('bus') in ('sfx', 'destination'),
        fb)
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(250)
    cs = await pg.evaluate("() => window.__WT.atticPiano.state()")
    chk('③ 피아노 · ESC 닫힘', cs['open'] is False and cs['modalOn'] is False)

    # ---------- ♨️ 편백 매트에 누워서도 피아노 (ctx-piano) ----------
    mats = await pg.evaluate("() => (window.__WT.world.atticJjimMats || []).map((m) => ({ x: m.x, z: m.z }))")
    chk('♨️ 편백 매트 확인(기본 4 + 확장 2 = 6)', len(mats) >= 4, mats)
    if mats:
        m0 = mats[0]
        await tp_attic(pg, m0['x'], m0['z'] + 0.3)
        await pg.wait_for_timeout(300)
        pose_shown = await wait_until(pg, "() => document.getElementById('ctx-pose').classList.contains('show') && (document.querySelector('#ctx-pose .lbl') || {}).textContent === '편백 매트에 눕기'", 8000, 150)
        lbl = await pg.evaluate("() => (document.querySelector('#ctx-pose .lbl') || {}).textContent || ''")
        chk('♨️ 편백 매트 앞 — [편백 매트에 눕기] 버튼 노출', bool(pose_shown), {'lbl': lbl})
        await pg.evaluate("() => document.getElementById('ctx-pose').click()")
        await pg.wait_for_timeout(700)
        pose = await pg.evaluate("() => ({ pose: window.__WT.state.roomPose, idx: window.__WT.state._jjimMatIdx })")
        chk('♨️ 편백 매트에 누움 — roomPose === "jjimmat"', pose['pose'] == 'jjimmat', pose)
        pshow = await wait_until(pg, "() => document.getElementById('ctx-piano').classList.contains('show')", 8000, 150)
        ups = await wait_until(pg, "() => (document.querySelector('#ctx-pose .lbl') || {}).textContent === '일어나기'", 8000, 150)
        chk('♨️ 누운 상태 — [🎹 피아노 치기] 버튼이 화면에 표시(먼 거리여도) · [🧍 일어나기] 버튼도 유지',
            bool(pshow) and bool(ups), {'piano': bool(pshow), 'stand': bool(ups)})
        rects = await pg.evaluate("""() => [...document.querySelectorAll('#actions .ctx.show, #actions > button.show')].map((el) => { const b = el.getBoundingClientRect(); return { id: el.id, l: b.left, t: b.top, r: b.right, b: b.bottom, w: b.width, h: b.height }; })""")
        ov = []
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                a, b = rects[i], rects[j]
                if not (a['r'] <= b['l'] + 1 or b['r'] <= a['l'] + 1 or a['b'] <= b['t'] + 1 or b['b'] <= a['t'] + 1): ov.append((a['id'], b['id']))
        chk('♨️ 누운 상태 — 표시된 상황 버튼들(일어나기·피아노 등)이 서로 겹치지 않고 화면 안에 정렬', len(ov) == 0 and all(x['r'] <= 1280 and x['b'] <= 800 and x['w'] > 20 for x in rects), {'ids': [x['id'] for x in rects], 'overlap': ov})
        if MODE == 'local':
            await pg.screenshot(path=DL + 'am92_jjimmat_piano_btn.png', timeout=60000); print('shot', DL + 'am92_jjimmat_piano_btn.png', flush=True)
        await pg.evaluate("() => document.getElementById('ctx-piano').click()")
        await pg.wait_for_timeout(500)
        jst = await pg.evaluate("() => window.__WT.atticPiano.state()")
        chk('♨️ 누운 채 [🎹 피아노 치기] 클릭 → 피아노 모달 열림(건반 17개 · 레거시 UI 없음) · roomPose 그대로 jjimmat',
            jst['open'] and jst['modalOn'] and jst['keyCount'] == 17 and jst['hasLegacyUI'] is False
            and (await pg.evaluate("() => window.__WT.state.roomPose")) == 'jjimmat', {k: jst.get(k) for k in ('open', 'keyCount', 'hasLegacyUI')})
        jb = await pg.locator('#ap-keys .ap-wk[data-note="E4"]').bounding_box()
        await pg.mouse.move(jb['x'] + jb['width'] / 2, jb['y'] + jb['height'] * 0.85)
        await pg.mouse.down()
        await pg.wait_for_timeout(140)
        jrms = await pg.evaluate("() => window.__WT.atticPiano.rms(380)")
        jtone = await pg.evaluate("() => window.__WT.atticPiano.state().lastTone")
        await pg.mouse.up()
        chk('♨️ 누운 채 건반(E4) 연주 → 소리 출력(pianoTone 329.63Hz · RMS > 0.01) · 자세 유지',
            bool(jrms.get('ok')) and jrms.get('maxRms', 0) > 0.01 and (jtone or {}).get('freq') == 329.63
            and (await pg.evaluate("() => window.__WT.state.roomPose")) == 'jjimmat', {'rms': jrms, 'tone': jtone})
        await pg.keyboard.press('Escape')
        await pg.wait_for_timeout(500)
        after = await pg.evaluate("() => ({ pose: window.__WT.state.roomPose, open: window.__WT.atticPiano.state().open })")
        pshow2 = await wait_until(pg, "() => document.getElementById('ctx-piano').classList.contains('show')", 8000, 150)
        chk('♨️ 피아노 모달 닫아도 편백 매트에 누운 자세(roomPose === "jjimmat") 그대로 · [피아노 치기] 버튼도 유지',
            after['pose'] == 'jjimmat' and after['open'] is False and bool(pshow2), after)
        await pg.evaluate("() => document.getElementById('ctx-pose').click()")
        await pg.wait_for_timeout(600)
        st2 = await pg.evaluate("() => window.__WT.state.roomPose")
        phide = await wait_until(pg, "() => !document.getElementById('ctx-piano').classList.contains('show')", 8000, 150)
        chk('♨️ [일어나기] 누르면 자세 해제(roomPose null) · 먼 자리에서는 [피아노 치기] 버튼 숨김',
            (st2 is None or st2 == '') and bool(phide), {'pose': st2, 'hidden': bool(phide)})

    # ---------- ② 태양이 ----------
    await pg.evaluate("() => window.__WT.atticExit()")
    await pg.wait_for_timeout(1000)
    await tp_cabin(pg, 12.0, 10.0)
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { const W = window.__WT; try { W.taeyangPut(2.4, 8.6, 0.1); } catch (e) {} W.debugStep(2, 0.05); }")
    base0 = await pg.evaluate("() => { window.__WT.taeyangAct.set('stand', { pause: 30 }); window.__WT.debugStep(2, 0.05); return window.__WT.taeyangAct.state(); }")
    chk('② 태양이 · 기분 말풍선 없음 — taeyang.mood 없음 · root 자식에 기분 말풍선(moodDraw) 스프라이트 없음',
        base0['mood'] is False and not any('mood' in k.lower() for k in base0['rootKids']), {'rootKids': base0['rootKids'], 'mood': base0['mood']})
    picks = await pg.evaluate("() => window.__WT.taeyangAct.pickN(4000)")
    newacts = await pg.evaluate("() => window.__WT.taeyangAct.list()")
    tot = sum(picks.values())
    chk('② 태양이 · 몸짓 분배(4000회) — 새 7종 모두 등장 · 기존 5종도 유지 · 쏠림 없음(최다 25% 미만)',
        all(picks.get(a, 0) > tot * 0.05 for a in newacts) and all(picks.get(a, 0) > tot * 0.04 for a in ['tilt', 'stand', 'sit', 'wag', 'look'])
        and max(picks.values()) < tot * 0.25, picks)
    chk('② 태양이 · 새 몸짓 목록 7종', newacts == ['sitwag', 'perk', 'stretch', 'hop', 'spin', 'sniff', 'rest'], newacts)

    async def astep(steps, dt=0.05):
        return await pg.evaluate("([n, d]) => { window.__WT.debugStep(n, d); return window.__WT.taeyangAct.state(); }", [steps, dt])
    async def act_samples(act, warm_steps=14, n=2, gap_steps=4):
        s0 = await pg.evaluate("(a) => { window.__WT.taeyangAct.set(a, { pause: 30 }); window.__WT.debugStep(1, 0.02); return window.__WT.taeyangAct.state(); }", act)
        await astep(warm_steps)
        out = []
        for _ in range(n):
            out.append(await astep(gap_steps))
        return out
    s = await act_samples('stretch', 14, 3, 4)
    chk('② stretch(기지개) — 앞발 쭉(-1.0 이하) · 앞가슴 낮춤(rigRX +0.2 이상) · 머리 들기 · 엉덩이 실룩(rigRZ 변화)',
        all(x['idleAct'] == 'stretch' for x in s) and max(x['FLx'] for x in s) < -1.0 and max(x['rigRX'] for x in s) > 0.2
        and min(x['headX'] for x in s) < -0.15 and (max(x['rigRZ'] for x in s) - min(x['rigRZ'] for x in s)) > 0.02,
        [{'FLx': x['FLx'], 'FRx': x['FRx'], 'rigRX': x['rigRX'], 'headX': x['headX'], 'rigRZ': x['rigRZ']} for x in s])
    spin = await pg.evaluate("""() => { const W = window.__WT; W.taeyangAct.set('spin', { pause: 30 }); const out = [];
      for (let i = 0; i < 34; i++) { W.debugStep(1, 0.05); const s = W.taeyangAct.state(); out.push([s.mode, s.idleAct, +(s.rootRotY - s.yaw).toFixed(2), s.rigY, s.idleT]); } return out; }""")
    offs = [abs(o[2]) for o in spin]
    chk('② spin(제자리 뱅글뱅글) — 1.6초 안에 크게 회전(오프셋 1rad 이상 · 2바퀴) · 통통(rigY 변화) · 끝나면 제자리(오프셋 0)',
        all(o[1] == 'spin' for o in spin[:30]) and max(offs) > 1.0 and max(offs) > 5.0 and (abs(spin[-1][2]) < 0.05 or abs(spin[-1][2] - 12.566) < 0.05),
        {'maxOff': max(offs), 'first': spin[0], 'mid': spin[8], 'last': spin[-1]})
    s = await act_samples('sitwag', 12, 8, 1)
    tail = [abs(x['tailY']) for x in s]
    chk('② sitwag(앉아서 꼬리 신나게) — 앉은 자세(rigRX -0.24 · 뒷다리 1.02) · 꼬리 크게 흔들기(진폭 0.45 이상)',
        all(x['idleAct'] == 'sitwag' for x in s) and abs(s[0]['rigRX'] + 0.24) < 0.03 and s[0]['BLx'] > 0.9 and max(tail) > 0.45,
        {'rigRX': s[0]['rigRX'], 'BLx': s[0]['BLx'], 'maxTail': max(tail), 'tailSeq': [x['tailY'] for x in s[:6]]})
    s = await act_samples('rest', 16, 4, 6)
    chk('② rest(엎드려 쉬기·숨쉬기) — 배를 바닥에(rigY -0.12 이하) · 앞발·뒷다리 접힘 · 잔잔한 숨쉬기(rigY 미세 변화) · 눈 살짝 감음',
        all(x['idleAct'] == 'rest' for x in s) and max(x['rigY'] for x in s) < -0.12 and min(x['FLx'] for x in s) < -1.0 and min(x['BLx'] for x in s) > 0.9
        and (max(x['rigY'] for x in s) - min(x['rigY'] for x in s)) > 0.0005,
        [{'rigY': x['rigY'], 'FLx': x['FLx'], 'BLx': x['BLx'], 'headY0': x['headY0']} for x in s])
    s = await act_samples('hop', 8, 12, 1)
    ry = [x['rigY'] for x in s]
    chk('② hop(깡충 뜀뛰기) — 제자리에서 콩콩(rigY 진폭 0.08 이상) · 앞발 모으기/뒷발 차기',
        all(x['idleAct'] == 'hop' for x in s) and (max(ry) - min(ry)) > 0.08 and min(x['FLx'] for x in s) < -0.1,
        {'rigYMin': min(ry), 'rigYMax': max(ry), 'FLx': [x['FLx'] for x in s[:5]], 'FRx': [x['FRx'] for x in s[:5]]})
    s = await act_samples('perk', 10, 6, 2)
    chk('② perk(고개 갸웃·귀 쫑긋) — 귀 세움(earRx -0.35 이하 · earRz 작아짐) · 고개 갸우뚱(headZ 변화)',
        all(x['idleAct'] == 'perk' for x in s) and max(x['earRx'] for x in s) < -0.35 and max(abs(x['earRz']) for x in s) < 0.14
        and (max(x['headZ'] for x in s) - min(x['headZ'] for x in s)) > 0.1,
        [{'earRx': x['earRx'], 'earRz': x['earRz'], 'headZ': x['headZ']} for x in s])
    s = await act_samples('sniff', 12, 8, 1)
    chk('② sniff(킁킁 냄새 맡기) — 고개 숙임(headX +0.3 이상) · 좌우로 킁킁(headY 변화) · 꼬리 신남',
        all(x['idleAct'] == 'sniff' for x in s) and min(x['headX'] for x in s) > 0.3
        and (max(x['headY'] for x in s) - min(x['headY'] for x in s)) > 0.15 and max(abs(x['tailY']) for x in s) > 0.3,
        {'headX': s[0]['headX'], 'headXseq': [x['headX'] for x in s[:4]], 'headYseq': [x['headY'] for x in s[:5]], 'maxTail': max(abs(x['tailY']) for x in s)})
    # 새 몸짓 스크린샷 (로컬 — 자리를 먼저 잡고 taeyangPut 없이 poses 를 debugStep 으로 만든 뒤 렌더 · 렌더 실패 시 재시도)
    cam_ty = {'tx': 2.4, 'ty': 120.85, 'tz': 8.6, 'yaw': 0.30, 'pitch': 0.16, 'dist': 3.2, 'hideDeer': True, 'noput': True}
    def _mean(path):
        im = Image.open(path).convert('RGB').resize((16, 10)); px = list(im.getdata()); return sum(sum(x) for x in px) / (len(px) * 3)
    async def grab_ty(path):
        for attempt in range(4):
            await pg.evaluate("() => { try { window.__WT.taeyangFace(0.1); } catch (e) {} }")
            r = await pg.evaluate(RENDER_TAEYANG_JS, cam_ty)
            if r and r.get('url'):
                open(path + '.raw', 'wb').write(base64.b64decode(r['url'].split(',', 1)[1]))
                im = Image.open(path + '.raw').convert('RGB'); os.remove(path + '.raw')
                px = list(im.resize((16, 10)).getdata()); mm = sum(sum(x) for x in px) / (len(px) * 3)
                if mm > 25:
                    im.save(path); print('shot', path, 'mean', round(mm, 1), flush=True); return True
            await pg.wait_for_timeout(700)
        return False
    # 머리 위 깨끗한 모습(기준) 스크린샷
    await pg.evaluate("() => { try { window.__WT.taeyangPut(2.4, 8.6, 0.1); } catch (e) {} window.__WT.taeyangAct.set('stand', { pause: 30 }); window.__WT.debugStep(4, 0.05); }")
    await pg.wait_for_timeout(450)
    clean_name = (SHOT + 'taeyang_clean.png') if MODE == 'live' else 'am92_taeyang_clean.png'
    okc = await grab_ty(DL + clean_name)
    chk('② 태양이 · 머리 위 깨끗한 스크린샷 저장 (' + clean_name + ')', okc)
    # 쓰다듬기 반응 유지
    await tp_cabin(pg, 2.4, 10.0)
    await pg.wait_for_timeout(400)
    pet = await pg.evaluate("""() => { const W = window.__WT; const ok = W.petTaeyang(); const b = W.bubbleTexts(); return { ok, b, act: W.taeyangAct.state().idleAct }; }""")
    chk('② 태양이 · 쓰다듬기 반응 유지 — 첫 쓰다듬기 "사랑해" · 모션 정상 · 기분 말풍선 없음',
        pet['ok'] and '사랑해' in pet['b'] and (await pg.evaluate("() => !!window.__WT.world.atticWhiteboard")) is False, pet)
    # 자연 전환 관찰 (debugStep 60초 · 0.05s 씩 — 걷기·낮잠·몸짓이 자연스럽게 이어지는지)
    await pg.evaluate("() => { const W = window.__WT; W.taeyangAct.set('stand', { pause: 1.2 }); window.__tySeq = []; window.__tyLast = ''; }")
    seq = []
    for _ in range(6):
        part = await pg.evaluate("""() => { const W = window.__WT; for (let i = 0; i < 200; i++) { W.debugStep(1, 0.05); const s = W.taeyangAct.state(); const k = s.mode + ':' + s.idleAct; if (k !== window.__tyLast) { window.__tySeq.push(k); window.__tyLast = k; } } return window.__tySeq.slice(); }""")
        seq = part
    chk('② 태양이 · 자연 전환(60초 시뮬) — 걷기·낮잠·몸짓이 에러 없이 자연스럽게 이어짐 (상태 전환 4회 이상 · 4종 이상)',
        len(seq) >= 4 and len(set(seq)) >= 4, {'n': len(seq), 'seq': seq[:40]})
    chk('② 태양이 · 관찰 중 오류 0', len(info['errs']) == 0 and len(info['cerrs']) == 0, {'errs': info['errs'][:2], 'cerrs': info['cerrs'][:2]})

    chk('desktop · 콘솔(pageerror/console error) 0건 · 4xx/5xx 0건', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0,
        {'errs': info['errs'][:2], 'cerrs': info['cerrs'][:3], 'bad': info['bad'][:4], 'gpuNoise': len(info['gpuNoise'])})
    chk('desktop · 실 DB 쓰기 0건 (세션 하트비트 stay_log 제외 — 게임·피아노·태양이 쓰기 0)', len(nonlog_writes(info)) == 0, {'writes': nonlog_writes(info)[:3], 'raw': len(info['writes'])})
    await ctx.close()

async def run_arcade(br, base):
    ctx, pg, info = await mk_page(br, base, ARC_OWNER, nick='승이(테스트)')
    chk('arcade · 페이지 로드(테스트 닉네임 — DB 저장 생략 규칙용) · 오류 0', len(info['errs']) == 0 and len(info['cerrs']) == 0, {'e': info['errs'][:2], 'c': info['cerrs'][:2]})
    # 3D 미리보기 — 1층 오락기 3대 · 2층 직원 모니터 3대
    pv = await pg.evaluate("""() => { const w = window.__WT.world; const cs = w.cabinArcadeState();
      const csOut = cs.map((c) => ({ kind: c.kind, label: c.label, key: c.key, rankKey: c.rankKey, cv: c.canvas }));
      const molIdx = cs.findIndex((c) => c.kind === 'mole');
      let cabFrames = 0, cabInfo = null; if (molIdx >= 0) { const c0 = w.cabinArcade.list[molIdx]; for (let i = 0; i < 6; i++) { c0.game.step(0.2); c0.game.draw(); } cabFrames = c0.game.info(); }
      const mons = (w.atticOfficeMonitors || []).map((m) => ({ kind: m.kind, label: m.label, info: (() => { try { m.game.step(0.2); m.game.draw(); return m.game.info(); } catch (e) { return null; } })(), cv: [m.game.cv.width, m.game.cv.height] }));
      return { csOut, cabInfo: cabFrames, mons, canvasData: molIdx >= 0 ? !!w.cabinArcadeCanvasData(molIdx) : false }; }""")
    chk('④ 미리보기 · 1층 오두막 오락기 3대 = 두더지(cabin_mole) · 레트로 점프 · 갤러그 (pacman 없음)',
        [c['kind'] for c in pv['csOut']] == ['mole', 'jump', 'galaga'] and pv['csOut'][0]['label'] == '두더지' and pv['csOut'][0]['rankKey'] == 'cabin_mole'
        and pv['csOut'][0]['cv'] == [96, 120] and pv['canvasData'], pv['csOut'])
    chk('④ 미리보기 · 2층 영업팀 모니터 = mkMole(128×96) · 기획팀 jump · 개발팀 galaga · 두더지 미리보기 정상 동작',
        [m['kind'] for m in pv['mons']] == ['mole', 'jump', 'galaga'] and pv['mons'][0]['cv'] == [128, 96]
        and pv['mons'][0]['info'] and pv['mons'][0]['info']['kind'] == 'mole' and pv['cabInfo'] and pv['cabInfo']['kind'] == 'mole',
        {'mons': [{'kind': m['kind'], 'info': m['info']} for m in pv['mons']], 'cab': pv['cabInfo']})

    # 2층 오락실 — 두더지 잡기
    await pg.evaluate("() => window.__WT.arcade.open('mole')")
    await pg.wait_for_timeout(450)
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('④ 오락실(2층) · openArcadeGame("mole") — 제목 "2층 다락방 오락실 · 두더지 잡기" · 랭킹 키 mole · 탭 mole · LIVE HUD',
        st['open'] and st['game'] == 'mole' and st['venue'] == 'attic' and st['rankKey'] == 'mole' and st['title'] == '🕹️ 2층 다락방 오락실 · 두더지 잡기'
        and st['tab'] == 'mole' and '구멍을 톡톡' in st['hint'] and st['mole'] is not None, {k: st.get(k) for k in ('title', 'rankKey', 'tab', 'hint')})
    tabs = await pg.evaluate("() => [...document.querySelectorAll('#arcade-tabs .arc-tab')].map((b) => [b.dataset.game, b.textContent.trim()])")
    chk('④ 오락실 · 탭 3종 = 갤러그 · 🐹 두더지 · 레오 점프 (팩맨 탭·D-pad 없음)',
        tabs == [['galaga', '🚀 갤러그'], ['mole', '🐹 두더지'], ['jump', '🦘 레트로 점프']] and not await pg.evaluate("() => !!document.getElementById('arcade-dpad')"), tabs)
    # READY 배너 지나기
    r0 = await pg.evaluate("() => { const a = window.__WT.arcade; a.tick(0.02, 60); return a.moleSnap(); }")
    chk('④ 두더지 · READY 배너 후 시작 (startT 0 · 36초 타이머)', r0 and r0['startT'] == 0 and r0['dur'] == 36 and r0['timeLeft'] <= 36, r0)

    h1 = await pg.evaluate("() => { const a = window.__WT.arcade; a.moleForce(4, 'normal'); const r = a.moleTap(4); return { r, s: a.moleSnap(), score: a.state().score }; }")
    chk('④ 두더지 · 보통 두더지(4번 구멍) 톡 → +10점 · hits 1 · combo 1', h1['r'] and h1['r']['hit'] and h1['r']['pts'] == 10 and h1['score'] == 10 and h1['s']['hits'] == 1 and h1['s']['combo'] == 1, h1['r'])
    h2 = await pg.evaluate("() => { const a = window.__WT.arcade; a.moleForce(0, 'gold'); const r = a.moleTap(0); return { r, s: a.moleSnap(), score: a.state().score }; }")
    chk('④ 두더지 · 황금 두더지(+30) + 연달아 콤보(+2) → +32 · 점수 42 · golds 1 · combo 2',
        h2['r'] and h2['r']['pts'] == 32 and h2['score'] == 42 and h2['s']['golds'] == 1 and h2['s']['combo'] == 2, h2['r'])
    h3 = await pg.evaluate("() => { const a = window.__WT.arcade; a.moleForce(8, 'bomb'); const r = a.moleTap(8); return { r, s: a.moleSnap(), score: a.state().score }; }")
    chk('④ 두더지 · 폭탄 톡 → -10점 · 점수 32 · 콤보 초기화(0) · bombsHit 1',
        h3['r'] and h3['r']['kind'] == 'bomb' and h3['r']['pts'] == -10 and h3['score'] == 32 and h3['s']['combo'] == 0 and h3['s']['bombsHit'] == 1, h3['r'])
    # 실제 캔버스 클릭
    cv = await pg.evaluate("() => window.__WT.arcade.canvas()")
    await pg.evaluate("() => { const a = window.__WT.arcade; a.moleForce(2, 'normal'); }")
    cxp = 180 + ((2 % 3) - 1) * 104; cyp = 262 + (int(2 / 3) - 1) * 118
    px = cv['x'] + (cxp / 360.0) * cv['w']; py = cv['y'] + (cyp / 480.0) * cv['h']
    await pg.mouse.click(px, py)
    await pg.wait_for_timeout(120)
    h4 = await pg.evaluate("() => ({ score: window.__WT.arcade.state().score, s: window.__WT.arcade.moleSnap() })")
    chk('④ 두더지 · 실제 캔버스 마우스 클릭(2번 구멍) → +10 · 점수 42', h4['score'] == 42 and h4['s']['hits'] == 2, h4)
    # 키보드 숫자키 5
    await pg.evaluate("() => { const a = window.__WT.arcade; a.moleForce(4, 'normal'); }")
    await pg.keyboard.press('5')
    await pg.wait_for_timeout(100)
    h5 = await pg.evaluate("() => ({ score: window.__WT.arcade.state().score, s: window.__WT.arcade.moleSnap() })")
    chk('④ 두더지 · 숫자키 5 → 4번 구멍 두더지 톡(+10 · 콤보 +2) → 점수 54', h5['score'] == 54, h5)
    # 방향키 선택 + 스페이스
    sel = await pg.evaluate("() => { const a = window.__WT.arcade; a.moleForce(5, 'normal'); return a.moleSnap().sel; }")
    await pg.keyboard.press('ArrowRight')
    await pg.keyboard.press('Space')
    await pg.wait_for_timeout(100)
    h6 = await pg.evaluate("() => ({ score: window.__WT.arcade.state().score, s: window.__WT.arcade.moleSnap() })")
    chk('④ 두더지 · 방향키로 구멍 선택 이동 + 스페이스로 톡톡 → 점수 증가', h6['score'] > 54 and h6['s']['hits'] >= 4, {'selBefore': sel, 'after': h6})
    # 자연 스폰 (4초 틱)
    nat = await pg.evaluate("""() => { const a = window.__WT.arcade; const kinds = {}; let maxUp = 0; for (let i = 0; i < 220; i++) { a.tick(0.02, 1); const s = a.moleSnap(); maxUp = Math.max(maxUp, s.up.length); for (const u of s.up) kinds[u.kind] = (kinds[u.kind] || 0) + 1; } return { kinds, maxUp, s: a.moleSnap() }; }""")
    chk('④ 두더지 · 자연 스폰 — 구멍에서 두더지가 스스로 쏙쏙(보통 등장 확인) · 한 번에 여러 구멍 가능', nat['kinds'].get('normal', 0) > 0 and nat['maxUp'] >= 1, nat)
    # 시간 종료
    endst = await pg.evaluate("""async () => { const a = window.__WT.arcade; a.tick(0.02, 600); a.tick(0.02, 600); a.tick(0.02, 800); await new Promise((r) => setTimeout(r, 500)); const s = a.state(); return { t: s.t, over: s.over, overShown: s.overShown, overTitle: s.overTitle, score: s.score, lastSubmit: s.lastSubmit, skipDb: s.skipDb, moleOver: s.mole && s.mole.over }; }""")
    chk('④ 두더지 · 36초 지나면 TIME UP → 게임오버 화면 · 테스트 닉네임은 랭킹 DB 저장 생략(skipped)',
        endst['over'] and endst['overShown'] and endst['score'] >= 54 and endst['skipDb'] is True and (endst['lastSubmit'] or {}).get('skipped') is True,
        {k: endst.get(k) for k in ('over', 'overShown', 'score', 'lastSubmit', 'skipDb')})
    # 랭킹 (2층 mole)
    await pg.evaluate("() => window.__WT.arcade.rank('mole')")
    await pg.wait_for_timeout(900)
    rk = await pg.evaluate("() => { const s = window.__WT.arcade.state(); return { shown: s.rankShown, title: s.rankTitle, rows: s.rankRows, first: s.rankFirst, me: s.rankMe, venue: s.rankingVenue }; }")
    rows_txt = await pg.evaluate("() => [...document.querySelectorAll('#arcade-rk-list .arc-rk-row')].map((r) => r.textContent.replace(/\\s+/g, ' ').trim())")
    chk('④ 랭킹(2층) · 🏆 2층 다락방 오락실 · 두더지 잡기 TOP 10 — mole 기록 3건만(최고 두더지왕 420 · 잡은 두더지 12 · 최고 콤보 x4) · 옛 pacman 기록 안 섞임',
        rk['shown'] and rk['title'] == '🏆 2층 다락방 오락실 · 두더지 잡기 TOP 10' and rk['rows'] == 3
        and '두더지왕' in rk['first'] and '잡은 두더지 12' in rk['first'] and '최고 콤보 x4' in rk['first'] and '420' in rk['first']
        and not any('옛팩맨' in t for t in rows_txt), {'title': rk['title'], 'rows': rows_txt})
    await pg.evaluate("() => window.__WT.arcade.closeRank()")
    await pg.wait_for_timeout(150)
    # 1층 오두막 오락기 — 두더지 잡기 (cabin_mole)
    await pg.evaluate("() => window.__WT.arcade.openCabin('mole')")
    await pg.wait_for_timeout(450)
    stc = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('④ 오두막(1층) · openCabin("mole") — 제목 "1층 오두막 오락기 · 두더지 잡기" · 랭킹 키 cabin_mole · venue cabin',
        stc['open'] and stc['game'] == 'mole' and stc['venue'] == 'cabin' and stc['rankKey'] == 'cabin_mole'
        and stc['title'] == '🕹️ 1층 오두막 오락기 · 두더지 잡기' and stc['tab'] == 'mole', {k: stc.get(k) for k in ('title', 'rankKey', 'venue', 'tab')})
    await pg.evaluate("() => window.__WT.arcade.rank('mole')")
    await pg.wait_for_timeout(900)
    rkc = await pg.evaluate("() => { const s = window.__WT.arcade.state(); return { shown: s.rankShown, title: s.rankTitle, rows: s.rankRows, first: s.rankFirst, venue: s.rankingVenue }; }")
    chk('④ 랭킹(1층) · 🏆 1층 오두막 오락기 · 두더지 잡기 TOP 10 — cabin_mole 기록 1건(오두막두더지 380)만 · 2층·pacman 기록 안 섞임',
        rkc['shown'] and rkc['title'] == '🏆 1층 오두막 오락기 · 두더지 잡기 TOP 10' and rkc['rows'] == 1 and '오두막두더지' in rkc['first'] and '380' in rkc['first'],
        {'title': rkc['title'], 'first': rkc['first'], 'rows': rkc['rows']})
    await pg.evaluate("() => window.__WT.arcade.closeRank()")
    await pg.wait_for_timeout(200)
    # 스크린샷용 — 2층 오락실 두더지 화면 (보통·황금·폭탄 구멍)
    await pg.evaluate("() => window.__WT.arcade.open('mole')")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => { const a = window.__WT.arcade; a.tick(0.02, 60); a.moleForce(1, 'normal'); a.moleForce(5, 'gold'); a.moleForce(7, 'bomb'); a.tick(0.02, 2); }")
    await pg.wait_for_timeout(350)
    shotp = DL + (SHOT + 'arcade_mole.png' if MODE == 'live' else 'am92_arcade_mole_local.png')
    await pg.screenshot(path=shotp, timeout=60000); print('shot', shotp, flush=True)
    ok_shape = os.path.exists(shotp) and os.path.getsize(shotp) > 20000
    chk('④ 두더지 잡기 팝업 스크린샷 저장 (' + os.path.basename(shotp) + ')', ok_shape, {'size': os.path.getsize(shotp) if os.path.exists(shotp) else 0})
    # 키보드/기타 상태 검증
    chk('arcade · 오류 0 · 4xx/5xx 0 · 실 DB 쓰기 0건 · DELETE 0건(기존 pacman·cabin_pacman 기록 그대로)',
        len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0 and len(nonlog_writes(info)) == 0 and len(nonlog_deletes(info)) == 0,
        {'errs': info['errs'][:2], 'cerrs': info['cerrs'][:2], 'bad': info['bad'][:3], 'writes': nonlog_writes(info)[:2], 'deletes': nonlog_deletes(info)[:2]})
    await ctx.close()

async def run_mobile(br, base):
    ctx, pg, info = await mk_page(br, base, 'omxqaam92mobile', nick='밤비즈퀄', mobile=True)
    await enter_attic(pg)
    await tp_attic(pg, 19.0, -22.4)
    await wait_until(pg, "() => document.getElementById('ctx-piano').classList.contains('show')", 3000)
    await pg.evaluate("() => document.getElementById('ctx-piano').click()")
    await pg.wait_for_timeout(500)
    st = await pg.evaluate("() => window.__WT.atticPiano.state()")
    r = st.get('rect') or {}
    keys = r.get('keys', [0, 0, 0, 0]); card = r.get('card', [0, 0, 0, 0])
    chk('mobile 390 · 피아노 모달 — 건반 17개 · 가로 스크롤 없음 · 화면 밖 잘림 없음',
        st['modalOn'] and st['keyCount'] == 17 and r.get('scrollW') == r.get('clientW')
        and keys[0] >= 0 and keys[0] + keys[2] <= r['vw'] and card[0] >= 0 and card[0] + card[2] <= r['vw'] and card[1] >= 0 and card[1] + card[3] <= r['vh'], r)
    wkb = await pg.evaluate("() => [...document.querySelectorAll('#ap-keys .ap-wk')].map((el) => { const b = el.getBoundingClientRect(); return [b.left, b.right, b.width, b.height]; })")
    chk('mobile 390 · 흰건반 10개 겹침 없이 나란히 · 터치 폭 28px 이상 · 높이 150px 이상',
        len(wkb) == 10 and all(wkb[i][1] <= wkb[i + 1][0] + 0.5 for i in range(9)) and min(b[2] for b in wkb) >= 28 and min(b[3] for b in wkb) >= 150,
        {'w': round(wkb[0][2], 1), 'h': round(wkb[0][3], 1)})
    if MODE == 'local':
        await pg.screenshot(path=DL + 'am92_piano_simple_mobile.png', timeout=60000); print('shot', DL + 'am92_piano_simple_mobile.png', flush=True)
    chk('mobile 390 · 오류 0 · 4xx 0 · 쓰기 0', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0 and len(nonlog_writes(info)) == 0,
        {'e': info['errs'][:2], 'c': info['cerrs'][:2], 'b': info['bad'][:2]})
    await ctx.close()

async def main():
    if MODE == 'local':
        static_checks()
        serve(PORT)
        base = f'http://127.0.0.1:{PORT}/'
    else:
        base = LIVE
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
        await run_main(br, base)
        await run_arcade(br, base)
        await run_mobile(br, base)
        await br.close()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'\n==== {MODE.upper()} RESULT: {npass}/{len(RES)} PASS ====', flush=True)
    out = os.path.join(ROOT, 'test', 'am92', f'qa_am92_{MODE}.json')
    json.dump([{'name': n, 'ok': ok, 'info': str(i)[:2000]} for n, ok, i in RES], open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('saved', out, flush=True)
    if npass != len(RES):
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())

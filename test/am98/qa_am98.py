"""am98 검증 — ① 복주머니 투명모드 안내 삭제 ② 비밀번호 중복 문구 삭제 ③ 태양이 랜덤 '안아주기'
④ 복주머니 기본 탭 = 걸린 소원(목록) + 탭 순서 교체 ⑤ 좋아요(하트)·좋아요순 삭제 ⑥ 응원봉 버튼 = 콘서트장/전광판 구역만
 · 모든 /rest/v1/** 는 인메모리 mock (실 DB 쓰기 0건)
usage: python3 test/am98/qa_am98.py
"""
import os, sys, json, asyncio, time, base64, math
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
from PIL import Image

SHOT = HERE + '/shots/'
os.makedirs(SHOT, exist_ok=True)
DL = '/workspace/downloads/'
PORT = 8598
LVER = '20270102am98'
OWNER_T = 'omxdw1bhwqkcvsr26'      # 유령(투명) 게이트 통과 owner — 투명 모드 + 테스트 닉네임
OWNER_N = 'omxqaam98normal01'      # 일반 owner (투명 OFF)
RES = []

def chk(name, ok, info=''):
    RES.append({'name': name, 'ok': bool(ok), 'info': str(info)[:1500]})
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:420] if info != '' else ''), flush=True)

RENDER_JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  try { if (a.fov) { c.fov = a.fov; } } catch (e) {}
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz); c.updateMatrixWorld(true);
  try { r.render(s, c); } catch (e) { return 'ERR ' + String(e); }
  const url = r.domElement.toDataURL('image/png');
  c.fov = 52; c.updateProjectionMatrix();
  return url; }"""

RENDER_PLAIN_JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz); c.updateMatrixWorld(true);
  try { r.render(s, c); } catch (e) { return 'ERR ' + String(e); }
  return r.domElement.toDataURL('image/png'); }"""

def save_data_url(url, path):
    if not url or not url.startswith('data:image'):
        print('SHOT ERR', path, str(url)[:120], flush=True); return False
    open(path + '.raw', 'wb').write(base64.b64decode(url.split(',', 1)[1]))
    im = Image.open(path + '.raw').convert('RGB')
    px = list(im.resize((8, 8)).getdata()); mm = sum(sum(q) for q in px) / (len(px) * 3)
    im.save(path)
    try: os.remove(path + '.raw')
    except Exception: pass
    print('shot', path, 'mean', round(mm, 1), flush=True)
    return mm > 8

def wish_rows():
    return [
        {'id': 'nyw_qa_mine_1', 'kind': 'ny_wish_2027', 'nickname': '승이', 'owner_id': OWNER_N, 'scarf': 0,
         'species': json.dumps({'v': 1, 'text': '2027년에는 모두 행복하자!', 'color': 'red'}, ensure_ascii=False),
         'created_at': '2027-01-01T10:00:00Z'},
        {'id': 'nyw_qa_other_2', 'kind': 'ny_wish_2027', 'nickname': '한음이바라기', 'owner_id': 'o_other_98', 'scarf': 2,
         'species': json.dumps({'v': 1, 'text': '한음이 올해도 함께해요', 'color': 'pink', 'pwHash': 'sha256:deadbeef'}, ensure_ascii=False),
         'created_at': '2027-01-01T11:00:00Z'},
    ]

def make_store():
    return {'wish': wish_rows(), 'writes': [], 'gets': [], 'likeGets': 0, 'other': []}

def make_route(st):
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u:
            await route.continue_(); return
        if mt in ('POST', 'PATCH', 'DELETE'):
            body = {}
            try: body = json.loads(request.post_data or '{}')
            except Exception: pass
            st['writes'].append({'m': mt, 'u': u[-90:], 'kind': (body or {}).get('kind') if isinstance(body, dict) else None})
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'ny_wish_like' in u:
            st['likeGets'] += 1
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'}); return
        if 'kind=eq.ny_wish_2027' in u:
            st['gets'].append(u[:160])
            rows = sorted(st['wish'], key=lambda r: r.get('created_at', ''), reverse=True)
            await route.fulfill(status=200, body=json.dumps(rows, ensure_ascii=False), headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    return _route

async def boot(br, st, owner, nick, concert=True, viewport=None):
    ctx = await br.new_context(viewport=viewport or {'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
    pg = await ctx.new_page()
    info = {'errs': [], 'cerrs': [], 'bad': [], 'reqs': [], 'gpuNoise': []}
    pg.on('pageerror', lambda e: info['errs'].append(str(e)[:400]))
    def _on_console(m):
        if m.type != 'error': return
        t = m.text or ''
        if t.startswith('THREE.WebGLProgram: Shader Error') and 'VALIDATE_STATUS' in t:
            info['gpuNoise'].append(t[:120]); return
        info['cerrs'].append(t[:300])
    pg.on('console', _on_console)
    pg.on('response', lambda r: info['bad'].append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('request', lambda r: info['reqs'].append(r.url[:160]) if '/rest/v1/' in r.url else None)
    await pg.route('**/rest/v1/**', make_route(st))
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    await pg.add_init_script("localStorage.setItem('wt_nick', %s);localStorage.setItem('wt_joined','1');" % json.dumps(nick))
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={LVER}', wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2600)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-start'):
            await pg.fill('#intro-nick', nick)
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception as e:
        print('  intro err', e, flush=True)
    await pg.wait_for_timeout(1600)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(90):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(900)
    return ctx, pg, info

def static_checks():
    idx = open(ROOT + '/index.html', encoding='utf-8').read()
    src = open(ROOT + '/main.js', encoding='utf-8').read()
    chk('S1 버전 버스터 am98 (index→main · main→world · am97 잔재 없음)',
        './main.js?v=20270102am98' in idx and "from './world.js?v=20270102am98'" in src and '20270102am97' not in idx and '20270102am97' not in src)
    # ① 안내 문구 삭제
    chk('S2 ① 투명모드 안내 문구 삭제 · wishSelfSkip() 분기 유지(동작 그대로)',
        '지금은 이 기기에만 보관돼요' not in src and '지금은 이 기기에만 보관돼요' not in idx
        and 'el.note.textContent = \'\'; el.note.hidden = true;' in src and 'function wishSelfSkip(nick)' in src
        and 'wishSelfSkip(nick) || wishSelfSkip(myNick)' in src)
    chk('S2b 일반 안내 문구는 유지', '소원을 걸면 전광판 옆 금빛 거치대에 복주머니가 하나씩 걸려요 · 모두가 함께 봐요' in src and '소원을 걸면 전광판 옆 금빛 거치대에 복주머니가 하나씩 걸려요 · 모두가 함께 봐요' in idx)
    # ② 비밀번호 문구
    chk('S3 ② 비밀번호 placeholder 문구·wish-pwhint 완전 제거 (index·main)',
        '비밀번호를 걸면 어느 기기에서든 수정·삭제' not in src and '비밀번호를 걸면 어느 기기에서든 수정·삭제' not in idx
        and 'wish-pwhint' not in idx and 'wish-pwhint' not in src and '수정·삭제 시 사용 / 소원은 모두에게 공개돼요' not in idx)
    chk('S3b 라벨 🗝️ 수정·삭제용 비밀번호 (선택 · 4~12자) 유지 · index #wish-pw placeholder="" ',
        'id="wish-pw"' in idx and 'placeholder=""' in idx and '🗝️ 수정·삭제용 비밀번호' in idx)
    # ④ 탭 기본·순서
    a = idx.find('<div class="wish-tabs"'); b = idx.find('</div>', a)
    tabs = idx[a:b]
    chk('S4 ④ 탭 순서 = 걸린 소원(list) → 소원 빌기(write) · 기본 활성 list',
        tabs.find('data-wish-tab="list"') > 0 and tabs.find('data-wish-tab="write"') > tabs.find('data-wish-tab="list"')
        and 'class="wish-tab on" id="wish-tab-list"' in tabs and 'aria-selected="true"' in tabs)
    chk('S4b 초기 패널 상태 = write hidden · list 표시',
        '<div class="wish-pane" id="wish-pane-write" hidden>' in idx and '<div class="wish-pane" id="wish-pane-list">' in idx)
    chk('S4c openWishModal 기본 탭 = list (tab:\'write\' 명시 때만 write)',
        "WISH.tab = (opts && opts.tab === 'write') ? 'write' : 'list';" in src and "tab: 'list', sort: 'new', color: 'red'" in src)
    # ⑤ 좋아요 삭제
    chk('S5 ⑤ 좋아요 UI·정렬·핸들러 삭제 (wish-like · wishToggleLike · sort-like · 좋아요순 · WISH_LIKE_KIND 없음)',
        all(t not in src for t in ['wishToggleLike', 'WISH_LIKE_KIND', 'ny_wish_like', 'wishLikedLs', 'data-wish-like', 'sortLike', 'likeBusy', 'lastLikeOk', 'lastLikeSkip', 'lastLikeFail'])
        and all(t not in idx for t in ['wish-like', 'wish-sort-like', '좋아요순', 'data-wish-like'])
        and 'wish-like' not in src)
    chk('S5b 좋아요 제거 후 최신순 정렬 유지 · row 에 likes/liked 없음',
        'function wishSorted() {\n  /* am98 — 좋아요순 정렬 제거: 항상 최신순(내림차순) */\n  return WISH.rows.slice().sort((a, b) => (b.at - a.at));\n}' in src
        and 'likes: r.likes' not in src and 'liked: r.liked' not in src)
    # ③ 안아주기
    chk('S6 ③ 안아주기 상수 — 확률 0.27(25~30%) · 길이 1.85s(1.6~2.0) · 대사 2종',
        'const TAEYANG_HUG_RATE = 0.27;' in src and 'const TAEYANG_HUG_DUR = 1.85;' in src
        and "const TAEYANG_HUG_LINES = ['따뜻해♡', '포근해!'];" in src and 'const TAEYANG_HUG_DIST = 0.68;' in src)
    chk('S6b 첫 쓰다듬기 사랑해 규칙 유지 + 2번째부터 랜덤(잠자는 중·앉음 제외)',
        "taeyang.lastLine = '사랑해';\n    taeyangSay('사랑해', 2.4, -1.5);" in src
        and "const hugStarted = (!wasSleeping && !firstPet && !state.roomPose && taeyangHugRoll()) ? taeyangHugStart() : false;" in src
        and 'return Math.random() < TAEYANG_HUG_RATE;' in src)
    chk('S6c 기존 🐾 쓰다듬기 버튼·petTaeyang 흐름 유지 · 버튼 추가 없음(ctx-taeyang 그대로 1개)',
        idx.count('id="ctx-taeyang"') == 1 and "if (ctxTaeyang) ctxTaeyang.addEventListener('click', (e) => { e.stopPropagation(); petTaeyang(); });" in src)
    chk('S6d 안아주기 포즈 가드·복원 — updateTaeyang hug 타이머/포즈 · updatePlayer 이동/포즈 · 끝나면 hugTEnd→복원',
        all(t in src for t in ['function taeyangHugEnvOf(t)', 'function taeyangHugStart()', 'function taeyangHugEnd()', 'function taeyangHugMovePlayer()', 'function taeyangHugPoseDeer(t)',
                               'if (taeyang.hugT >= 0) return;   // 🐶 am98 — 안아주기 동안은 서로 바짝 붙어 있도록', '|| taeyangHugActive()) { ix = 0; iy = 0; mag = 0; }',
                               "deer.head.position.set(0, 1.34, 0.02);", "if (hugEnv > 0) { petEnv *= (1 - hugEnv); hop +="]))
    chk('S6e 안아주기 중 기존 AI 정지(petT·chatT·photoT·hugT 가드) · 원격동기(petT) 그대로',
        'taeyang.hugT < 0) {\n    if (taeyang.task) {' in src and 'taeyangSetLock(\'pet\', (hugStarted ? TAEYANG_HUG_DUR + 0.5 : TAEYANG_PET_DUR) * 1000 + 500);' in src)
    # ⑥ 응원봉
    chk('S6f 응원봉 버튼 표시 = (콘서트장 || 전광판 구역) && !inCabin · 구역 이탈 시 안전 정리',
        'function lightstickZoneNow()' in src and "if (CONC.inHall) return { ok: true, where: 'hall' };" in src
        and 'boardDistNow() <= TV_BOARD_SOUND_NEAR' in src and 'lightstickZoneTick();' in src
        and 'else if (LIGHT.on) {\n    try { releaseHallLightstick(true); } catch (e) {}' in src
        and 'if (!lightstickZoneNow().ok) return;   // 🪄 am98 — 콘서트장·전광판 구역 밖에서는 흔들지 않는다' in src)
    chk('S6g 기존 콘서트장/오두막 정리 로직 유지 (concertLightstickFollowsHall · syncCabinLightstick)',
        'function concertLightstickFollowsHall(inHall)' in src and 'function syncCabinLightstick()' in src
        and 'if (CONC.inHall) return { ok: true, where: \'hall\' };' in src)

async def wish_tests(br, st):
    # ── A. 투명(유령)·테스트 모드: 안내 숨김 + 기본 탭 list + 좋아요 없음
    ctx, pg, info = await boot(br, st, OWNER_T, '승이(테스트)')
    chk('W0 부팅 오류 0 · 4xx 0', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0, (info['errs'][:2], info['cerrs'][:2], info['bad'][:2]))
    stt = await pg.evaluate("() => window.__WT.stealthState()")
    skip = await pg.evaluate("() => window.__WT.wish.skip()")
    chk('W1 투명 ON + 테스트 닉네임 → wishSelfSkip() true (문구 숨김 대상)', stt.get('on') is True and skip is True, (stt.get('on'), skip))
    # 모달 열기 (mock 소원 목록 GET)
    opened = await pg.evaluate("() => { const W = window.__WT; const ok = W.wish.open(); return { ok, state: W.wish.state() }; }")
    await pg.wait_for_timeout(700)
    s = await pg.evaluate("() => window.__WT.wish.state()")
    dom = await pg.evaluate("""() => { const m = document.getElementById('wish-modal');
      const tabs = Array.from(m.querySelectorAll('.wish-tab')).map(b => ({ id: b.id, tab: b.dataset.wishTab, on: b.classList.contains('on'), sel: b.getAttribute('aria-selected'), text: b.textContent.replace(/\\s+/g,' ').trim() }));
      const pw = document.getElementById('wish-pw');
      return { tabs, order: tabs.map(t => t.tab), paneListHidden: document.getElementById('wish-pane-list').hidden, paneWriteHidden: document.getElementById('wish-pane-write').hidden,
        noteHidden: document.getElementById('wish-note').hidden, noteText: document.getElementById('wish-note').textContent, noteDisplay: getComputedStyle(document.getElementById('wish-note')).display,
        pwPlaceholder: pw.placeholder, pwHint: !!document.querySelector('.wish-pwhint'), modalOn: m.classList.contains('on'),
        items: Array.from(m.querySelectorAll('.wish-item')).map(e => e.textContent.replace(/\\s+/g,' ').trim()),
        likes: m.querySelectorAll('.wish-like,[data-wish-like]').length, sortBtns: Array.from(m.querySelectorAll('.wish-sort')).map(d => Array.from(d.querySelectorAll('button')).map(b => b.id)),
        editBtns: m.querySelectorAll('[data-wish-edit]').length, delBtns: m.querySelectorAll('[data-wish-del]').length, anyLikedGlyph: /❤|🤍/.test(m.innerText) };
    }""")
    chk('W2 복주머니 모달 열림 · 첫 화면 기본 탭 = 걸린 소원(list)', opened['ok'] and s.get('open') is True and s.get('tab') == 'list' and dom['modalOn'] and dom['order'] == ['list', 'write'], (s.get('tab'), dom['order']))
    chk('W2b 탭 순서 = 걸린 소원(왼쪽)·소원 빌기(오른쪽) · 활성/aria-selected·패널 hidden 일치',
        dom['tabs'][0]['on'] is True and dom['tabs'][0]['sel'] == 'true' and dom['tabs'][1]['on'] is False and dom['tabs'][1]['sel'] == 'false'
        and dom['paneListHidden'] is False and dom['paneWriteHidden'] is True, dom['tabs'])
    chk('W3 ⑤ 목록에 좋아요(하트) 버튼·좋아요 수·좋아요순 정렬 없음 · 최신순만',
        dom['likes'] == 0 and dom['anyLikedGlyph'] is False and dom['sortBtns'] == [['wish-sort-new', 'wish-refresh']], (dom['likes'], dom['sortBtns'], dom['anyLikedGlyph']))
    chk('W3b 좋아요 데이터 GET 0건 · ny_wish_like 요청 없음', st['likeGets'] == 0 and all('ny_wish_like' not in r for r in info['reqs']), st['likeGets'])
    chk('W3c 목록에 mock 소원 2건 표시 · 내 소원만 수정/삭제 버튼(1개씩) · 항목에 좋아요 숫자 없음',
        len(dom['items']) == 2 and any('2027년에는 모두 행복하자!' in x for x in dom['items']) and any('한음이 올해도 함께해요' in x for x in dom['items'])
        and dom['editBtns'] == 1 and dom['delBtns'] == 1, (len(dom['items']), dom['editBtns'], dom['delBtns']))
    chk('W3d wishState items 에 likes/liked 없음 · lastLike* 없음',
        all(('likes' not in it and 'liked' not in it) for it in s['items']) and 'lastLikeOk' not in s and 'lastLikeFail' not in s, list(s['items'][0].keys()))
    # 내 소원(GET mock 의 내 것? 내 owner 는 OWNER_T 라서 위 목록의 어느 것도 내 것이 아님 — 목록 내 보유 행 확인용으로 로컬 소원 제출)
    # 스크린샷 ① (투명 모드 · 기본 목록 탭)
    box = await pg.evaluate("() => { const r = document.querySelector('#wish-modal .wish-card').getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; }")
    await pg.screenshot(path=SHOT + 'am98_wish_list_transparent.png', clip=box)
    # 쓰기 탭 전환(수동 클릭) → 안내 문구·비밀번호 문구 삭제 확인
    await pg.evaluate("() => document.getElementById('wish-tab-write').click()")
    await pg.wait_for_timeout(250)
    s2 = await pg.evaluate("() => window.__WT.wish.state()")
    d2 = await pg.evaluate("""() => { const m = document.getElementById('wish-modal');
      const t = Array.from(m.querySelectorAll('.wish-tab')).map(b => ({ tab: b.dataset.wishTab, on: b.classList.contains('on'), sel: b.getAttribute('aria-selected') }));
      const nt = document.getElementById('wish-note'); const pw = document.getElementById('wish-pw');
      return { tabs: t, paneListHidden: document.getElementById('wish-pane-list').hidden, paneWriteHidden: document.getElementById('wish-pane-write').hidden,
        noteHidden: nt.hidden, noteText: nt.textContent, noteDisplay: getComputedStyle(nt).display, noteBox: nt.getBoundingClientRect().height,
        pwPlaceholder: pw.placeholder, pwHint: !!document.querySelector('.wish-pwhint'), pwHintText: (m.innerText||'').includes('수정·삭제 시 사용'),
        modalText: m.innerText.replace(/\\s+/g,' ').slice(0, 400) }; }""")
    chk('W4 ① 투명모드 쓰기 탭: #wish-note 비어 있고 hidden(display none·높이 0)', s2.get('tab') == 'write' and d2['paneWriteHidden'] is False and d2['paneListHidden'] is True
        and d2['noteHidden'] is True and d2['noteText'] == '' and d2['noteDisplay'] == 'none' and d2['noteBox'] == 0
        and '이 기기에만' not in d2['modalText'] and '서버에는 저장되지' not in d2['modalText'], d2)
    chk('W5 ② 비밀번호 입력칸 placeholder "" · wish-pwhint 삭제 · "비밀번호를 걸면" 문구 없음',
        d2['pwPlaceholder'] == '' and d2['pwHint'] is False and d2['pwHintText'] is False and '비밀번호를 걸면' not in d2['modalText'], (d2['pwPlaceholder'], d2['pwHintText']))
    chk('W5b 탭 전환 수동 동작 — 활성 클래스·aria-selected·패널 hidden 일치',
        d2['tabs'][1]['on'] is True and d2['tabs'][1]['sel'] == 'true' and d2['tabs'][0]['on'] is False and d2['tabs'][0]['sel'] == 'false', d2['tabs'])
    await pg.screenshot(path=SHOT + 'am98_wish_write_transparent.png', clip=box)
    # 로컬 소원 제출(테스트 모드 → POST 없이 localStorage) → 목록 탭 자동 전환 · 좋아요 없는 카드
    sub = await pg.evaluate("""async () => { const W = window.__WT; document.getElementById('wish-text').value = 'am98 소원 테스트'; document.getElementById('wish-text').dispatchEvent(new Event('input', {bubbles:true}));
      const r = await W.wish.submit(); await new Promise(res => setTimeout(res, 150)); return { r, state: W.wish.state() }; }""")
    chk('W6 테스트모드 제출 → 로컬 저장(local:true) · POST 0 · 목록 탭 자동 복귀 · note hidden 유지',
        sub['r'].get('ok') is True and sub['r'].get('local') is True and len(st['writes']) == 0 and sub['state']['tab'] == 'list'
        and sub['state']['noteHidden'] is True and any('am98 소원 테스트' in it['text'] for it in sub['state']['items']), (sub['r'], len(st['writes'])))
    # 내 로컬 소원 수정 진입(수정 모드 → 쓰기 탭 이동 흐름) · placeholder ''
    loc_id = [it['id'] for it in sub['state']['items'] if 'am98 소원 테스트' in it['text']][0]
    ed = await pg.evaluate("""(id) => { const W = window.__WT; const r = W.wish.edit(id); const s = W.wish.state(); const pw = document.getElementById('wish-pw');
      return { r, tab: s.tab, editing: s.editing, editBanner: s.editBanner, submitLabel: s.submitLabel, pwPlaceholder: pw.placeholder,
        paneWriteHidden: document.getElementById('wish-pane-write').hidden, tabs: Array.from(document.querySelectorAll('#wish-modal .wish-tab')).map(b => b.dataset.wishTab + ':' + b.classList.contains('on')) }; }""", loc_id)
    chk('W7 수정 버튼 → 수정 모드(쓰기 탭 이동 · 배너 · 저장 라벨) 기존대로 동작 · pw placeholder "" 유지',
        ed['r'].get('ok') is True and ed['tab'] == 'write' and ed['editing'] == loc_id and ed['editBanner'] is True and ed['submitLabel'] == '💾 수정 저장'
        and ed['paneWriteHidden'] is False and ed['pwPlaceholder'] == '' and ed['tabs'] == ['list:false', 'write:true'], ed)
    await pg.evaluate("() => { window.__WT.wish.cancelEdit(); document.getElementById('wish-tab-list').click(); }")
    await pg.wait_for_timeout(150)
    s3 = await pg.evaluate("() => window.__WT.wish.state()")
    chk('W7b 수정 취소 → 취소 후 수동 탭 전환 정상(list)', s3['editBanner'] is False and s3['tab'] == 'list', (s3['tab'], s3['editBanner']))
    chk('W8 페이지 오류 0 (투명모드 페이지)', len(info['errs']) == 0 and len(info['cerrs']) == 0, (info['errs'][:2], info['cerrs'][:2]))
    await pg.evaluate("() => window.__WT.wish.close()")
    await ctx.close()

async def wish_normal_tests(pg2, info2, st2):
    # ── A2. 일반 모드(stealth OFF · 닉네임 '승이'): 일반 안내 문구 유지 · 비번 슬롯 '' · 수정/비번 흐름
    skip2 = await pg2.evaluate("() => ({ skip: window.__WT.wish.skip(), stealth: window.__WT.stealthState().on })")
    await pg2.evaluate("() => window.__WT.wish.open()")
    await pg2.wait_for_timeout(600)
    d = await pg2.evaluate("""() => { const W = window.__WT; const m = document.getElementById('wish-modal'); const nt = document.getElementById('wish-note');
      return { tab: W.wish.state().tab, noteHidden: nt.hidden, noteText: nt.textContent, noteDisplay: getComputedStyle(nt).display,
        pw: document.getElementById('wish-pw').placeholder, items: Array.from(m.querySelectorAll('.wish-item')).map(e => e.textContent.replace(/\\s+/g,' ').trim()),
        editBtns: m.querySelectorAll('[data-wish-edit]').length, likes: m.querySelectorAll('.wish-like').length }; }""")
    chk('N1 일반 모드(투명 OFF) → wishSelfSkip() false · 첫 탭은 여전히 걸린 소원(list)', skip2.get('skip') is False and skip2.get('stealth') is False and d['tab'] == 'list', skip2)
    chk('N2 일반 모드 목록: 좋아요 0 · 수정/삭제 버튼 = 내 소원 + 비번 걸린 소원(2건) · 일반 안내 문구 유지',
        d['noteText'] == '소원을 걸면 전광판 옆 금빛 거치대에 복주머니가 하나씩 걸려요 · 모두가 함께 봐요'
        and d['likes'] == 0 and d['editBtns'] == 2 and len(d['items']) == 2, (d['noteText'][:30], d['editBtns'], len(d['items'])))
    await pg2.evaluate("() => document.getElementById('wish-tab-write').click()")
    await pg2.wait_for_timeout(200)
    d2n = await pg2.evaluate("""() => { const nt = document.getElementById('wish-note'); const pw = document.getElementById('wish-pw');
      return { tab: window.__WT.wish.state().tab, noteHidden: nt.hidden, noteText: nt.textContent, noteDisplay: getComputedStyle(nt).display, pw: pw.placeholder }; }""")
    chk('N3 쓰기 탭: 일반 안내 문구 보임(hidden false) · 비밀번호 placeholder ""',
        d2n['tab'] == 'write' and d2n['noteHidden'] is False and d2n['noteDisplay'] != 'none' and d2n['noteText'] == '소원을 걸면 전광판 옆 금빛 거치대에 복주머니가 하나씩 걸려요 · 모두가 함께 봐요' and d2n['pw'] == '', d2n)
    box2 = await pg2.evaluate("() => { const r = document.querySelector('#wish-modal .wish-card').getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; }")
    await pg2.screenshot(path=SHOT + 'am98_wish_write_normal.png', clip=box2)
    # 내 소원 수정(비번 없는 내 소원) → 수정 모드, placeholder 없음 / 비번 있는 남의 소원 → 비번 확인 창
    await pg2.evaluate("() => document.getElementById('wish-tab-list').click()")
    await pg2.wait_for_timeout(150)
    flows = await pg2.evaluate("""() => { const W = window.__WT; const rows = W.wish.rows();
      const mine = rows.find(r => r.owner_id === 'omxqaam98normal01'), other = rows.find(r => r.owner_id === 'o_other_98');
      const e1 = W.wish.edit(mine.id); const s1 = { tab: W.wish.state().tab, editing: W.wish.state().editing, banner: W.wish.state().editBanner, pw: document.getElementById('wish-pw').placeholder };
      W.wish.cancelEdit(); W.wish.setTab('list');
      const e2 = W.wish.edit(other.id); const s2 = { ret: e2, auth: W.wish.authState() }; W.wish.authClose(); W.wish.setTab('list');
      return { mine: s1, other: s2 }; }""")
    chk('N4 수정 흐름: 내 소원(비번 없음) → 바로 수정 모드 · placeholder "" / 비번 걸린 소원 → 비밀번호 확인 창',
        flows['mine']['tab'] == 'write' and flows['mine']['banner'] is True and flows['mine']['pw'] == ''
        and flows['other']['ret'].get('auth') is True and flows['other']['auth'].get('open') is True and flows['other']['auth'].get('mode') == 'edit', flows)
    await pg2.evaluate("() => window.__WT.wish.close()")
    chk('N5 페이지 오류 0 (일반 모드)', len(info2['errs']) == 0 and len(info2['cerrs']) == 0, (info2['errs'][:2], info2['cerrs'][:2]))


async def hug_tests(pg, info, st):
    await pg.evaluate("() => { if (window.__enterCabinForGame && !window.__WT.state.inCabin) window.__enterCabinForGame(); }")
    await pg.wait_for_timeout(1000)
    inCab = await pg.evaluate("() => ({ inCabin: window.__WT.state.inCabin, taeyang: window.__WT.taeyangState().visible })")
    chk('H0 오두막 입장 · 태양이 표시', inCab['inCabin'] is True and inCab['taeyang'] is True, inCab)
    # 확률 분포 (내부 roll 직접) + 상수
    roll = await pg.evaluate("() => { const W = window.__WT; let n = 0; const N = 4000; for (let i = 0; i < N; i++) if (W.taeyangHugRoll()) n++; return { n, N, rate: n / N }; }")
    chk('H1 안아주기 확률 ≈ 27% (25~30% · 4000회 roll)', 0.24 <= roll['rate'] <= 0.30, roll)
    # 첫 쓰다듬기('사랑해') 고정 · 강제 확률 1 이어도 첫 쓰다듬기는 안아주기 없음 · 2번째에 발동
    pre = await pg.evaluate("""() => { const W = window.__WT;
      W.taeyangAct.set('stand', { pause: 90 });
      W.taeyangPut(2.4, 8.6, 0.1);
      W.player.pos.set(2.4, 120.04, 10.0); W.player.baseY = 120.04; W.player.yaw = Math.PI; W.player.targetYaw = Math.PI; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos);
      W.debugStep(1, 0.05);
      W.taeyangHugChance(1);
      const ok1 = W.petTaeyang(); const s1 = W.taeyangState(); const b1 = W.bubbleTexts().slice(-1);
      W.debugStep(12, 0.05);   // petCd 0.45s 해제
      const ok2 = W.petTaeyang(); const s2 = W.taeyangState(); const b2 = W.bubbleTexts().slice(-1);
      return { ok1, ok2, s1: { petCount: s1.petCount, hugActive: s1.hugActive, hugT: s1.hugT, hugCount: s1.hugCount }, b1,
        s2: { petCount: s2.petCount, hugActive: s2.hugActive, hugT: s2.hugT, hugCount: s2.hugCount, hugLine: s2.hugLine }, b2, dbg: W.taeyangHugDbg(), p: [W.player.pos.x, W.player.pos.z], yaw: W.player.yaw,
        root: [s2.x, s2.z] }; }""")
    chk('H2 첫 쓰다듬기 = "사랑해" 고정 · 강제확률 1이어도 안아주기 미발동(첫 쓰다듬기 규칙 유지)',
        pre['ok1'] is True and pre['s1']['petCount'] == 1 and pre['s1']['hugActive'] is False and pre['s1']['hugCount'] == 0 and pre['b1'] == ['사랑해'], (pre['s1'], pre['b1']))
    chk('H3 2번째 쓰다듬기(확률 1) → 안아주기 발동 · hugCount 1 · 말풍선 "따뜻해♡"/"포근해!" 중 하나',
        pre['ok2'] is True and pre['s2']['hugActive'] is True and pre['s2']['hugCount'] == 1 and pre['b2'] and pre['b2'][-1] in ['따뜻해♡', '포근해!'] and pre['s2']['hugLine'] in ['따뜻해♡', '포근해!'], (pre['s2'], pre['b2']))
    # 중간(약 0.9s) 상태 캡처 → 이어서 별도 evaluate 로 렌더(실프레임 간섭 최소)
    mid = await pg.evaluate("""() => { const W = window.__WT; W.debugStep(18, 0.05);
      const s = W.taeyangState(); const d = W.deer; const p = W.player.pos;
      return { hugT: s.hugT, env: s.hugEnv, rigRX: s.rigRX2, rigY: s.rigY, legFL: s.legFL, legFR: s.legFR, legBL: s.legBL, headRX: s.headRX, headRZ: s.headRZ, tailY: s.tailY, eyeSY: s.eyeSY, hearts: s.hearts,
        player: [+p.x.toFixed(3), +p.z.toFixed(3)], pyaw: +W.player.yaw.toFixed(3), tx: +s.x.toFixed(3), tz: +s.z.toFixed(3), dist: +Math.hypot(p.x - s.x, p.z - s.z).toFixed(3),
        deerRigX: +d.rig.rotation.x.toFixed(3), deerRigY: +d.rig.position.y.toFixed(3), armLx: +d.arms.L.rotation.x.toFixed(3), armRx: +d.arms.R.rotation.x.toFixed(3),
        armLy: +d.arms.L.rotation.y.toFixed(3), armRy: +d.arms.R.rotation.y.toFixed(3), legL: +d.legs.L.rotation.x.toFixed(3), headPos: [+d.head.position.x.toFixed(3), +d.head.position.y.toFixed(3), +d.head.position.z.toFixed(3)],
        headY: +d.head.rotation.y.toFixed(3), headZ: +d.head.rotation.z.toFixed(3), hugOn: !!d._hugOn, bubbles: W.bubbleTexts().slice(-2), hugLine: s.hugLine }; }""")
    m = mid
    dbg = pre['dbg']
    # hugYaw 기준 각도 차 (2π 래핑)
    yaw_err = min(abs(m['pyaw'] - dbg['yaw']), 2 * math.pi - abs(m['pyaw'] - dbg['yaw']))
    chk('H4 안아주기 중반(≈0.9s): 플레이어가 태양이 앞으로 바짝 다가옴(0.68m · 태양이 정면 응시 · 시작 자리→안는 자리) · 입력 정지',
        m['env'] > 0.95 and abs(m['dist'] - 0.68) < 0.06 and yaw_err < 0.06 and abs(m['player'][0] - dbg['sx']) < 0.03 and abs(m['player'][1] - dbg['sz']) < 0.03, (m['dist'], yaw_err, dbg, pre.get('root')))
    chk('H5 태양이 포즈: 뒷발로 살짝 서서 기대기(rigRX≈-0.30) · 앞발 들기(FL≈-1.1) · 기뻐 눈웃음/꼬리/하트',
        m['rigRX'] < -0.25 and m['legFL'] < -0.8 and m['legFR'] < -0.8 and m['legBL'] > 0.1 and m['eyeSY'] < 0.8 and m['hearts'] >= 4, (m['rigRX'], m['legFL'], m['legFR'], m['legBL'], m['eyeSY'], m['hearts']))
    chk('H6 플레이어 포즈: 살짝 숙여(rigX≈0.10) 양팔 앞으로 끌어안기(armX≈-1.4) · 고개 갸웃(headY/Z) · 헤드 위치 오프셋',
        m['deerRigX'] > 0.07 and m['armLx'] < -1.2 and m['armRx'] < -1.2 and abs(m['armLy'] - 0.42) < 0.08 and m['legL'] < -0.5 and m['headPos'][0] > 0.2 and m['headZ'] > 0.12, m)
    chk('H7 안아주기 말풍선 "따뜻해♡"/"포근해!" 표시 · 핑크 하트 파티클 다수',
        any(b in ['따뜻해♡', '포근해!'] for b in m['bubbles']) and m['hearts'] >= 4, (m['bubbles'], m['hearts']))
    shots = [
        ('side', {'tx': 2.4, 'ty': 120.86, 'tz': 8.95, 'yaw': 1.57, 'pitch': 0.12, 'dist': 2.7}),
        ('frontq', {'tx': 2.4, 'ty': 120.86, 'tz': 8.95, 'yaw': 2.35, 'pitch': 0.12, 'dist': 2.7}),
    ]
    shot_ok = True; shot_dbg = []
    for nm, cam in shots:
        got = False
        for attempt in range(4):
            r = await pg.evaluate("""(a) => { const W = window.__WT; const lost = W.renderer.getContext().isContextLost();
              if (lost) return { err: 'lost' };
              const c = W.camera, r = W.renderer, s = W.scene;
              c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
              const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
              c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
              c.lookAt(a.tx, a.ty, a.tz); c.updateMatrixWorld(true);
              try { r.render(s, c); } catch (e) { return { err: String(e) }; }
              return { url: r.domElement.toDataURL('image/png'), hugT: +W.taeyangState().hugT.toFixed(2) }; }""", cam)
            if r and r.get('url'):
                if save_data_url(r['url'], SHOT + f'am98_hug_{nm}.png'): got = True; shot_dbg.append((nm, r.get('hugT'))); break
            shot_dbg.append((nm, 'retry', str(r)[:80]))
            await pg.wait_for_timeout(500)
        shot_ok = shot_ok and got
    chk('H7b 안아주기 스크린샷 2종(측면·정면 대각) 저장', shot_ok, shot_dbg)
    # 끝까지 진행 → 100% 복원 확인
    end = await pg.evaluate("""() => { const W = window.__WT; let maxTail = 0; for (let i = 0; i < 10; i++) { W.debugStep(1, 0.05); const ty = W.taeyangState().tailY; if (Math.abs(ty) > Math.abs(maxTail)) maxTail = ty; } W.debugStep(34, 0.05); const s = W.taeyangState(); const d = W.deer; const p = W.player.pos; const st = W.state;
      return { maxTail, hugActive: s.hugActive, hugT: s.hugT, hugCount: s.hugCount, rigRX: s.rigRX2, rigY: s.rigY, legFL: s.legFL, legFR: s.legFR, legBL: s.legBL, headRX: s.headRX,
        player: [+p.x.toFixed(3), +p.z.toFixed(3)], pyaw: +W.player.yaw.toFixed(3), tyaw: +W.player.targetYaw.toFixed(3),
        deerRigX: +d.rig.rotation.x.toFixed(3), armLx: +d.arms.L.rotation.x.toFixed(3), armRx: +d.arms.R.rotation.x.toFixed(3), armLy: +d.arms.L.rotation.y.toFixed(3), armRy: +d.arms.R.rotation.y.toFixed(3),
        headPos: [+d.head.position.x.toFixed(3), +d.head.position.y.toFixed(3), +d.head.position.z.toFixed(3)], headY: +d.head.rotation.y.toFixed(3), hugOn: !!d._hugOn, petCd: s.petCd }; }""")
    chk('H5b 안아주기 동안 꼬리 신나게 흔들림(|tailY| 최대 > 0.35)', end.get('maxTail') and abs(end['maxTail']) > 0.35, end.get('maxTail'))
    yaw_err2 = min(abs(end['pyaw'] - dbg['syaw']), 2 * math.pi - abs(end['pyaw'] - dbg['syaw']))
    chk('H8 끝난 뒤 100% 복원: hugActive false · 플레이어 시작 자리·방향 복귀 · 사슴 팔/머리/몸·태양이 다리/몸/머리 모두 원래값',
        end['hugActive'] is False and abs(end['player'][0] - dbg['px']) < 0.01 and abs(end['player'][1] - dbg['pz']) < 0.01 and yaw_err2 < 0.02
        and end['armLy'] == 0 and end['armRy'] == 0 and end['hugOn'] is False and end['headPos'] == [0, 1.34, 0.02] and abs(end['headY']) < 0.001
        and abs(end['deerRigX']) < 0.06 and abs(end['armLx']) < 0.05 and abs(end['armRx']) < 0.05
        and abs(end['rigRX']) < 0.02 and abs(end['legFL']) < 0.02 and abs(end['legFR']) < 0.02 and abs(end['legBL']) < 0.02, end)
    # 3번째 쓰다듬기(확률 0) → 안아주기 없음 (기존 쓰다듬기 흐름 정상)
    third = await pg.evaluate("""() => { const W = window.__WT; W.taeyangAct.set('stand', { pause: 90 }); W.taeyangPut(2.4, 8.6, 0.1);
      W.player.pos.set(2.4, 120.04, 10.0); W.player.baseY = 120.04; W.player.speed = 0; W.player.moving = false; W.player.yaw = Math.PI; W.player.targetYaw = Math.PI; W.deer.root.position.copy(W.player.pos);
      W.debugStep(14, 0.05); W.taeyangHugChance(0); const ok = W.petTaeyang(); const s = W.taeyangState(); return { ok, petCount: s.petCount, hugActive: s.hugActive, hugCount: s.hugCount, bubbles: W.bubbleTexts().slice(-1) }; }""")
    chk('H9 3번째 쓰다듬기(확률 0) → 기존 쓰다듬기만(안아주기 없음 · 카운터/말풍선 정상)', third['ok'] is True and third['petCount'] == 3 and third['hugActive'] is False and third['hugCount'] == 1, third)
    chk('H10 안아주기 동안·후 페이지 오류 0', len(info['errs']) == 0 and len(info['cerrs']) == 0, (info['errs'][:2], info['cerrs'][:2]))

async def lightstick_tests(br):
    st = make_store()
    ctx, pg, info = await boot(br, st, OWNER_N, '승이')
    geo = await pg.evaluate("""() => { const W = window.__WT, w = W.world; const tb = w.tiktokBoard && w.tiktokBoard.pos, hc = w.concertHallPos, ex = w.concertExitPos;
      const seats = (w.sofaSeats || []).filter(s => s && s.pos && !s.concert).map(s => ({ x: s.pos.x, z: s.pos.z }));
      let far = null;
      for (let r = 30; r <= 80 && !far; r += 5) for (let a = 0; a < 6.28 && !far; a += 0.3) {
        const x = Math.cos(a) * r, z = -4 + Math.sin(a) * r;
        if (tb && Math.hypot(x - tb.x, z - tb.z) < 34) continue;
        if (hc && Math.hypot(x - hc.x, z - hc.z) < 38) continue;
        if (seats.some(s => Math.hypot(x - s.x, z - s.z) < 12)) continue;
        far = { x: +x.toFixed(2), z: +z.toFixed(2) };
      }
      return { tb: tb ? { x: +tb.x.toFixed(2), z: +tb.z.toFixed(2) } : null, hc: hc ? { x: +hc.x.toFixed(2), z: +hc.z.toFixed(2) } : null, seats, far, exitPos: ex ? { x: +ex.x.toFixed(2), z: +ex.z.toFixed(2) } : null, spawn: [+W.player.pos.x.toFixed(2), +W.player.pos.z.toFixed(2)] }; }""")
    print('  geo', json.dumps(geo, ensure_ascii=False)[:300], flush=True)
    async def wait_ls(js, timeout=5000, step=150):
        t0 = time.time()
        while (time.time() - t0) * 1000 < timeout:
            r = await pg.evaluate(js)
            if r: return r
            await pg.wait_for_timeout(step)
        return None
    async def tp(x, z, y=None):
        await pg.evaluate("""([x, z, y]) => { const W = window.__WT; const gy = (typeof y === 'number') ? y : (W.player.pos.y); W.player.pos.set(x, gy, z); W.player.baseY = gy; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }""", [x, z, y])
    far = geo['far']
    tb = geo['tb']
    # ① 광장 기본(먼 곳) — 숨김
    await tp(far['x'], far['z'], 0)
    await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === false && s.on === false && s.zoneNow === ''; }")
    await pg.wait_for_timeout(200)
    s1 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone(), hidden: !document.getElementById('lightstick-btn').classList.contains('show') })")
    chk('L1 ① 광장(기본·구역 밖) → 응원봉 버튼 숨김 · 응원봉 없음 · zone ""',
        s1['zone'].get('ok') is False and s1['ls']['btnShow'] is False and s1['ls']['on'] is False and s1['ls']['deerVis'] is False, s1)
    await pg.screenshot(path=SHOT + 'am98_lightstick_plaza_hidden.png')
    # 숨김 상태에서 클릭해도 아무 일 없음
    clk = await pg.evaluate("() => { document.getElementById('lightstick-btn').click(); return window.__WT.lightstickState(); }")
    chk('L1b 숨김 상태에서 버튼 클릭 → 흔들기/켜짐 없음 (가드)', clk['on'] is False and clk['shakeT'] == 0, clk)
    # ② 전광판 관람 구역(전광판 10m 앞) → 표시
    bx, bz = tb['x'], tb['z'] + 10.0
    await tp(bx, bz, 0.0)
    await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === true && s.on === true && s.zoneNow === 'board'; }")
    await pg.wait_for_timeout(200)
    s2 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone() })")
    chk('L2 ② 전광판 구역 진입(전광판 10m) → 버튼 표시 · 응원봉 ON · zone "board"',
        s2['zone'].get('ok') is True and s2['zone'].get('where') == 'board' and s2['ls']['btnShow'] is True and s2['ls']['on'] is True and s2['ls']['deerVis'] is True, s2)
    await pg.screenshot(path=SHOT + 'am98_lightstick_board_shown.png')
    sh2 = await pg.evaluate("() => { document.getElementById('lightstick-btn').click(); return window.__WT.lightstickState(); }")
    chk('L2b 전광판 구역에서 흔들기 버튼 클릭 → shakeT > 0', sh2['shakeT'] > 0, sh2)
    # ③ 전광판 구역 이탈(먼 광장) → 다시 숨김 + 안전 정리
    await tp(far['x'], far['z'], 0)
    await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === false && s.on === false && s.zoneNow === ''; }")
    await pg.wait_for_timeout(200)
    s3 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone() })")
    chk('L3 ③ 전광판 구역 이탈 → 버튼 숨김 · 응원봉 내려놓음(on false·shakeT 0·deerVis false)·zone ""',
        s3['zone'].get('ok') is False and s3['ls']['btnShow'] is False and s3['ls']['on'] is False and s3['ls']['shakeT'] == 0 and s3['ls']['deerVis'] is False, s3)
    # ④ 콘서트장 진입 → 표시 · 흔들기
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === true && s.on === true && s.zoneNow === 'hall'; }")
    await pg.wait_for_timeout(200)
    s4 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone(), inHall: window.__WT.state.inCabin ? null : window.__party.CONC.inHall })")
    chk('L4 ④ 콘서트장 진입 → zone "hall" · 버튼 표시 · 응원봉 ON',
        s4['zone'].get('ok') is True and s4['zone'].get('where') == 'hall' and s4['ls']['btnShow'] is True and s4['ls']['on'] is True and s4['ls']['deerVis'] is True, s4)
    await pg.screenshot(path=SHOT + 'am98_lightstick_hall_shown.png')
    sh4 = await pg.evaluate("() => { document.getElementById('lightstick-btn').click(); return window.__WT.lightstickState(); }")
    chk('L4b 콘서트장에서 흔들기 버튼 클릭 → shakeT > 0', sh4['shakeT'] > 0, sh4)
    # ⑤ 콘서트장 이탈 → 다시 숨김
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === false && s.on === false && s.zoneNow === ''; }")
    await pg.wait_for_timeout(200)
    s5 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone(), inHall: window.__party.CONC.inHall, pos: [+window.__WT.player.pos.x.toFixed(1), +window.__WT.player.pos.z.toFixed(1)] })")
    chk('L5 ⑤ 콘서트장 이탈 → inHall false · zone "" · 버튼 숨김 · 응원봉 내려놓음',
        s5['inHall'] is False and s5['zone'].get('ok') is False and s5['ls']['btnShow'] is False and s5['ls']['on'] is False and s5['ls']['deerVis'] is False, s5)
    # ⑥ 오두막 내부 → 숨김
    await pg.evaluate("() => { if (window.__enterCabinForGame) window.__enterCabinForGame(); }")
    await wait_ls("() => { const s = window.__WT.lightstickState(); return s.inCab === true && s.btnShow === false && s.on === false; }")
    await pg.wait_for_timeout(200)
    s6 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone(), inCab: window.__WT.state.inCabin })")
    chk('L6 ⑥ 오두막 내부 → inCab true · zone "" · 버튼 숨김 · 응원봉 없음',
        s6['inCab'] is True and s6['zone'].get('ok') is False and s6['ls']['btnShow'] is False and s6['ls']['on'] is False and s6['ls']['deerVis'] is False, s6)
    await pg.screenshot(path=SHOT + 'am98_lightstick_cabin_hidden.png')
    # ⑦ 오두막 밖(밖 광장 기본 위치) → 여전히 숨김
    await pg.evaluate("() => { if (window.__exitCabinForGame) window.__exitCabinForGame(); }")
    await wait_ls("() => { const s = window.__WT.lightstickState(); return s.inCab === false && s.btnShow === false && s.on === false && s.zoneNow === ''; }")
    await pg.wait_for_timeout(200)
    s7 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone(), inCab: window.__WT.state.inCabin, pos: [+window.__WT.player.pos.x.toFixed(1), +window.__WT.player.pos.z.toFixed(1)] })")
    chk('L7 ⑦ 오두막에서 나온 뒤(광장) → 여전히 숨김', s7['inCab'] is False and s7['zone'].get('ok') is False and s7['ls']['btnShow'] is False and s7['ls']['on'] is False, s7)
    # ⑧ 광장 전광판 소파 관람 구역(비콘서트 소파석 6.5m) → 표시 (있을 때만)
    if geo['seats']:
        st0 = geo['seats'][0]
        await tp(st0['x'] + 1.5, st0['z'] + 1.5, 0)
        await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === true && s.zoneNow === 'board'; }")
        await pg.wait_for_timeout(200)
        s8 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone() })")
        chk('L8 ⑧ 광장 전광판 소파 관람 구역 → zone "board" · 버튼 표시', s8['zone'].get('ok') is True and s8['zone'].get('where') == 'board' and s8['ls']['btnShow'] is True, s8)
        await tp(far['x'], far['z'], 0)
        await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === false && s.on === false && s.zoneNow === ''; }")
        await pg.wait_for_timeout(200)
        s9 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone() })")
        chk('L8b 소파 구역 이탈 → 다시 숨김', s9['zone'].get('ok') is False and s9['ls']['btnShow'] is False and s9['ls']['on'] is False, s9)
    nll = [w for w in st['writes'] if not (w.get('kind') in ('stay_log', 'visit') or 'stay_' in (w.get('u') or '') or 'visit_' in (w.get('u') or ''))]
    chk('L9 응원봉 구역 테스트 오류 0 · 4xx 0 · 실 DB 쓰기 0(하트비트 제외)', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0 and len(nll) == 0,
        (info['errs'][:2], info['cerrs'][:2], info['bad'][:2], nll[:3]))
    await ctx.close()

def compose_lightstick():
    names = ['am98_lightstick_plaza_hidden.png', 'am98_lightstick_board_shown.png', 'am98_lightstick_hall_shown.png', 'am98_lightstick_cabin_hidden.png']
    paths = [SHOT + n for n in names if os.path.exists(SHOT + n)]
    if len(paths) < 4: return
    ims = [Image.open(p).convert('RGB').resize((640, 400)) for p in paths]
    canvas = Image.new('RGB', (640 * 2 + 18, 400 * 2 + 18), (22, 24, 34))
    for i, im in enumerate(ims):
        canvas.paste(im, ((i % 2) * 640 + (6 if i % 2 else 12), (i // 2) * 400 + (6 if i // 2 else 12)))
    canvas.save(DL + 'am98_lightstick_zones_compare.png')
    print('composed', DL + 'am98_lightstick_zones_compare.png', flush=True)

async def main():
    static_checks()
    serve(PORT)
    async with async_playwright() as p:
        br = await launch(p)
        st_w = make_store()
        await wish_tests(br, st_w)
        st2 = make_store()
        ctx2, pg2, info2 = await boot(br, st2, OWNER_N, '승이')
        await hug_tests(pg2, info2, st2)
        await wish_normal_tests(pg2, info2, st2)
        chk('Z1 일반 페이지 총 오류 0 · 실 DB 쓰기 0(하트비트 stay_log/visit 제외)', len(info2['errs']) == 0 and len(info2['cerrs']) == 0 and len(info2['gpuNoise']) <= 2 and len(st2['wish']) == 2,
            (info2['errs'][:2], info2['cerrs'][:2], len(info2['gpuNoise']), len(st2['wish'])))
        nw = [w for w in st2['writes'] if not (w.get('kind') in ('stay_log', 'visit') or 'stay_' in (w.get('u') or '') or 'visit_' in (w.get('u') or ''))]
        chk('Z1b 일반 페이지 실 DB 쓰기 0(하트비트 제외)', len(nw) == 0, nw[:3])
        await ctx2.close()
        await lightstick_tests(br)
        await br.close()
    compose_lightstick()
    ok = sum(1 for r in RES if r['ok']); tot = len(RES)
    print(f'\n== {ok}/{tot} PASS ==', flush=True)
    json.dump(RES, open(HERE + '/qa_am98_local.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0 if ok == tot else 1

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))

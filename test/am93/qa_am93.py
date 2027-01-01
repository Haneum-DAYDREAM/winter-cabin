"""am93 검증 — 🧧 광장 전광판 오른쪽 '금빛 복주머니 거치대' · 2027 새해 소원 빌기
usage: python3 test/am93/qa_am93.py [local|live]
- Supabase REST 는 전부 mock store → 실 DB 쓰기 0건 (읽기·쓰기 모두 브라우저 안에서 가로챔)
- 로컬(local) 은 서버 자동 기동 + 정적 검사 / 라이브(live) 는 GitHub Pages 실주소 + md5 일치 확인
"""
import os, sys, json, asyncio, time, datetime, hashlib, urllib.request, base64, urllib.parse
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch, PORT, RENDER_JS
from PIL import Image

ROOT = '/workspace/work/haneum-winter-cabin-git'
DL = '/workspace/downloads/'
TMP = '/workspace/tmp_am93/'
os.makedirs(TMP, exist_ok=True)
os.makedirs(DL, exist_ok=True)
LVER = '20270101am93'
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
QA_OWNER = 'omxqaam93owneraa'
TEST_OWNER = 'omxqaam93testaa'
ADM_OWNER = 'omxqaam93adminaa'
SHOT = 'am93_live_' if MODE == 'live' else 'am93_local_'

RES = []
def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:900] if info != '' else '')), flush=True)

KST = datetime.timezone(datetime.timedelta(hours=9))

def _is_log(w):
    b = w.get('b') or ''; kind = w.get('kind') or ''; u = w.get('u') or ''; wid = str(w.get('id') or '')
    return kind in ('stay_log', 'visit') or ('stay_log' in b) or ('"kind":"visit"' in b) or ('visit_' in wid) or ('stay_' in u) or ('visit_' in u)
def wish_writes(info, kinds=('ny_wish_2027', 'ny_wish_like')):
    return [w for w in info['writes'] if w.get('kind') in kinds or any(k in (w.get('b') or '') for k in kinds)]
def nonlog_writes(info):
    return [w for w in info['writes'] if not _is_log(w)]

# ---------------- mock store (실 DB 쓰기 0) ----------------
def mk_store(small=False):
    def W(id_, nick, text, color, owner, ts, scarf):
        return {'id': id_, 'kind': 'ny_wish_2027', 'x': 0, 'z': 0, 'rot': 0, 'scarf': scarf,
                'nickname': nick, 'species': json.dumps({'v': 1, 'text': text, 'color': color}, ensure_ascii=False),
                'owner_id': owner, 'created_at': ts}
    wishes = [
        W('nyw_s1', '별똥별', '2027년에는 꼭 콘서트에 가자!', 'red', 'o_other1', '2027-01-01T02:10:00Z', 0),
        W('nyw_s2', '겨울사슴', '올해는 건강하고 행복하게!', 'gold', 'o_other2', '2027-01-01T03:00:00Z', 1),
        W('nyw_s3', '밤비즈퀄', '내 소원은 좋아요 많이 받기 ♥', 'pink', QA_OWNER, '2027-01-01T03:20:00Z', 2),
        W('nyw_s4', '눈사람', '2027도 같이 있어 줘!', 'lavender', 'o_other4', '2027-01-01T03:40:00Z', 3),
    ]
    likes = [
        {'id': 'nywl_nyw_s2_o1', 'kind': 'ny_wish_like', 'nickname': 'nyw_s2', 'owner_id': 'o_other1', 'species': '{"v":1}'},
        {'id': 'nywl_nyw_s2_o4', 'kind': 'ny_wish_like', 'nickname': 'nyw_s2', 'owner_id': 'o_other4', 'species': '{"v":1}'},
        {'id': 'nywl_nyw_s1_ome', 'kind': 'ny_wish_like', 'nickname': 'nyw_s1', 'owner_id': QA_OWNER, 'species': '{"v":1}'},
    ]
    if small:
        # 모바일 목록 스크롤용 — 소원 12개 더
        for i in range(12):
            mm = 5 + i
            wishes.append(W('nyw_x%02d' % i, '밤비%d' % (i + 1), '2027 소원 %d번 — 모두 행복하길!' % (i + 1),
                            ['red', 'gold', 'pink', 'lavender'][i % 4], 'o_otherx%d' % i,
                            '2027-01-01T04:%02d:00Z' % mm, i % 4))
        return {'wishes': wishes, 'likes': likes, 'fail_next': None}
    return {'wishes': wishes, 'likes': likes, 'fail_next': None}

def make_route(info, store):
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u:
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
            kind = (qs.get('kind') or [''])[0].replace('eq.', '')
            if mt == 'POST':
                b = {}
                try: b = json.loads(request.post_data or '{}')
                except Exception: b = {}
                info['writes'].append({'m': 'POST', 'kind': b.get('kind'), 'id': b.get('id'), 'b': (request.post_data or '')[:400]})
                if b.get('kind') == 'ny_wish_2027':
                    if store['fail_next'] == 'wish':
                        store['fail_next'] = None
                        await route.fulfill(status=500, body='{"error":"qa_fail"}', headers={'content-type': 'application/json'}); return
                    store['wishes'].insert(0, b)
                    await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
                if b.get('kind') == 'ny_wish_like':
                    if store['fail_next'] == 'like':
                        store['fail_next'] = None
                        await route.fulfill(status=500, body='{"error":"qa_fail"}', headers={'content-type': 'application/json'}); return
                    if any(l.get('id') == b.get('id') for l in store['likes']):
                        await route.fulfill(status=409, body='{"code":"23505"}', headers={'content-type': 'application/json'}); return
                    store['likes'].append(b)
                    await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
            if mt == 'DELETE':
                info['writes'].append({'m': 'DELETE', 'u': u[-200:], 'kind': kind, 'qs': qs})
                if store['fail_next'] == 'delete':
                    store['fail_next'] = None
                    await route.fulfill(status=500, body='{"error":"qa_fail"}', headers={'content-type': 'application/json'}); return
                idf = (qs.get('id') or [''])[0]
                if idf.startswith('eq.'):
                    rid = idf[3:]
                    store['wishes'] = [r for r in store['wishes'] if r.get('id') != rid]
                    store['likes'] = [r for r in store['likes'] if r.get('id') != rid]
                if kind == 'ny_wish_like' and qs.get('nickname'):
                    wid = (qs['nickname'][0] or '').replace('eq.', '')
                    store['likes'] = [r for r in store['likes'] if r.get('nickname') != wid]
                await route.fulfill(status=204, body=''); return
            if mt == 'PATCH':
                info['writes'].append({'m': 'PATCH', 'u': u[-160:]})
                await route.fulfill(status=401, body='{"error":"qa_no_patch"}', headers={'content-type': 'application/json'}); return
            # GET
            if kind == 'config':
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
            if kind == 'ny_wish_2027':
                rows = sorted(store['wishes'], key=lambda r: r.get('created_at', ''), reverse=True)
                await route.fulfill(status=200, body=json.dumps(rows, ensure_ascii=False), headers={'content-type': 'application/json'}); return
            if kind == 'ny_wish_like':
                await route.fulfill(status=200, body=json.dumps(store['likes'], ensure_ascii=False), headers={'content-type': 'application/json'}); return
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'}); return
        if '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'}); return
        await route.continue_()
    return _route

# ---------------- static checks ----------------
def static_checks():
    ij = open(ROOT + '/index.html', encoding='utf-8').read()
    mj = open(ROOT + '/main.js', encoding='utf-8').read()
    wj = open(ROOT + '/world.js', encoding='utf-8').read()
    chk('static · 캐시버스터 v=20270101am93 (index.html→main.js · main.js→world.js) · am92 버스터 잔재 0',
        f'main.js?v={LVER}' in ij and f"world.js?v={LVER}" in mj and '20270101am92' not in ij and '20270101am92' not in mj and '20270101am92' not in wj)
    chk('static · world — 금빛 복주머니 거치대: 전광판 로컬 (9.95, 1.15) · 3단 12/10/8=30칸 · 4색(red/gold/pink/lavender) · 금빛 기둥·옷칠 받침 · 고리 30',
        'const WR_LX = 9.95, WR_LZ = 1.15;' in wj and '{ y: 1.80, n: 12, span: 2.56 }' in wj and '{ y: 1.31, n: 10, span: 2.40 }' in wj
        and '{ y: 0.82, n: 8, span: 2.24 }' in wj and 'red: new THREE.MeshStandardMaterial' in wj and 'lavender: new THREE.MeshStandardMaterial' in wj
        and 'wrRingGeo = new THREE.TorusGeometry(0.03, 0.007, 6, 12)' in wj and 'WR_POST_X = 1.34' in wj
        and "world.wishRack = wrRef;" in wj and "type: 'box', x: WR_X, z: WR_Z, hw: 1.56, hd: 0.34, rot: TK_YAW" in wj)
    chk('static · world — 3D 라벨(🧧 새해 소원 빌기) · 팻말(2027 새해 소원) · 미니 초롱불 1개 · setWishes/state API · update 애니(살랑·팝·숨쉬기)',
        "c.fillText('🧧 새해 소원 빌기', W / 2, H / 2 + 4)" in wj and "c.fillText('2027', W / 2, 84)" in wj and "c.fillText('새해 소원', W / 2, 172)" in wj
        and 'mWrLantern' in wj and 'setWishes(list) {' in wj and 'state() {' in wj
        and 'p.sg.rotation.z = Math.sin(t * 1.5 + p.ph) * 0.055;' in wj and 'wr._glowMat.opacity = 0.46 + 0.16 * Math.sin(t * 2.0);' in wj)
    chk('static · main — 거치대 직접 톡(targets+isWishRack) · ctx-wish 6.2m · hideContexts · ESC(__WISH_OPEN) · ny_wish 실시간 재조회 · 시작 시 목록 GET',
        "if (world.wishRack && world.wishRack.group) targets.push(world.wishRack.group);" in mj
        and 'const isWishRack = world.wishRack && world.wishRack.group &&' in mj and 'openWishModal({ fromTap: true });' in mj
        and "const ctxWish = $('ctx-wish');" in mj and 'dist2(player.pos, world.wishRack.pos) < 6.2' in mj
        and 'ctxTiktok, ctxGift, ctxWish]' in mj and "if (window.__WISH_OPEN) { if (k === 'escape')" in mj
        and "} else if (ev === 'ny_wish') {" in mj and 'wishLoad(false); } catch (e) {} }, 700);' in mj)
    a = ij.find('<!-- 🧧 am93 — 2027 새해 소원 빌기')
    b = ij.find('\n</body>', a)
    modal = ij[a:b] if a > 0 and b > a else ''
    chk('static · index #wish-modal — 탭 2(소원 빌기/걸린 소원) · 닉네임(12) · 색 4(빨강/금빛/분홍/연보라) · textarea(70)+카운터 · 등록 · 최신순/좋아요순/새로고침 · #wish-list',
        'id="wish-modal"' in modal and 'id="wish-tab-write"' in modal and 'id="wish-tab-list"' in modal and 'id="wish-nick"' in modal
        and 'maxlength="12"' in modal and modal.count('data-wish-color=') == 4 and 'data-wish-color="red"' in modal and 'data-wish-color="gold"' in modal
        and 'data-wish-color="pink"' in modal and 'data-wish-color="lavender"' in modal
        and 'id="wish-text" maxlength="70"' in modal and 'id="wish-len"' in modal and 'id="wish-submit"' in modal
        and 'data-wish-sort="new"' in modal and 'data-wish-sort="like"' in modal and 'id="wish-refresh"' in modal and 'id="wish-list"' in modal)
    chk('static · index — ctx-wish 버튼(🧧 새해 소원 빌기) · #wish-list/#wish-form pan-y 스크롤 예외 · wish CSS',
        'id="ctx-wish"' in ij and '<span class="emo">🧧</span><span class="lbl">새해 소원 빌기</span>' in ij
        and '#wish-list, #wish-list *, #wish-form, #wish-form * { touch-action: pan-y !important;' in ij
        and '#wish-modal .wish-card' in ij and '#wish-modal.on { display:flex; }' in ij)
    chk("static · main 저장소 — kind 'ny_wish_2027'/'ny_wish_like' · likeId 'nywl_<wish>_<owner>' · 좋아요 INSERT/DELETE 만(UPDATE/PATCH 없음) · '테스트'·투명 모드 skip · 2탭 삭제(3초) · 본인/IS_ADMIN 가드",
        "const WISH_KIND = 'ny_wish_2027';" in mj and "const WISH_LIKE_KIND = 'ny_wish_like';" in mj
        and "return ('nywl_' + String(wishId) + '_' + own).slice(0, 120);" in mj
        and "n.indexOf('테스트') >= 0 || String(myNick || '').indexOf('테스트') >= 0;" in mj and 'return isStealthOn() ||' in mj
        and "WISH.deleteArm = { id: wid, until: now + 3000 };" in mj and "armed ? '정말 삭제?' : '🗑 삭제'" in mj
        and "if (!(row.mine || IS_ADMIN)) { try { toast('본인 또는 관리자만 지울 수 있어요', 1600); } catch (e) {} return { ok: false, reason: 'forbidden' }; }" in mj
        and "method: 'PATCH'" not in mj[mj.find('const WISH_KIND'):mj.find('window.__WT.wish = {')])
    chk('static · 유지 — am92(ESN 화이트보드 복원 · 태양이 말풍선 제거+몸짓 7종 · 피아노 단순화+PIANO_GAIN 0.5 · 두더지 잡기 2층/1층 · 편백 매트 피아노) · am90 셔플(18567·103편) · am83 새해 불꽃/오디오 규칙',
        "c.fillText('· 윤성모 이사 퇴사', 34, 164)" in wj and 'const wbTex = _wallTex(768, 488, (c, w, h) => {' in wj
        and 'TAEYANG_MOODS' not in mj and 'const TAEYANG_IDLE_ACTS = [' in mj and 'else if (bowK > 0) {' in mj
        and 'const PIANO_GAIN = 0.5;' in mj and 'id="ap-keys"' in ij and 'pianoRecUI' not in mj and 'pianoSaveShared' not in mj
        and "mole: { id: 'mole', tab: '🐹 두더지', name: '두더지 잡기'" in mj and "kind: 'mole', label: '두더지'" in wj and 'const mkMole = () => {' in wj
        and 'const JJIM_ENABLED = true;' in wj and 'lyingJjim' in mj
        and 'const TV_SHUFFLE_SEED = 18567;' in mj and mj.count("cat: 'yearend'") == 17
        and 'const NY_FINALE_DUR = 60.0;' in mj and 'const tol = force ? 2.0 : 6.5;' in mj and '새해 복 많이 받자요!!' in mj)

# ---------------- page factory ----------------
async def mk_page(br, base, owner, nick='밤비즈퀄', mobile=False, admin=False, store=None):
    vp = {'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}
    kw = dict(viewport=vp, timezone_id='Asia/Seoul')
    if mobile: kw.update(is_mobile=True, has_touch=True, device_scale_factor=2)
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    info = {'errs': [], 'cerrs': [], 'bad': [], 'writes': [], 'gpuNoise': []}
    pg.on('pageerror', lambda e: info['errs'].append(str(e)[:500]))
    def _on_console(m):
        if m.type != 'error': return
        t = m.text or ''
        if t.startswith('THREE.WebGLProgram: Shader Error') and 'VALIDATE_STATUS' in t:
            info['gpuNoise'].append(t[:120]); return
        info['cerrs'].append(t[:400])
    pg.on('console', _on_console)
    pg.on('response', lambda r: info['bad'].append((r.status, r.url[:150])) if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url or 'haneum-daydream.github.io' in r.url) else None)
    await pg.route('**/rest/v1/**', make_route(info, store if store is not None else mk_store()))
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    url = base + 'index.html?v=' + LVER + ('&admin=1' if admin else '')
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
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { m.classList.remove('open'); m.style.display = 'none'; } const g = document.getElementById('gift-notice'); if (g && g.classList.contains('on')) { const x = document.getElementById('gift-notice-x'); if (x) x.click(); } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(1500)
    return ctx, pg, info

async def tp(pg, x, z):
    await pg.evaluate("""([x, z]) => { const W = window.__WT; W.player.pos.set(x, 0.05, z); W.player.baseY = 0.05; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }""", [x, z])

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

def img_diff_count(a, b, thr=50):
    from PIL import ImageChops
    ia = Image.open(a).convert('RGB'); ib = Image.open(b).convert('RGB')
    d = ImageChops.difference(ia, ib).convert('L')
    h = d.histogram()
    return sum(h[thr:])

VIEW_WIDE = {'tx': -6.0, 'ty': 3.4, 'tz': 43.5, 'yaw': 3.10, 'pitch': 0.10, 'dist': 21.0, 'hideDeer': True}
VIEW_CLOSE = {'tx': -11.9, 'ty': 1.30, 'tz': 42.4, 'yaw': 3.10, 'pitch': 0.02, 'dist': 6.2, 'hideDeer': True}

RACK_CANVAS_PIX_JS = """() => {
  const W = window.__WT, wr = W.world.wishRack;
  const cv = W.renderer.domElement; const w = cv.width, h = cv.height;
  const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d');
  x.drawImage(cv, 0, 0);
  const d = x.getImageData(0, 0, w, h).data;
  // 거치대 화면 영역(중앙 부근) — 금빛 픽셀(r>g>b, r>140, g>100) 세기
  let gold = 0, red = 0, tot = 0;
  const cx0 = Math.floor(w * 0.30), cx1 = Math.floor(w * 0.80), cy0 = Math.floor(h * 0.25), cy1 = Math.floor(h * 0.80);
  for (let yy = cy0; yy < cy1; yy += 2) for (let xx = cx0; xx < cx1; xx += 2) {
    const i = (yy * w + xx) * 4; const r = d[i], g = d[i + 1], b = d[i + 2]; tot++;
    if (r > 130 && g > 95 && b < 130 && r > b + 45 && g > b + 20) gold++;
    if (r > 150 && g < 110 && b < 130 && r > g + 70) red++;
  }
  return { gold, red, tot, w, h };
}"""

# ---------------- desktop main flow (normal nickname, mock store) ----------------
async def run_main(br, base):
    store = mk_store()
    ctx, pg, info = await mk_page(br, base, QA_OWNER, nick='밤비즈퀄', store=store)
    chk('desktop · 페이지 로드 (pageerror 0 · console error 0 · 4xx/5xx 0)',
        len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0,
        {'errs': info['errs'][:2], 'cerrs': info['cerrs'][:2], 'bad': info['bad'][:2]})
    st0 = await pg.evaluate("() => window.__WT.wish.state()")
    rack0 = st0['rack'] or {}
    # 시작 시 목록 GET 이 이미 돈 뒤
    await wait_until(pg, "() => window.__WT.wish.state().rows >= 4", 6000)
    st0 = await pg.evaluate("() => window.__WT.wish.state()")
    rack0 = st0['rack'] or {}
    chk('desktop · 시작 시 서버 소원 4개를 읽어 거치대에 복주머니 4개가 걸림 (색 순서 red·gold·pink·lavender)',
        st0['rows'] == 4 and rack0.get('count') == 4 and rack0.get('visible') == 4 and rack0.get('colors') == ['red', 'gold', 'pink', 'lavender'],
        {'rows': st0['rows'], 'rack': {k: rack0.get(k) for k in ('count', 'visible', 'colors')}})
    chk('desktop · 거치대 배치 — 월드(-11.89, 0.067, 42.44) · 3단 12/10/8=30칸 · 가로 3.06m·높이 2.15m(전광판 9.6m 보다 훨씬 아담) · 라벨/팻말/초롱불 좌표',
        abs(rack0.get('pos', [9, 9, 9])[0] + 11.89) < 0.05 and abs(rack0.get('pos', [9, 9, 9])[2] - 42.44) < 0.05
        and rack0.get('max') == 30 and rack0.get('rows') == [12, 10, 8] and rack0.get('width') == 3.06 and rack0.get('height') == 2.15
        and rack0.get('label') == '🧧 새해 소원 빌기' and rack0.get('signText') == '2027 새해 소원' and len(rack0.get('slotXs') or []) == 30,
        {k: rack0.get(k) for k in ('pos', 'rows', 'max', 'width', 'height', 'label', 'signText', 'plaque', 'lantern')})
    # 주변 오브젝트와 미충돌 (충돌체 겹침 0 · 전나무와 3.5m 이상)
    ov = await pg.evaluate("""() => {
      const W = window.__WT, w = W.world, wr = w.wishRack;
      const cs = w.colliders; const mine = cs.filter(c => (c.type === 'box' && Math.abs(c.x - wr.pos.x) < 0.01 && Math.abs(c.z - wr.pos.z) < 0.01) || (c.type === 'circle' && Math.abs(c.x - wr.plaquePos.x) < 0.05 && Math.abs(c.z - wr.plaquePos.z) < 0.05));
      const others = cs.filter(c => !mine.includes(c));
      const yaw = wr.yaw, csn = Math.cos(yaw), sn = Math.sin(yaw);
      const toLocal = (x, z) => { const dx = x - wr.pos.x, dz = z - wr.pos.z; return { x: dx * csn - dz * sn, z: dx * sn + dz * csn }; };
      const hits = [];
      const hw = 1.56, hd = 0.34;
      for (const c of others) {
        if (c.type === 'circle') {
          const p = toLocal(c.x, c.z); const rr = (c.r || 0.5) + 0.35;
          if (Math.abs(p.x) < hw + rr && Math.abs(p.z) < hd + rr) hits.push({ k: 'circle', x: c.x, z: c.z, r: c.r, lx: +p.x.toFixed(2), lz: +p.z.toFixed(2) });
        } else if (c.type === 'box') {
          const p = toLocal(c.x, c.z); const rr = Math.hypot(c.hw || 0, c.hd || 0) + 0.35;
          if (Math.abs(p.x) < hw + rr && Math.abs(p.z) < hd + rr) hits.push({ k: 'box', x: +c.x.toFixed(1), z: +c.z.toFixed(1), lx: +p.x.toFixed(2), lz: +p.z.toFixed(2) });
        }
      }
      const tree = (w.firTreePts || []).map(p => (Array.isArray(p) ? { x: p[0], z: p[1] } : { x: p.x, z: p.z })).filter(p => isFinite(p.x) && Math.hypot(p.x - wr.pos.x, p.z - wr.pos.z) < 12).sort((a, b) => Math.hypot(a.x - wr.pos.x, a.z - wr.pos.z) - Math.hypot(b.x - wr.pos.x, b.z - wr.pos.z))[0];
      const dTree = tree ? Math.hypot(tree.x - wr.pos.x, tree.z - wr.pos.z) : 99;
      const tb = w.tiktokBoard; const dTv = Math.hypot(tb.pos.x - wr.pos.x, tb.pos.z - wr.pos.z);
      // right-of-TV (local +x of board)
      const dx = wr.pos.x - tb.pos.x, dz = wr.pos.z - tb.pos.z; const lx = dx * Math.cos(tb.yaw) - dz * Math.sin(tb.yaw);
      return { mine: mine.length, hits, dTree: +dTree.toFixed(2), dTv: +dTv.toFixed(2), tvLocalX: +lx.toFixed(2), nOthers: others.length };
    }""")
    chk('desktop · 주변 미충돌 — 다른 충돌체와 겹침 0 · 전나무와 3.8m+ · 전광판 중심에서 10m(오른쪽 +x 9.9m) · 전광판보다 아담',
        ov['mine'] == 2 and len(ov['hits']) == 0 and ov['dTree'] > 3.8 and 9.5 < ov['dTv'] < 11 and ov['tvLocalX'] > 8,
        ov)
    # ctx-wish: spawn(멀리)에서는 숨김 → 가까이 → 표시
    ctx_far = await pg.evaluate("() => document.getElementById('ctx-wish').classList.contains('show')")
    await tp(pg, -10.9, 40.4)
    shown = await wait_until(pg, "() => document.getElementById('ctx-wish').classList.contains('show')", 4000, 120)
    lbl = await pg.evaluate("() => (document.querySelector('#ctx-wish .lbl') || {}).textContent || ''")
    chk('desktop · [🧧 새해 소원 빌기] 상황 버튼 — 광장 기본 위치에선 숨김 · 거치대 6.2m 이내에서 표시', ctx_far is False and bool(shown) and lbl == '새해 소원 빌기', {'far': ctx_far, 'near': bool(shown), 'lbl': lbl})
    # 거치대 직접 톡 (3D 레이캐스트) — 모달 열림 (카메라를 거치대 쪽으로 돌리고 '2027 새해 소원' 팻말을 클릭)
    await pg.evaluate("() => { const W = window.__WT; W.view.yaw = Math.PI; W.view.pitch = 0.10; W.view.dist = 9.0; W.view.target.set(W.player.pos.x, W.player.pos.y + 1.15, W.player.pos.z); }")
    for _i in range(40):
        cp = await pg.evaluate("() => { const c = window.__WT.camera.position; return [c.x, c.y, c.z]; }")
        if abs(cp[0] + 10.9) < 0.8 and cp[2] < 32.5: break
        await pg.wait_for_timeout(500)
    proj = await pg.evaluate("""() => { const W = window.__WT; const P = W.world.wishRack.plaquePos.clone(); P.y += 0.93; const q = P.clone().project(W.camera); return { x: (q.x * 0.5 + 0.5) * window.innerWidth, y: (-q.y * 0.5 + 0.5) * window.innerHeight, z: q.z }; }""")
    okproj = 0 < proj['x'] < 1280 and 0 < proj['y'] < 800 and proj['z'] < 1
    if okproj:
        await pg.mouse.click(proj['x'], proj['y'])
        await pg.wait_for_timeout(600)
    st = await pg.evaluate("() => window.__WT.wish.state()")
    chk('desktop · 거치대 직접 톡(화면 투영 클릭: 2027 새해 소원 팻말) → #wish-modal 열림 · 소원 빌기 탭 · 닉네임 자동 입력(밤비즈퀄) · 목록 4개',
        okproj and st['open'] and st['modalOn'] and st['tab'] == 'write' and st['nick'] == '밤비즈퀄' and st['rows'] == 4,
        {'proj': {k: round(v, 1) for k, v in proj.items()}, 'open': st['open'], 'tab': st['tab'], 'nick': st['nick'], 'rows': st['rows']})
    if not st['open']:
        await pg.evaluate("() => window.__WT.wish.open()")
        await pg.wait_for_timeout(400)
    dom = await pg.evaluate("""() => {
      const m = document.getElementById('wish-modal');
      const tabs = [...m.querySelectorAll('.wish-tab')].map(b => b.textContent.replace(/\\s+/g, ' ').trim());
      const cols = [...m.querySelectorAll('[data-wish-color]')].map(b => b.dataset.wishColor + ':' + b.textContent.trim());
      const ta = document.getElementById('wish-text');
      const card = m.querySelector('.wish-card').getBoundingClientRect();
      const sub = document.getElementById('wish-submit').getBoundingClientRect();
      return { tabs, cols, maxlen: ta.getAttribute('maxlength'), sub: [sub.left, sub.top, sub.right, sub.bottom], card: [card.left, card.top, card.right, card.bottom], vw: innerWidth, vh: innerHeight,
        htmlLang: document.documentElement.lang };
    }""")
    chk('desktop · 모달 구성 — 탭 2(✍️ 소원 빌기 · 🧧 걸린 소원 4) · 색 4(빨강·금빛·분홍·연보라) · 소원 입력 maxlength 70 · 카드/등록 버튼 화면 안',
        len(dom['tabs']) == 2 and '소원 빌기' in dom['tabs'][0] and '걸린 소원' in dom['tabs'][1] and '4' in dom['tabs'][1]
        and dom['cols'] == ['red:빨강', 'gold:금빛', 'pink:분홍', 'lavender:연보라'] and dom['maxlen'] == '70'
        and dom['card'][0] >= 0 and dom['card'][2] <= dom['vw'] and dom['sub'][3] <= dom['card'][3] + 0.5, dom)
    # 70자 제한 + 카운터
    await pg.fill('#wish-text', '가' * 90)
    await pg.wait_for_timeout(120)
    ln = await pg.evaluate("() => ({ v: document.getElementById('wish-text').value.length, c: document.getElementById('wish-len').textContent })")
    chk('desktop · 소원 한 줄 — 90자 입력해도 70자로 잘림 · 카운터 70/70', ln['v'] == 70 and ln['c'] == '70', ln)
    # 빈 소원 등록 차단
    await pg.fill('#wish-text', '   ')
    await pg.click('#wish-submit')
    await pg.wait_for_timeout(250)
    stb = await pg.evaluate("() => window.__WT.wish.state()")
    chk('desktop · 빈 소원은 등록되지 않음 (안내 토스트 · 행 증가 0 · POST 0)',
        stb['rows'] == 4 and len(wish_writes(info)) == 0 and '한 줄 소원을 적어 주세요' in (await pg.evaluate("() => document.getElementById('toast').textContent")),
        {'rows': stb['rows'], 'writes': len(wish_writes(info)), 'toast': await pg.evaluate("() => document.getElementById('toast').textContent")})
    # 색 선택 → 연보라, 소원 작성 → 등록
    await pg.click('[data-wish-color="lavender"]')
    await pg.fill('#wish-text', '2027년엔 더 자주 웃기를!')
    await pg.wait_for_timeout(100)
    selcol = await pg.evaluate("() => ({ color: window.__WT.wish.state().color, len: document.getElementById('wish-len').textContent })")
    await pg.click('#wish-submit')
    await pg.wait_for_timeout(900)
    st = await pg.evaluate("() => window.__WT.wish.state()")
    wl = wish_writes(info, ('ny_wish_2027',))
    body = json.loads(wl[-1]['b']) if wl else {}
    sp = {}
    try: sp = json.loads(body.get('species') or '{}')
    except Exception: sp = {}
    chk('desktop · 소원 등록 — 연보라 선택 · POST kind=ny_wish_2027 · id nyw_… · scarf=3 · nickname=밤비즈퀄 · owner_id=내 기기 · species{v:1,text,color:lavender} · x/z/rot 0',
        selcol['color'] == 'lavender' and selcol['len'] == '16' and len(wl) == 1 and body.get('kind') == 'ny_wish_2027'
        and str(body.get('id', '')).startswith('nyw_') and body.get('scarf') == 3 and body.get('nickname') == '밤비즈퀄'
        and body.get('owner_id') == QA_OWNER and sp.get('text') == '2027년엔 더 자주 웃기를!' and sp.get('color') == 'lavender' and sp.get('v') == 1
        and body.get('x') == 0 and body.get('z') == 0 and body.get('rot') == 0, body)
    chk('desktop · 등록 직후 — 목록 탭으로 전환 · 맨 위 내 소원(내 소원 배지) · 개수 5 · 거치대 복주머니 5개',
        st['tab'] == 'list' and st['rows'] == 5 and st['count'] == '5' and st['items'][0]['mine'] is True
        and st['items'][0]['text'] == '2027년엔 더 자주 웃기를!' and st['items'][0]['liked'] is False
        and st['rack']['visible'] == 5 and '내 소원' in st['listText'] and '2027년엔 더 자주 웃기를!' in st['listText'],
        {'tab': st['tab'], 'rows': st['rows'], 'count': st['count'], 'rack': st['rack']['visible'], 'top': st['items'][0]})
    # 최신순 / 좋아요순
    await pg.click('[data-wish-sort="like"]')
    await pg.wait_for_timeout(150)
    dom_order = "() => ({ sort: window.__WT.wish.state().sort, ids: [...document.querySelectorAll('#wish-list .wish-item')].map((e) => e.dataset.wishRow), likes: [...document.querySelectorAll('#wish-list .wish-like')].map((b) => Number((b.textContent.match(/\\d+/) || [0])[0])) })"
    stl = await pg.evaluate(dom_order)
    await pg.click('[data-wish-sort="new"]')
    await pg.wait_for_timeout(150)
    stn = await pg.evaluate(dom_order)
    chk('desktop · 정렬 — ❤️ 좋아요순: nyw_s2(2) → nyw_s1(1) → 나머지 0 · 🆕 최신순: 방금 올린 내 소원이 맨 위',
        stl['sort'] == 'like' and stl['ids'][0] == 'nyw_s2' and stl['ids'][1] == 'nyw_s1' and stl['likes'][0] == 2 and stl['likes'][1] == 1
        and stn['sort'] == 'new' and stn['ids'][0] == st['items'][0]['id'], {'like': stl, 'new': stn['ids']})
    # 좋아요 (남의 소원 nyw_s2) — DOM 클릭 → 낙관적 반영 + POST
    info['writes'].clear()
    await pg.click('[data-wish-like="nyw_s2"]')
    await pg.wait_for_timeout(700)
    stk = await pg.evaluate("() => window.__WT.wish.state()")
    s2 = [i for i in stk['items'] if i['id'] == 'nyw_s2'][0]
    lw = wish_writes(info, ('ny_wish_like',))
    lb = json.loads(lw[-1]['b']) if lw else {}
    ls1 = await pg.evaluate("() => JSON.parse(localStorage.getItem('wc_ny_wish_liked_v1') || '[]')")
    chk('desktop · ❤️ 좋아요 — 낙관적 2→3 · POST kind=ny_wish_like · id nywl_nyw_s2_<owner> · nickname=nyw_s2 · owner_id=내 기기 · localStorage 기록',
        s2['likes'] == 3 and s2['liked'] is True and stk['lastLikeOk'] >= 1 and len(lw) == 1
        and lb.get('id') == 'nywl_nyw_s2_' + QA_OWNER and lb.get('kind') == 'ny_wish_like' and lb.get('nickname') == 'nyw_s2' and lb.get('owner_id') == QA_OWNER
        and 'nyw_s2' in ls1 and '❤️ 3' in stk['listText'], {'s2': s2, 'body': lb, 'ls': ls1})
    # 좋아요 취소 — DELETE
    info['writes'].clear()
    await pg.click('[data-wish-like="nyw_s2"]')
    await pg.wait_for_timeout(700)
    stu = await pg.evaluate("() => window.__WT.wish.state()")
    s2u = [i for i in stu['items'] if i['id'] == 'nyw_s2'][0]
    dw = [w for w in info['writes'] if w.get('m') == 'DELETE']
    ls2 = await pg.evaluate("() => JSON.parse(localStorage.getItem('wc_ny_wish_liked_v1') || '[]')")
    chk('desktop · ❤️ 좋아요 취소 — 3→2 · DELETE id=eq.nywl_nyw_s2_<owner> · localStorage에서 제거',
        s2u['likes'] == 2 and s2u['liked'] is False and len(dw) == 1 and ('nywl_nyw_s2_' + QA_OWNER) in dw[0]['u'] and 'nyw_s2' not in ls2,
        {'s2': s2u, 'del': dw, 'ls': ls2})
    # 좋아요 실패 시 롤백 (서버 500)
    store['fail_next'] = 'like'
    r = await pg.evaluate("async () => await window.__WT.wish.like('nyw_s4')")
    await pg.wait_for_timeout(400)
    stf = await pg.evaluate("() => window.__WT.wish.state()")
    s4 = [i for i in stf['items'] if i['id'] == 'nyw_s4'][0]
    ls3 = await pg.evaluate("() => JSON.parse(localStorage.getItem('wc_ny_wish_liked_v1') || '[]')")
    chk('desktop · 좋아요 실패(500) → 낙관적 반영 롤백(0·🤍) · lastLikeFail 1 · localStorage에도 안 남음',
        r.get('ok') is False and s4['likes'] == 0 and s4['liked'] is False and stf['lastLikeFail'] == 1 and 'nyw_s4' not in ls3,
        {'r': r, 's4': s4, 'fail': stf['lastLikeFail'], 'ls': ls3})
    info['cerrs'] = [c for c in info['cerrs'] if 'status of 500' not in c]
    info['bad'] = [b for b in info['bad'] if b[0] != 500]
    # 남의 소원 삭제 시도 → 금지 (버튼도 없음)
    info['writes'].clear()
    has_del_other = await pg.evaluate("() => !!document.querySelector('[data-wish-del=\"nyw_s1\"]')")
    r_forb = await pg.evaluate("async () => await window.__WT.wish.del('nyw_s1')")
    chk('desktop · 남의 소원 — 🗑 삭제 버튼 없음 · del() 금지(forbidden) · DELETE 0',
        has_del_other is False and r_forb.get('reason') == 'forbidden' and len([w for w in info['writes'] if w.get('m') == 'DELETE']) == 0, r_forb)
    # 내 소원 2탭 삭제 — 1탭: '정말 삭제?' 만 (DELETE 0) → 2탭: DELETE + 좋아요 정리
    myid = st['items'][0]['id']
    info['writes'].clear()
    await pg.click(f'[data-wish-del="{myid}"]')
    await pg.wait_for_timeout(200)
    armed = await pg.evaluate("(id) => { const b = document.querySelector('[data-wish-del=\"' + id + '\"]'); return b ? b.textContent.trim() : ''; }", myid)
    dw1 = [w for w in info['writes'] if w.get('m') == 'DELETE']
    st1 = await pg.evaluate("() => window.__WT.wish.state()")
    chk('desktop · 내 소원 삭제 1탭 — 버튼이 \"정말 삭제?\"로 바뀜(3초 무장) · 아직 DELETE 0 · 행 유지',
        armed == '정말 삭제?' and len(dw1) == 0 and st1['rows'] == 5 and st1['deleteArm'] == myid, {'btn': armed, 'del': dw1, 'rows': st1['rows']})
    await pg.click(f'[data-wish-del="{myid}"]')
    await pg.wait_for_timeout(700)
    st2 = await pg.evaluate("() => window.__WT.wish.state()")
    dw2 = [w for w in info['writes'] if w.get('m') == 'DELETE']
    chk('desktop · 내 소원 삭제 2탭 — DELETE id=eq.<wish> + 좋아요 정리(kind=ny_wish_like&nickname=eq.<id>) · 목록 4개 · 거치대 4개로 복귀',
        len(dw2) == 2 and any(('id=eq.' + myid) in w['u'] for w in dw2) and any(w.get('kind') == 'ny_wish_like' and (w.get('qs') or {}).get('nickname') == ['eq.' + myid] for w in dw2)
        and st2['rows'] == 4 and st2['rack']['visible'] == 4 and st2['lastDeleteOk'] >= 1 and not any(i['id'] == myid for i in st2['items']),
        {'del': dw2, 'rows': st2['rows'], 'rack': st2['rack']['visible']})
    # 무장 만료 (3.1초) — 다시 '🗑 삭제' 로 돌아오고 DELETE 없음
    info['writes'].clear()
    await pg.click('[data-wish-del="nyw_s3"]')
    await pg.wait_for_timeout(200)
    b1 = await pg.evaluate("() => (document.querySelector('[data-wish-del=\"nyw_s3\"]') || {}).textContent || ''")
    await pg.wait_for_timeout(3300)
    b2 = await pg.evaluate("() => (document.querySelector('[data-wish-del=\"nyw_s3\"]') || {}).textContent || ''")
    stx = await pg.evaluate("() => window.__WT.wish.state()")
    chk('desktop · 삭제 무장 3초 만료 — \"정말 삭제?\" → \"🗑 삭제\" 복귀 · DELETE 0 · 행 유지',
        '정말 삭제?' in b1 and '삭제' in b2 and b2.strip() == '🗑 삭제' and len([w for w in info['writes'] if w.get('m') == 'DELETE']) == 0 and stx['rows'] == 4, {'b1': b1, 'b2': b2})
    # 서버 실패 시 등록 롤백
    store['fail_next'] = 'wish'
    await pg.evaluate("() => window.__WT.wish.setTab('write')")
    await pg.fill('#wish-text', '실패 테스트 소원')
    await pg.click('#wish-submit')
    await pg.wait_for_timeout(900)
    stf2 = await pg.evaluate("() => window.__WT.wish.state()")
    chk('desktop · 소원 등록 서버 실패(500) → 낙관적 행 롤백(목록 4 유지 · 거치대 4 유지) · lastSubmitOk 그대로',
        stf2['rows'] == 4 and stf2['rack']['visible'] == 4 and stf2['lastSubmitOk'] == 1 and not any(i['text'] == '실패 테스트 소원' for i in stf2['items']) and stf2['submitBusy'] is False,
        {'rows': stf2['rows'], 'rack': stf2['rack']['visible'], 'ok': stf2['lastSubmitOk']})
    info['cerrs'] = [c for c in info['cerrs'] if 'status of 500' not in c]
    info['bad'] = [b for b in info['bad'] if b[0] != 500]
    # ESC 닫힘 → 다시 상황 버튼으로 열기
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(300)
    stc = await pg.evaluate("() => window.__WT.wish.state()")
    await pg.evaluate("() => document.getElementById('ctx-wish').click()")
    await pg.wait_for_timeout(500)
    sto = await pg.evaluate("() => window.__WT.wish.state()")
    chk('desktop · ESC 로 닫힘 · [🧧 새해 소원 빌기] 상황 버튼으로 다시 열림', stc['open'] is False and stc['modalOn'] is False and sto['open'] is True and sto['modalOn'] is True,
        {'afterEsc': stc['open'], 'reopen': sto['open']})
    # 거치대 렌더 — 0 / 15 / 30개 (디버그) — 같은 카메라로 캡처해 복주머니 픽셀 변화량 비교
    await pg.evaluate("() => window.__WT.wish.close()")
    await pg.wait_for_timeout(200)
    renders = {}
    shotn = {}
    for n in (0, 15, 30):
        stw = await pg.evaluate("(n) => window.__WT.wish.rack(n)", n)
        await pg.wait_for_timeout(1100)
        shotn[n] = TMP + f'rack_{MODE}_{n}.png'
        await shot_canvas(pg, shotn[n], VIEW_CLOSE)
        renders[n] = {'visible': stw['visible']}
    d15 = img_diff_count(shotn[0], shotn[15]); d30 = img_diff_count(shotn[0], shotn[30]); d30_15 = img_diff_count(shotn[15], shotn[30])
    chk('desktop · 복주머니 0개/15개/30개 렌더 — 칸 수 0/15/30 · 화면 픽셀 변화량 0→15 < 0→30 · 15→30 추가 변화 > 0 (실제 3D 복주머니가 그려짐)',
        renders[0]['visible'] == 0 and renders[15]['visible'] == 15 and renders[30]['visible'] == 30
        and 0 < d15 < d30 and d30_15 > 0, {'r': renders, 'd15': d15, 'd30': d30, 'd30_15': d30_15})
    st15 = await pg.evaluate("() => window.__WT.wish.rack(15)")
    await pg.wait_for_timeout(900)
    chk('desktop · 15개 배치 — 위줄 12개 꽉 참 + 가운데줄 3개(가운데부터) · 4색 알록달록',
        st15['visible'] == 15 and st15['colors'][:4] == ['red', 'gold', 'pink', 'lavender'] and st15['slotYs'][0] == 1.8 and st15['slotYs'][12] == 1.31, {k: st15.get(k) for k in ('visible', 'colors')})
    # 스크린샷 (live 이름 고정 3종 중 wide / close)
    shot_wide = DL + SHOT + 'wish_rack_wide.png'
    chk('desktop · 스크린샷 — 전광판 + 오른쪽 금빛 복주머니 거치대가 한 화면(와이드)', await shot_canvas(pg, shot_wide, VIEW_WIDE))
    shot_close = DL + SHOT + 'wish_rack_close.png'
    chk('desktop · 스크린샷 — 복주머니 15개가 알록달록 걸린 근접 뷰', await shot_canvas(pg, shot_close, VIEW_CLOSE))
    st_rest = await pg.evaluate("() => window.__WT.wish.rackRestore()")
    chk('desktop · 렌더 확인 뒤 거치대를 실제 목록 상태(4개)로 복원', st_rest and st_rest['visible'] == 4, st_rest and st_rest['visible'])
    chk('desktop · 오류 0 · 4xx/5xx 0 · ny_wish 외 쓰기 0 (테스트 로그 stay_log/visit 제외)',
        len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0 and len(nonlog_writes(info)) > 0 and all(w.get('kind') in ('ny_wish_2027', 'ny_wish_like') or w.get('m') == 'DELETE' for w in nonlog_writes(info)),
        {'errs': info['errs'][:2], 'cerrs': info['cerrs'][:2], 'bad': info['bad'][:2], 'w': [w.get('m') for w in nonlog_writes(info)][:8]})
    await ctx.close()

# ---------------- 테스트 닉네임: 서버 쓰기 0 · 이 기기에만 ----------------
async def run_test_nick(br, base):
    store = mk_store()
    ctx, pg, info = await mk_page(br, base, TEST_OWNER, nick='승이(테스트)', store=store)
    await wait_until(pg, "() => window.__WT.wish.state().rows >= 4", 6000)
    await tp(pg, -10.9, 40.4)
    await wait_until(pg, "() => document.getElementById('ctx-wish').classList.contains('show')", 4000, 120)
    await pg.evaluate("() => document.getElementById('ctx-wish').click()")
    await pg.wait_for_timeout(500)
    note = await pg.evaluate("() => document.getElementById('wish-note').textContent")
    await pg.fill('#wish-text', '테스트 소원 — 서버에 안 남아요')
    await pg.click('#wish-submit')
    await pg.wait_for_timeout(600)
    st = await pg.evaluate("() => window.__WT.wish.state()")
    ww = wish_writes(info)
    loc = await pg.evaluate("() => JSON.parse(localStorage.getItem('wc_ny_wish_local_v1') || '[]')")
    chk('test · 승이(테스트) — 안내 문구 \"이 기기에만\" · 등록해도 서버 POST 0건 · localStorage에만 저장 · 거치대에는 걸림 · lastSubmitSkip 1',
        '이 기기에만' in note and len(ww) == 0 and st['lastSubmitSkip'] == 1 and st['rows'] == 5 and any(r.get('text') == '테스트 소원 — 서버에 안 남아요' for r in loc)
        and st['rack']['visible'] == 5 and st['items'][0]['local'] is True and '이 기기' in st['listText'], {'note': note, 'writes': ww, 'rows': st['rows'], 'loc': len(loc)})
    # 좋아요 — 서버 쓰기 없이 기기에만
    info['writes'].clear()
    r = await pg.evaluate("async () => await window.__WT.wish.like('nyw_s2')")
    await pg.wait_for_timeout(300)
    st2 = await pg.evaluate("() => window.__WT.wish.state()")
    s2 = [i for i in st2['items'] if i['id'] == 'nyw_s2'][0]
    chk('test · ❤️ 좋아요 — 서버 POST 0건 · 이 기기에서만 2→3 반영(lastLikeSkip 1)',
        r.get('ok') is True and r.get('local') is True and len(wish_writes(info, ('ny_wish_like',))) == 0 and s2['liked'] is True and s2['likes'] == 3 and st2['lastLikeSkip'] == 1,
        {'r': r, 's2': s2, 'w': len(info['writes'])})
    # 로컬 소원 삭제 — 서버 DELETE 0건
    info['writes'].clear()
    lid = st['items'][0]['id']
    await pg.evaluate("async (id) => await window.__WT.wish.del(id)", lid)
    await pg.evaluate("async (id) => await window.__WT.wish.del(id)", lid)
    await pg.wait_for_timeout(300)
    st3 = await pg.evaluate("() => window.__WT.wish.state()")
    loc3 = await pg.evaluate("() => JSON.parse(localStorage.getItem('wc_ny_wish_local_v1') || '[]')")
    chk('test · 이 기기 소원 삭제(2탭) — 서버 DELETE 0건 · localStorage에서 제거 · 목록 4·거치대 4 복귀',
        len([w for w in info['writes'] if w.get('m') == 'DELETE']) == 0 and len(loc3) == 0 and st3['rows'] == 4 and st3['rack']['visible'] == 4, {'rows': st3['rows'], 'loc': len(loc3)})
    # 새로고침 후에도 로컬 소원 유지되는지
    await pg.evaluate("() => window.__WT.wish.setTab('write')")
    await pg.wait_for_timeout(200)
    await pg.fill('#wish-text', '새로고침 유지 테스트')
    await pg.click('#wish-submit')
    await pg.wait_for_timeout(400)
    await pg.reload(wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(1500)
    st4 = await pg.evaluate("() => window.__WT.wish.state()")
    chk('test · 새로고침 후에도 이 기기 소원이 거치대에 유지 (localStorage → 시작 시 적용) · 목록 5개',
        st4['rows'] == 5 and st4['rack']['visible'] == 5 and any(i['text'] == '새로고침 유지 테스트' for i in st4['items']), {'rows': st4['rows'], 'rack': st4['rack']['visible']})
    chk('test · 오류 0 · 4xx/5xx 0 · 서버 쓰기 0 (로그 제외)', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0 and len(nonlog_writes(info)) == 0,
        {'errs': info['errs'][:2], 'cerrs': info['cerrs'][:2], 'bad': info['bad'][:2], 'w': nonlog_writes(info)[:3]})
    await ctx.close()

# ---------------- 관리자: 남의 소원 삭제 ----------------
async def run_admin(br, base):
    store = mk_store()
    ctx, pg, info = await mk_page(br, base, ADM_OWNER, nick='관리자', admin=True, store=store)
    await wait_until(pg, "() => window.__WT.wish.state().rows >= 4", 6000)
    await pg.evaluate("() => window.__WT.wish.open({ tab: 'list' })")
    await pg.wait_for_timeout(500)
    has_del = await pg.evaluate("() => !!document.querySelector('[data-wish-del=\"nyw_s1\"]')")
    await pg.click('[data-wish-del="nyw_s1"]')
    await pg.wait_for_timeout(200)
    await pg.click('[data-wish-del="nyw_s1"]')
    await pg.wait_for_timeout(600)
    st = await pg.evaluate("() => window.__WT.wish.state()")
    dw = [w for w in info['writes'] if w.get('m') == 'DELETE' and 'id=eq.nyw_s1' in w.get('u', '')]
    chk('admin · ?admin=1 — 남의 소원에도 🗑 삭제 버튼 · 2탭 삭제 → DELETE id=eq.nyw_s1 · 목록 3개로',
        has_del is True and len(dw) == 1 and st['rows'] == 3 and not any(i['id'] == 'nyw_s1' for i in st['items']), {'has_del': has_del, 'del': len(dw), 'rows': st['rows']})
    await ctx.close()

# ---------------- 모바일 390×844 ----------------
async def run_mobile(br, base):
    store = mk_store(small=True)
    ctx, pg, info = await mk_page(br, base, QA_OWNER, nick='밤비즈퀄', mobile=True, store=store)
    await wait_until(pg, "() => window.__WT.wish.state().rows >= 16", 7000)
    await tp(pg, -10.9, 40.4)
    await wait_until(pg, "() => document.getElementById('ctx-wish').classList.contains('show')", 5000, 120)
    await pg.evaluate("() => document.getElementById('ctx-wish').click()")
    await pg.wait_for_timeout(700)
    ovl1 = await pg.evaluate("""() => {
      const m = document.getElementById('wish-modal');
      const card = m.querySelector('.wish-card').getBoundingClientRect();
      const ids = ['concert-btn','firework-btn','ny-btn','popcorn-btn','cake-eat-btn','concert-song-btn','concert-tv-btn'];
      const hits = [];
      for (const id of ids) { const e = document.getElementById(id); if (!e) continue; const cs = getComputedStyle(e); if (cs.display === 'none' || e.offsetParent === null) continue; const b = e.getBoundingClientRect(); if (b.right > card.left && b.left < card.right && b.bottom > card.top && b.top < card.bottom) hits.push(id); }
      const pts = [];
      for (const sel of ['.wish-tab', '#wish-sort-new', '#wish-sort-like', '#wish-submit', '#wish-text', '#wish-close']) { const e = m.querySelector(sel); if (!e) continue; const b = e.getBoundingClientRect(); const el = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); pts.push({ sel, inside: !!(el && el.closest('#wish-modal')), top: el ? (el.id || el.className || el.tagName) : null }); }
      return { hits, pts, z: getComputedStyle(m).zIndex, parent: m.parentElement ? m.parentElement.tagName : null };
    }""")
    chk('mobile 390 · 모달이 HUD 위에 뜸 — 상단 버튼(콘서트장·폭죽·새해 글자 불꽃 등)과 카드 겹침 0 · 탭/정렬/입력/등록/닫기 중심점이 모두 모달 요소',
        len(ovl1['hits']) == 0 and all(p['inside'] for p in ovl1['pts']) and ovl1['parent'] == 'BODY',
        ovl1)
    lay = await pg.evaluate("""() => {
      const m = document.getElementById('wish-modal'), card = m.querySelector('.wish-card'), form = document.getElementById('wish-form');
      const r = card.getBoundingClientRect();
      const q = (sel) => { const e = m.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom, b.width, b.height]; };
      const tabs = [...m.querySelectorAll('.wish-tab')].map(b => { const q = b.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; });
      const cols = [...m.querySelectorAll('[data-wish-color]')].map(b => { const q = b.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; });
      return { vw: innerWidth, vh: innerHeight, card: [r.left, r.top, r.right, r.bottom], cardScrollW: card.scrollWidth, cardClientW: card.clientWidth,
        formScrollW: form.scrollWidth, formClientW: form.clientWidth, formScrollH: form.scrollHeight, formClientH: form.clientHeight,
        tabs, cols, nick: q('#wish-nick'), ta: q('#wish-text'), sub: q('#wish-submit'), note: q('#wish-note'), close: q('#wish-close') };
    }""")
    inb = lambda b: b is not None and b[0] >= 0 and b[2] <= lay['vw'] + 0.5 and b[1] >= 0 and b[3] <= lay['vh'] + 0.5
    noov = all(lay['tabs'][i][2] <= lay['tabs'][i + 1][0] + 0.5 for i in range(len(lay['tabs']) - 1)) and all(lay['cols'][i][2] <= lay['cols'][i + 1][0] + 0.5 for i in range(len(lay['cols']) - 1))
    chk('mobile 390 · 소원 빌기 탭 — 카드 화면 안 · 가로 넘침 0 · 탭 2·색 4 나란히(겹침 0) · 닉네임·입력·등록·닫기 모두 화면 안',
        inb(lay['card']) and lay['cardScrollW'] <= lay['cardClientW'] + 1 and lay['formScrollW'] <= lay['formClientW'] + 1 and noov
        and inb(lay['nick']) and inb(lay['ta']) and inb(lay['sub']) and inb(lay['close']) and lay['sub'][3] <= lay['card'][3] + 0.5,
        {k: lay[k] for k in ('vw', 'vh', 'card', 'cardScrollW', 'cardClientW', 'tabs', 'sub', 'close')})
    await pg.fill('#wish-text', '모바일에서도 소원 빌기 성공!')
    await pg.tap('[data-wish-color="pink"]')
    await pg.wait_for_timeout(150)
    await pg.tap('#wish-submit')
    await pg.wait_for_timeout(800)
    st = await pg.evaluate("() => window.__WT.wish.state()")
    wl = wish_writes(info, ('ny_wish_2027',))
    body = json.loads(wl[-1]['b']) if wl else {}
    chk('mobile 390 · 색(분홍) 탭 + 소원 입력 + 등록 탭 → POST(ny_wish_2027 · scarf=2 · pink) · 목록 탭 전환 · 17개',
        st['tab'] == 'list' and st['rows'] == 17 and len(wl) == 1 and body.get('scarf') == 2 and 'pink' in (body.get('species') or '')
        and st['items'][0]['text'] == '모바일에서도 소원 빌기 성공!' and st['rack']['visible'] == 17, {'rows': st['rows'], 'rack': st['rack']['visible'], 'body': body})
    ll = await pg.evaluate("""() => {
      const m = document.getElementById('wish-modal'), card = m.querySelector('.wish-card').getBoundingClientRect();
      const list = document.getElementById('wish-list');
      const items = [...list.querySelectorAll('.wish-item')].map(e => { const b = e.getBoundingClientRect(); return [b.left, b.right]; });
      const btns = [...list.querySelectorAll('button')].map(e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; });
      const lb = list.getBoundingClientRect();
      const vis = btns.filter(b => b[1] >= lb.top - 1 && b[1] <= lb.bottom);
      return { card: [card.left, card.top, card.right, card.bottom], list: [lb.left, lb.top, lb.right, lb.bottom],
        scrollH: list.scrollHeight, clientH: list.clientHeight, scrollTop: list.scrollTop, items, btns, vis: vis.length, visBtns: vis,
        ta: getComputedStyle(list).touchAction, n: items.length };
    }""")
    okitems = all(x[0] >= ll['card'][0] - 0.5 and x[1] <= ll['card'][2] + 0.5 for x in ll['items'])
    okbtns = ll['vis'] >= 2 and all(b[0] >= ll['card'][0] - 0.5 and b[2] <= ll['card'][2] + 0.5 and b[1] >= ll['list'][1] - 1 and b[1] <= ll['list'][3] for b in ll['visBtns'][:8])
    chk('mobile 390 · 소원 목록 — 카드 17개 화면 폭 안 · 좋아요/삭제 버튼 안쪽 · 목록 스크롤 가능(scrollHeight > clientHeight · pan-y)',
        ll['n'] == 17 and okitems and okbtns and ll['scrollH'] > ll['clientH'] and 'pan-y' in ll['ta'], {'n': ll['n'], 'scrollH': ll['scrollH'], 'clientH': ll['clientH'], 'ta': ll['ta'], 'okitems': okitems, 'okbtns': okbtns, 'vis': ll['vis']})
    await pg.evaluate("() => { const l = document.getElementById('wish-list'); l.scrollTop = 260; }")
    await pg.wait_for_timeout(200)
    sct = await pg.evaluate("() => document.getElementById('wish-list').scrollTop")
    chk('mobile 390 · 소원 목록 스크롤 동작 (scrollTop 260)', sct >= 200, sct)
    # 모바일에서 좋아요 탭
    await pg.evaluate("() => { document.getElementById('wish-list').scrollTop = 0; }")
    await pg.wait_for_timeout(150)
    await pg.tap('[data-wish-like="nyw_s2"]')
    await pg.wait_for_timeout(600)
    st2 = await pg.evaluate("() => window.__WT.wish.state()")
    s2 = [i for i in st2['items'] if i['id'] == 'nyw_s2'][0]
    chk('mobile 390 · ❤️ 좋아요 탭 → 2→3 · POST ny_wish_like', s2['liked'] is True and s2['likes'] == 3 and len(wish_writes(info, ('ny_wish_like',))) == 1, s2)
    shot_m = DL + SHOT + 'wish_modal_mobile.png'
    await pg.screenshot(path=shot_m, timeout=60000); print('shot', shot_m, flush=True)
    chk('mobile 390 · 스크린샷 저장 (' + os.path.basename(shot_m) + ')', os.path.exists(shot_m) and os.path.getsize(shot_m) > 20000, os.path.getsize(shot_m) if os.path.exists(shot_m) else 0)
    chk('mobile 390 · 오류 0 · 4xx/5xx 0', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0, {'errs': info['errs'][:2], 'cerrs': info['cerrs'][:2], 'bad': info['bad'][:2]})
    await ctx.close()

async def main():
    STAGE = sys.argv[2] if len(sys.argv) > 2 else 'all'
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
        t0 = time.time()
        if STAGE in ('all', 'main'): await run_main(br, base)
        if STAGE in ('all', 'nick'): await run_test_nick(br, base)
        if STAGE in ('all', 'admin'): await run_admin(br, base)
        if STAGE in ('all', 'mobile'): await run_mobile(br, base)
        print('stage %s elapsed %.1fs' % (STAGE, time.time() - t0), flush=True)
        await br.close()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'\n==== {MODE.upper()} RESULT: {npass}/{len(RES)} PASS ====', flush=True)
    out = os.path.join(ROOT, 'test', 'am93', f'qa_am93_{MODE}' + ('' if STAGE == 'all' else '_' + STAGE) + '.json')
    json.dump([{'name': n, 'ok': ok, 'info': str(i)[:2000]} for n, ok, i in RES], open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('saved', out, flush=True)
    if npass != len(RES):
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())

"""am99 (#10·#11) 검증 — NPC 한음 회색털 · 산타복/산타모자 제거 → 은은한 파스텔 한복 (연보라·연핑크·연하늘)
 · 모든 /rest/v1/** 는 인메모리 mock (실 DB 쓰기 0건)
usage: python3 test/am99/qa_am99_hanbok.py
"""
import os, sys, json, asyncio, base64
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
from PIL import Image

SHOT = HERE + '/shots/'
os.makedirs(SHOT, exist_ok=True)
DL = '/workspace/downloads/'
PORT = 8599
LVER = '20270102am99'
OWNER = 'omxqaam99normal01'   # 일반(비투명) owner — 시각 확인용
RES = []

def chk(name, ok, info=''):
    RES.append({'name': name, 'ok': bool(ok), 'info': str(info)[:1500]})
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:420] if info != '' else ''), flush=True)

def save_data_url(url, path):
    if not url or not url.startswith('data:image'):
        print('SHOT ERR', path, str(url)[:120], flush=True); return False
    raw = path + '.raw'
    open(raw, 'wb').write(base64.b64decode(url.split(',', 1)[1]))
    im = Image.open(raw).convert('RGB')
    im.save(path)
    try: os.remove(raw)
    except Exception: pass
    print('shot', path, im.size, flush=True)
    return True

RENDER_JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  if (a.fov) { c.fov = a.fov; } c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz); c.updateMatrixWorld(true);
  try { r.render(s, c); } catch (e) { return 'ERR ' + String(e); }
  const url = r.domElement.toDataURL('image/png');
  return url; }"""

def make_store():
    return {'writes': [], 'reqs': []}

def make_route(st):
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u:
            await route.continue_(); return
        if mt in ('POST', 'PATCH', 'DELETE'):
            body = {}
            try: body = json.loads(request.post_data or '{}')
            except Exception: pass
            st['writes'].append({'m': mt, 'u': u[-80:], 'kind': (body or {}).get('kind') if isinstance(body, dict) else None})
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    return _route

async def boot(br, st, owner=OWNER, nick='승이(테스트)', viewport=None):
    ctx = await br.new_context(viewport=viewport or {'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
    pg = await ctx.new_page()
    info = {'errs': [], 'cerrs': [], 'bad': [], 'reqs': []}
    pg.on('pageerror', lambda e: info['errs'].append(str(e)[:400]))
    def _c(m):
        if m.type != 'error': return
        t = m.text or ''
        if t.startswith('THREE.WebGLProgram: Shader Error') and 'VALIDATE_STATUS' in t: return
        info['cerrs'].append(t[:300])
    pg.on('console', _c)
    pg.on('response', lambda r: info['bad'].append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('request', lambda r: info['reqs'].append(r.url[:160]) if '/rest/v1/' in r.url else None)
    await pg.route('**/rest/v1/**', make_route(st))
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    await pg.add_init_script("localStorage.setItem('wt_nick', %s);localStorage.setItem('wt_joined','1');" % json.dumps(nick))
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={LVER}', wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2600)
    try:
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-start'):
            await pg.fill('#intro-nick', nick); await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception as e:
        print(' intro err', e, flush=True)
    await pg.wait_for_timeout(1600)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(90):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(1200)
    return ctx, pg, info

def static_checks():
    idx = open(ROOT + '/index.html', encoding='utf-8').read()
    src = open(ROOT + '/main.js', encoding='utf-8').read()
    ch = open(ROOT + '/characters.js', encoding='utf-8').read()
    chk('S1 버전 버스터 am99 (index→main · main→world · am98 잔재 없음)',
        './main.js?v=20270102am99' in idx and "from './world.js?v=20270102am99'" in src and '20270102am98' not in idx and '20270102am98' not in src)
    chk('S2 #10 NPC 한음 회색털(3) · 산타모자 제거(hat 0)',
        "const NPC_STYLE = { species: 'deer', fur: 3, scarf: 0, hat: 0 };" in src and 'santaKnitTex' in src)
    chk('S2b NPC 산타 분장(빨간코·솜수염·산타니트) 미착용 · npc.beard/noseMat null',
        'npcMiniBeard' not in src.split('function buildNpc()')[1].split('/* ============================================ 인사')[0]
        and 'redNose' not in src.split('function buildNpc()')[1].split('/* ============================================ 인사')[0]
        and 'npc.noseMat = null;' in src and 'npc.beard = null;' in src)
    chk('S3 #11 산타 기본 착용 OFF · 한복 기본 ON',
        'const ALL_SANTA_DEFAULT = false;' in src and 'const ALL_HANBOK_DEFAULT = true;' in src and 'const NPC_HANBOK_IDX = 2;' in src)
    chk('S3b applyAllSanta 호출 0 (정의 제외) · applyAllHanbok 호출 5곳 이상',
        src.count('applyAllHanbok(') >= 5 and 'try { applyAllSanta(' not in src)
    chk('S4 한복 팔레트 8종 · 연보라/연핑크/연하늘 메인',
        'export const HANBOK_PALETTES = [' in ch and all(t in ch for t in ["name: '연보라'", "name: '연핑크'", "name: '연하늘'", "name: '옥색'", "name: '크림'", "name: '연살구'", "name: '연노랑'", "name: '백색회청'"]))
    chk('S5 결정론 배정 hanbokIndexOf(FNV-1a) · randomStyle 산타모자 제외',
        'export function hanbokIndexOf(seed)' in ch and 'Math.imul(h, 16777619)' in ch and 'filter((i) => i !== 1)' in ch)
    chk('S6 buildPet 호출지 applyAllHanbok 로 교체 · syncSantaCapeFor 한복 가시성 동기',
        'if (pet._hanbok) {\n    const hv = ALL_HANBOK_DEFAULT && !petIsSkating(pet);' in src)

async def main():
    static_checks()
    serve(PORT)
    st = make_store()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, info = await boot(br, st)
        chk('H0 부팅 오류 0 · 4xx 0', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0,
            (info['errs'][:2], info['cerrs'][:2], info['bad'][:2]))
        state = await pg.evaluate("() => window.__WT.hanbok.state()")
        print(' state me  ', json.dumps(state[0], ensure_ascii=False), flush=True)
        print(' state npc ', json.dumps(state[1], ensure_ascii=False), flush=True)
        me, npc = state[0], state[1]
        chk('H1 #10 NPC 한음 fur=3(회색) · hat=0(none) · hairstyle 산타모자 없음',
            npc['fur'] == 3 and npc['hat'] == 0 and npc['hatType'] == 'none' and npc['santaHat'] is False and npc['bodyMapIsSanta'] is False, npc)
        chk('H2 #11 NPC 산타 분장 흔적 0 — 산타 니트·망토·솜수염 없음',
            npc['bodyMapIsSanta'] is False and npc['santaCape'] is False and npc['beard'] is False and npc['scarfVisible'] is False, npc)
        chk('H3 #11 NPC 한음 한복 = 연하늘 고정(pi 2) · 저고리·치마·소매 2개 착용',
            npc['hasHanbok'] and npc['visible'] and npc['pi'] == 2 and npc['palette'] == '연하늘' and npc['sleeves'] == 2 and npc['sleevesVisible'] == 2 and npc['hanbokParts'] >= 8, npc)
        chk('H4 내 캐릭터 한복 자동 착용 · owner_id 해시 = 팔레트 결정론',
            me['hasHanbok'] and me['visible'] and me['palette'] == (await pg.evaluate("() => window.__WT.hanbok.palettes[window.__WT.hanbok.indexOf(%s)].name" % json.dumps(OWNER)))
            and me['sleeves'] == 2 and me['scarfVisible'] is False and me['santaHat'] is False and me['santaCape'] is False, me)
        # 팔레트 배정 분산(8명 owner_id) — 결정론 + 다양한 색
        dist = await pg.evaluate("""() => { const W = window.__WT.hanbok; const seeds = ['oA','oB','oC','oD','oE','oF','oG','oH','oI','oJ','oK','oL'];
          const a = seeds.map((s) => W.indexOf(s)); const b = seeds.map((s) => W.indexOf(s)); return { idx: a, same: JSON.stringify(a) === JSON.stringify(b), names: a.map((i) => W.palettes[i].name), uniq: new Set(a).size }; }""")
        chk('H5 owner_id 해시 배정 — 결정론(두 번 동일) · 여러 팔레트로 고루 분산', dist['same'] and dist['uniq'] >= 4, dist)
        # 스크린샷 ① NPC 한음 회색털+연하늘 한복 클로즈업 — __WT.npc.root 에서 위치·방향을 직접 읽는다
        npos_sel = await pg.evaluate("() => { const n = window.__WT.npc; const p = n.root.position, r = n.root.rotation; return { x: p.x, y: p.y, z: p.z, ry: r.y }; }")
        ppos = await pg.evaluate("() => { const W = window.__WT; return { x: W.player.pos.x, y: W.player.pos.y, z: W.player.pos.z, yaw: W.player.yaw }; }")
        print(' npc sel', npos_sel, 'me', ppos, flush=True)
        if npos_sel:
            url = await pg.evaluate(RENDER_JS, {'tx': npos_sel['x'], 'ty': npos_sel['y'] + 0.95, 'tz': npos_sel['z'], 'yaw': npos_sel['ry'] + 0.22, 'pitch': 0.10, 'dist': 2.9, 'fov': 38})
            ok1 = save_data_url(url, SHOT + 'am99_npc_haneum_hanbok.png')
            chk('P1 스크린샷 — NPC 한음(회색털 + 연하늘 한복) 클로즈업', ok1)
        url2 = await pg.evaluate(RENDER_JS, {'tx': ppos['x'], 'ty': ppos['y'] + 0.95, 'tz': ppos['z'], 'yaw': ppos['yaw'] + 0.3, 'pitch': 0.10, 'dist': 2.9, 'fov': 38})
        chk('P2 스크린샷 — 내 캐릭터 한복 클로즈업', save_data_url(url2, SHOT + 'am99_me_hanbok.png'))
        # 라인업: 은은한 파스텔 한복 8색 + 내 캐릭터 + NPC 한음(회색털·연하늘) — 광장 빈 자리에 세워 촬영
        lineup = await pg.evaluate("""() => {
          const W = window.__WT; const api = W.coverApi(); const sc = api.scene; const gh = api.groundHeight;
          const baseZ = 7.6, baseX = -2.9, gap = 1.12;
          const specs = [
            { species: 'cat', fur: 2, scarf: 3, hat: 4, pi: 1 },      // 연핑크
            { species: 'deer', fur: 0, scarf: 0, hat: 0, pi: 0 },     // 연보라
            { species: 'dog', fur: 1, scarf: 2, hat: 2, pi: 3 },      // 옥색
            { species: 'mouse', fur: 3, scarf: 4, hat: 0, pi: 4 },    // 크림
            { species: 'pig', fur: 0, scarf: 3, hat: 0, pi: 5 },      // 연살구
            { species: 'deer', fur: 2, scarf: 1, hat: 3, pi: 6 },     // 연노랑
            { species: 'cat', fur: 1, scarf: 5, hat: 4, pi: 7 },      // 백색회청
          ];
          // 내 캐릭터를 라인업 맨 왼쪽에 세운다 (연보라 — owner 해시 결과)
          const px = baseX, pz = baseZ;
          W.player.pos.set(px, gh(px, pz), pz); W.player.baseY = gh(px, pz);
          W.player.yaw = W.player.targetYaw = 0; W.player.speed = 0; W.player.moving = false;
          W.deer.root.position.copy(W.player.pos); W.deer.root.rotation.set(0, 0, 0);
          window.__qaPets = [];
          specs.forEach((s, i) => {
            const p = api.buildPet({ species: s.species, fur: s.fur, scarf: s.scarf, hat: s.hat });
            const x = baseX + (i + 1) * gap, z = baseZ;
            p.root.position.set(x, gh(x, z) + 0.01, z);
            p.root.rotation.y = 0;
            p.root.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
            sc.add(p.root); W.hanbok.apply(p, true, s.pi);
            window.__qaPets.push(p);
          });
          return { px, pz, cx: baseX + 4.5 * gap }; }""")
        await pg.wait_for_timeout(300)
        # NPC 한음을 라인업 오른쪽 끝으로 잠깐 옮겨 함께 렌더(렌더 직후 원복)
        url3 = await pg.evaluate("""(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, sc = W.scene;
          const np = W.npc; const gh = W.coverApi().groundHeight;
          const keep = { x: np.root.position.x, y: np.root.position.y, z: np.root.position.z, ry: np.root.rotation.y };
          const nx = a.baseX + 8 * a.gap, nz = a.baseZ - 0.15;
          np.root.position.set(nx, gh(nx, nz) + 0.01, nz); np.root.rotation.y = 0.0;
          const ty = 1.0, tz = a.baseZ;
          c.fov = 40; c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
          c.position.set(a.cx, ty + 1.1, tz + 10.4); c.lookAt(a.cx, ty, tz); c.updateMatrixWorld(true);
          r.render(sc, c);
          const url = r.domElement.toDataURL('image/png');
          np.root.position.set(keep.x, keep.y, keep.z); np.root.rotation.y = keep.ry;
          return url; }""", {'baseX': -2.9, 'baseZ': 7.6, 'gap': 1.12, 'cx': -2.9 + 4.5 * 1.12})
        chk('P3 스크린샷 — 은은한 파스텔 한복 8벌 + 회색털 NPC 한음 라인업', save_data_url(url3, SHOT + 'am99_hanbok_lineup.png'))
        url4 = await pg.evaluate(RENDER_JS, {'tx': -2.9 + 4.5 * 1.12, 'ty': 1.0, 'tz': 7.6, 'yaw': 0.0, 'pitch': 0.10, 'dist': 7.4, 'fov': 38})
        chk('P4 스크린샷 — 한복 라인업 가까이', save_data_url(url4, SHOT + 'am99_hanbok_lineup_close.png'))
        chk('H6 라인업 후에도 오류 0', len(info['errs']) == 0 and len(info['cerrs']) == 0, (info['errs'][:2], info['cerrs'][:2]))
        nw = [w for w in st['writes'] if not (w.get('kind') in ('stay_log', 'visit') or 'stay_' in (w.get('u') or '') or 'visit_' in (w.get('u') or ''))]
        chk('H7 실 DB 쓰기 0 (하트비트 제외)', len(nw) == 0, nw[:3])
        await ctx.close()
        await br.close()
    ok = sum(1 for r in RES if r['ok']); tot = len(RES)
    print(f'\n== {ok}/{tot} PASS ==', flush=True)
    json.dump(RES, open(HERE + '/qa_am99_hanbok.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0 if ok == tot else 1

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))

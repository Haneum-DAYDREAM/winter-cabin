"""am98 라이브 스모크 — 실제 GitHub Pages (?v=20270102am98) 를 mock REST 로만 검증 (실 DB 쓰기 0)
 · md5: 라이브 index.html / main.js / world.js == 로컬 파일
 · 복주머니 기본 탭(list)·탭 순서·좋아요 삭제·placeholder '' · 태양이 안아주기 · 응원봉 구역(콘서트장/전광판/오두막)
usage: python3 test/am98/qa_am98_live.py
"""
import os, sys, json, asyncio, time, base64, hashlib, math, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG
from playwright.async_api import async_playwright
from PIL import Image

LVER = '20270102am98'
BASE = 'https://haneum-daydream.github.io/winter-cabin/'
OWNER = 'omxqaam98live01'
SHOT = HERE + '/shots/'
DL = '/workspace/downloads/'
os.makedirs(SHOT, exist_ok=True)
RES = []

def chk(name, ok, info=''):
    RES.append({'name': name, 'ok': bool(ok), 'info': str(info)[:1500]})
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:400] if info != '' else ''), flush=True)

def fetch_bytes(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'Pragma': 'no-cache', 'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def md5(b): return hashlib.md5(b).hexdigest()

def wish_rows():
    return [
        {'id': 'nyw_live_mine_1', 'kind': 'ny_wish_2027', 'nickname': '승이', 'owner_id': OWNER, 'scarf': 0,
         'species': json.dumps({'v': 1, 'text': '라이브 소원 테스트', 'color': 'red'}, ensure_ascii=False), 'created_at': '2027-01-01T10:00:00Z'},
        {'id': 'nyw_live_other_2', 'kind': 'ny_wish_2027', 'nickname': '한음이바라기', 'owner_id': 'o_live_other', 'scarf': 2,
         'species': json.dumps({'v': 1, 'text': '한음이 올해도 함께해요', 'color': 'pink'}, ensure_ascii=False), 'created_at': '2027-01-01T11:00:00Z'},
    ]

RENDER_PLAIN_JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  if (r.getContext().isContextLost()) return 'ERR lost';
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz); c.updateMatrixWorld(true);
  try { r.render(s, c); } catch (e) { return 'ERR ' + String(e); }
  return r.domElement.toDataURL('image/png'); }"""

def save_shot(url, path):
    if not url or not url.startswith('data:image'):
        print('SHOT ERR', path, str(url)[:120], flush=True); return False
    open(path + '.raw', 'wb').write(base64.b64decode(url.split(',', 1)[1]))
    im = Image.open(path + '.raw').convert('RGB'); px = list(im.resize((8, 8)).getdata()); mm = sum(sum(q) for q in px) / (len(px) * 3)
    im.save(path); os.remove(path + '.raw')
    print('shot', path, 'mean', round(mm, 1), flush=True)
    return mm > 8

async def main():
    # 0. md5 라이브 == 로컬
    try:
        li = fetch_bytes(BASE + 'index.html?t=' + str(int(time.time())))
        lm = fetch_bytes(BASE + 'main.js?v=' + LVER + '&t=' + str(int(time.time())))
        lw = fetch_bytes(BASE + 'world.js?v=' + LVER + '&t=' + str(int(time.time())))
        local_i = open(ROOT + '/index.html', 'rb').read(); local_m = open(ROOT + '/main.js', 'rb').read(); local_w = open(ROOT + '/world.js', 'rb').read()
        chk('L0 라이브 md5 == 로컬 (index.html · main.js · world.js)', md5(li) == md5(local_i) and md5(lm) == md5(local_m) and md5(lw) == md5(local_w),
            {'idx': (md5(li), md5(local_i)), 'main': (md5(lm), md5(local_m)), 'world': (md5(lw), md5(local_w))})
        chk('L0b 라이브 index.html 이 am98 버스터를 참조', b'./main.js?v=20270102am98' in li)
    except Exception as e:
        chk('L0 라이브 md5 확인', False, str(e)[:200])

    st = {'wish': wish_rows(), 'writes': [], 'likeGets': 0}
    async with async_playwright() as p:
        br = await p.chromium.launch(args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
        pg = await ctx.new_page()
        info = {'errs': [], 'cerrs': [], 'bad': [], 'gpuNoise': [], 'reqs': []}
        pg.on('pageerror', lambda e: info['errs'].append(str(e)[:400]))
        def _con(m):
            if m.type != 'error': return
            t = m.text or ''
            if t.startswith('THREE.WebGLProgram: Shader Error') and 'VALIDATE_STATUS' in t: info['gpuNoise'].append(t[:100]); return
            info['cerrs'].append(t[:300])
        pg.on('console', _con)
        pg.on('response', lambda r: info['bad'].append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('/rest/v1/' in r.url or 'haneum-daydream.github.io' in r.url) else None)
        pg.on('request', lambda r: info['reqs'].append(r.url[:140]) if '/rest/v1/' in r.url else None)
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
                rows = sorted(st['wish'], key=lambda r: r.get('created_at', ''), reverse=True)
                await route.fulfill(status=200, body=json.dumps(rows, ensure_ascii=False), headers={'content-type': 'application/json'}); return
            if 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))
        await pg.add_init_script("localStorage.setItem('wt_nick', '승이');localStorage.setItem('wt_joined','1');")
        await pg.goto(BASE + 'index.html?v=' + LVER, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-start'):
                await pg.fill('#intro-nick', '승이'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception as e: print('intro', e, flush=True)
        await pg.wait_for_timeout(1600)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        for _ in range(90):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(900)
        ver = await pg.evaluate("() => (performance.getEntriesByType('resource')||[]).map(e=>e.name).filter(n=>/main\\.js|world\\.js/.test(n)).map(n=>n.split('/').pop())")
        chk('L1 라이브 부팅 오류 0 · 4xx 0 · am98 모듈 로드', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0
            and any('main.js?v=20270102am98' in v for v in ver) and any('world.js?v=20270102am98' in v for v in ver), (info['errs'][:2], info['cerrs'][:2], info['bad'][:2], ver))
        # 복주머니: 기본 탭 list · 탭 순서 · 좋아요 없음 · placeholder '' · 일반 안내 문구
        await pg.evaluate("() => window.__WT.wish.open()")
        await pg.wait_for_timeout(700)
        w = await pg.evaluate("""() => { const W = window.__WT; const m = document.getElementById('wish-modal');
          const tabs = Array.from(m.querySelectorAll('.wish-tab')).map(b => ({ tab: b.dataset.wishTab, on: b.classList.contains('on'), sel: b.getAttribute('aria-selected') }));
          const nt = document.getElementById('wish-note');
          return { tab: W.wish.state().tab, tabs, listHidden: document.getElementById('wish-pane-list').hidden, writeHidden: document.getElementById('wish-pane-write').hidden,
            noteHidden: nt.hidden, noteText: nt.textContent, pw: document.getElementById('wish-pw').placeholder, pwhint: !!document.querySelector('.wish-pwhint'),
            likes: m.querySelectorAll('.wish-like,[data-wish-like]').length, sorts: Array.from(m.querySelectorAll('.wish-sort button')).map(b => b.id), items: m.querySelectorAll('.wish-item').length }; }""")
        chk('L2 복주머니 첫 탭 = 걸린 소원(list) · 순서 [list, write] · 활성 일치 · 좋아요/좋아요순 없음',
            w['tab'] == 'list' and [t['tab'] for t in w['tabs']] == ['list', 'write'] and w['tabs'][0]['on'] is True and w['tabs'][0]['sel'] == 'true'
            and w['tabs'][1]['on'] is False and w['listHidden'] is False and w['writeHidden'] is True and w['likes'] == 0 and w['sorts'] == ['wish-sort-new', 'wish-refresh'], w)
        box = await pg.evaluate("() => { const r = document.querySelector('#wish-modal .wish-card').getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; }")
        await pg.screenshot(path=SHOT + 'am98_live_wish_list.png', clip=box)
        await pg.evaluate("() => document.getElementById('wish-tab-write').click()")
        await pg.wait_for_timeout(250)
        w2 = await pg.evaluate("""() => { const nt = document.getElementById('wish-note'); const pw = document.getElementById('wish-pw');
          return { tab: window.__WT.wish.state().tab, noteHidden: nt.hidden, noteText: nt.textContent, pw: pw.placeholder, pwhint: !!document.querySelector('.wish-pwhint'),
            hasOldHint: (document.getElementById('wish-modal').innerText || '').includes('비밀번호를 걸면') || (document.getElementById('wish-modal').innerText || '').includes('이 기기에만') }; }""")
        chk('L3 쓰기 탭: 일반 안내 문구 그대로 · placeholder "" · wish-pwhint·옛 문구 없음', w2['tab'] == 'write' and w2['noteHidden'] is False
            and w2['noteText'] == '소원을 걸면 전광판 옆 금빛 거치대에 복주머니가 하나씩 걸려요 · 모두가 함께 봐요' and w2['pw'] == '' and w2['pwhint'] is False and w2['hasOldHint'] is False, w2)
        await pg.screenshot(path=SHOT + 'am98_live_wish_write.png', clip=box)
        chk('L3b ny_wish_like 요청 0', st['likeGets'] == 0 and all('ny_wish_like' not in r for r in info['reqs']), st['likeGets'])
        await pg.evaluate("() => window.__WT.wish.close()")
        # 안아주기 (라이브)
        await pg.evaluate("() => { if (window.__enterCabinForGame && !window.__WT.state.inCabin) window.__enterCabinForGame(); }")
        await pg.wait_for_timeout(1100)
        pre = await pg.evaluate("""() => { const W = window.__WT;
          W.taeyangAct.set('stand', { pause: 90 }); W.taeyangPut(2.4, 8.6, 0.1);
          W.player.pos.set(2.4, 120.04, 10.0); W.player.baseY = 120.04; W.player.yaw = Math.PI; W.player.targetYaw = Math.PI; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos);
          W.debugStep(1, 0.05);
          W.taeyangHugChance(1); const ok1 = W.petTaeyang(); const s1 = W.taeyangState(); const b1 = W.bubbleTexts().slice(-1);
          W.debugStep(12, 0.05);
          W.taeyangHugChance(1); const ok2 = W.petTaeyang(); const s2 = W.taeyangState(); const b2 = W.bubbleTexts().slice(-1);
          return { ok1, ok2, s1: { petCount: s1.petCount, hugActive: s1.hugActive, hugCount: s1.hugCount }, b1, s2: { petCount: s2.petCount, hugActive: s2.hugActive, hugCount: s2.hugCount, hugLine: s2.hugLine }, b2, dbg: W.taeyangHugDbg() }; }""")
        chk('L4 첫 쓰다듬기 "사랑해"(안아주기 없음) → 2번째 강제확률 1 에서 안아주기 발동',
            pre['s1']['hugActive'] is False and pre['b1'] == ['사랑해'] and pre['s2']['hugActive'] is True and pre['s2']['hugCount'] == 1 and pre['b2'][-1] in ['따뜻해♡', '포근해!'], pre)
        mid = await pg.evaluate("""() => { const W = window.__WT; W.debugStep(18, 0.05); const s = W.taeyangState(); const d = W.deer; const p = W.player.pos;
          return { hugT: s.hugT, env: s.hugEnv, rigRX: s.rigRX2, legFL: s.legFL, legFR: s.legFR, tailY: s.tailY, eyeSY: s.eyeSY, hearts: s.hearts,
            player: [+p.x.toFixed(3), +p.z.toFixed(3)], pyaw: +W.player.yaw.toFixed(3), dist: +Math.hypot(p.x - s.x, p.z - s.z).toFixed(3),
            deerRigX: +d.rig.rotation.x.toFixed(3), armLx: +d.arms.L.rotation.x.toFixed(3), armRx: +d.arms.R.rotation.x.toFixed(3), armLy: +d.arms.L.rotation.y.toFixed(3),
            headPos: [+d.head.position.x.toFixed(3), +d.head.position.y.toFixed(3)], bubbles: W.bubbleTexts().slice(-2) }; }""")
        d = pre['dbg']
        yerr = min(abs(mid['pyaw'] - d['yaw']), 2 * math.pi - abs(mid['pyaw'] - d['yaw']))
        chk('L5 라이브 안아주기 중반: 0.68m 밀착 · 사슴 숙이며 양팔 끌어안기 · 태양이 뒷발 서서 앞발 들기 · 하트·말풍선',
            mid['env'] > 0.95 and abs(mid['dist'] - 0.68) < 0.06 and yerr < 0.06 and mid['rigRX'] < -0.25 and mid['legFL'] < -0.8 and mid['legFR'] < -0.8
            and mid['deerRigX'] > 0.07 and mid['armLx'] < -1.2 and mid['armRx'] < -1.2 and mid['hearts'] >= 4 and mid['eyeSY'] < 0.8, mid)
        shot_ok = False
        for cam in [{'tx': 2.4, 'ty': 120.86, 'tz': 8.95, 'yaw': 1.57, 'pitch': 0.12, 'dist': 2.7}, {'tx': 2.4, 'ty': 120.86, 'tz': 8.95, 'yaw': 2.35, 'pitch': 0.12, 'dist': 2.7}]:
            u = await pg.evaluate(RENDER_PLAIN_JS, cam)
            if save_shot(u, SHOT + ('am98_live_hug_side.png' if cam['yaw'] == 1.57 else 'am98_live_hug_frontq.png')): shot_ok = True
            elif cam['yaw'] == 1.57: shot_ok = False
        chk('L5b 라이브 안아주기 스크린샷 저장', shot_ok)
        end = await pg.evaluate("""() => { const W = window.__WT; W.debugStep(46, 0.05); const s = W.taeyangState(); const d = W.deer; const p = W.player.pos;
          return { hugActive: s.hugActive, rigRX: s.rigRX2, legFL: s.legFL, player: [+p.x.toFixed(3), +p.z.toFixed(3)], pyaw: +W.player.yaw.toFixed(3),
            deerRigX: +d.rig.rotation.x.toFixed(3), armLy: +d.arms.L.rotation.y.toFixed(3), armRy: +d.arms.R.rotation.y.toFixed(3), headPos: [+d.head.position.x.toFixed(3), +d.head.position.y.toFixed(3), +d.head.position.z.toFixed(3)], hugOn: !!d._hugOn }; }""")
        ye2 = min(abs(end['pyaw'] - d['syaw']), 2 * math.pi - abs(end['pyaw'] - d['syaw']))
        chk('L6 라이브 안아주기 종료 후 100% 복원(자리·방향·팔·머리·다리)',
            end['hugActive'] is False and abs(end['player'][0] - d['px']) < 0.01 and abs(end['player'][1] - d['pz']) < 0.01 and ye2 < 0.02
            and end['armLy'] == 0 and end['armRy'] == 0 and end['hugOn'] is False and end['headPos'] == [0, 1.34, 0.02]
            and abs(end['deerRigX']) < 0.06 and abs(end['rigRX']) < 0.02 and abs(end['legFL']) < 0.02, end)
        await pg.evaluate("() => { if (window.__exitCabinForGame) window.__exitCabinForGame(); }")
        await pg.wait_for_timeout(900)
        # 응원봉 구역 (라이브)
        async def wait_ls(js, timeout=6000, step=150):
            t0 = time.time()
            while (time.time() - t0) * 1000 < timeout:
                r = await pg.evaluate(js)
                if r: return r
                await pg.wait_for_timeout(step)
            return None
        geo = await pg.evaluate("""() => { const W = window.__WT, w = W.world; const tb = w.tiktokBoard && w.tiktokBoard.pos, hc = w.concertHallPos;
          const seats = (w.sofaSeats || []).filter(s => s && s.pos && !s.concert).map(s => ({ x: s.pos.x, z: s.pos.z }));
          let far = null;
          for (let r = 30; r <= 80 && !far; r += 5) for (let a = 0; a < 6.28 && !far; a += 0.3) {
            const x = Math.cos(a) * r, z = -4 + Math.sin(a) * r;
            if (tb && Math.hypot(x - tb.x, z - tb.z) < 34) continue;
            if (hc && Math.hypot(x - hc.x, z - hc.z) < 38) continue;
            if (seats.some(s => Math.hypot(x - s.x, z - s.z) < 12)) continue;
            far = { x: +x.toFixed(2), z: +z.toFixed(2) };
          }
          return { tb: tb ? { x: +tb.x.toFixed(2), z: +tb.z.toFixed(2) } : null, far }; }""")
        async def tp(x, z):
            await pg.evaluate("""([x, z]) => { const W = window.__WT; W.player.pos.set(x, 0, z); W.player.baseY = 0; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }""", [x, z])
        await tp(geo['far']['x'], geo['far']['z'])
        await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === false && s.on === false && s.zoneNow === ''; }")
        s1 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone() })")
        chk('L7 라이브 ① 광장(구역 밖) → 응원봉 버튼 숨김', s1['zone'].get('ok') is False and s1['ls']['btnShow'] is False and s1['ls']['on'] is False, s1)
        await tp(geo['tb']['x'], geo['tb']['z'] + 10.0)
        await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === true && s.on === true && s.zoneNow === 'board'; }")
        s2 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone() })")
        chk('L8 라이브 ② 전광판 구역 → 버튼 표시 · 응원봉 ON', s2['zone'].get('where') == 'board' and s2['ls']['btnShow'] is True and s2['ls']['on'] is True, s2)
        await tp(geo['far']['x'], geo['far']['z'])
        await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === false && s.on === false && s.zoneNow === ''; }")
        s3 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone() })")
        chk('L9 라이브 ③ 전광판 구역 이탈 → 다시 숨김', s3['ls']['btnShow'] is False and s3['ls']['on'] is False, s3)
        await pg.evaluate("() => window.__party.enterConcertHall()")
        await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === true && s.on === true && s.zoneNow === 'hall'; }")
        s4 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone() })")
        chk('L10 라이브 ④ 콘서트장 → 버튼 표시 · 응원봉 ON', s4['zone'].get('where') == 'hall' and s4['ls']['btnShow'] is True and s4['ls']['on'] is True, s4)
        await pg.evaluate("() => window.__party.leaveConcertHall()")
        await wait_ls("() => { const s = window.__WT.lightstickState(); return s.btnShow === false && s.on === false && s.zoneNow === ''; }")
        s5 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone(), inHall: window.__party.CONC.inHall })")
        chk('L11 라이브 ⑤ 콘서트장 이탈 → 다시 숨김', s5['inHall'] is False and s5['ls']['btnShow'] is False and s5['ls']['on'] is False, s5)
        await pg.evaluate("() => { if (window.__enterCabinForGame) window.__enterCabinForGame(); }")
        await wait_ls("() => { const s = window.__WT.lightstickState(); return s.inCab === true && s.btnShow === false && s.on === false; }")
        s6 = await pg.evaluate("() => ({ ls: window.__WT.lightstickState(), zone: window.__WT.lightstickZone(), inCab: window.__WT.state.inCabin })")
        chk('L12 라이브 ⑥ 오두막 내부 → 숨김', s6['inCab'] is True and s6['ls']['btnShow'] is False and s6['ls']['on'] is False and s6['zone'].get('ok') is False, s6)
        nll = [w for w in st['writes'] if not (w.get('kind') in ('stay_log', 'visit') or 'stay_' in (w.get('u') or '') or 'visit_' in (w.get('u') or ''))]
        chk('L13 라이브 오류 0 · 실 DB 쓰기 0(하트비트 제외)', len(info['errs']) == 0 and len(info['cerrs']) == 0 and len(info['bad']) == 0 and len(nll) == 0,
            (info['errs'][:2], info['cerrs'][:2], info['bad'][:2], nll[:3]))
        await ctx.close(); await br.close()
    ok = sum(1 for r in RES if r['ok']); tot = len(RES)
    print(f'\n== {ok}/{tot} PASS ==', flush=True)
    json.dump(RES, open(HERE + '/qa_am98_live.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0 if ok == tot else 1

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))

"""am79 라이브 스모크 — GitHub Pages ?v=20261231am79 판매 배포 확인
 - 라이브 md5 == 로컬 (index.html · main.js · neummm_261231_01~24.jpg)
 - 캐시버스터 체인: index.html → main.js?v=20261231am79 → world.js?v=20261231am79
 - 오두막 진입 직후 idx 2 = neummm_261231_03(#3) · idx 3 = neummm_261231_14(#14) · 영상 액자 0 · 24장 순서 순환 · 옛 후기 사진 0
 - REST 는 mock (읽기 GET mock, 쓰기 DELETE/POST 는 환경에서 204 차단) → 실 DB 저장 0
usage: python3 test/am79/qa_am79_live.py
"""
import os, sys, json, asyncio, time, hashlib, urllib.request, math, re

sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am79')
from am79_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20261231am79'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'live_shots/'
os.makedirs(SH, exist_ok=True)


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:400] if info != '' else ''), flush=True)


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


TAP_JS = """(fi) => { const W = window.__WT; const f = (W.world.roomFrames || []).find(x => x.userData.frameIdx === fi); if (!f) return null;
  f.updateWorldMatrix(true, true);
  const V = f.position.constructor; const v = new V(); f.getWorldPosition(v); v.y += 0.4;
  const c = W.camera;
  c.position.set(v.x + 9, v.y, v.z); c.up.set(0, 1, 0); c.lookAt(v.x, v.y, v.z); c.updateMatrixWorld(true);
  const p = v.clone().project(c);
  const x = Math.round((p.x * 0.5 + 0.5) * window.innerWidth), y = Math.round((-p.y * 0.5 + 0.5) * window.innerHeight);
  W.tapAt(x, y);
  return { x, y }; }"""

PIC_JS = """(idx) => { const W = window.__WT.world; const f = (W.roomFrames || []).find(x => x.userData.frameIdx === idx); if (!f) return null;
  let pic = null; f.traverse(c => { if (c.isMesh && c.geometry && c.geometry.type === 'PlaneGeometry') pic = c; });
  const m = pic && pic.material && pic.material.map; const im = m ? m.image : null;
  return { hasMap: !!m, kind: im ? (im.tagName || 'IMG') : null, src: im ? (im.currentSrc || im.src || '') : null,
    iw: im ? (im.naturalWidth || im.width || 0) : 0, ih: im ? (im.naturalHeight || im.height || 0) : 0,
    colorSpace: m ? m.colorSpace : null, toneMapped: pic ? pic.material.toneMapped : null, fog: pic ? pic.material.fog : null }; }"""


async def main():
    local = ROOT + '/'
    for f in ['index.html', 'main.js']:
        lv = md5_url(LIVE + f); lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})
    mism = []
    for i in range(1, 25):
        f = 'assets/fancon_frames/neummm_261231_%02d.jpg' % i
        lv = md5_url(LIVE + f); lc = md5_file(local + f)
        if lv != lc: mism.append((i, lv, lc))
    chk('라이브 md5 일치: neummm_261231_01~24.jpg 24장', not mism, mism[:3])
    # 라이브 index.html 이 am79 버스터를 싣는지 (캐시 무시 위해 ?t)
    html = urllib.request.urlopen(urllib.request.Request(LIVE + 'index.html?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'}), timeout=30).read().decode('utf-8', 'ignore')
    chk('라이브 index.html → main.js?v=20261231am79 링크', 'main.js?v=20261231am79' in html)

    p = await async_playwright().start()
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
    pg = await ctx.new_page()
    errs, cerrs, bad, reqs, vreq = [], [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url.split('?')[-1] if 'main.js' in r.url or 'world.js' in r.url else '') if ('main.js' in r.url or 'world.js' in r.url) else None)
    pg.on('response', lambda r: vreq.append(r.url.split('/')[-1]) if 'video_' in r.url else None)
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
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))
    await pg.goto(LIVE + 'index.html?v=' + LVER, wait_until='load', timeout=180000)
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
    chk('라이브 캐시버스트 체인: main.js?v=20261231am79 · world.js?v=20261231am79 로드',
        any(x.endswith('20261231am79') for x in reqs) and sum(1 for x in reqs if x.endswith('20261231am79')) >= 2, reqs[:4])
    await pg.evaluate("() => window.__enterCabinForGame()")
    for _ in range(50):
        st = await pg.evaluate("() => { const W = window.__WT.world; const f = (i) => W.roomFrames.find(x => x.userData.frameIdx === i); const a = f(2), b = f(3); return !!(a && b && a.scale.x > 1.01 && b.scale.x > 1.01 && a.userData.curPhotoIdx === 2 && b.userData.curPhotoIdx === 13); }")
        if st: break
        await pg.wait_for_timeout(500)
    await pg.wait_for_timeout(900)

    info = await pg.evaluate("() => window.__WT.framePhotoInfo()")
    cab = await pg.evaluate("() => window.__WT.cabinPhotos()")
    ig = await pg.evaluate("() => window.__WT.cabinIg261229Photos()")
    vids = await pg.evaluate("() => window.__WT.cabinFrameVideos()")
    chk('라이브 액자 9개 · 풀 분리(2·3 fan · 8 ig261229 · 나머지 haneum) · CABIN_PHOTOS 36 · ig 8',
        len(info) == 9 and {x['idx']: x['pool'] for x in info} == {0: 'haneum', 1: 'haneum', 2: 'fan', 3: 'fan', 4: 'haneum', 5: 'haneum', 6: 'haneum', 7: 'haneum', 8: 'ig261229'}
        and len(cab) == 36 and len(ig) == 8, {'n': len(info), 'cab': len(cab), 'ig': len(ig)})
    chk('라이브 진입 직후 2번 = neummm_261231_03 (#3 · 01_05 브이 윙크) · 3번 = neummm_261231_14 (#14 · 02_01 교복 넥타이)',
        info[2]['cur'] == 2 and info[2]['src'].endswith('neummm_261231_03.jpg') and info[2]['title'] == '261231 FROM.HANEUM · @neummm_ #3'
        and info[3]['cur'] == 13 and info[3]['src'].endswith('neummm_261231_14.jpg') and info[3]['title'] == '261231 FROM.HANEUM · @neummm_ #14',
        [info[2], info[3]])
    p2 = await pg.evaluate(PIC_JS, 2); p3 = await pg.evaluate(PIC_JS, 3)
    chk('라이브 idx 2·3 텍스처: 이미지(VIDEO 아님) · 900×1200 · SRGB · 톤매핑/안개 없음 · 영상 액자 0 · video_* 요청 0',
        p2['kind'] == 'IMG' and p3['kind'] == 'IMG' and p2['iw'] == 900 and p2['ih'] == 1200 and p3['iw'] == 900 and p3['ih'] == 1200
        and p2['colorSpace'] == 'srgb' and p3['colorSpace'] == 'srgb' and p2['toneMapped'] is False and p2['fog'] is False
        and len(vids) == 0 and not vreq, {'p2': p2, 'p3': p3, 'vids': len(vids), 'vreq': vreq[:3]})
    sc = await pg.evaluate("""() => { const W = window.__WT.world; const o = {}; for (const i of [2, 3]) { const f = W.roomFrames.find(x => x.userData.frameIdx === i); o[i] = [+f.scale.x.toFixed(3), +f.scale.y.toFixed(3)]; } return o; }""")
    chk('라이브 비율: idx 2·3 스케일 1.137×1.22 (3:4 피팅 · idx 8 과 동일)', abs(sc['2'][0] - 1.137) < .01 and abs(sc['2'][1] - 1.22) < .01 and sc['2'] == sc['3'], sc)
    dims = await pg.evaluate("""(LIVE) => Promise.all(Array.from({length: 24}, (_, i) => new Promise((res) => {
        const im = new Image(); im.onload = () => res({ i: i + 1, ok: true, w: im.naturalWidth, h: im.naturalHeight });
        im.onerror = () => res({ i: i + 1, ok: false }); im.src = LIVE + 'assets/fancon_frames/neummm_261231_' + String(i + 1).padStart(2, '0') + '.jpg'; })))""", LIVE)
    chk('라이브 24장 로드 200 · 900×1200(18) / 1024×768(6)', len([d for d in dims if d.get('ok')]) == 24 and sum(1 for d in dims if d.get('w') == 900) == 18 and sum(1 for d in dims if d.get('w') == 1024) == 6, dims[:2])

    # 실제 탭으로 idx 2 24장 순환
    seq = []
    for k in range(25):
        await pg.evaluate(TAP_JS, 2)
        await pg.wait_for_timeout(240)
        seq.append(await pg.evaluate("() => { const x = window.__WT.framePhotoInfo().find(p => p.idx === 2); return [x.cur, (x.src || '').split('/').pop()]; }"))
    exp = [(2 + 1 + k) % 24 for k in range(25)]
    chk('라이브 idx 2 톡 25번: 24장 순서 순환 (#4→…→#24→#1→#2→#3→#4) · 한 바퀴 후 기본 복귀 · 옛 후기 사진 0',
        [s[0] for s in seq] == exp and [s[1] for s in seq] == ['neummm_261231_%02d.jpg' % (i + 1) for i in exp]
        and not any('aya_' in s[1] or 'review_1221' in s[1] for s in seq), seq[:3] + seq[-3:])
    # 3번도 한 번 탭 확인 + 나머지 액자 불변
    info_b = await pg.evaluate("() => window.__WT.framePhotoInfo()")
    await pg.evaluate(TAP_JS, 3); await pg.wait_for_timeout(400)
    info_c = await pg.evaluate("() => window.__WT.framePhotoInfo()")
    chk('라이브 idx 3 톡 → #15 (13→14) · 다른 액자 0·1·4~8 불변 · 3번은 2번 순환에 영향 0',
        info_c[3]['cur'] == 14 and info_c[3]['src'].endswith('neummm_261231_15.jpg')
        and all(info_c[i]['src'] == info_b[i]['src'] for i in (0, 1, 4, 5, 6, 7, 8)), [(i, info_c[i]['cur'], (info_c[i]['src'] or '').split('/')[-1]) for i in range(9)])
    # 기본 배치로 되돌려 라이브 확인샷
    await pg.evaluate("() => { window.__applyRoomFrameByIdx(2, 2); window.__applyRoomFrameByIdx(3, 13); }")
    await pg.wait_for_timeout(1200)
    await canvas_shot(pg, '/workspace/downloads/am79_cabin_live_wide.png', {'tx': -25.75, 'ty': 125.3, 'tz': 0.0, 'yaw': math.pi / 2, 'pitch': 0.0, 'dist': 17.0, 'hideDeer': True}, fov=78)
    await canvas_shot(pg, '/workspace/downloads/am79_cabin_live_f2.png', {'tx': -25.75, 'ty': 125.3, 'tz': -6.5, 'yaw': math.pi / 2, 'pitch': 0.0, 'dist': 9.0, 'hideDeer': True}, fov=62)
    chk('라이브 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'\n==== am79 LIVE: {npass}/{len(RES)} PASS ====', flush=True)
    for n, ok, info in RES:
        if not ok: print('FAILED:', n, '|', str(info)[:300], flush=True)


asyncio.run(main())

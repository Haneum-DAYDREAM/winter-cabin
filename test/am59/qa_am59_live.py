import os, sys, json, asyncio, time, hashlib, urllib.request, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am59')
from am59_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261229am59'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:300] if info != '' else ''), flush=True)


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


async def main():
    local = '/workspace/work/haneum-winter-cabin-git/'
    for f in ['index.html', 'main.js', 'world.js']:
        lv = md5_url(LIVE + f)
        lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})
    for i in range(1, 9):
        f = f'assets/fancon_frames/ig_261229_{i:02d}.jpg'
        lv = md5_url(LIVE + f)
        lc = md5_file(local + f)
        chk(f'라이브 md5 일치: ig_261229_{i:02d}.jpg', lv == lc, {'live': lv, 'local': lc})

    p = await async_playwright().start()
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
    pg = await ctx.new_page()
    errs, cerrs, bad, reqs = [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url) if ('main.js' in r.url or 'world.js' in r.url) else None)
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
    await pg.goto(LIVE + 'index.html?v=' + VER, wait_until='load', timeout=180000)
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
    chk('라이브 캐시버스트: index.html → main.js?v=20261229am59 → world.js?v=20261229am59 로드',
        any('main.js?v=20261229am59' in u for u in reqs) and any('world.js?v=20261229am59' in u for u in reqs), reqs[:4])
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2000)
    # 라이브 네트워크 속도차 — 8번 액자 사진 텍스처가 걸릴 때까지 최대 20초 기다린다
    for _ in range(40):
        if await pg.evaluate("() => { const W = window.__WT.world; const f = W.roomFrames.find(x => x.userData.frameIdx === 8); return !!(f && f.scale.x > 1.01); }"): break
        await pg.wait_for_timeout(500)
    await pg.wait_for_timeout(600)

    info = await pg.evaluate("() => window.__WT.framePhotoInfo()")
    ig = await pg.evaluate("() => window.__WT.cabinIg261229Photos()")
    cab = await pg.evaluate("() => window.__WT.cabinPhotos()")
    chk('라이브 1층 오두막 액자 9개 (idx 0~8) · idx 8 pool ig261229 · 기본 #1(ig_261229_01.jpg)',
        len(info) == 9 and info[8]['pool'] == 'ig261229' and info[8]['cur'] == 0 and 'ig_261229_01.jpg' in info[8]['src'],
        {'n': len(info), 'f8': info[8] if len(info) > 8 else None})
    chk('라이브 전용 목록 8장 · CABIN_PHOTOS 36장 불변 · 풀 분리(2·3 fan / 8 ig261229 / 나머지 haneum)',
        len(ig) == 8 and len(cab) == 36 and {x['idx']: x['pool'] for x in info} == {0: 'haneum', 1: 'haneum', 2: 'fan', 3: 'fan', 4: 'haneum', 5: 'haneum', 6: 'haneum', 7: 'haneum', 8: 'ig261229'},
        {'ig': len(ig), 'cab': len(cab)})
    b8 = await pg.evaluate("""() => { const W = window.__WT.world; const f = W.roomFrames.find(x => x.userData.frameIdx === 8); if (!f) return null;
      f.updateWorldMatrix(true, true); let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9;
      f.traverse(c => { if (!c.isMesh || !c.geometry) return; if (!c.geometry.boundingBox) c.geometry.computeBoundingBox(); const bb = c.geometry.boundingBox; const e = c.matrixWorld.elements;
        for (let i=0;i<8;i++){ const x=i&1?bb.max.x:bb.min.x, y=i&2?bb.max.y:bb.min.y, z=i&4?bb.max.z:bb.min.z;
          const wx=e[0]*x+e[4]*y+e[8]*z+e[12], wy=e[1]*x+e[5]*y+e[9]*z+e[13], wz=e[2]*x+e[6]*y+e[10]*z+e[14];
          if(wx<x0)x0=wx; if(wx>x1)x1=wx; if(wy<y0)y0=wy; if(wy>y1)y1=wy; if(wz<z0)z0=wz; if(wz>z1)z1=wz; }});
      return { x:[+x0.toFixed(2),+x1.toFixed(2)], y:[+(y0-120).toFixed(2),+(y1-120).toFixed(2)], z:[+z0.toFixed(2),+z1.toFixed(2)],
        pos:[+f.position.x.toFixed(2), +f.position.y.toFixed(2), +f.position.z.toFixed(2)], scale:[+f.scale.x.toFixed(3),+f.scale.y.toFixed(3)] }; }""")
    chk('라이브 idx 8 위치/비율: 남쪽 벽 x 17.25 · z 19.75 · fit 1.137×1.22 · bbox x 14.71~19.79',
        b8 and abs(b8['pos'][0]-17.25) < .01 and abs(b8['pos'][2]-19.75) < .01 and abs(b8['scale'][0]-1.137) < .01 and abs(b8['scale'][1]-1.22) < .01
        and abs(b8['x'][0]-14.71) < .02 and abs(b8['x'][1]-19.79) < .02, b8)
    p8 = await pg.evaluate("""() => { const W = window.__WT.world; const f = W.roomFrames.find(x => x.userData.frameIdx === 8); let pic = null;
      f.traverse(c => { if (c.isMesh && c.geometry && c.geometry.type === 'PlaneGeometry') pic = c; });
      const m = pic && pic.material && pic.material.map; return { hasMap: !!m, src: m && m.image ? (m.image.currentSrc || m.image.src || '') : null, iw: m && m.image ? m.image.naturalWidth : 0, ih: m && m.image ? m.image.naturalHeight : 0 }; }""")
    chk('라이브 idx 8 텍스처 900×1200 로드 (#1)', p8['hasMap'] and p8['iw'] == 900 and p8['ih'] == 1200 and 'ig_261229_01.jpg' in (p8['src'] or ''), p8)
    # 순환 8회 (#2 → … → #1)
    seq = []
    for k in range(8):
        await pg.evaluate("() => { const W = window.__WT.world; const f = W.roomFrames.find(x => x.userData.frameIdx === 8); window.__WT.randomizeFramePhoto(f); }")
        await pg.wait_for_timeout(450)
        seq.append(await pg.evaluate("() => { const x = window.__WT.framePhotoInfo().find(p => p.idx === 8); return (x.src || '').split('/').pop(); }"))
    chk('라이브 idx 8 톡 치면 8장 순서 순환 (#2→…→#8→#1)',
        seq == [f'ig_261229_{i:02d}.jpg' for i in [2,3,4,5,6,7,8,1]], seq)
    dims = await pg.evaluate("""() => Promise.all(Array.from({length: 8}, (_, i) => new Promise((res) => {
        const im = new Image(); im.onload = () => res({ i: i + 1, ok: true, w: im.naturalWidth, h: im.naturalHeight });
        im.onerror = () => res({ i: i + 1, ok: false }); im.src = LIVE_PATH + 'assets/fancon_frames/ig_261229_0' + (i + 1) + '.jpg';
      })))""".replace('LIVE_PATH', json.dumps(LIVE)))
    chk('라이브 이미지 8장 200 · 900×1200', all(d.get('ok') and d.get('w') == 900 and d.get('h') == 1200 for d in dims), dims)
    # 라이브 확인샷 (새 액자 정면)
    a = {'tx': 17.25, 'ty': 125.3, 'tz': 20.0, 'yaw': math.atan2(17.25 - 17.25, 10.5 - 20.0), 'pitch': math.asin((122.0 - 125.3) / math.hypot(9.5, 3.3)), 'dist': math.hypot(9.5, 3.3), 'hideDeer': True}
    await pg.wait_for_timeout(300)
    await canvas_shot(pg, '/workspace/downloads/am59_cabin_live.png', a, fov=78)
    # 2층 다락방 회귀 (am58)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2200)
    d = await pg.evaluate("""() => { const W=window.__WT, w=W.world; const g=W.atticGallery(); const j=W.jjimState();
      return { galN:g.n, galFrames:g.frames, room:j.room, castle: w.atticAlbumCastle ? w.atticAlbumCastle.layers : null,
               kotatsu: !!(w.atticCozy && w.atticCozy.kotatsu), cozy: !!w.cabinCozy, signs:(w.atticJjimSigns||[]).length, fontOk: document.fonts.check('700 64px "Galmuri11"') }; }""")
    chk('라이브 am58/am57 회귀: 찜질방(x -45~-26 · z 5.0~19.8 · 천장 8.6) · 앨범 성 30층 · 코타츠 · 1층 아늑화 · 갤러리 43/11 · 간판 4종',
        d['room'] and abs(d['room']['x0'] + 45) < .01 and abs(d['room']['z0'] - 5.0) < .01 and abs(d['room']['ceilY'] - 8.6) < .01
        and d['castle'] == 30 and d['kotatsu'] and d['cozy'] and d['galN'] == 43 and d['galFrames'] == 11 and d['signs'] == 4 and d['fontOk'] is True,
        {k: d[k] for k in ('galN', 'galFrames', 'castle', 'kotatsu', 'cozy', 'signs', 'fontOk')})
    chk('라이브 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'\n==== am59 LIVE: {npass}/{len(RES)} PASS ====', flush=True)
    for n, ok, info in RES:
        if not ok: print('FAILED:', n, '|', str(info)[:300], flush=True)

asyncio.run(main())

import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am59')
from am59_util import *
from PIL import Image, ImageDraw, ImageFont

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
DL = '/workspace/downloads/'
RES = []
FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:400] if info != '' else ''), flush=True)


def cam_from(cam, tgt):
    dx, dy, dz = cam[0]-tgt[0], cam[1]-tgt[1], cam[2]-tgt[2]
    d = math.sqrt(dx*dx+dy*dy+dz*dz)
    return {'tx': tgt[0], 'ty': tgt[1], 'tz': tgt[2], 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy/d), 'dist': d}


def compose(items, out, bg=(18, 20, 28), pad=12, title=None):
    ims = [Image.open(p).convert('RGB') for p, _ in items]
    w = sum(i.width for i in ims) + pad * (len(ims) + 1)
    head = (44 if title else 0) + 44
    h = max(i.height for i in ims) + pad * 2 + head
    cv = Image.new('RGB', (w, h), bg)
    dr = ImageDraw.Draw(cv)
    try:
        f = ImageFont.truetype(FONT, 22)
        fb = ImageFont.truetype(FONT, 27)
    except Exception:
        f = fb = ImageFont.load_default()
    if title:
        dr.text((pad, 8), title, font=fb, fill=(255, 224, 150))
    capY = 48 if title else 10
    x = pad
    for im, cap in zip(ims, [c for _, c in items]):
        cv.paste(im, (x, head + pad))
        dr.text((x + 4, capY), cap, font=f, fill=(226, 234, 250))
        x += im.width + pad
    cv.save(out)
    print('deliver', out, cv.size, flush=True)


async def shot_cam(pg, path, cam, tgt, fov=60, hide_deer=True):
    a = cam_from(cam, tgt); a['hideDeer'] = hide_deer
    await canvas_shot(pg, path, a, fov=fov)


BOX_JS = """(idx) => { const W = window.__WT.world; const f = (W.roomFrames || []).find(x => x.userData.frameIdx === idx); if (!f) return null;
  f.updateWorldMatrix(true, true); let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9;
  f.traverse(c => { if (!c.isMesh || !c.geometry) return; if (!c.geometry.boundingBox) c.geometry.computeBoundingBox(); const bb = c.geometry.boundingBox; const e = c.matrixWorld.elements;
    for (let i=0;i<8;i++){ const x=i&1?bb.max.x:bb.min.x, y=i&2?bb.max.y:bb.min.y, z=i&4?bb.max.z:bb.min.z;
      const wx=e[0]*x+e[4]*y+e[8]*z+e[12], wy=e[1]*x+e[5]*y+e[9]*z+e[13], wz=e[2]*x+e[6]*y+e[10]*z+e[14];
      if(wx<x0)x0=wx; if(wx>x1)x1=wx; if(wy<y0)y0=wy; if(wy>y1)y1=wy; if(wz<z0)z0=wz; if(wz>z1)z1=wz; }});
  return { x:[+x0.toFixed(2),+x1.toFixed(2)], y:[+(y0-120).toFixed(2),+(y1-120).toFixed(2)], z:[+z0.toFixed(2),+z1.toFixed(2)],
    pos:[+f.position.x.toFixed(2), +f.position.y.toFixed(2), +f.position.z.toFixed(2)], ry:+f.rotation.y.toFixed(3),
    scale:[+f.scale.x.toFixed(3),+f.scale.y.toFixed(3)], fit:f.userData.fitScale, cur:f.userData.curPhotoIdx, def:f.userData.defaultPhotoSrc }; }"""

PIC_JS = """(idx) => { const W = window.__WT.world; const f = (W.roomFrames || []).find(x => x.userData.frameIdx === idx); if (!f) return null;
  let pic = null; f.traverse(c => { if (c.isMesh && c.geometry && c.geometry.type === 'PlaneGeometry') pic = c; });
  const m = pic && pic.material && pic.material.map;
  return { hasMap: !!m, src: m && m.image ? (m.image.currentSrc || m.image.src || '') : null,
    iw: m && m.image ? (m.image.naturalWidth || m.image.width) : 0, ih: m && m.image ? (m.image.naturalHeight || m.image.height) : 0,
    colorSpace: m ? m.colorSpace : null, toneMapped: pic ? pic.material.toneMapped : null, fog: pic ? pic.material.fog : null,
    gain: pic ? pic.material.color.getHex() : null }; }"""


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(4200)

    info = await pg.evaluate("() => window.__WT.framePhotoInfo()")
    ig = await pg.evaluate("() => window.__WT.cabinIg261229Photos()")
    cab = await pg.evaluate("() => window.__WT.cabinPhotos()")
    fidx = await pg.evaluate("() => window.__WT.ig261229FrameIdx()")
    chk('am59 액자 수 9개 (기존 8 + idx 8 추가) · IG261229_FRAME_IDX = 8', len(info) == 9 and fidx == 8 and [x['idx'] for x in info] == list(range(9)), [x['idx'] for x in info])
    b8 = await pg.evaluate(BOX_JS, 8)
    b7 = await pg.evaluate(BOX_JS, 7)
    chk('am59 idx 8 위치 = 1층 남쪽 벽 x 17.25 · y 5.30 · z 19.75 · rotY π (7번 액자와 남동쪽 트리 사이 빈 벽)',
        abs(b8['pos'][0]-17.25) < .01 and abs(b8['pos'][1]-5.30) < .01 and abs(b8['pos'][2]-19.75) < .01 and abs(abs(b8['ry'])-3.1416) < .01, b8)
    chk('am59 idx 8 = 3:4 사진 비율 그대로(찌그러짐 없음) fit 1.137×1.22 · bbox x 14.71~19.79 · y 2.09~8.51',
        abs(b8['scale'][0]-1.137) < .01 and abs(b8['scale'][1]-1.22) < .01 and abs(b8['x'][0]-14.71) < .02 and abs(b8['x'][1]-19.79) < .02
        and abs(b8['y'][0]-2.09) < .02 and abs(b8['y'][1]-8.51) < .02, b8)
    chk('am59 idx 8 비겹침: 7번 액자와 ≥0.60m(현재 %.2f · 3:4 최대폭 기준 %.2f) · 남동쪽 트리(20.50~)와 %.2f' % (
            b8['x'][0] - b7['x'][1], (17.25 - 2.535) - (11.5 + 2.535), 20.50 - b8['x'][1]),
        b8['x'][0] - b7['x'][1] >= 0.60 and (17.25 - 2.535) - (11.5 + 2.535) >= 0.60 and 20.50 - b8['x'][1] >= 0.70 and b7['x'][1] < b8['x'][0],
        {'gap7': round(b8['x'][0]-b7['x'][1], 3), 'gap7max': round((17.25-2.535)-(11.5+2.535), 3), 'gapTree': round(20.50-b8['x'][1], 3)})
    p8 = await pg.evaluate(PIC_JS, 8)
    chk('am59 idx 8 기본 사진 = ig_261229_01 (#1) · 텍스처 900×1200 · SRGB · 톤매핑/안개 없음',
        p8['hasMap'] and 'ig_261229_01.jpg' in (p8['src'] or '') and p8['iw'] == 900 and p8['ih'] == 1200 and p8['colorSpace'] == 'srgb' and p8['toneMapped'] is False and p8['fog'] is False, p8)
    chk('am59 전용 목록 8장 (ig_261229_01~08) · 기존 CABIN_PHOTOS 36장 불변',
        len(ig) == 8 and [x['src'].split('/')[-1] for x in ig] == [f'ig_261229_{i:02d}.jpg' for i in range(1, 9)] and len(cab) == 36, {'ig': len(ig), 'cab': len(cab)})
    pools = {x['idx']: x['pool'] for x in info}
    chk('am59 풀 분리: 2·3번 fan · 8번 ig261229 · 나머지 haneum · ig 사진은 2층 다락방 풀(CABIN_PHOTOS)에 없음',
        pools == {0: 'haneum', 1: 'haneum', 2: 'fan', 3: 'fan', 4: 'haneum', 5: 'haneum', 6: 'haneum', 7: 'haneum', 8: 'ig261229'}
        and not any('ig_261229' in x['src'] for x in cab), pools)
    # 모든 8장 파일 HTTP 200 + 900x1200
    dims = await pg.evaluate("""() => Promise.all(Array.from({length: 8}, (_, i) => new Promise((res) => {
        const im = new Image(); im.onload = () => res({ i: i + 1, ok: true, w: im.naturalWidth, h: im.naturalHeight });
        im.onerror = () => res({ i: i + 1, ok: false }); im.src = './assets/fancon_frames/ig_261229_0' + (i + 1) + '.jpg?t=' + Date.now(); })))""")
    chk('am59 이미지 8장 모두 로드 OK · 900×1200 (3:4)', all(d.get('ok') and d.get('w') == 900 and d.get('h') == 1200 for d in dims), dims)
    # 클릭 순환: 8번 → #2 → … → #8 → #1
    seq = []
    for k in range(8):
        await pg.evaluate("() => { const W = window.__WT.world; const f = W.roomFrames.find(x => x.userData.frameIdx === 8); window.__WT.randomizeFramePhoto(f); }")
        await pg.wait_for_timeout(450)
        r = await pg.evaluate("() => { const x = window.__WT.framePhotoInfo().find(p => p.idx === 8); return { cur: x.cur, src: x.src.split('/').pop() }; }")
        seq.append(r)
    exp = [f'ig_261229_{i:02d}.jpg' for i in [2,3,4,5,6,7,8,1]]
    chk('am59 idx 8 톡 치면 전용 8장 순서대로 #2→#3→…→#8→#1 순환', [s['src'] for s in seq] == exp and [s['cur'] for s in seq] == [1,2,3,4,5,6,7,0], seq)
    p8b = await pg.evaluate(PIC_JS, 8)
    chk('am59 순환 후 텍스처 정상 재로드(900×1200 · #1)', p8b['hasMap'] and p8b['iw'] == 900 and p8b['ih'] == 1200 and 'ig_261229_01.jpg' in (p8b['src'] or ''), p8b)
    # 다른 액자는 그대로(8번만 바뀌어야)
    info2 = await pg.evaluate("() => window.__WT.framePhotoInfo()")
    others_same = all(info2[i]['src'] == info[i]['src'] for i in range(8))
    chk('am59 다른 액자 0~7 은 그대로 (8번만 순환)', others_same, [(i, info2[i]['src'].split('/')[-1]) for i in range(8)])

    # 스크린샷 (1층 오두막)
    await pg.evaluate("() => { const W = window.__WT.world; const f = W.roomFrames.find(x => x.userData.frameIdx === 8); window.__WT.randomizeFramePhoto(f); }")  # #2 (다음 사진 확인용)
    await shot_cam(pg, SH + 'am59_straight_2.png', (17.25, 120+2.0, 10.5), (17.25, 120+5.3, 20), fov=78)
    await pg.evaluate("() => { const W = window.__WT.world; for (let i = 0; i < 7; i++) { const f = W.roomFrames.find(x => x.userData.frameIdx === 8); window.__WT.randomizeFramePhoto(f); } }")
    await pg.wait_for_timeout(600)
    await shot_cam(pg, SH + 'am59_straight_1.png', (17.25, 120+2.0, 10.5), (17.25, 120+5.3, 20), fov=78)
    await shot_cam(pg, SH + 'am59_south_wide.png', (4.0, 120+2.2, 5.0), (9.0, 120+4.8, 20), fov=82)
    await shot_cam(pg, SH + 'am59_from_center.png', (0.0, 120+2.4, 0.0), (17.25, 120+5.0, 19.75), fov=78)
    compose([(SH + 'am59_straight_1.png', '1층 오두막 추가 액자(idx 8) 직선 뷰 — 261229 인스타 #1 (오른쪽 7번 액자)'),
             (SH + 'am59_south_wide.png', '남쪽 벽 넓은 뷰 — 8번(왼쪽) · 7번 · 세로형 TV')],
            '/workspace/downloads/am59_cabin_frame.png',
            title='am59 · 1층 오두막 인스타 추가 액자 (남쪽 벽 x 17.25 · @haneum_official 8장 순환)')

    # 2층 다락방 회귀 (am58 · am57 · am43) — 1번 컨텍스트에서 확인 후 닫는다
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2200)
    d = await pg.evaluate("""() => { const W=window.__WT, w=W.world; const af = w.atticFrames || []; const g = W.atticGallery();
      return { galN: g.n, galFrames: g.frames, galCur: (g.cur || []).map(c => c && c.src ? c.src.split('/').pop() : null),
               jj: W.jjimState().room, castle: w.atticAlbumCastle ? w.atticAlbumCastle.layers : null,
               kotatsu: !!(w.atticCozy && w.atticCozy.kotatsu), cozy: !!w.cabinCozy,
               jjimSigns: (w.atticJjimSigns || []).length, fontOk: document.fonts.check('700 64px "Galmuri11"') }; }""")
    chk('am59 2층 다락방 회귀: 태양이 갤러리 43편·액자 11개 유지 · ig_261229 사진 없음',
        d['galN'] == 43 and d['galFrames'] == 11 and not any(s and 'ig_261229' in s for s in d['galCur']), {k: d[k] for k in ('galN', 'galFrames')})
    chk('am58 회귀: 찜질방(입구 z13.8~19.4 · x -45~-26 · 천장 8.6) · 앨범 성 30층 · 코타츠 · 1층 아늑화 · 간판 4종 유지',
        d['jj'] and abs(d['jj']['z0'] - 5.0) < .01 and abs(d['jj']['x0'] + 45) < .01 and abs(d['jj']['ceilY'] - 8.6) < .01
        and d['castle'] == 30 and d['kotatsu'] and d['cozy'] and d['jjimSigns'] == 4 and d['fontOk'] is True,
        {k: d[k] for k in ('jj', 'castle', 'kotatsu', 'cozy', 'jjimSigns', 'fontOk')})
    chk('am59 pageerror 0 · 콘솔에러 0 · 4xx/5xx 0', not errs and not cerrs and not bad, {'e': errs[:3], 'c': cerrs[:3], 'b': bad[:3]})
    await ctx.close()

    # 저장값 회귀: 기존 액자 인덱스가 유지되고 8번은 기본 #1 (컨텍스트 하나만 살아 있게 새로 연다)
    ctx2 = await br.new_context(viewport={'width': 1280, 'height': 800})
    pg2 = await ctx2.new_page()
    e2, c2, b2 = [], [], []
    pg2.on('pageerror', lambda e: e2.append(str(e)[:300]))
    pg2.on('console', lambda m: c2.append(m.text[:300]) if m.type == 'error' else None)
    pg2.on('response', lambda r: b2.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)
    async def _route2(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg2.route('**/rest/v1/**', _route2)
    await pg2.add_init_script(WS_BLOCK)
    await pg2.add_init_script("localStorage.setItem('wc_owner_id_v1', %s); localStorage.setItem('wc_room_frames_v1', JSON.stringify({0:10,1:12,2:0,3:9,4:20,5:21,6:22,7:23}));" % json.dumps(OWNER))
    await pg2.goto(f'http://127.0.0.1:{PORT}/index.html?v={VER}', wait_until='load', timeout=180000)
    await pg2.wait_for_timeout(2400)
    try:
        if await pg2.is_visible('#gift-notice.on'): await pg2.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg2.is_visible('#intro-nick'):
            await pg2.fill('#intro-nick', '승이(테스트)')
            await pg2.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg2.wait_for_timeout(2200)
    for _ in range(60):
        if await pg2.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg2.wait_for_timeout(1000)
    await pg2.evaluate("() => window.__enterCabinForGame()")
    await pg2.wait_for_timeout(4200)
    inf2 = await pg2.evaluate("() => window.__WT.framePhotoInfo()")
    chk('am59 저장값 회귀: 기존 0~7번 저장 인덱스(10·12·0·9·20·21·22·23) 유지 · 8번은 기본 #1',
        [x['cur'] for x in inf2] == [10, 12, 0, 9, 20, 21, 22, 23, 0] and 'ig_261229_01.jpg' in inf2[8]['src'], [(x['idx'], x['cur'], (x['src'] or '').split('/')[-1]) for x in inf2])
    chk('am59 저장값 탭: 2·3번 fan 풀(11장) 저장 인덱스 0·9 유효 · 8번은 ig 풀',
        inf2[2]['pool'] == 'fan' and inf2[2]['cur'] == 0 and inf2[3]['cur'] == 9 and inf2[8]['pool'] == 'ig261229', [inf2[2]['src'].split('/')[-1], inf2[3]['src'].split('/')[-1]])
    chk('am59 저장값 탭 pageerror/콘솔에러/4xx 0', not e2 and not c2 and not b2, {'e': e2[:2], 'c': c2[:2], 'b': b2[:2]})
    await ctx2.close(); await br.close(); await p.stop()
    nfail = sum(1 for _, ok, _ in RES if not ok)
    print('\n==== am59 LOCAL SUMMARY: %d checks, %d fail ====' % (len(RES), nfail), flush=True)
    for nm, ok, _ in RES:
        if not ok: print('  FAILED:', nm, flush=True)

asyncio.run(main())

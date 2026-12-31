"""am79 QA — 오두막 침대 쪽(서쪽 벽) 액자 2개(idx 2, 3)를 @neummm_ 261231 한음이 사진 24장으로 교체
 · 진입 직후 기본 배치: 2번 = neummm_261231_03(원본 01_05 브이 윙크) · 3번 = neummm_261231_14(원본 02_01 교복 넥타이)
 · 팬 후기·인증 사진(aya_* · review_1221_01)과 팬 후기 영상(video_* mp4)이 더 이상 idx 2·3 에 나오지 않음
 · 톡 치면 24장이 #1→#2→…→#24→#1 순서로 순환 (실제 탭 경로 __WT.tapAt + 레이캐스트)
 · 저장값(localStorage·서버 room_frame_2/3) 회귀: 예전 값이 무시되고 진입 시 기본 배치로 시작 · 다른 액자 0·1·4~8 은 그대로
 · REST mock → 실 DB 저장 0건
usage: python3 test/am79/qa_am79.py [all|local]
"""
import sys, asyncio, json, os, math, time, re

sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am79')
from am79_util import *
from PIL import Image, ImageDraw, ImageFont

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
DL = '/workspace/downloads/'
os.makedirs(DL, exist_ok=True)
RES = []
FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
T0 = time.time()


def log(*a):
    print('[%6.1fs]' % (time.time() - T0), *a, flush=True)


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:600] if info != '' else ''), flush=True)


def cam_from(cam, tgt):
    dx, dy, dz = cam[0] - tgt[0], cam[1] - tgt[1], cam[2] - tgt[2]
    d = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tgt[0], 'ty': tgt[1], 'tz': tgt[2], 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / d), 'dist': d}


def compose(items, out, bg=(16, 18, 26), pad=12, title=None, note=None):
    ims = [Image.open(p).convert('RGB') for p, _ in items]
    w = sum(i.width for i in ims) + pad * (len(ims) + 1)
    head = (46 if title else 0) + (30 if note else 0) + 46
    h = max(i.height for i in ims) + pad * 2 + head
    cv = Image.new('RGB', (w, h), bg)
    dr = ImageDraw.Draw(cv)
    try:
        f = ImageFont.truetype(FONT, 22)
        fb = ImageFont.truetype(FONT, 28)
        fs = ImageFont.truetype(FONT, 19)
    except Exception:
        f = fb = fs = ImageFont.load_default()
    y0 = 0
    if title:
        dr.text((pad, 8), title, font=fb, fill=(255, 224, 150)); y0 += 46
    if note:
        dr.text((pad, y0), note, font=fs, fill=(170, 200, 235)); y0 += 30
    capY = y0 + 10
    x = pad
    for im, (_, cap) in zip(ims, items):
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
    scale:[+f.scale.x.toFixed(3),+f.scale.y.toFixed(3)], fit:f.userData.fitScale, cur:f.userData.curPhotoIdx }; }"""

PIC_JS = """(idx) => { const W = window.__WT.world; const f = (W.roomFrames || []).find(x => x.userData.frameIdx === idx); if (!f) return null;
  let pic = null; f.traverse(c => { if (c.isMesh && c.geometry && c.geometry.type === 'PlaneGeometry') pic = c; });
  const m = pic && pic.material && pic.material.map;
  const im = m ? m.image : null;
  return { hasMap: !!m, kind: im ? (im.tagName || 'IMG') : null, isVideo: !!(im && im.tagName === 'VIDEO'),
    src: im ? (im.currentSrc || im.src || '') : null,
    iw: im ? (im.videoWidth || im.naturalWidth || im.width || 0) : 0, ih: im ? (im.videoHeight || im.naturalHeight || im.height || 0) : 0,
    colorSpace: m ? m.colorSpace : null, toneMapped: pic ? pic.material.toneMapped : null, fog: pic ? pic.material.fog : null,
    gain: pic ? pic.material.color.getHex() : null }; }"""

# 실제 탭 경로: 카메라를 액자 정면(+x 쪽 9m)에 두고 액자 중심을 화면 좌표로 투영 → __WT.tapAt(x, y) (handleTap 레이캐스트)
TAP_JS = """(fi) => { const W = window.__WT; const f = (W.world.roomFrames || []).find(x => x.userData.frameIdx === fi); if (!f) return null;
  f.updateWorldMatrix(true, true);
  const V = f.position.constructor; const v = new V(); f.getWorldPosition(v); v.y += 0.4;
  const c = W.camera;
  c.position.set(v.x + 9, v.y, v.z); c.up.set(0, 1, 0); c.lookAt(v.x, v.y, v.z); c.updateMatrixWorld(true);
  const p = v.clone().project(c);
  const x = Math.round((p.x * 0.5 + 0.5) * window.innerWidth), y = Math.round((-p.y * 0.5 + 0.5) * window.innerHeight);
  W.tapAt(x, y);
  return { x, y, ndc: [+p.x.toFixed(3), +p.y.toFixed(3)] }; }"""

ONEFOOT = """() => { const x = window.__WT.framePhotoInfo().find(p => p.idx === %d); return { cur: x.cur, src: (x.src || '').split('/').pop(), title: x.title, pool: x.pool }; }"""



def _live_room_frames():
    """라이브 Supabase 의 room_frame_% 행 읽기(읽기 전용) — DB 저장이 없었는지 확인용"""
    import urllib.request
    key = re.search(r"const SB_KEY = '([^']+)'", open(ROOT + '/main.js', encoding='utf-8').read()).group(1)
    url = 'https://poqisxptpkuurzfhsalm.supabase.co/rest/v1/winter_snow_creations?id=like.room_frame_%25&select=id,scarf,created_at'
    req = urllib.request.Request(url, headers={'apikey': key, 'Authorization': 'Bearer ' + key, 'Accept': 'application/json'})
    rows = json.loads(urllib.request.urlopen(req, timeout=25).read().decode())
    return {r['id']: r for r in rows}

def static_checks():
    root = ROOT
    idx = open(root + '/index.html', encoding='utf-8').read()
    mj = open(root + '/main.js', encoding='utf-8').read()
    chk('정적: index.html main.js?v=20261231am79 · main.js world.js?v=20261231am79 · 이전 버스터(am78) 잔존 0',
        'src="./main.js?v=20261231am79"' in idx and "from './world.js?v=20261231am79'" in mj
        and 'v=20261231am78' not in idx and 'v=20261231am78' not in mj)
    files = ['assets/fancon_frames/neummm_261231_%02d.jpg' % i for i in range(1, 25)]
    have = [f for f in files if os.path.exists(root + '/' + f)]
    left = [f for f in files if f not in have]
    chk('정적: assets/fancon_frames/neummm_261231_01~24.jpg 24장 존재', len(have) == 24, left)
    keep = ['aya_%02d.jpg' % i for i in range(1, 11)] + ['review_1221_01.jpg', 'video_neum.mp4', 'video_num.mp4', 'video_rice.mp4', 'video_aya.mp4',
                                                           'video_neum_poster.jpg', 'video_num_poster.jpg', 'video_rice_poster.jpg', 'video_aya_poster.jpg']
    miss = [k for k in keep if not os.path.exists(root + '/assets/fancon_frames/' + k)]
    chk('정적: 기존 팬 후기 사진(aya_01~10 · review_1221_01) · 팬 후기 영상(mp4 4 · 포스터 4) 파일 보존(삭제 0)', not miss, miss)
    chk('정적: CABIN_FAN_PHOTOS_LEGACY(백업) · CABIN_FRAME_VIDEOS_LEGACY(백업) · CABIN_FRAME_VIDEOS = {} · VIDEO_IDXS = []',
        'const CABIN_FAN_PHOTOS_LEGACY = [' in mj and 'const CABIN_FRAME_VIDEOS_LEGACY = {' in mj
        and 'const CABIN_FRAME_VIDEOS = {};' in mj and 'const CABIN_FRAME_VIDEO_IDXS = [];' in mj
        and mj.count("{ src: './assets/fancon_frames/neummm_261231_") == 24)
    chk('정적: FRAME_FAN_DEFAULT = { 2: 2, 3: 13 } (2번 #3=01_05 브이 윙크 · 3번 #14=02_01 교복 넥타이)',
        re.search(r'const FRAME_FAN_DEFAULT = \{ 2: 2, 3: 13 \};', mj) is not None)
    # am75~78 코드 무손상 표식 (팝콘 자동 ON · 새해 카운트다운 · 오락기 전환 · 찜질방)
    marks = ['POP_AUTO_START_MS', 'popcornAutoOn', 'am76', 'am77', 'am78', 'am75']
    chk('정적: am75/am76/am77/am78 표식 코드 잔존', all(m in mj for m in marks), [m for m in marks if m not in mj])


async def main():
    static_checks()
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    reqs = []
    pg.on('request', lambda r: reqs.append(r.url.split('/')[-1].split('?')[0]))
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(5000)

    info = await pg.evaluate("() => window.__WT.framePhotoInfo()")
    cab = await pg.evaluate("() => window.__WT.cabinPhotos()")
    ig = await pg.evaluate("() => window.__WT.cabinIg261229Photos()")
    chk('액자 9개 · 풀 분리 유지: 2·3 = fan · 8 = ig261229 · 나머지 0·1·4·5·6·7 = haneum',
        [x['idx'] for x in info] == list(range(9)) and {x['idx']: x['pool'] for x in info} == {0: 'haneum', 1: 'haneum', 2: 'fan', 3: 'fan', 4: 'haneum', 5: 'haneum', 6: 'haneum', 7: 'haneum', 8: 'ig261229'},
        {x['idx']: x['pool'] for x in info})
    chk('기존 풀 불변: CABIN_PHOTOS 36장 · ig261229 8장', len(cab) == 36 and len(ig) == 8, {'cab': len(cab), 'ig': len(ig)})

    # 진입 직후 기본 배치
    f2 = await pg.evaluate(ONEFOOT % 2); f3 = await pg.evaluate(ONEFOOT % 3)
    chk('진입 직후 2번 = neummm_261231_03 (cur 2 · 제목 #3 · 01_05 브이 윙크)',
        f2['cur'] == 2 and f2['src'] == 'neummm_261231_03.jpg' and f2['title'] == '261231 FROM.HANEUM · @neummm_ #3', f2)
    chk('진입 직후 3번 = neummm_261231_14 (cur 13 · 제목 #14 · 02_01 교복 넥타이)',
        f3['cur'] == 13 and f3['src'] == 'neummm_261231_14.jpg' and f3['title'] == '261231 FROM.HANEUM · @neummm_ #14', f3)
    chk('2번·3번 서로 다른 사진', f2['src'] != f3['src'] and f2['title'] != f3['title'])

    # 영상 액자 비활성
    vids = await pg.evaluate("() => window.__WT.cabinFrameVideos()")
    p2 = await pg.evaluate(PIC_JS, 2); p3 = await pg.evaluate(PIC_JS, 3)
    chk('영상 액자 비활성: cabinFrameVideos() 0개 · idx 2·3 텍스처는 이미지(VIDEO 아님) · video_* 요청 0건',
        len(vids) == 0 and p2['kind'] == 'IMG' and p3['kind'] == 'IMG' and not p2['isVideo'] and not p3['isVideo']
        and not any(r.startswith('video_') for r in reqs), {'vids': vids, 'reqs': [r for r in reqs if r.startswith('video_')]})
    chk('idx 2 텍스처: neummm_261231_03 · 900×1200 · SRGB · 톤매핑/안개 없음',
        p2['hasMap'] and p2['src'].endswith('neummm_261231_03.jpg') and p2['iw'] == 900 and p2['ih'] == 1200
        and p2['colorSpace'] == 'srgb' and p2['toneMapped'] is False and p2['fog'] is False, p2)
    chk('idx 3 텍스처: neummm_261231_14 · 900×1200 · SRGB · 톤매핑/안개 없음',
        p3['hasMap'] and p3['src'].endswith('neummm_261231_14.jpg') and p3['iw'] == 900 and p3['ih'] == 1200
        and p3['colorSpace'] == 'srgb' and p3['toneMapped'] is False and p3['fog'] is False, p3)

    b2 = await pg.evaluate(BOX_JS, 2); b3 = await pg.evaluate(BOX_JS, 3); b8 = await pg.evaluate(BOX_JS, 8)
    chk('비율 정상: idx 2·3 = 3:4(900×1200) 피팅 1.137×1.22 — idx 8(ig 900×1200)과 같은 스케일 · 찌그러짐 0',
        abs(b2['scale'][0] - 1.137) < .01 and abs(b2['scale'][1] - 1.22) < .01 and b2['scale'] == b3['scale']
        and abs(b2['scale'][0] - b8['scale'][0]) < .002 and abs(b2['scale'][1] - b8['scale'][1]) < .002, {'b2': b2['scale'], 'b3': b3['scale'], 'b8': b8['scale']})
    chk('위치 불변: 2번 서쪽 벽 x -25.75 · z -6.5 · rotY π/2 / 3번 x -25.75 · z 6.5 · rotY π/2 · 창문과 겹침 없음',
        b2['pos'] == [-25.75, 5.3, -6.5] and b3['pos'] == [-25.75, 5.3, 6.5] and abs(b2['ry'] - 1.571) < .01 and abs(b3['ry'] - 1.571) < .01
        and b2['z'][1] < 0 and b3['z'][0] > 0, {'b2': b2['z'], 'b3': b3['z']})

    # 24장 파일 로드 (HTTP 200 · 크기 · 비율)
    dims = await pg.evaluate("""() => Promise.all(Array.from({length: 24}, (_, i) => new Promise((res) => {
        const im = new Image(); im.onload = () => res({ i: i + 1, ok: true, w: im.naturalWidth, h: im.naturalHeight });
        im.onerror = () => res({ i: i + 1, ok: false }); im.src = './assets/fancon_frames/neummm_261231_' + String(i + 1).padStart(2, '0') + '.jpg?t=' + Date.now(); })))""")
    okd = [d for d in dims if d.get('ok') and ((d['w'] == 900 and d['h'] == 1200) or (d['w'] == 1024 and d['h'] == 768))]
    chk('24장 모두 로드 OK · 900×1200(세로 18장) 또는 1024×768(가로 6장) · 긴 변 ≤1200 · 비율 3:4/4:3 유지',
        len(okd) == 24 and sum(1 for d in okd if d['w'] == 900) == 18 and sum(1 for d in okd if d['w'] == 1024) == 6,
        [(d['i'], d.get('w'), d.get('h')) for d in dims if d not in okd])
    szs = [round(os.path.getsize(ROOT + '/assets/fancon_frames/neummm_261231_%02d.jpg' % i) / 1024) for i in range(1, 25)]
    chk('파일 크기 절감: 24장 합계 %.2fMB · 최대 %dKB · 깨진 파일 0 (PIL 검증)' % (sum(szs) / 1024, max(szs)), sum(szs) < 4.5 * 1024 and max(szs) < 400)
    try:
        badim = []
        for i in range(1, 25):
            im = Image.open(ROOT + '/assets/fancon_frames/neummm_261231_%02d.jpg' % i); im.verify()
        chk('PIL verify: 24장 모두 정상 JPEG', not badim)
    except Exception as e:
        chk('PIL verify: 24장 모두 정상 JPEG', False, str(e))

    # 실제 탭 경로(__WT.tapAt)로 idx 2 를 25번 → 24장 순서 순환 확인
    seq2 = []
    first_xy = None
    for k in range(25):
        xy = await pg.evaluate(TAP_JS, 2)
        if first_xy is None: first_xy = xy
        await pg.wait_for_timeout(260)
        r = await pg.evaluate(ONEFOOT % 2)
        seq2.append(r)
    exp_i = [(2 + 1 + k) % 24 for k in range(25)]
    chk('idx 2 톡(실제 탭) 25번: cur 2→3→…→23→0→1→2→3 · 24장 한 바퀴 후 기본값(#3)으로 복귀',
        [s['cur'] for s in seq2] == exp_i, [(s['cur'], s['src']) for s in seq2][:6] + ['...'] + [(s['cur'], s['src']) for s in seq2][-4:])
    chk('idx 2 순환 src = neummm_261231_04→…→24→01→02→03 (순서대로 · #1→#24 전체 24장 확인)',
        [s['src'] for s in seq2] == ['neummm_261231_%02d.jpg' % (i + 1) for i in exp_i] and len(set(s['src'] for s in seq2)) == 24,
        [s['src'] for s in seq2][:5])
    chk('idx 2 순환 중 제목 = "261231 FROM.HANEUM · @neummm_ #N" (N = cur+1)',
        all(s['title'] == '261231 FROM.HANEUM · @neummm_ #%d' % (s['cur'] + 1) for s in seq2), seq2[0])

    seq3 = []
    for k in range(24):
        await pg.evaluate(TAP_JS, 3)
        await pg.wait_for_timeout(220)
        r = await pg.evaluate(ONEFOOT % 3)
        seq3.append(r)
    exp3 = [(13 + 1 + k) % 24 for k in range(24)]
    chk('idx 3 톡 24번: cur 13→14→…→23→0→…→13 · 24장 순환 후 기본값(#14) 복귀 · 2번과 독립',
        [s['cur'] for s in seq3] == exp3 and [s['src'] for s in seq3] == ['neummm_261231_%02d.jpg' % (i + 1) for i in exp3], [s['src'] for s in seq3][:4])

    # 순환 전체에서 옛 팬 후기 사진·영상이 한 번도 안 나옴
    allsrc = [s['src'] for s in seq2 + seq3] + [f2['src'], f3['src']]
    chk('옛 팬 후기·인증 사진(aya_* · review_1221_01) 이 idx 2·3 에 한 번도 안 나옴', not any(('aya_' in s or 'review_1221' in s or s.endswith('.mp4')) for s in allsrc))

    # 다른 액자 그대로 (2·3 만 바뀜): 0·1·4·5·6·7·8 cur 불변
    info2 = await pg.evaluate("() => window.__WT.framePhotoInfo()")
    others = [i for i in range(9) if i not in (2, 3)]
    chk('다른 액자(0·1·4·5·6·7·8) 선택값 불변 · 8번 ig_261229_01 유지',
        all(info2[i]['cur'] == info[i]['cur'] and info2[i]['src'] == info[i]['src'] for i in others) and info2[8]['src'].endswith('ig_261229_01.jpg'),
        [(i, info2[i]['cur'], (info2[i]['src'] or '').split('/')[-1]) for i in others])

    # 스크린샷 — 기본 배치로 되돌린 뒤 서쪽 벽 정면 샷 (applyRoomFrameByIdx 는 방송·저장 없이 로컬 적용)
    await pg.evaluate("() => { window.__applyRoomFrameByIdx(2, 2); window.__applyRoomFrameByIdx(3, 13); }")
    await pg.wait_for_timeout(900)
    p2b = await pg.evaluate(PIC_JS, 2); p3b = await pg.evaluate(PIC_JS, 3)
    chk('스크린샷 직전 idx 2·3 텍스처: #3 · #14 · 900×1200',
        p2b['src'].endswith('neummm_261231_03.jpg') and p2b['iw'] == 900 and p3b['src'].endswith('neummm_261231_14.jpg') and p3b['iw'] == 900, p2b['src'])
    await shot_cam(pg, SH + 'am79_f2_front.png', (-25.75 + 9.0, 120 + 5.3, -6.5), (-25.75, 120 + 5.3, -6.5), fov=62)
    await shot_cam(pg, SH + 'am79_f3_front.png', (-25.75 + 9.0, 120 + 5.3, 6.5), (-25.75, 120 + 5.3, 6.5), fov=62)
    await shot_cam(pg, SH + 'am79_west_wide.png', (-25.75 + 17.0, 120 + 5.3, 0.0), (-25.75, 120 + 5.3, 0.0), fov=78)
    # 톡 친 뒤(다음 사진) 한 장 — 2번을 한 번 탭 → #4
    await pg.evaluate(TAP_JS, 2); await pg.wait_for_timeout(600)
    await shot_cam(pg, SH + 'am79_f2_next.png', (-25.75 + 9.0, 120 + 5.3, -6.5), (-25.75, 120 + 5.3, -6.5), fov=62)
    after_tap = await pg.evaluate(ONEFOOT % 2)
    chk('스크린샷용 탭 후 2번 = 다음 사진 #4 (neummm_261231_04)', after_tap['src'] == 'neummm_261231_04.jpg' and after_tap['title'].endswith('#4'), after_tap)
    # 최종 확인 시트 — 2×2 그리드 (각 1280×800): 서쪽 벽 전체 · 2번 · 3번 · 2번 톡 후
    tiles = [(SH + 'am79_west_wide.png', '서쪽 벽 전체 — 왼쪽 3번(교복 넥타이 #14) · 가운데 창문 · 오른쪽 2번(브이 윙크 #3)'),
             (SH + 'am79_f2_front.png', '2번 액자 [기본] — neummm_261231_03 (원본 01_05 · 브이 윙크)'),
             (SH + 'am79_f3_front.png', '3번 액자 [기본] — neummm_261231_14 (원본 02_01 · 교복 넥타이)'),
             (SH + 'am79_f2_next.png', '2번 액자 톡 친 뒤 — #4 (neummm_261231_04)')]
    try:
        ft = ImageFont.truetype(FONT, 30); fs = ImageFont.truetype(FONT, 22); fcap = ImageFont.truetype(FONT, 23)
    except Exception:
        ft = fs = fcap = ImageFont.load_default()
    TW, TH = 1280, 800
    pad = 14; head = 108; cap = 40
    W = pad + (TW + pad) * 2; H = head + (TH + cap + pad) * 2
    fin = Image.new('RGB', (W, H), (16, 18, 26)); dr = ImageDraw.Draw(fin)
    dr.text((pad + 4, 12), 'am79 · 1층 오두막 침대 쪽(서쪽 벽) 액자 2개 — @neummm_ 261231 FROM.HANEUM / HAPPY 사진 24장', font=ft, fill=(255, 224, 150))
    dr.text((pad + 4, 56), '진입 즉시 2번=#3(01_05 브이 윙크) · 3번=#14(02_01 교복 넥타이) · 톡 치면 #1→#2→…→#24→#1 순서로 순환 · 옛 팬 후기 사진·영상은 idx 2·3 에서 비움', font=fs, fill=(170, 200, 235))
    for k, (pth, label) in enumerate(tiles):
        r, c = divmod(k, 2)
        x = pad + c * (TW + pad); y = head + r * (TH + cap + pad)
        im = Image.open(pth).convert('RGB')
        if im.size != (TW, TH):
            im = im.resize((TW, TH))
        fin.paste(im, (x, y))
        dr.text((x + 4, y + TH + 7), label, font=fcap, fill=(226, 234, 250))
    fin.save(DL + 'am79_cabin_frames_261231.png')
    print('deliver', DL + 'am79_cabin_frames_261231.png', fin.size, flush=True)

    # 실 DB 저장 0건: 라이브 Supabase room_frame_2/3 행이 그대로인지 (읽기 전용 조회)
    try:
        rows = _live_room_frames()
        chk('실 DB 저장 0건: 라이브 room_frame_2=4 · room_frame_3=3 (2026-12-23 생성) 그대로 — QA 탭·순환으로 DB 변경 0',
            rows.get('room_frame_2', {}).get('scarf') == 4 and rows.get('room_frame_3', {}).get('scarf') == 3
            and str(rows.get('room_frame_2', {}).get('created_at', '')).startswith('2026-12-23')
            and str(rows.get('room_frame_3', {}).get('created_at', '')).startswith('2026-12-23'), rows)
    except Exception as e:
        log('live DB read skipped:', e)
    log('page-observed writes (POST/PATCH/DELETE):', len(posts), posts[:6], 'snowRemote:', await pg.evaluate("() => window.__WT.isSnowRemote()"))
    chk('pageerror 0 · 콘솔에러 0 · 4xx/5xx 0', not errs and not cerrs and not bad, {'e': errs[:3], 'c': cerrs[:3], 'b': bad[:3]})
    await ctx.close()
    await br.close()          # SwiftShader 에서 무거운 첫 세션 뒤 같은 브라우저의 두 번째 WebGL 컨텍스트가 셰이더 오류를 내는 경우가 있어 새 브라우저로 연다
    br = await launch(p)

    # ── B) 저장값 회귀: 옛 localStorage {2:0,3:9} + 서버 room_frame_2=4 · room_frame_3=3 → 그래도 진입 시 기본 배치
    ctx2 = await br.new_context(viewport={'width': 1280, 'height': 800})
    pg2 = await ctx2.new_page()
    e2, c2, b2, w2, r2 = [], [], [], [], []
    pg2.on('pageerror', lambda e: e2.append(str(e)[:300]))
    pg2.on('console', lambda m: c2.append(m.text[:300]) if m.type == 'error' else None)
    pg2.on('response', lambda r: b2.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)
    pg2.on('request', lambda r: w2.append(f'{r.method} {r.url.split("/")[-1][:40]}') if r.method in ('POST', 'PATCH', 'DELETE') else None)
    ROOMFR = ([{'id': 'room_frame_%d' % i, 'kind': 'room_frame', 'scarf': v, 'created_at': '2026-12-23T06:00:00Z'} for i, v in
               [(0, 32), (1, 4), (2, 4), (3, 3), (4, 21), (5, 29), (6, 33), (7, 12), (8, 0)]])

    async def _route2(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'room_%25' in u:
            await route.fulfill(status=200, body=json.dumps(ROOMFR), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg2.route('**/rest/v1/**', _route2)
    await pg2.add_init_script(WS_BLOCK)
    await pg2.add_init_script("localStorage.setItem('wc_owner_id_v1', %s); localStorage.setItem('wc_room_frames_v1', JSON.stringify({0:10,1:12,2:0,3:9,4:20,5:21,6:22,7:23,8:0}));" % json.dumps(OWNER))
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
    await pg2.wait_for_timeout(4800)
    inf2 = await pg2.evaluate("() => window.__WT.framePhotoInfo()")
    chk('저장값 회귀: 기기 저장 {2:0,3:9} + 서버 room_frame_2=4·3=3 이 있어도 idx 2·3 은 기본 배치(#3 · #14)로 시작',
        inf2[2]['cur'] == 2 and inf2[2]['src'].endswith('neummm_261231_03.jpg') and inf2[3]['cur'] == 13 and inf2[3]['src'].endswith('neummm_261231_14.jpg'),
        [(inf2[2]['cur'], (inf2[2]['src'] or '').split('/')[-1]), (inf2[3]['cur'], (inf2[3]['src'] or '').split('/')[-1])])
    chk('저장값 회귀: 다른 액자 0·1·4·5·6·7·8 은 예전처럼 서버 room_frame 값(32·4·21·29·33·12·0) 적용 · 8번 ig_261229_01 유지',
        [inf2[i]['cur'] for i in (0, 1, 4, 5, 6, 7, 8)] == [32, 4, 21, 29, 33, 12, 0]
        and inf2[8]['src'].endswith('ig_261229_01.jpg'),
        [(i, inf2[i]['cur'], (inf2[i]['src'] or '').split('/')[-1]) for i in range(9)])
    await pg2.evaluate(TAP_JS, 2); await pg2.wait_for_timeout(500)
    inf3 = await pg2.evaluate("() => window.__WT.framePhotoInfo()")
    chk('저장값 컨텍스트 탭: 2번 2→3 (#4) · 3번 그대로 #14', inf3[2]['cur'] == 3 and inf3[3]['cur'] == 13, [(inf3[2]['cur'], inf3[3]['cur'])])
    chk('저장값 컨텍스트 pageerror/콘솔에러/4xx 0', not e2 and not c2 and not b2, {'e': e2[:2], 'c': c2[:2], 'b': b2[:2]})
    log('ctx2 writes (mocked):', w2[:6], 'snowRemote:', await pg2.evaluate("() => window.__WT.isSnowRemote()"))
    if c2: print('CTX2_CONSOLE_ERRORS', c2[:6])
    await ctx2.close(); await br.close(); await p.stop()
    nfail = sum(1 for _, ok, _ in RES if not ok)
    print('\n==== am79 LOCAL SUMMARY: %d checks, %d fail ====' % (len(RES), nfail), flush=True)
    for nm, ok, _ in RES:
        if not ok: print('  FAILED:', nm, flush=True)


asyncio.run(main())

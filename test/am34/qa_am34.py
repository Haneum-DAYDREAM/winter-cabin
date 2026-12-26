"""am34 QA — 판짱 2 + 나다 3 = 5개 사슴 눈사람 영구고정 복구 검증 (v=20261226am34)
usage: python3 test/am34/qa_am34.py [local|live] [ver]
- Supabase 는 읽기(GET)만 실제로 쓰고, 쓰기(POST/PATCH/DELETE)는 전부 스텁(204/201) → DB 쓰기 0건.
- 실시간 릴레이 WebSocket 은 차단.
- world.snowmen 에 대상 5개 id 가 '정확히 1개씩'(중복 0) 있는지, 좌표·닉·종·스카프·rot·created_at·owner 유지, visible 확인.
- (모바일 390×844) 기능 검증 + 그룹별 스크린샷 / (데스크톱 1280×800) 합본용 3패널 → downloads/am34_pinned_snowmen.png (live)
"""
import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
from datetime import datetime

ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8434
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261226am34'
OUT = f'{ROOT}/test/am34/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
FAILS = []
WRITES = []
REQS = []

# DB 실측 원본 (2026-12-26 22:0x 조회, 읽기 전용)
TARGETS = [
    {"id": "smxefscnixqw", "nick": "판짱", "x": 26.52, "z": -0.55, "rot": 20.656, "scarf": 14262591, "created": "2026-12-08T08:27:50.697958+00:00", "owner": "omxdllr45o5jc9aix", "species": "deer"},
    {"id": "smxefvrnw9cr", "nick": "판짱", "x": 28.13, "z": -2.78, "rot": 20.67, "scarf": 14262591, "created": "2026-12-08T08:30:30.122656+00:00", "owner": "omxdllr45o5jc9aix", "species": "deer"},
    {"id": "smxfmjgrlrtf", "nick": "나다", "x": -21.13, "z": -23.11, "rot": -27.682, "scarf": 14262591, "created": "2026-12-09T04:24:40.049207+00:00", "owner": "omxdllr45o5jc9aix", "species": "deer"},
    {"id": "smxg44y025fg", "nick": "나다", "x": -13.79, "z": -25.49, "rot": 28.809, "scarf": 13126206, "created": "2026-12-09T12:37:15.294074+00:00", "owner": "omxfnla0gwn11pd23", "species": "deer"},
    {"id": "smy4elg5ekll", "nick": "나다", "x": 100.74, "z": 35.48, "rot": -16.879, "scarf": 13126206, "created": "2026-12-26T12:36:29.769278+00:00", "owner": "omy4eh2pkm624l5u2", "species": "deer"},
]
IDS = [t["id"] for t in TARGETS]

# 그룹별 화면 구도: (라벨, ids, px, pz, yaw(rad), pitch, dist)
VIEWS = [
    ("판짱 2", ["smxefscnixqw", "smxefvrnw9cr"], 25.2, 0.8, 0.0, 0.36, 12.0),      # 2호 트리 앞 — 남쪽에서 북쪽으로 (플레이어를 왼쪽에 세워 가리지 않게)
    ("나다 2", ["smxfmjgrlrtf", "smxg44y025fg"], -17.46, -21.3, 3.141592653589793, 0.34, 14.0),  # 오두막 북쪽 뒤 — 북쪽에서 남쪽으로
    ("나다 1", ["smy4elg5ekll"], 98.9, 37.6, 0.0, 0.26, 7.5),                      # 동쪽 설원 — 남쪽에서 북쪽으로 (플레이어 왼쪽)
]


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass


async def shot(pg, path):
    for _ in range(4):
        try: await pg.screenshot(path=path, timeout=60000); return True
        except Exception as e: print('shot retry', str(e)[:60], flush=True); await pg.wait_for_timeout(900)
    return False


def chk(d, name):
    ok = all(bool(v) for v in d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False), flush=True)
    FAILS.append((name, ok))
    return ok


def static_checks():
    idx = open(f'{ROOT}/index.html').read(); mj = open(f'{ROOT}/main.js').read()
    ids_all = all(f"'{i}'" in mj for i in IDS)
    chk({'index main.js?v=am34': f'main.js?v={VER}' in idx, 'no am33 in index': '20261226am33' not in idx,
         'main.js world.js?v=am34': f"world.js?v={VER}" in mj, 'no am33 in main import': '20261226am33' not in mj,
         'pinned query by id=in': 'kind=eq.snowman&id=in.(${PINNED_SNOW_IDS.join' in mj,
         'PINNED_SNOW_IDS has 5 target ids': ids_all,
         'old nickname pin gone': "nickname=eq.${encodeURIComponent('나다')}" not in mj},
        'S 정적 — v=am34 · pinnedSnowQuery ID 5개 · 이전 닉네임 핀 제거')


async def setup_page(br, vp, mob):
    kw = dict(viewport=vp)
    if mob: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw); pg = await ctx.new_page()
    errs, cerr, http_bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: cerr.append(m.text[:200]) if m.type == 'error' else None)
    pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:140]}') if r.status >= 400 else None)
    pg.on('request', lambda r: REQS.append(r.url) if ('kind=eq.snowman&id=in.' in r.url or 'limit=500' in r.url) else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            WRITES.append(mt + ' ' + u.split('/rest/v1/')[-1][:60])
            await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => document.getElementById('un-ok').click()")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { try { document.getElementById('un-ok').click(); } catch (e) {} } }")
    await pg.wait_for_timeout(300)
    for _ in range(30):
        got = await pg.evaluate("""(ids) => { const sm = window.__WT.world.snowmen || []; return ids.every((id) => sm.some((s) => s.snowId === id)); }""", IDS)
        if got: break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    return ctx, pg, errs, cerr, http_bad


INFO_JS = """(T) => {
  const W = window.__WT; const sm = W.world.snowmen || [];
  const per = {}; const ids = T.map(t => t.id);
  for (const id of ids) {
    const hits = sm.filter(s => s.snowId === id);
    per[id] = hits.map(s => ({ nick: s.info && s.info.nick, species: s.info && s.info.species, scarf: s.info && s.info.scarf,
      rot: s.info && s.info.rot, ix: s.info && s.info.x, iz: s.info && s.info.z,
      cx: +s.center.x.toFixed(2), cz: +s.center.z.toFixed(2), createdAt: s.createdAt, ownerId: s.ownerId || '',
      hiddenAtVoteBoard: !!s.hiddenAtVoteBoard, visible: !!(s.group && s.group.visible) }));
  }
  const allIds = sm.map(s => s.snowId).filter(Boolean);
  const dup = [...new Set(allIds.filter((id, i) => allIds.indexOf(id) !== i))];
  const byNick = {};
  for (const s of sm) { const n = (s.info && s.info.nick) || '?'; byNick[n] = (byNick[n] || 0) + 1; }
  const known = W.getKnownSnowIds ? W.getKnownSnowIds() : [];
  const dIds = (W.world.ducks || []).map(d => d.duckId).filter(Boolean);
  return {
    script: (document.querySelector('script[type=module]') || {}).src || '',
    totalSnowmen: sm.length, totalDucks: (W.world.ducks || []).length, byNick, dupAny: dup,
    per, knownHas: ids.filter(id => known.includes(id)),
    pinnedCount: ids.reduce((n, id) => n + sm.filter(s => s.snowId === id).length, 0),
    ownerId: W.getOwnerId(), remoteOK: W.isSnowRemote(), loopErr: window.__wcLoopErr || null,
  };
}"""


async def apply_view(pg, px, pz, yaw, pitch, dist):
    await pg.evaluate("""(c) => { const W = window.__WT; W.player.yaw = c.yaw + Math.PI; W.player.targetYaw = c.yaw + Math.PI;
        W.teleport(c.px, c.pz); W.view.yaw = c.yaw; W.view.pitch = c.pitch; W.view.dist = c.dist; W.snapCamera(); }""",
        {'px': px, 'pz': pz, 'yaw': yaw, 'pitch': pitch, 'dist': dist})
    await pg.wait_for_timeout(1300)


async def compose(panels):
    """panels: [{'label','ids','path','proj':[{id,x,y}]}] → downloads/am34_pinned_snowmen.png"""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as e:
        print('PIL missing', e); return None
    fp = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
    F1 = ImageFont.truetype(fp, 34); F2 = ImageFont.truetype(fp, 24); F3 = ImageFont.truetype(fp, 20)
    SC = 2.0 / 3.0
    ims = []
    for p in panels:
        im = Image.open(p['path']).convert('RGB')
        W0, H0 = im.size
        d = ImageDraw.Draw(im)
        for j, t in enumerate([t for t in TARGETS if t['id'] in p['ids']]):
            pr = next((q for q in p['proj'] if q['id'] == t['id']), None)
            if not pr: continue
            cx = pr['x'] * W0; cy = pr['y'] * H0
            r = 86
            num = IDS.index(t['id'])
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 64, 64), width=7)
            bx, by = cx - r - 14, cy - r - 14
            d.ellipse([bx - 26, by - 26, bx + 26, by + 26], fill=(255, 64, 64))
            d.text((bx - 12, by - 21), '①②③④⑤'[num], font=F2, fill=(255, 255, 255))
        ims.append((p, im.resize((int(W0 * SC), int(H0 * SC)))))
    pw, ph = ims[0][1].size
    head, cap = 78, 84
    out = Image.new('RGB', (pw * len(ims), head + ph + cap), (14, 20, 38)); dd = ImageDraw.Draw(out)
    dd.text((22, 14), 'am34 — 판짱 2 · 나다 3 눈사람 5개 영구고정 복구 (v=20261226am34)', font=F1, fill=(240, 246, 255))
    dd.text((22, 48), 'world.snowmen 대상 5개 ID 각 정확히 1개(중복 0) · hiddenAtVoteBoard false · visible true · DB 읽기 전용(쓰기 0건)', font=F3, fill=(160, 190, 220))
    for i, (p, im) in enumerate(ims):
        x = i * pw
        out.paste(im, (x, head))
        dd.rectangle([x, head + ph, x + pw - 1, head + ph + cap], fill=(24, 34, 60))
        dd.text((x + 14, head + ph + 6), p['label'], font=F2, fill=(255, 236, 170))
        line1 = '   '.join(f"{'①②③④⑤'[IDS.index(t['id'])]} {t['id']} ({t['x']}, {t['z']})" for t in TARGETS if t['id'] in p['ids'][:2])
        line2 = '   '.join(f"{'①②③④⑤'[IDS.index(t['id'])]} {t['id']} ({t['x']}, {t['z']})" for t in TARGETS if t['id'] in p['ids'][2:])
        dd.text((x + 14, head + ph + 36), line1, font=F3, fill=(200, 220, 240))
        if line2: dd.text((x + 14, head + ph + 60), line2, font=F3, fill=(200, 220, 240))
    path = f'{DL}/am34_pinned_snowmen.png'
    out.save(path)
    print('COMPOSITE', path, out.size, flush=True)
    return path


async def main():
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    static_checks()
    panels = []
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        # ---------- 1) 모바일 390×844: 기능 검증 ----------
        ctx, pg, errs, cerr, http_bad = await setup_page(br, {'width': 390, 'height': 844}, True)
        scripts = await pg.evaluate("() => Array.from(document.scripts).map(s => s.src).filter(s => s.includes('main.js'))")
        chk({'scripts am34': any(f'main.js?v={VER}' in s for s in scripts)}, 'M 로드 스크립트 main.js?v=' + VER)
        info = await pg.evaluate(INFO_JS, TARGETS)
        print('INFO', json.dumps(info, ensure_ascii=False), flush=True)
        pin_urls = [u for u in REQS if 'kind=eq.snowman&id=in.' in u]
        print('PIN_URL', json.dumps(pin_urls[:2], ensure_ascii=False), flush=True)
        exact = {t['id']: len(info['per'].get(t['id'], [])) for t in TARGETS}
        chk({'5 ids each exactly 1': all(v == 1 for v in exact.values()), 'pinned total 5': info['pinnedCount'] == 5,
             'no duplicate snowId in world.snowmen': len(info['dupAny']) == 0,
             'pinned query url used': len(pin_urls) >= 1},
            f'M ① 대상 5개 각 1개 · 중복 0 · ID 핀 조회 사용 :: per={exact} pinned={info["pinnedCount"]} dup={info["dupAny"]}')
        chk({'byNick 판짱 2': info['byNick'].get('판짱') == 2, 'byNick 나다 3': info['byNick'].get('나다') == 3,
             'known has 5': len(info['knownHas']) == 5},
            f'M ② 닉별 판짱 2 · 나다 3 :: byNick[판짱,나다]={info["byNick"].get("판짱")},{info["byNick"].get("나다")} known={len(info["knownHas"])}/5')
        drift = []
        for t in TARGETS:
            hits = info['per'].get(t['id'], [])
            if len(hits) != 1: drift.append((t['id'], 'count', len(hits))); continue
            h = hits[0]; exp_ms = int(datetime.fromisoformat(t['created']).timestamp() * 1000)
            checks = [h['nick'] == t['nick'], h['species'] == t['species'], h['scarf'] == t['scarf'],
                      abs(h['rot'] - t['rot']) < 0.001, abs(h['ix'] - t['x']) < 0.005, abs(h['iz'] - t['z']) < 0.005,
                      abs(h['cx'] - t['x']) < 0.01, abs(h['cz'] - t['z']) < 0.01, h['createdAt'] == exp_ms,
                      h['ownerId'] == t['owner'], h['hiddenAtVoteBoard'] is False, h['visible'] is True]
            if not all(checks): drift.append((t['id'], h, checks))
        chk({'all 12 fields match DB · visible': len(drift) == 0},
            f'M ③ 12개 필드 DB 원본 유지 + visible :: drift={json.dumps(drift, ensure_ascii=False)[:300]}')
        chk({'hiddenAtVoteBoard false (5)': all(info['per'][t['id']][0]['hiddenAtVoteBoard'] is False for t in TARGETS),
             'remoteOK true': info['remoteOK'] is True, 'loopErr null': info['loopErr'] is None},
            'M ④ 투표판 11m 가드 비충돌 · 서버 로드 OK · 루프 오류 없음')
        await pg.evaluate("() => { const W = window.__WT; W.teleport(0, 2); W.view.yaw = 0; W.view.pitch = 0.26; W.view.dist = 16; W.snapCamera(); }")
        await pg.wait_for_timeout(1500)
        await shot(pg, f'{OUT}/am34_plaza.png')
        print('ERRORS', json.dumps({'pageerror': errs[:5], 'console': cerr[:5], 'http_bad': http_bad[:5], 'writes_stubbed': len(WRITES)}, ensure_ascii=False), flush=True)
        chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(http_bad) == 0},
            'M ⑥ pageerror 0 / console error 0 / HTTP 4xx·5xx 0')
        await ctx.close()
        await br.close()

    # ---------- 2) 데스크톱 1280×800: 합본용 3패널 (별도 브라우저 — SwiftShader 컨텍스트 2개 동시 사용 시 바닥 텍스처 검게 깨짐 방지) ----------
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        ctx, pg, errs, cerr, http_bad = await setup_page(br, {'width': 1280, 'height': 800}, False)
        info2 = await pg.evaluate(INFO_JS, TARGETS)
        print('INFO_D', json.dumps({k: info2[k] for k in ('totalSnowmen', 'totalDucks', 'pinnedCount', 'dupAny', 'loopErr')}, ensure_ascii=False), flush=True)
        chk({'desktop: 5 pinned exactly once': info2['pinnedCount'] == 5 and all(len(info2['per'][t['id']]) == 1 for t in TARGETS)},
            'D ① 데스크톱에서도 대상 5개 각 1개')
        for (label, ids, px, pz, yaw, pitch, dist) in VIEWS:
            await apply_view(pg, px, pz, yaw, pitch, dist)
            proj = await pg.evaluate("""(T) => T.map(t => { const p = window.__WT.projectPoint(t.x, 1.2, t.z); return { id: t.id, x: p.x, y: p.y, z: p.z }; })""",
                [t for t in TARGETS if t['id'] in ids])
            sh = f'{OUT}/am34_d_{ids[0]}.png'
            await shot(pg, sh)
            ok = all(0.02 <= p['x'] <= 0.98 and 0.02 <= p['y'] <= 0.96 and p['z'] < 1 for p in proj)
            chk({'framed': ok}, f'D ② 합본 패널 [{label}] :: {json.dumps([{k: (round(v,3) if isinstance(v,(int,float)) else v) for k,v in p.items()} for p in proj], ensure_ascii=False)}')
            panels.append({'label': label, 'ids': ids, 'path': sh, 'proj': proj})
        print('ERRORS_D', json.dumps({'pageerror': errs[:5], 'console': cerr[:5], 'http_bad': http_bad[:5], 'writes_stubbed': len(WRITES)}, ensure_ascii=False), flush=True)
        chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(http_bad) == 0},
            'D ③ pageerror 0 / console error 0 / HTTP 4xx·5xx 0')
        await ctx.close()
        await br.close()
    comp = await compose(panels) if MODE == 'live' else None
    fails = [n for n, ok in FAILS if not ok]
    print('SUMMARY', json.dumps({'mode': MODE, 'ver': VER, 'total': len(FAILS), 'fail': len(fails), 'fails': fails}, ensure_ascii=False), flush=True)
    if comp: print('DOWNLOAD_SHOT', comp, flush=True)
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))

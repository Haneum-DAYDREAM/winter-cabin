import os, sys, re, json, asyncio, base64, threading, http.server, functools, time, urllib.parse
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
from PIL import Image

ROOT = '/workspace/work/haneum-winter-cabin-git'
VER = '20261231am80'
PORT = 8580
DL = '/workspace/downloads/'
TMP = '/workspace/tmp_am80/'
os.makedirs(TMP, exist_ok=True)
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
CFG = [
    {"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"},
    {"nickname": "birthday_2026", "species": "on", "created_at": "2026-12-19T03:20:32Z"},
    {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"},
    {"nickname": "popcorn_2026", "species": "off", "created_at": "2026-12-22T12:30:38Z"},
    {"nickname": "group_dance_2026", "species": "off", "created_at": "2026-12-22T12:30:59Z"},
    {"nickname": "anon_ball_2026", "species": "off@2026-12-21", "created_at": "2026-12-21T11:32:06Z"},
]


def _mk_arcade_rows():
    rows = []
    def add(game, score, nick, owner, lvl, ts='2026-12-29T12:00:00Z'):
        base = game.replace('cabin_', '')
        sp = {'v': 1, 'game': game, 'score': score}
        if game.startswith('cabin_'): sp['venue'] = 'cabin'
        if base == 'galaga': sp.update({'wave': lvl, 'combo': 0})
        elif base == 'pacman': sp.update({'stage': lvl, 'cookies': 120 + lvl * 10, 'ghosts': lvl})
        else: sp.update({'stars': lvl, 'meters': score // 10})
        rows.append({'id': f'arc_{game}_{nick}_{score}', 'nickname': nick[:12], 'species': json.dumps(sp), 'owner_id': owner, 'scarf': score, 'created_at': ts})
    gal = [(48200, '한음이바라기', 'o_a1', 4), (39100, '밤비즈1호', 'o_a2', 4), (27450, '별똥별', 'o_a3', 3), (21000, '겨울사슴', 'o_a4', 3),
           (15800, '코코아', 'o_a5', 2), (9800, '트리요정', 'o_a6', 2), (7400, '루돌프', 'o_a7', 2), (5200, '밤비즈2호', 'o_a8', 1),
           (3900, '눈사람', 'o_a9', 1), (2100, '산타', 'o_a10', 1), (1200, '첫눈', 'o_a11', 1), (30000, '승이(테스트)', 'omxdw1bhwqkcvsr26', 3),
           (500, '승이(테스트)', 'omxdw1bhwqkcvsr26', 1)]
    for sc, nk, ow, lv in gal: add('galaga', sc, nk, ow, lv)
    pac = [(18600, '쿠키몬스터', 'o_b1', 6), (12400, '유령사냥꾼', 'o_b2', 4), (8300, '와카와카', 'o_b3', 3), (4100, '미로탐험가', 'o_b4', 2),
           (1900, '파워펠렛', 'o_b5', 1), (9900, '승이(테스트)', 'omxdw1bhwqkcvsr26', 2), (3200, '승이(테스트)', 'omxdw1bhwqkcvsr26', 1)]
    for sc, nk, ow, lv in pac: add('pacman', sc, nk, ow, lv)
    jmp = [(22800, '점프왕', 'o_c1', 14), (19400, '하늘사슴', 'o_c2', 11), (15100, '별수집가', 'o_c3', 9), (12700, '런너', 'o_c4', 7),
           (9900, '뛰어', 'o_c5', 5), (8400, '뿌뇨', 'o_c6', 4), (6100, '두단점프', 'o_c7', 3), (4300, '한음이점프', 'o_c8', 2),
           (2200, '점프초보', 'o_c9', 1), (1100, '달리기', 'o_c10', 1), (600, '종종걸음', 'o_c11', 1), (300, '걷기', 'o_c12', 0)]
    for sc, nk, ow, lv in jmp: add('jump', sc, nk, ow, lv)
    # 🕹️ am66 — 1층 오두막 오락기 랭킹(별도 키 cabin_*) 모의 행 — 2층 랭킹과 섞이지 않아야 한다
    cgal = [(12500, '오두막갤러그왕', 'o_cg1', 5), (7300, '오두막손님', 'o_cg2', 2), (4100, '갤러그초보', 'o_cg3', 1), (30000, '승이(테스트)', 'omxdw1bhwqkcvsr26', 6)]
    cpac = [(9800, '오두막팩맨왕', 'o_cp1', 3), (5600, '쿠키사냥꾼', 'o_cp2', 2), (1200, '승이(테스트)', 'omxdw1bhwqkcvsr26', 1)]
    cjmp = [(15500, '오두막도약왕', 'o_cj1', 9), (6400, '오두막노루', 'o_cj2', 4), (2200, '한걸음', 'o_cj3', 1)]
    for sc, nk, ow, lv in cgal: add('cabin_galaga', sc, nk, ow, lv)
    for sc, nk, ow, lv in cpac: add('cabin_pacman', sc, nk, ow, lv)
    for sc, nk, ow, lv in cjmp: add('cabin_jump', sc, nk, ow, lv)
    rows.append({'id': 'arc_broken', 'nickname': '깨진행', 'species': '{not-json', 'owner_id': 'o_x', 'scarf': 999999, 'created_at': '2026-12-29T12:00:00Z'})
    rows.sort(key=lambda r: -r['scarf'])
    return rows

ARCADE_ROWS = _mk_arcade_rows()

_SRV = {}
def serve(port=PORT):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        h = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=ROOT))
        threading.Thread(target=h.serve_forever, daemon=True).start()
        _SRV[port] = h
        time.sleep(0.5)
    except OSError:
        pass

async def launch(p):
    return await p.chromium.launch(args=ARGS)

async def open_page(br, vp=None, mobile=False, owner='', query='', nick='승이(테스트)', date_script=None, ua=None, extra_init=None, timezone=None):
    kw = dict(viewport=vp or {'width': 1280, 'height': 800})
    if mobile:
        kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    if timezone:
        kw['timezone_id'] = timezone
    if ua:
        kw['user_agent'] = ua
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    errs, cerrs, bad, posts, bodies = [], [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('request', lambda r: posts.append(f'{r.method} {r.url.split("/")[-1][:50]}') if r.method in ('POST', 'PATCH', 'DELETE') else None)
    pg.on('request', lambda r: bodies.append(r.post_data or '') if (r.method in ('POST', 'PATCH') and '/rest/v1/' in r.url) else None)
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            # am80 — config 행은 mock 에도 저장을 반영 (cfgSync 20초 주기·다음 페이지 로드에서도 유지되게)
            try:
                if mt == 'DELETE' and 'kind=eq.config' in u:
                    mm = re.search(r'nickname=eq\.([^&]+)', u)
                    if mm:
                        key = urllib.parse.unquote(mm.group(1))
                        CFG[:] = [r for r in CFG if r.get('nickname') != key]
                elif mt == 'POST' and request.post_data:
                    data = json.loads(request.post_data)
                    if data.get('kind') == 'config' and data.get('nickname'):
                        CFG[:] = [r for r in CFG if r.get('nickname') != data['nickname']]
                        CFG.append({'nickname': data['nickname'], 'species': data.get('species'), 'created_at': data.get('created_at', '2026-12-31T00:00:00Z')})
            except Exception:
                pass
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.arcade_score' in u:
            await route.fulfill(status=200, body=json.dumps(ARCADE_ROWS), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    if extra_init:
        await pg.add_init_script(extra_init)
    if owner:
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    if date_script:
        await pg.add_init_script(date_script)
    url = f'http://127.0.0.1:{PORT}/index.html?{query}v={VER}' if query else f'http://127.0.0.1:{PORT}/index.html?v={VER}'
    await pg.goto(url, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2400)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', nick)
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(600)
    return ctx, pg, errs, cerrs, bad, posts, bodies

RENDER_JS = """(a) => { const W = window.__WT; const c = W.camera, r = W.renderer, s = W.scene;
  if (a.hideDeer) { try { W.deer.root.visible = false; } catch (e) {} }
  c.aspect = r.domElement.width / r.domElement.height; c.updateProjectionMatrix();
  const cp = Math.cos(a.pitch), sp = Math.sin(a.pitch);
  c.position.set(a.tx + Math.sin(a.yaw) * cp * a.dist, a.ty + sp * a.dist, a.tz + Math.cos(a.yaw) * cp * a.dist);
  c.lookAt(a.tx, a.ty, a.tz);
  c.updateMatrixWorld(true);
  try { r.render(s, c); } catch (e) { return 'ERR ' + String(e); }
  const url = r.domElement.toDataURL('image/png');
  if (a.hideDeer) { try { W.deer.root.visible = true; } catch (e) {} }
  return url; }"""

async def canvas_shot(pg, path, a, fov=None):
    old = None
    if fov:
        old = await pg.evaluate("() => window.__WT.camera.fov")
        await pg.evaluate("(f) => { const c = window.__WT.camera; c.fov = f; c.updateProjectionMatrix(); }", fov)
    await pg.wait_for_timeout(200)
    url = await pg.evaluate(RENDER_JS, a)
    await pg.wait_for_timeout(200)
    if fov:
        await pg.evaluate("(f) => { const c = window.__WT.camera; c.fov = f; c.updateProjectionMatrix(); }", old)
    if not url or url.startswith('ERR'):
        print('SHOT ERR', path, url); return
    raw = base64.b64decode(url.split(',', 1)[1])
    tmp = path + '.png'; open(tmp, 'wb').write(raw)
    Image.open(tmp).convert('RGB').save(path); os.remove(tmp)
    print('shot', path, flush=True)

def hcat(paths, out, pad=14, bg=(22, 24, 34), labels=None):
    ims = [Image.open(p).convert('RGB') for p in paths]
    h = max(i.height for i in ims); w = sum(i.width for i in ims) + pad * (len(ims) + 1)
    canvas = Image.new('RGB', (w, h + pad * 2), bg)
    x = pad
    for i in ims:
        canvas.paste(i, (x, pad)); x += i.width + pad
    canvas.save(out); print('composed', out, flush=True)

def vcat(paths, out, pad=14, bg=(22, 24, 34)):
    ims = [Image.open(p).convert('RGB') for p in paths]
    w = max(i.width for i in ims); h = sum(i.height for i in ims) + pad * (len(ims) + 1)
    canvas = Image.new('RGB', (w + pad * 2, h), bg)
    y = pad
    for i in ims:
        canvas.paste(i, (pad, y)); y += i.height + pad
    canvas.save(out); print('composed', out, flush=True)

MEASURE_JS = """() => {
  const T = window.__WT.taeyang, W = window.__WT.world;
  if (!T.root) return {err:'no root'};
  const room = (T.floor === 'attic') ? W.atticRoom : W.cabinRoom;
  const oy = (T.floor === 'attic') ? (W.atticOriginY||220) : (W.roomOriginY||120);
  T.root.updateMatrixWorld(true);
  const rw = T.root.matrixWorld.elements;
  const rx = rw[12], ry = rw[13], rz = rw[14];
  const yaw = T.yaw; const cs = Math.cos(yaw), sn = Math.sin(yaw);
  function toLocal(w) { const dx = w[0]-rx, dy = w[1]-ry, dz = w[2]-rz; return [cs*dx - sn*dz, dy, sn*dx + cs*dz]; }
  let mn = [1e9,1e9,1e9], mx = [-1e9,-1e9,-1e9];
  let wn = [1e9,1e9,1e9], wx2 = [-1e9,-1e9,-1e9];
  T.rig.traverse((o) => {
    if (!o.isMesh || !o.geometry) return;
    o.geometry.computeBoundingBox();
    const bb = o.geometry.boundingBox; if (!bb) return;
    const m = o.matrixWorld.elements;
    for (let i=0;i<8;i++) {
      const x = i&1 ? bb.max.x : bb.min.x, y = i&2 ? bb.max.y : bb.min.y, z = i&4 ? bb.max.z : bb.min.z;
      const wx = m[0]*x+m[4]*y+m[8]*z+m[12], wy = m[1]*x+m[5]*y+m[9]*z+m[13], wz = m[2]*x+m[6]*y+m[10]*z+m[14];
      const l = toLocal([wx,wy,wz]);
      for (let k=0;k<3;k++){ if (l[k]<mn[k]) mn[k]=l[k]; if (l[k]>mx[k]) mx[k]=l[k]; }
      const v = [wx, wy - oy, wz];
      for (let k=0;k<3;k++){ if (v[k]<wn[k]) wn[k]=v[k]; if (v[k]>wx2[k]) wx2[k]=v[k]; }
    }
  });
  const pc = W.petCorners[T.floor];
  return {
    floor: T.floor, sleeping: !!T.sleeping, idleAct: T.idleAct, mode: T.mode,
    root: [+T.root.position.x.toFixed(3), +T.root.position.y.toFixed(3), +T.root.position.z.toFixed(3)], yaw: +yaw.toFixed(3),
    headY: +T.head.position.y.toFixed(3), rigY: +T.rig.position.y.toFixed(3),
    sleepSpot: T.sleepSpot ? {kind:T.sleepSpot.kind, x:T.sleepSpot.x, z:T.sleepSpot.z, top:T.sleepSpot.top} : null,
    cushionPos: pc.cushionPos ? [+pc.cushionPos.x.toFixed(3), +pc.cushionPos.z.toFixed(3)] : null, cushionTop: pc.cushionTop, cushionR: pc.cushionRadius,
    sunPos: pc.sunCushionPos ? [+pc.sunCushionPos.x.toFixed(3), +pc.sunCushionPos.z.toFixed(3)] : (W.atticTaeyangCorner && W.atticTaeyangCorner.sunCushionPos ? [+W.atticTaeyangCorner.sunCushionPos.x.toFixed(3), +W.atticTaeyangCorner.sunCushionPos.z.toFixed(3)] : null),
    sunTop: pc.sunCushionTop, sunR: pc.sunCushionRadius,
    bboxLocal: { min: mn.map(v=>+v.toFixed(3)), max: mx.map(v=>+v.toFixed(3)), center: [0,1,2].map(k=>+((mn[k]+mx[k])/2).toFixed(3)) },
    bboxRoom: { min: wn.map(v=>+v.toFixed(3)), max: wx2.map(v=>+v.toFixed(3)), center: [0,2].map(k=>+((wn[k]+wx2[k])/2).toFixed(3)), c3: [0,1,2].map(k=>+((wn[k]+wx2[k])/2).toFixed(3)) },
    zzz: (window.__WT.taeyangZzzCount ? window.__WT.taeyangZzzCount() : null),
  };
}"""

async def force_sleep(pg, kind=None, wait_full=True):
    await pg.evaluate("""(kind) => { const W=window.__WT; W.taeyang.task=null; W.taeyang.petT=-1;
        W.taeyangPut(W.taeyang.root.position.x, W.taeyang.root.position.z, 0);
        return kind ? W.taeyangSleepNowAt(kind) : W.taeyangSleepNow(); }""", kind)
    st = None
    for _ in range(120):
        st = await pg.evaluate("() => window.__WT.taeyangState()")
        if st.get('sleeping') and st.get('headY', 1) < 0.585: break
        await pg.wait_for_timeout(400)
    return st

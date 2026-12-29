import os, sys, json, asyncio, time, hashlib, urllib.request, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am62')
from am62_util import *
from PIL import Image

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261230am62'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:400] if info != '' else ''), flush=True)


def md5_url(u, tries=10):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + '?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(6)
    return None


def md5_file(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


async def wait_js(pg, js, timeout=8, step=0.2, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last: return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def pose_click(pg):
    # handlePoseTap 의 550ms 디바운스 회피 (연속 클릭 간격 확보)
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => document.getElementById('ctx-pose').click()")
    await pg.wait_for_timeout(650)


async def main():
    local = '/workspace/work/haneum-winter-cabin-git/'
    for f in ['index.html', 'main.js', 'world.js']:
        lv = md5_url(LIVE + f)
        lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})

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
    chk('라이브 캐시버스트: index.html → main.js?v=20261230am62 → world.js?v=20261230am62 로드',
        any('main.js?v=20261230am62' in u for u in reqs) and any('world.js?v=20261230am62' in u for u in reqs), reqs[:4])
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2600)
    st = await pg.evaluate("""() => { const W = window.__WT, w = W.world;
      return { hs: w.cabinHammocks.map(h => ({ idx: h.idx, side: h.side, pos: [+h.pos.x.toFixed(1), +h.pos.z.toFixed(1)], lieY: +h.liePos.y.toFixed(2) })),
        seats: w.cabinCozy.seats.map(s => ({ idx: s.idx, kind: s.kind, x: s.x, z: s.z, seatY: s.seatY })),
        hc: w.cabinHammock === w.cabinHammocks[0], frames: (w.roomFrames||[]).length,
        amb: w.roomAmbLight ? w.roomAmbLight.color.getHexString() : null }; }""")
    chk('라이브: 1층 해먹 4개 (기존+신규 3) · 좌석 6석 (쿠션4·빈백2) · 기존 하위 호환·액자 9개·조명 ffc98c 유지',
        len(st['hs']) == 4 and [h['pos'] for h in st['hs']] == [[-23.9, -9.8], [-23.9, 11.4], [23.9, -11.4], [23.9, 11.4]]
        and [h['side'] for h in st['hs']] == ['west', 'west', 'east', 'east'] and all(abs(h['lieY'] - 121.81) < 0.01 for h in st['hs'])
        and len(st['seats']) == 6 and [s['kind'] for s in st['seats']] == ['cushion'] * 4 + ['beanbag'] * 2 and st['hc'] and st['frames'] == 9 and st['amb'] == 'ffc98c', st)

    # 동쪽 남 해먹(idx3) 눕기 → 흔들기 → 일어나기
    await pg.evaluate("() => { const W=window.__WT; W.player.pos.set(21.6, 120.04, 11.4); W.player.baseY = 120.04; W.deer.root.position.copy(W.player.pos); }")
    await pg.wait_for_timeout(500)
    lbl = await wait_js(pg, "() => { const p = window.__WT.cabinPoseInfo(); return (p.ctxShow && p.ctxLbl === '해먹에 눕기') ? p.ctxLbl : null; }", 6)
    await pose_click(pg)
    a = await wait_js(pg, "() => { const p = window.__WT.cabinPoseInfo(); return (p.pose === 'chammock' && p.hIdx === 3 && p.swingShow) ? p : null; }", 6) or await pg.evaluate("() => window.__WT.cabinPoseInfo()")
    await pg.evaluate("() => document.getElementById('ctx-hammock-swing').click()")
    h3 = await wait_js(pg, "() => { const H = window.__WT.cabinHammocksInfo()[3]; return (H.active && Math.abs(H.theta) > 0.02) ? H : null; }", 6)
    await pose_click(pg)
    up = await wait_js(pg, "() => !window.__WT.state.roomPose", 5)
    chk('라이브: 해먹 idx3 [해먹에 눕기] → 눕기(카메라 -0.98) → [흔들기] 진자 스윙(active·theta) → [일어나기]',
        lbl == '해먹에 눕기' and a['pose'] == 'chammock' and abs(a['viewYaw'] + 0.98) < 0.02 and h3 and abs(h3['theta']) > 0.02 and up, {'lbl': lbl, 'a_pose': a['pose'], 'viewYaw': a['viewYaw'], 'h3': h3})

    # 빈백 idx4 앉기 → 일어나기
    await pg.evaluate("() => { const W=window.__WT; W.player.pos.set(18.6, 120.04, 15.0); W.player.baseY = 120.04; W.deer.root.position.copy(W.player.pos); }")
    await pg.wait_for_timeout(500)
    lbl2 = await wait_js(pg, "() => { const p = window.__WT.cabinPoseInfo(); return (p.ctxShow && p.ctxLbl === '빈백에 앉기') ? p.ctxLbl : null; }", 6)
    await pose_click(pg)
    s4 = await wait_js(pg, "() => { const p = window.__WT.cabinPoseInfo(); return (p.pose === 'cseat' && p.sIdx === 4) ? p : null; }", 6) or await pg.evaluate("() => window.__WT.cabinPoseInfo()")
    await pose_click(pg)
    up2 = await wait_js(pg, "() => !window.__WT.state.roomPose", 5)
    chk('라이브: 빈백 idx4 [빈백에 앉기] → 착석(17.5,120.72,14.2) → [일어나기]', lbl2 == '빈백에 앉기' and s4['pose'] == 'cseat' and abs(s4['pos'][1] - 120.72) < 0.05 and up2, {'lbl2': lbl2, 'pos': s4['pos']})

    chk('라이브 콘솔 pageerror=0 · console error=0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    fails = [r for r in RES if not r[1]]
    print('\n==== am62 LIVE SUMMARY: %d/%d PASS, %d FAIL ====' % (len(RES) - len(fails), len(RES), len(fails)), flush=True)
    for f in fails: print('FAILED:', f[0], '|', str(f[2])[:400], flush=True)
    await ctx.close(); await br.close(); await p.stop()
    sys.exit(0 if not fails else 1)


asyncio.run(main())

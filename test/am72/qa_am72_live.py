"""am72 라이브 스모크 — 배포본이 main.js?v=20261230am72 로드 · 광장 전광판 탭이 채널 전환(tv_sync)을 내보내지 않음 확인
usage: python3 test/am71/qa_am71_live.py
- 라이브(https://haneum-daydream.github.io/winter-cabin/) 에 승이(테스트)1 한 컨텍스트로 접속.
- REST(/rest/v1)는 목(mock) — 실서버 DB 저장 0.
"""
import os, sys, json, asyncio, time, random, string
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')
from playwright.async_api import async_playwright

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261230am72'
TMP = '/workspace/tmp_am72/'
os.makedirs(TMP, exist_ok=True)
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
CFG = [
    {'id': 'config_edit_public_2026', 'nickname': 'edit_public_2026', 'species': 'on', 'created_at': '2026-12-22T12:31:00Z'},
    {'id': 'config_group_dance_2026', 'nickname': 'group_dance_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:59Z'},
    {'id': 'config_popcorn_2026', 'nickname': 'popcorn_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:38Z'},
    {'id': 'cfg_concert_2026', 'nickname': 'concert_2026', 'species': 'on', 'created_at': '2026-12-21T16:52:26Z'},
    {'id': 'config_birthday_2026', 'nickname': 'birthday_2026', 'species': 'on', 'created_at': '2026-12-19T03:20:32Z'},
]
RESULTS = []


def chk(name, ok, info=''):
    RESULTS.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (('  | ' + str(info)[:400]) if info != '' else ''), flush=True)


async def main():
    writes, errs, cerrs = [], [], []
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        pg.set_default_timeout(60000)
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)

        async def route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
                writes.append(f'{mt} {u.split("/")[-1][:80]}')
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u and 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()

        await pg.route('**/rest/v1/**', route)
        owner = 'om' + 'z' + ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(14))
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
        await pg.goto(f'{LIVE}?v={VER}&nc={int(time.time())}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(1800)
        srcs = await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('main.js'))")
        chk('라이브 · index.html 이 main.js?v=20261230am72 로드', any('main.js?v=20261230am72' in s for s in srcs), json.dumps(srcs))
        try:
            if await pg.is_visible('#gift-notice.on'):
                await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)1')
                await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception as e:
            print('intro err', str(e)[:120])
        for _ in range(90):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
                break
            await pg.wait_for_timeout(1000)
        await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
        await pg.wait_for_timeout(1000)
        joined = False
        for _ in range(40):
            r = await pg.evaluate("() => window.__WT.rt()")
            if r.get('joined'):
                joined = True
                break
            await pg.wait_for_timeout(500)
        chk('라이브 · Realtime join 성공', joined, json.dumps(await pg.evaluate("() => window.__WT.rt()"), ensure_ascii=False))
        st = await pg.evaluate("() => window.__WT.tvState()")
        chk('라이브 · 전광판 채널 재생 중 (tvState.idx != null)', st.get('idx') is not None, json.dumps(st))
        await pg.evaluate("() => { window.__WT._bcLog = []; }")
        await pg.wait_for_timeout(8000)
        log = await pg.evaluate("() => (window.__WT._bcLog || []).map(x => x.ev)")
        npos = sum(1 for e in log if e == 'pos')
        nts = sum(1 for e in log if e == 'tv_sync')
        chk('라이브 · 일반 접속 8초간 tv_sync 0건', nts == 0, json.dumps({'tv_sync': nts, 'pos': npos, 'events': log[:20]}, ensure_ascii=False))
        chk('라이브 · 8초간 pos 정상 송신', npos >= 1, str(npos))
        # 전광판 앞으로 이동해 화면 가장자리(uv 0.06)·가운데 톡 → tv_sync 방송/채널 변경 없음 (라이브 배포본 검증)
        await pg.evaluate("""async () => {
            const THREE = await import('./three.module.min.js');
            window.__p = { rays: new THREE.Raycaster(),
              uvPoint(u, v) { const tb = window.__WT.world.tiktokBoard; const q = tb.screenQuadWorld();
                const top = q[0].clone().lerp(q[1], u), bot = q[3].clone().lerp(q[2], u); return top.lerp(bot, v); },
              probe(u, v) { const W = window.__WT; const p = this.uvPoint(u, v); const ndc = p.clone().project(W.camera);
                const x = (ndc.x * 0.5 + 0.5) * innerWidth, y = (-ndc.y * 0.5 + 0.5) * innerHeight;
                this.rays.setFromCamera(new THREE.Vector2(ndc.x, ndc.y), W.camera);
                const h = this.rays.intersectObjects([W.world.tiktokBoard.group], true)[0];
                return { x: +x.toFixed(1), y: +y.toFixed(1), inView: x >= 0 && x < innerWidth && y >= 0 && y < innerHeight && ndc.z < 1,
                         first: h ? (h.object === W.world.tiktokBoard.screenMesh ? 'screen' : 'other') : 'none' };
              } };
        }""")
        await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const ny = tb.group.rotation.y;
            const nx = Math.sin(ny), nz = Math.cos(ny); const p = tb.pos; let dir = 1;
            if (Math.hypot(p.x + nx * 4.2, p.z + nz * 4.2) > Math.hypot(p.x - nx * 4.2, p.z - nz * 4.2)) dir = -1;
            const px = p.x + nx * dir * 4.2, pz = p.z + nz * dir * 4.2;
            W.player.pos.x = px; W.player.pos.z = pz;
            const yaw = Math.atan2(-(p.x - px), -(p.z - pz));
            W.view.yaw = yaw; W.view.pitch = 0.0; W.view.dist = 9.0; }""")
        await pg.wait_for_timeout(1500)
        async def probe_u(u):
            for v in (0.55, 0.65, 0.75, 0.45, 0.85, 0.35):
                p = await pg.evaluate("(a) => window.__p.probe(a[0], a[1])", [u, v])
                if p.get('inView') and p.get('first') == 'screen':
                    return p
            return None
        pc = await probe_u(0.5)
        chk('라이브 · 전광판 가운데 프로브', pc is not None, json.dumps(pc))
        if pc:
            await pg.evaluate("() => { window.__WT._bcLog = []; }")
            for _try in range(3):
                pc = await probe_u(0.5) or pc
                await pg.mouse.click(pc['x'], pc['y']); await pg.wait_for_timeout(900)
                s1 = await pg.evaluate("() => window.__WT.tvState()")
                if s1.get('muted') is False:
                    break
                await pg.wait_for_timeout(600)
            t1 = await pg.evaluate("() => { const t = document.getElementById('toast'); return { toast: t ? t.textContent : '', show: !!(t && t.classList.contains('show')), open: window.__WT.tvState().open, outSofa: window.__WT.state.outSofa, dist: (() => { const W = window.__WT; const tb = W.world.tiktokBoard; return Math.hypot(W.player.pos.x - tb.pos.x, W.player.pos.z - tb.pos.z); })() }; }")
            print('   [live center tap]', pc, t1, flush=True)
            chk('라이브 · 가운데 톡 → 소리 켜짐(음소거 아님)', s1.get('muted') is False, json.dumps({k: s1.get(k) for k in ('idx','muted','paused','open','autoplayBlocked','soundByUser','readyState')}))
            pe = await probe_u(0.06)
            chk('라이브 · 전광판 왼쪽 가장자리 프로브', pe is not None, json.dumps(pe))
            if pe:
                await pg.mouse.click(pe['x'], pe['y']); await pg.wait_for_timeout(900)
                s2 = await pg.evaluate("() => window.__WT.tvState()")
                bcl = await pg.evaluate("() => (window.__WT._bcLog||[]).filter(x=>x.ev==='tv_sync').map(x=>x.p)")
                chk('라이브 · 왼쪽 가장자리 톡 → 채널 그대로·tv_sync 방송 0건', s2.get('idx') == s1.get('idx') and len(bcl) == 0, json.dumps({'before': s1.get('idx'), 'after': s2.get('idx'), 'tv_sync': bcl}, ensure_ascii=False))
                await pg.evaluate("() => window.__WT.closeTvSheet()")
        chk('라이브 · pageerror 없음', len(errs) == 0, errs[:3])
        rt_errs = [e for e in cerrs if 'websocket' in e.lower() or 'realtime' in e.lower() or 'wss://' in e.lower()]
        chk('라이브 · WebSocket/Realtime 콘솔 에러 없음', len(rt_errs) == 0, rt_errs[:4])
        print('  writes(mock):', writes[:6], flush=True)
        await ctx.close()
        await br.close()
    print('\nSUMMARY', sum(1 for _, ok, _ in RESULTS if ok), '/', len(RESULTS), ' PASS')
    json.dump([{'name': n, 'ok': ok, 'info': str(i)[:400]} for n, ok, i in RESULTS], open(f'{TMP}qa_am72_live_result.json', 'w'), ensure_ascii=False, indent=1)
    return 0 if all(ok for _, ok, _ in RESULTS) else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))

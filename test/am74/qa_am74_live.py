"""am74 라이브 스모크 — 배포본이 main.js?v=20261231am74 로드 · 매트 4·5 90도 회전(북쪽 머리) · 눕기 확인
usage: python3 test/am74/qa_am74_live.py
- 라이브(https://haneum-daydream.github.io/winter-cabin/) 에 승이(테스트)1 한 컨텍스트로 접속.
- REST(/rest/v1)는 목(mock) — 실서버 DB 저장 0.
"""
import os, sys, json, asyncio, time, random, string
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')
from playwright.async_api import async_playwright

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261231am74'
TMP = '/workspace/tmp_am74/'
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
    writes, errs, cerrs, bad = [], [], [], []
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        pg.set_default_timeout(60000)
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
        pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and 'haneum-daydream.github.io' in r.url else None)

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
        owner = 'om' + ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(20))
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
        await pg.goto(f'{LIVE}?v={VER}&nc={int(time.time())}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        srcs = await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('main.js'))")
        chk('라이브 · index.html 이 main.js?v=20261231am74 로드', any('main.js?v=20261231am74' in s for s in srcs), json.dumps(srcs))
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
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
        try:
            await pg.evaluate("() => { if (window.__atticArcadeNotice && window.__atticArcadeNotice.isOpen()) window.__atticArcadeNotice.hide(); }")
        except Exception:
            pass
        inv = await pg.evaluate("""() => { const w=window.__WT.world, JJ=w.atticJjimRoom;
          return { mats: (w.atticJjimMats||[]).map(m => ({ idx:m.idx, x:+m.x.toFixed(2), z:+m.z.toFixed(2), color:'#'+m.color.toString(16).padStart(6,'0'), ry:+m.group.rotation.y.toFixed(4), yaw:m.lie.yaw, zOff:m.lie.zOff, xOff:m.lie.xOff })),
            plats: (JJ && JJ.plats || []).map(p => ({ lx0:p.lx0, lx1:p.lx1, lz0:p.lz0, lz1:p.lz1, y:p.y })),
            deck: (() => { const g=w.atticJjim && w.atticJjim.group; let d=null, t=null; if (g) g.traverse(o => { if (o.name==='jjimWestDeck') d=o; if (o.name==='jjimWestDeckTop') t=o; });
              if (!d) return null; d.updateMatrixWorld(true); const b=new (d.geometry.boundingBox ? Object : Object)(); d.geometry.computeBoundingBox(); const bb=d.geometry.boundingBox; const m=d.matrixWorld.elements;
              const out={x0:1e9,x1:-1e9,z0:1e9,z1:-1e9}; for (let i=0;i<8;i++){ const x=i&1?bb.max.x:bb.min.x, z=i&4?bb.max.z:bb.min.z; const wx=m[0]*x+m[8]*z+m[12], wz=m[2]*x+m[10]*z+m[14]; if(wx<out.x0)out.x0=wx; if(wx>out.x1)out.x1=wx; if(wz<out.z0)out.z0=wz; if(wz>out.z1)out.z1=wz; }
              return { x0:+out.x0.toFixed(2), x1:+out.x1.toFixed(2), z0:+out.z0.toFixed(2), z1:+out.z1.toFixed(2), top: !!t }; })() }; }""")
        mats = inv['mats']
        chk('라이브 · 매트 4 (-37.48, 7.65) #bcd9ee · 5 (-39.52, 7.65) #f4c8d6 · group rotation.y +π/2 · 눕기 yaw 0 · zOff 0.18 · xOff 0',
            len(mats) == 6 and [(m['idx'], m['x'], m['z'], m['color']) for m in mats[4:]] == [(4, -37.48, 7.65, '#bcd9ee'), (5, -39.52, 7.65, '#f4c8d6')]
            and all(abs(m['ry'] - 1.5708) < 0.001 and abs(m['yaw']) < 0.01 and abs(m['zOff'] - 0.18) < 0.01 and abs(m['xOff']) < 0.01 for m in mats[4:])
            and all(m['ry'] == 0 and abs(m['yaw'] + 1.5708) < 0.01 and abs(m['xOff'] + 0.18) < 0.01 and abs(m['zOff']) < 0.01 for m in mats[:4]),
            json.dumps(mats))
        dk = inv['deck'] or {}
        chk('라이브 · 서쪽 연장 평상 90도 회전(jjimWestDeck x -40.55~-36.45 · z 6.2~9.1 · Top 있음) · plats 2개(연장 lx -6.2~-3.3 · lz 10.45~14.55)',
            dk and abs(dk['x0'] + 40.55) < .03 and abs(dk['x1'] + 36.45) < .03 and abs(dk['z0'] - 6.2) < .03 and abs(dk['z1'] - 9.1) < .03 and dk['top']
            and len(inv['plats']) == 2 and abs(inv['plats'][1]['lx0'] + 6.2) < .01 and abs(inv['plats'][1]['lx1'] + 3.3) < .01 and abs(inv['plats'][1]['lz0'] - 10.45) < .01 and abs(inv['plats'][1]['lz1'] - 14.55) < .01,
            json.dumps({'deck': dk, 'plats': inv['plats']}))

        LIE = """(i) => { const W=window.__WT; const d=W.deer.root; const q=d.quaternion.clone(); const v=d.position.clone().set(0,1,0).applyQuaternion(q);
          const m=W.world.atticJjimMats[i]; m.group.updateMatrixWorld(true); let pil=null;
          m.group.traverse(o => { if (o.isMesh && o.geometry && o.geometry.type==='CylinderGeometry' && o.geometry.parameters && Math.abs((o.geometry.parameters.radiusTop||0)-0.135)<1e-4) { const w=o.position.clone(); o.getWorldPosition(w); pil=[w.x,w.z]; } });
          const c=W.camera.position; return { pose:W.state.roomPose, idx:W.state._jjimMatIdx, head:[+v.x.toFixed(3),+v.y.toFixed(3),+v.z.toFixed(3)], root:[+d.position.x.toFixed(2),+d.position.z.toFixed(2)], pillow:pil, cam:[+c.x.toFixed(1),+c.z.toFixed(1)] }; }"""
        res = {}
        for i, sx in ((4, -37.48), (5, -39.52)):
            await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(200)
            await pg.evaluate("([x]) => { const W=window.__WT; W.atticSeed(x, 7.65, 0); }", [sx]); await pg.wait_for_timeout(200)
            near = await pg.evaluate("() => window.__WT.atticNearPose()")
            r = await pg.evaluate("(i) => window.__WT.atticPoseToggle('jjimmat', i)", i); await pg.wait_for_timeout(900)
            lie = await pg.evaluate(LIE, i)
            good = (near and near.get('mode') == 'jjimmat' and near.get('idx') == i and r is True and lie['pose'] == 'jjimmat' and lie['idx'] == i
                    and lie['head'][2] < -0.8 and abs(lie['head'][0]) < 0.15 and abs(lie['root'][0] - sx) < 0.01 and abs(lie['root'][1] - 7.83) < 0.01
                    and lie['pillow'] and abs(lie['pillow'][0] - sx) < 0.02 and abs(lie['pillow'][1] - 6.63) < 0.02
                    and -45 <= lie['cam'][0] <= -25.6 and 5.0 <= lie['cam'][1] <= 19.8)
            res[i] = {'near': near, 'r': r, 'lie': lie, 'good': good}
        chk('라이브 · 매트 4·5 앞 → jjimmat:4/5 판정 · 눕기 성공 · 머리 방향 북쪽(head.z<-0.8) · 루트 (-37.48/-39.52, 7.83) · 목베개 (-37.48/-39.52, 6.63) 일치 · 카메라 방 안',
            all(v['good'] for v in res.values()), json.dumps(res, ensure_ascii=False))
        await pg.evaluate("() => { const W=window.__WT; if (W.state.roomPose) W.atticPoseToggle(); }"); await pg.wait_for_timeout(300)
        # 라이브 화면 캡처 (매트 4·5 보이게)
        await pg.evaluate("""() => { const W=window.__WT; W.atticSeed(-37.0, 12.0, 0); W.player.yaw = 0; W.player.targetYaw = 0; W.view.yaw = 0.22; W.view.pitch = 0.46; W.view.dist = 15.0; }""")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=TMP + 'live_am74.png')
        chk('라이브 · 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, json.dumps({'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]}))
        chk('라이브 · REST 목 — 실 DB 저장은 전부 모의응답(201)', True, json.dumps(writes[:5]))
        await ctx.close(); await br.close()
    npass = sum(1 for _, ok, _ in RESULTS if ok); nfail = len(RESULTS) - npass
    print('\n==== am74 LIVE: %d PASS / %d FAIL ====' % (npass, nfail), flush=True)
    for n, ok, info in RESULTS:
        if not ok: print('FAILED:', n, str(info)[:300])
    sys.exit(0 if nfail == 0 else 1)

asyncio.run(main())

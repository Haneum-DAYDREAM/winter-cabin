import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
from PIL import Image
import statistics
PORT = 8609; LVER = '20270102am100'
OUT = HERE + '/sweep/'; os.makedirs(OUT, exist_ok=True)

def judge(path):
    im = Image.open(path).convert('RGB').resize((98, 211))
    px = list(im.getdata())
    n = len(px)
    lum = [0.2126 * r + 0.7152 * g + 0.0722 * b for (r, g, b) in px]
    dark = sum(1 for v in lum if v < 16) / n
    # 대표 색 하나가 화면 대부분(>94%)인지 = 벽/천장이 카메라를 덮음
    q = {}
    for (r, g, b) in px:
        k = (r // 32, g // 32, b // 32); q[k] = q.get(k, 0) + 1
    dom = max(q.values()) / n
    # 상단 60% (UI 제외 구역)만 다시
    return {'dark': round(dark, 2), 'dom': round(dom, 2), 'mean': round(sum(lum) / n, 1),
            'blocked': bool(dark > 0.55 or dom > 0.86)}

async def boot(p):
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u: await route.continue_(); return
        if mt in ('POST', 'PATCH', 'DELETE'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul', has_touch=True)
    pg = await ctx.new_page()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam100swp01');localStorage.setItem('wt_nick','승이(테스트)');localStorage.setItem('wt_joined','1');")
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={LVER}', wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    for _ in range(80):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(700)
    await pg.wait_for_timeout(500)
    return br, ctx, pg

async def sit_and_shot(pg, name, x, z, y, log, kind=''):
    E = pg.evaluate
    # 1) 텔레포트 → ctx-pose(앉기) 뜨면 클릭
    await E("(a) => { const p = window.__WT.coverApi().player.pos; p.set(a[0], a[2], a[1]); }", [x, z, y])
    await pg.wait_for_timeout(450)
    st0 = await E("() => ({ show: document.getElementById('ctx-pose').classList.contains('show'), lbl: (document.querySelector('#ctx-pose .lbl') || {}).textContent || '' })")
    if st0['show']:
        await E("() => document.getElementById('ctx-pose').click()")
        await pg.wait_for_timeout(600)
    pose = await E("() => ({ pose: window.__WT.cabinPoseInfo().pose, yaw: window.__WT.cabinPoseInfo().viewYaw })")
    # 2) 카메라가 자리 잡게 한 프레임씩 진행
    await E("() => window.__WT.debugStep(18, 0.05)")
    await pg.wait_for_timeout(500)
    pose2 = await E("() => ({ pose: window.__WT.cabinPoseInfo().pose, yaw: +(window.__WT.cabinPoseInfo().viewYaw || 0) })")
    p = OUT + name + '.png'
    await pg.screenshot(path=p)
    j = judge(p)
    lost = await E("() => { try { return window.__WT.coverApi().renderer.getContext().isContextLost(); } catch (e) { return null; } }")
    rec = {'name': name, 'kind': kind, 'pose': pose2['pose'], 'viewYaw': pose2['yaw'], 'btn': st0, **j, 'ctxLost': lost}
    log.append(rec); print('SEAT', json.dumps(rec, ensure_ascii=False), flush=True)
    # 3) 일어나기 — ctx-pose(일어나기) 있으면 클릭, 없으면(숨김) 점프
    st1 = await E("() => ({ show: document.getElementById('ctx-pose').classList.contains('show'), lbl: (document.querySelector('#ctx-pose .lbl') || {}).textContent || '' })")
    if st1['show'] and ('일어' in st1['lbl'] or '나가' in st1['lbl'] or '그만' in st1['lbl']):
        await E("() => document.getElementById('ctx-pose').click()")
    elif pose2['pose']:
        await pg.keyboard.press('Space')
        await pg.wait_for_timeout(300)
        pp = await E("() => window.__WT.cabinPoseInfo().pose")
        if pp:
            await pg.keyboard.press('Space'); await pg.wait_for_timeout(300)
    await pg.wait_for_timeout(500)
    left = await E("() => window.__WT.cabinPoseInfo().pose")
    if left:
        # 강제 정리(다음 자리 측정을 위해)
        await E("() => { try { window.__WT.cabinSeatSit(window.__WT.cabinPoseInfo().sIdx); } catch (e) {} }")
        await pg.keyboard.press('Space'); await pg.wait_for_timeout(350)
    return rec

async def main():
    serve(PORT); log = []
    async with async_playwright() as p:
        # ---------------- 1층
        br, ctx, pg = await boot(p); E = pg.evaluate
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2000)
        seats = await E("() => window.__WT.cabinSeatsInfo()")
        for s in seats:
            await sit_and_shot(pg, f'1f_cushion{s["idx"]}_{s["kind"]}', s['x'], s['z'], 120.04, log, s['kind'])
        # 해먹 4개
        hms = await E("() => window.__WT.cabinHammocksInfo()")
        for hm in hms:
            await E("(i) => window.__WT.cabinHammockPose(i)", hm['idx']); await pg.wait_for_timeout(600)
            pose = await E("() => window.__WT.cabinPoseInfo().pose")
            await E("() => window.__WT.debugStep(14, 0.05)"); await pg.wait_for_timeout(450)
            p = OUT + f'1f_hammock{hm["idx"]}.png'; await pg.screenshot(path=p); j = judge(p)
            rec = {'name': f'1f_hammock{hm["idx"]}', 'kind': 'chammock', 'pose': pose, **j}; log.append(rec); print('SEAT', json.dumps(rec, ensure_ascii=False), flush=True)
            await E("() => window.__WT.cabinHammockPose && document.getElementById('ctx-pose').classList.contains('show') && document.getElementById('ctx-pose').click()")
            await pg.wait_for_timeout(400)
            if await E("() => window.__WT.cabinPoseInfo().pose"):
                await pg.keyboard.press('Space'); await pg.wait_for_timeout(400)
        # 소파/의자/침대/피아노 — 좌표 목록
        targets = await E("""() => { const w = window.__WT.world; const out = [];
          if (w.roomSofaSeats) out.push(['1f_sofa_east', w.roomSofaSeats[1].x, w.roomSofaSeats[1].z, 'sofa']);
          if (w.roomTVSofaSeats) out.push(['1f_sofa_tv', w.roomTVSofaSeats[1].x, w.roomTVSofaSeats[1].z, 'tvsofa']);
          if (w.roomNSofaSeats) out.push(['1f_sofa_north', w.roomNSofaSeats[1].x, w.roomNSofaSeats[1].z, 'nsofa']);
          if (w.roomChairs && w.roomChairs.length) { out.push(['1f_chair_roundtable_0', w.roomChairs[0].pos.x + 0.9, w.roomChairs[0].pos.z + 0.9, 'chair']); out.push(['1f_chair_roundtable_6', w.roomChairs[6].pos.x + 0.9, w.roomChairs[6].pos.z + 0.9, 'chair']); }
          if (w.roomBedPos) out.push(['1f_bed', w.roomBedPos.x + 2.3, w.roomBedPos.z, 'bed']);
          if (w.roomPianoPos) out.push(['1f_piano', w.roomPianoPos.x + 1.2, w.roomPianoPos.z + 1.0, 'piano']);
          return out; }""")
        for (nm, x, z, kd) in targets:
            await sit_and_shot(pg, nm, x, z, 120.04, log, kd)
        await ctx.close(); await br.close()

        # ---------------- 2층 다락방
        br, ctx, pg = await boot(p); E = pg.evaluate
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1500)
        await E("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2000)
        await E("() => { try { window.__atticArcadeNotice && window.__atticArcadeNotice.hide(); } catch (e) {} }")
        oy = await E("() => window.__WT.world.atticOriginY")
        kinds = await E("""() => { const w = window.__WT.world; return { cushions: (w.atticCushions || []).length, hammocks: (w.atticHammocks || []).length, beds: (w.atticBeds || []).length, jjim: (w.atticJjimMats || []).length, chair: !!w.atticChairSeat, kotatsu: !!w.atticKotatsu }; }""")
        print('ATTIC', json.dumps(kinds), flush=True)
        for i in range(kinds['cushions']):
            inf = await E("(i) => window.__WT.atticSeatInfo('cushion', i)", i)
            if not inf: continue
            await sit_and_shot(pg, f'2f_cushion{i}', inf['x'] + 0.72, inf['z'] + 0.72, oy + 0.04, log, 'cushion')
        if kinds['chair']:
            inf = await E("() => window.__WT.atticSeatInfo('chair', -1)")
            await sit_and_shot(pg, '2f_chair', inf['x'] + 0.9, inf['z'] + 0.9, oy + 0.04, log, 'chair')
        for i in range(kinds['hammocks']):
            inf = await E("(i) => window.__WT.atticSeatInfo('hammock', i)", i)
            if inf: await sit_and_shot(pg, f'2f_hammock{i}', inf['x'] + 1.0, inf['z'] + 1.0, oy + 0.04, log, 'hammock')
        for i in range(kinds['beds']):
            inf = await E("(i) => window.__WT.atticSeatInfo('bed', i)", i)
            if inf: await sit_and_shot(pg, f'2f_bed{i}', inf['x'] + 1.6, inf['z'] + 1.2, oy + 0.04, log, 'bed')
        for i in range(kinds['jjim']):
            inf = await E("(i) => window.__WT.atticSeatInfo('jjimmat', i)", i)
            if inf: await sit_and_shot(pg, f'2f_jjim{i}', inf['x'] + 1.2, inf['z'] + 1.2, oy + 0.04, log, 'jjimmat')
        await ctx.close(); await br.close()
    blocked = [r for r in log if r.get('blocked')]
    print('SWEEP_TOTAL', len(log), 'BLOCKED', len(blocked), json.dumps([{'n': r['name'], **{k: r[k] for k in ('dark', 'dom', 'mean', 'pose')}} for r in blocked], ensure_ascii=False), flush=True)
    json.dump(log, open(HERE + '/seat_sweep_result.json', 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())

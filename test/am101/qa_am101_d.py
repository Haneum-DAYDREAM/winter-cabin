import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8620; LVER = '20270102am101'; SHOT = HERE + '/shots/'
os.makedirs(SHOT, exist_ok=True)
RES = []
def chk(name, ok, detail=''):
    RES.append((name, bool(ok), str(detail)[:420]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(detail)[:300] if detail else ''), flush=True)

async def main():
    async with async_playwright() as p:
        serve(PORT)
        async def _route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' not in u: await route.continue_(); return
            if mt in ('POST', 'PATCH', 'DELETE'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
            if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
        pg = await ctx.new_page(); errs = []; bad = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)[:300]))
        pg.on('response', lambda r: bad.append(str(r.status) + ' ' + r.url.split('/')[-1][:40]) if r.status >= 400 and '127.0.0.1' in r.url else None)
        await pg.route('**/rest/v1/**', _route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam101d');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={LVER}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-start'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        for _ in range(80):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        E = pg.evaluate
        # ============ #24 모자 목록에서 산타·방울 제거 ============
        await E("() => document.getElementById('btn-profile').click()")
        await pg.wait_for_timeout(700)
        hats = await E("() => Array.from(document.querySelectorAll('#hat-row [data-hat]')).map((b) => ({ i: +b.dataset.hat, t: b.textContent.trim() }))")
        names = [h['t'] for h in hats]
        chk('#24 모자 칩 8종 (산타모자·방울모자 제거 · 전통 4종 노출)', len(hats) == 8 and ('산타모자' not in names) and ('방울모자' not in names) and all(n in names for n in ['복건', '조바위', '작은 갓', '꽃 족두리']), json.dumps(names, ensure_ascii=False))
        fb = await E("() => { window.__WT.setStyle({ species: 'deer', fur: 0, scarf: 0, hat: 1 }); const a = window.__WT.getStyle().hat; window.__WT.setStyle({ species: 'deer', fur: 0, scarf: 0, hat: 2 }); const b = window.__WT.getStyle().hat; window.__WT.setStyle({ species: 'deer', fur: 0, scarf: 0, hat: 9 }); const c = window.__WT.getStyle().hat; return { a, b, c }; }")
        chk('#24 예전 저장값(산타=1·방울=2) → 기본(0) 안전 폴백 · 새 모자(9)는 유지', fb['a'] == 0 and fb['b'] == 0 and fb['c'] == 9, json.dumps(fb))
        await pg.screenshot(path=SHOT + 'am101_21_hats8.png')
        await E("() => document.getElementById('who-close').click()")
        await pg.wait_for_timeout(300)
        # ============ 오두막 입장 ============
        await E("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(2400)
        # ============ #22 태양이 안아주기 충돌 방지 ============
        hd = await E("() => window.__WT.am101.hugDist()")
        chk('#22 안길 때 최소 거리 0.86m (0.78~0.92)', 0.78 <= hd <= 0.92, str(hd))
        # 장애물을 사이에 두는 (태양이 시작 S · 플레이어 P) 자리를 실제 roomObs 에서 찾는다
        pair = await E("""() => { const B = window.__WT.am101.hugBlocked; const W = window.__WT.am101;
            const blocked = (x, z, pad) => B(x, z, pad);
            const pts = [];
            for (let x = -26; x <= 26; x += 0.9) for (let z = -18; z <= 18; z += 0.9) { if (!blocked(x, z, 0.30)) pts.push([x, z]); }
            for (const s of pts) for (const pl of pts) {
              const d = Math.hypot(s[0] - pl[0], s[1] - pl[1]);
              if (d < 2.0 || d > 3.1) continue;
              const ux = (s[0] - pl[0]) / d, uz = (s[1] - pl[1]) / d;
              const ex = pl[0] + ux * 0.86, ez = pl[1] + uz * 0.86;
              if (blocked(ex, ez, 0.30)) continue;
              // 직선(플레이어→도착 or 시작→도착)이 막혔는지
              let straightBlocked = false;
              for (let t = 0.05; t <= 0.95; t += 0.05) { const x = s[0] + (ex - s[0]) * t, z = s[1] + (ez - s[1]) * t; if (blocked(x, z, 0.26)) { straightBlocked = true; break; } }
              if (!straightBlocked) continue;
              const pb = W.hugPathBuild(s[0], s[1], ex, ez);
              if (!pb || pb.bad > 0) continue;
              return { s, p: pl, e: [ex, ez], pb };
            }
            return null; }""")
        chk('#22 장애물을 사이에 둔 안아주기 경로(직선 막힘 → 옆으로 도는 경로) 존재', bool(pair) and pair['pb']['bad'] == 0 and pair['pb']['n'] >= 3, json.dumps(pair, ensure_ascii=False)[:400] if pair else 'none')
        if pair:
            await E("(a) => { const W = window.__WT; const p = W.coverApi().player.pos; p.set(a.p[0], 120.04, a.p[1]); W.taeyangPut(a.s[0], a.s[1], 0); W.taeyang.hugGotEarly = false; W.taeyang.petCount = 1; W.taeyang.petCd = 0; W.taeyang.hugChance = 1; }", pair)
            await pg.wait_for_timeout(500)
            await E("() => { const W = window.__WT; W.taeyangQAForceUnlock(); }")
            r = await E("() => window.__WT.taeyangPet()")
            await pg.wait_for_timeout(200)
            hq = await E("() => window.__WT.am101.hugQA()")
            chk('#22 안아주기 시작 → 경로(경유점) 생성', r is True and hq['wp'] and len(hq['wp']) >= 3, json.dumps(hq, ensure_ascii=False)[:300])
            # 재생 중 태양이 위치가 장애물 안으로 들어가지 않는지 단계별 확인
            samples = []
            for _ in range(26):
                s = await E("""() => { const W = window.__WT; const q = W.am101.hugQA(); const t = W.taeyangState(); return { hugT: q.hugT, x: t.x, z: t.z, blocked: W.am101.hugBlocked(t.x, t.z, 0.20) }; }""")
                samples.append(s)
                if s['hugT'] < 0: break
                await pg.wait_for_timeout(120)
            ins = [s for s in samples if s['hugT'] >= 0]
            blockedAny = [s for s in ins if s['blocked']]
            hq2 = await E("() => window.__WT.am101.hugQA()")
            # 안긴 순간의 거리
            dists = [round(((s['x'] - pair['p'][0]) ** 2 + (s['z'] - pair['p'][1]) ** 2) ** 0.5, 3) for s in ins]
            chk('#22 달려오는 동안 장애물(가구·벽) 안으로 들어가지 않음', len(ins) >= 3 and len(blockedAny) == 0, json.dumps({'n': len(ins), 'blocked': blockedAny[:2]}, ensure_ascii=False))
            md = min(dists) if dists else None
            chk('#22 안길 때 플레이어 몸 안으로 파묻히지 않음(최소 0.78m 이상)', md is not None and md >= 0.76, json.dumps({'minDist': md, 'samples': dists[-4:]}))
        # ============ #27 해먹에 누워 있을 때도 개인기 버튼 동작 ============
        await E("() => { const W = window.__WT; W.atticEnter(); }")
        await pg.wait_for_timeout(2400)
        await E("() => { const b = document.getElementById('attic-arcade-ok') || document.getElementById('attic-arcade-x'); if (b) b.click(); const n = document.getElementById('attic-arcade-notice'); if (n) n.style.display = 'none'; }")
        await E("() => window.__WT.atticPoseToggle('hammock', 0)")
        await pg.wait_for_timeout(900)
        pose = await E("() => window.__WT.cabinPoseInfo()")
        chk('#27 준비: 해먹에 누움(roomPose=hammock)', pose['pose'] == 'hammock', json.dumps({'pose': pose['pose']}))
        lie = await E("""() => { const W = window.__WT; const p = W.coverApi().player.pos; W.taeyangPut(p.x + 1.5, p.z + 0.2, 0); return { px: p.x, pz: p.z }; }""")
        await pg.wait_for_timeout(700)
        tr = await E("() => { const W = window.__WT; const r = W.taeyangTrick('paw'); const s = W.taeyangState(); return { r, trickActive: s.trickActive, trickKind: s.trickKind, trickT: s.trickT, pose: W.cabinPoseInfo().pose, ctxBtn: document.getElementById('ctx-taeyang-trick').classList.contains('show') }; }")
        chk('#27 해먹 누운 채로 🎪 개인기 발동 (플레이어는 계속 누움)', tr['r'] == 'paw' and tr['trickActive'] is True and tr['pose'] == 'hammock', json.dumps(tr, ensure_ascii=False))
        await pg.wait_for_timeout(500)
        st2 = await E("() => { const W = window.__WT; const s = W.taeyangState(); return { trickActive: s.trickActive, trickT: s.trickT, busy: s.busy, pose: W.cabinPoseInfo().pose }; }")
        chk('#27 개인기 재생이 roomPose 로 끊기지 않고 계속', st2['trickActive'] is True and st2['pose'] == 'hammock', json.dumps(st2))
        await pg.screenshot(path=SHOT + 'am101_22_hammock_trick.png')
        await pg.wait_for_timeout(1600)
        # ============ #28 다락방 → 1층 내려올 때 문 앞 ============
        await E("() => { const W = window.__WT; W.atticPoseToggle('stand'); }")
        await pg.wait_for_timeout(300)
        await E("() => window.__WT.atticExit()")
        await pg.wait_for_timeout(1200)
        ex = await E("() => { const W = window.__WT; const p = W.coverApi().player.pos; return { x: +p.x.toFixed(2), y: +p.y.toFixed(2), z: +p.z.toFixed(2), yaw: +W.coverApi().player.yaw.toFixed(2), pose: W.cabinPoseInfo().pose }; }")
        chk('#28 다락방→1층: 침대(-20.6,-1.0)가 아니라 문 앞(0, 7.5)에서 등장', abs(ex['x']) < 0.6 and abs(ex['z'] - 7.5) < 0.6 and ex['pose'] is None, json.dumps(ex))
        await pg.screenshot(path=SHOT + 'am101_23_exit_door.png')
        # ============ #26 앨범 성 info ============
        ci = await E("() => { const c = window.__WT.world.atticAlbumCastle; const g = c && c.group; const imgs = []; if (g) g.traverse((o) => { if (o.isInstancedMesh) imgs.push({ name: o.name, n: o.count, mats: Array.isArray(o.material) ? o.material.length : 1 }); }); return { style: c && c.style, albums: c && c.albums, imgs }; }")
        chk('#26 앨범 성 = InstancedMesh(DAY·DREAM) 인스턴스로 건축', ci['style'] == 'palace3' and ci['albums'] >= 300 and len(ci['imgs']) == 2 and all(i['mats'] == 6 for i in ci['imgs']), json.dumps(ci, ensure_ascii=False))
        chk('#load pageerror 0 (d)', len(errs) == 0, json.dumps(errs[:3], ensure_ascii=False))
        chk('#load 4xx 0 (d)', len(bad) == 0, json.dumps(bad[:5]))
        await ctx.close(); await br.close()
    n = sum(1 for r in RES if r[1]); print(f'\n== QA am101 (d) {n}/{len(RES)} PASS ==')
    json.dump([{'name': a, 'ok': b, 'detail': c} for a, b, c in RES], open(HERE + '/qa_am101_result_d.json', 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())

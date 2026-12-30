import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am66')
from am66_util import *

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'mobile/'
os.makedirs(SH, exist_ok=True)
RES = []


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:700] if info != '' else ''), flush=True)


async def wait_js(pg, js, timeout=10, step=0.15, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


ATOM_TAP_JS = """([x,y,z]) => { const W = window.__WT; const v = W.player.pos.clone().set(x, y, z); v.project(W.camera);
  const sx = (v.x * 0.5 + 0.5) * window.innerWidth, sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
  W.tapAt(sx, sy); return { sx: +sx.toFixed(1), sy: +sy.toFixed(1) }; }"""


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 402, 'height': 874}, mobile=True, owner=OWNER)
    pg.set_default_timeout(120000)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2600)

    # 모바일 화면으로 오락기 3대 앞 구도 렌더
    await pg.evaluate("() => { const W=window.__WT; W.player.pos.set(6.1, 120.04, 15.4); W.player.baseY = 120.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); W.view.yaw = Math.PI; W.view.pitch = 0.16; W.view.dist = 9.0; }")
    await wait_js(pg, "() => window.__WT.view.target.distanceTo(window.__WT.player.pos) < 1.4", 25, 0.25)
    await pg.wait_for_timeout(400)
    await canvas_shot(pg, SH + 'mobile_front.png', {'tx': 6.1, 'ty': 121.45, 'tz': 19.5, 'yaw': math.pi, 'pitch': 0.12, 'dist': 6.6, 'hideDeer': True}, fov=62)

    # 오락기 톡 → 1층 오두막 오락기 팝업
    tap = await pg.evaluate(ATOM_TAP_JS, [6.1, 121.5, 19.44])
    await pg.wait_for_timeout(600)
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('M1 모바일(402×874) 1층 오락기 톡(가운데=레트로 점프) → 팝업 열림 · venue=cabin · 게임 jump · 헤더 "🕹️ 1층 오두막 오락기 · 레트로 점프"',
        st['open'] and st['venue'] == 'cabin' and st['game'] == 'jump' and st['title'] == '🕹️ 1층 오두막 오락기 · 레트로 점프', {'tap': tap, 'state': {k: st.get(k) for k in ('open', 'game', 'venue', 'title')}})

    lay = await pg.evaluate("""() => { const c = document.getElementById('arcade-card').getBoundingClientRect(); const t = document.getElementById('arcade-title');
      return { card: [c.left, c.top, c.right, c.bottom, c.width, c.height].map(v => +v.toFixed(1)), vw: innerWidth, vh: innerHeight,
        title: t.textContent, titleOverflow: t.scrollWidth - t.clientWidth, sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight,
        venueCls: document.getElementById('arcade-modal').classList.contains('venue-cabin') }; }""")
    chk('M2 모바일 팝업 레이아웃: 카드가 뷰포트 안 · 가로 넘침 0 · 헤더 "🕹️ 1층 오두막 오락기 · 레트로 점프" 잘림 0 · venue-cabin 클래스',
        lay['card'][0] >= 0 and lay['card'][2] <= lay['vw'] + 0.5 and lay['card'][1] >= 0 and lay['card'][3] <= lay['vh'] + 0.5
        and lay['titleOverflow'] <= 1 and lay['sw'] <= lay['vw'] and lay['venueCls'],
        {'card': lay['card'], 'vw': lay['vw'], 'vh': lay['vh'], 'titleOverflow': lay['titleOverflow'], 'title': lay['title']})

    # 모바일 랭킹 화면 — 1층
    await pg.evaluate("() => window.__WT.arcade.rank(null, { force: true })")
    st2 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 8, 0.15) or await pg.evaluate("() => window.__WT.arcade.state()")
    rk = await pg.evaluate("""() => { const t = document.getElementById('arcade-rk-title'); const l = document.getElementById('arcade-rk-list'); const c = document.getElementById('arcade-card').getBoundingClientRect();
      return { title: t.textContent, over: t.scrollWidth - t.clientWidth, rows: l.querySelectorAll('.arc-rk-row').length, card: [c.left, c.top, c.right, c.bottom].map(v => +v.toFixed(1)), vw: innerWidth, vh: innerHeight }; }""")
    chk('M3 모바일 1층 랭킹: 제목 "🏆 1층 오두막 오락기 · 레트로 점프 TOP 10" 잘림 0 · cabin 기록 3줄 · 카드 뷰포트 안',
        rk['title'] == '🏆 1층 오두막 오락기 · 레트로 점프 TOP 10' and rk['over'] <= 1 and rk['rows'] == 3
        and rk['card'][0] >= 0 and rk['card'][2] <= rk['vw'] + 0.5 and rk['card'][3] <= rk['vh'] + 0.5, rk)
    await pg.screenshot(path=SH + 'mobile_cabin_rank.png')

    # 2층(기존) 랭킹 제목과 구분되는지 — venue attic
    await pg.evaluate("() => window.__WT.arcade.closeRank()")
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__WT.arcade.open('jump', { venue: 'attic' })")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.arcade.rank('jump', { force: true, venue: 'attic' })")
    st3 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 8, 0.15) or await pg.evaluate("() => window.__WT.arcade.state()")
    chk('M4 모바일 2층 랭킹(회귀): "🏆 2층 다락방 오락실 · 레트로 점프 TOP 10" · 기존 키 기록만',
        st3['rankTitle'] == '🏆 2층 다락방 오락실 · 레트로 점프 TOP 10' and st3['rankRows'] >= 8 and st3['title'] == '🕹️ 2층 다락방 오락실 · 레트로 점프', {'title': st3['rankTitle'], 'rows': st3['rankRows']})

    chk('M5 모바일 콘솔·페이지 오류 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    print('\n==== MOBILE SUMMARY %d/%d PASS ====' % (sum(1 for _, ok, _ in RES if ok), len(RES)))
    for n, ok, _ in RES:
        if not ok: print('FAILED:', n)
    open(TMP + 'qa_am66_mobile_result.json', 'w', encoding='utf-8').write(json.dumps([{'name': n, 'ok': ok, 'info': str(i)[:2000]} for n, ok, i in RES], ensure_ascii=False, indent=1))
    try:
        await ctx.close(); await br.close(); await p.stop()
    except Exception as e:
        print('close warn', e)


asyncio.run(main())

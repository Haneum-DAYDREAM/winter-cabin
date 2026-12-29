import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am65')
from am65_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
RES = []
MSG = '직원 모니터에서 미니게임 3종을 즐겨보세요!'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:900] if info != '' else ''), flush=True)


async def wait_js(pg, js, timeout=10, step=0.15, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


NOTICE_JS = """() => {
  const el = document.getElementById('attic-arcade-notice');
  if (!el) return { exists: false };
  const cs = getComputedStyle(el);
  const cardEl = el.querySelector('.aan-card');
  const card = cardEl.getBoundingClientRect();
  const msg = document.getElementById('attic-arcade-msg');
  const ok = document.getElementById('attic-arcade-ok');
  const x = document.getElementById('attic-arcade-x');
  const mcs = msg ? getComputedStyle(msg) : null;
  const arc = document.getElementById('arcade-modal');
  return {
    exists: true, on: el.classList.contains('on'), aria: el.getAttribute('aria-hidden'), display: cs.display,
    z: +cs.zIndex, zArcade: arc ? +getComputedStyle(arc).zIndex : null,
    open: window.__atticArcadeNotice.isOpen(), seen: window.__atticArcadeNotice.seen(),
    ss: sessionStorage.getItem('wc_attic_arcade_notice_v1'),
    msg: msg ? msg.textContent : null, msgFont: mcs ? mcs.fontFamily : null, msgSize: mcs ? mcs.fontSize : null,
    chips: Array.from(el.querySelectorAll('.aan-chip')).map((c) => c.textContent.trim()),
    okText: ok ? ok.textContent.trim() : null, hasX: !!x,
    cardFont: getComputedStyle(cardEl).fontFamily,
    card: [card.left, card.top, card.right, card.bottom, card.width, card.height],
    vw: innerWidth, vh: innerHeight,
    cardScroll: cardEl.scrollHeight, cardClient: cardEl.clientHeight,
    sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight,
  };
}"""


async def enter_attic(pg, wait=650):
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(wait)


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)

    # ============================================================ A. 입장 전 — 숨김 상태
    n0 = await pg.evaluate(NOTICE_JS)
    chk('A1 팝업 DOM 존재 · 광장/입장 전에는 숨김 (on=false · display none · aria-hidden true · sessionStorage 키 없음)',
        n0.get('exists') and not n0['on'] and n0['display'] == 'none' and n0['aria'] == 'true' and not n0['open']
        and n0['ss'] is None and n0['seen'] is False and n0['z'] == 148 and n0['zArcade'] == 150,
        {k: n0.get(k) for k in ('on', 'display', 'aria', 'open', 'seen', 'ss', 'z', 'zArcade')})
    chk('A2 문구·게임 3종 칩·[확인]·✕ 버튼 구성: "' + MSG + '" · 🟡 팩맨 / 🦘 레트로 점프 / 🚀 갤러그 · 확인 텍스트 · ✕ 있음',
        n0['msg'] == MSG and len(n0['chips']) == 3
        and all(g in ' '.join(n0['chips']) for g in ('팩맨', '레트로 점프', '갤러그'))
        and n0['chips'] == ['🟡 팩맨', '🦘 레트로 점프', '🚀 갤러그']
        and n0['okText'] == '확인' and n0['hasX'] is True and ('Galmuri' in (n0['msgFont'] or '')),
        {k: n0.get(k) for k in ('msg', 'chips', 'okText', 'hasX', 'msgFont')})

    # 1층 오두막 입장 — 아직 다락방이 아니므로 팝업이 뜨면 안 된다
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2400)
    n1 = await pg.evaluate(NOTICE_JS)
    st1 = await pg.evaluate("() => window.__WT.atticState()")
    chk('A3 1층 오두막 입장(__enterCabinForGame)만으로는 팝업이 뜨지 않음 (inAttic=false · on=false · seen=false)',
        st1['inAttic'] is False and st1['inCabin'] is True and not n1['on'] and not n1['open'] and not n1['seen'] and n1['ss'] is None,
        {'inCabin': st1['inCabin'], 'inAttic': st1['inAttic'], 'on': n1['on'], 'seen': n1['seen']})

    # ============================================================ B. 실제 다락방 입장(관리자 코드 admSubmit → enterAttic) → 팝업 노출
    entered = await pg.evaluate("() => window.__WT.admSubmit('승이짱')")
    await pg.wait_for_timeout(200)
    st2 = await wait_js(pg, "() => { const s = window.__WT.atticState(); return s.inAttic ? s : null; }", 5, 0.15)
    await pg.wait_for_timeout(450)
    n2 = await pg.evaluate(NOTICE_JS)
    chk('B1 다락방 입장(__WT.admSubmit("승이짱") → enterAttic) 즉시 팝업 노출: on=true · display flex · aria-hidden false · isOpen true',
        entered is True and bool(st2) and n2['on'] and n2['display'] == 'flex' and n2['aria'] == 'false' and n2['open'] is True,
        {'entered': entered, 'inAttic': bool(st2), 'd': {k: n2.get(k) for k in ('on', 'display', 'aria', 'open')}})
    # 등장 애니메이션이 끝난 뒤(카드 transform:none) 레이아웃을 잰다 — 헤드리스에서는 3D 초기화로 프레임이 늦어질 수 있음
    await wait_js(pg, "() => { const e = document.getElementById('attic-arcade-notice'); if (!e.classList.contains('on')) return true; const c = e.querySelector('.aan-card'); return (getComputedStyle(c).transform === 'none' && getComputedStyle(e).opacity === '1') ? true : null; }", 15, 0.25)
    n2 = await pg.evaluate(NOTICE_JS)
    chk('B2 팝업 문구 정확히 일치: "' + MSG + '" · 3종 칩(팩맨·레트로 점프·갤러그) · [확인] · ✕',
        n2['msg'] == MSG and n2['chips'] == ['🟡 팩맨', '🦘 레트로 점프', '🚀 갤러그'] and n2['okText'] == '확인' and n2['hasX'],
        {k: n2.get(k) for k in ('msg', 'chips', 'okText')})
    chk('B3 sessionStorage 1회 노출 기록: wc_attic_arcade_notice_v1="1" · seen()=true',
        n2['ss'] == '1' and n2['seen'] is True, {'ss': n2['ss'], 'seen': n2['seen']})
    lay_ok = (n2['card'][0] >= 0 and n2['card'][1] >= 0 and n2['card'][2] <= n2['vw'] and n2['card'][3] <= n2['vh']
              and abs((n2['card'][0] + n2['card'][2]) / 2 - n2['vw'] / 2) < 2
              and abs((n2['card'][1] + n2['card'][3]) / 2 - n2['vh'] / 2) < 2
              and n2['cardScroll'] <= n2['cardClient'] + 1 and n2['sw'] <= n2['vw'] and n2['sh'] <= n2['vh'])
    chk('B4 데스크톱 1280×800 중앙 정렬 · 카드가 뷰포트 안(여백 확보) · 카드 자체 스크롤 0 · 페이지 스크롤 0',
        lay_ok, {k: n2.get(k) for k in ('card', 'vw', 'vh', 'cardScroll', 'cardClient', 'sw', 'sh')})
    chk('B5 톤앤매너: 카드·문구 Galmuri11 계열 폰트 · z-index 148 (오락실 150 아래, 공지 135 위)',
        ('Galmuri' in (n2['cardFont'] or '')) and ('Galmuri' in (n2['msgFont'] or '')) and n2['z'] == 148 and n2['zArcade'] == 150,
        {'cardFont': n2['cardFont'], 'msgFont': n2['msgFont'], 'z': n2['z']})

    # 팝업이 떠 있는 동안에는 광장 이동 키가 막힌다
    pos0 = await pg.evaluate("() => window.__WT.player.pos.toArray().map(v => +v.toFixed(3))")
    await pg.keyboard.down('w')
    await pg.wait_for_timeout(800)
    await pg.keyboard.up('w')
    await pg.keyboard.press(' ')
    await pg.wait_for_timeout(300)
    pos1 = await pg.evaluate("() => window.__WT.player.pos.toArray().map(v => +v.toFixed(3))")
    chk('B6 팝업이 떠 있는 동안 W·Space 키 → 광장 아바타 이동·점프 차단 (위치 불변)', pos0 == pos1, {'pos0': pos0, 'pos1': pos1})
    await pg.screenshot(path=SH + 'desktop_popup.png')

    # ============================================================ C. 닫기 — [확인]
    await pg.click('#attic-arcade-ok')
    await pg.wait_for_timeout(250)
    n3 = await pg.evaluate(NOTICE_JS)
    chk('C1 [확인] 버튼 클릭 → 팝업 닫힘 (on=false · display none · aria-hidden true · open=false) · sessionStorage 기록 유지',
        (not n3['on']) and n3['display'] == 'none' and n3['aria'] == 'true' and (not n3['open']) and n3['ss'] == '1',
        {k: n3.get(k) for k in ('on', 'display', 'aria', 'open', 'ss')})
    # 닫은 뒤에는 이동 복귀
    await pg.keyboard.down('w')
    moved = await wait_js(pg, "(p1) => { const p = window.__WT.player.pos; return Math.hypot(p.x - p1[0], p.z - p1[2]) > 0.05 ? [+p.x.toFixed(3), +p.y.toFixed(3), +p.z.toFixed(3)] : null; }", 10, 0.2, pos1)
    await pg.keyboard.up('w')
    chk('C2 팝업을 닫으면 광장 이동 키 복귀 (W → 아바타 이동)', bool(moved), {'pos1': pos1, 'moved': moved})

    # ============================================================ D. 같은 세션 재입장 — 다시 안 뜸
    await pg.evaluate("() => window.__WT.atticExit()")
    await pg.wait_for_timeout(400)
    n4 = await pg.evaluate(NOTICE_JS)
    chk('D1 다락방 나가기(atticExit) 후 팝업 숨김 상태 유지 · 1층(inAttic=false)',
        (not n4['on']) and ((await pg.evaluate("() => window.__WT.atticState().inAttic")) is False), {k: n4.get(k) for k in ('on', 'open')})
    await enter_attic(pg)
    n5 = await pg.evaluate(NOTICE_JS)
    chk('D2 같은 세션에서 다락방 재입장 → 팝업 재노출 안 됨 (sessionStorage 1회 · on=false · open=false · seen=true)',
        (not n5['on']) and (not n5['open']) and n5['seen'] is True and n5['ss'] == '1', {k: n5.get(k) for k in ('on', 'open', 'seen', 'ss')})

    # ============================================================ E. 닫기 경로 — 배경 탭 · ✕ · ESC · 오락실 열기 · 다락방 나가기
    await pg.evaluate("() => window.__atticArcadeNotice.reset()")
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(300)
    await enter_attic(pg)
    n6 = await pg.evaluate(NOTICE_JS)
    await pg.mouse.click(30, 420)   # 배경(화면 밖) 탭
    await pg.wait_for_timeout(250)
    n6b = await pg.evaluate(NOTICE_JS)
    chk('E1 sessionStorage 초기화 후 재입장 → 팝업 다시 노출 · 배경(화면 밖) 탭 → 닫힘',
        n6['on'] and (not n6b['on']) and n6b['display'] == 'none' and (not n6b['open']),
        {'shown': n6['on'], 'afterBg': {k: n6b.get(k) for k in ('on', 'display', 'open')}})

    await pg.evaluate("() => window.__atticArcadeNotice.reset()")
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(300)
    await enter_attic(pg)
    n7 = await pg.evaluate(NOTICE_JS)
    await pg.click('#attic-arcade-x')
    await pg.wait_for_timeout(250)
    n7b = await pg.evaluate(NOTICE_JS)
    chk('E2 팝업 다시 노출 → ✕ 버튼 → 닫힘', n7['on'] and (not n7b['on']) and (not n7b['open']),
        {'shown': n7['on'], 'afterX': {k: n7b.get(k) for k in ('on', 'display', 'open')}})

    await pg.evaluate("() => window.__atticArcadeNotice.reset()")
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(300)
    await enter_attic(pg)
    n8 = await pg.evaluate(NOTICE_JS)
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(250)
    n8b = await pg.evaluate(NOTICE_JS)
    chk('E3 팝업 다시 노출 → ESC 키 → 닫힘', n8['on'] and (not n8b['on']) and (not n8b['open']),
        {'shown': n8['on'], 'afterEsc': {k: n8b.get(k) for k in ('on', 'display', 'open')}})

    await pg.evaluate("() => window.__atticArcadeNotice.reset()")
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(300)
    await enter_attic(pg)
    n9 = await pg.evaluate(NOTICE_JS)
    await pg.evaluate("() => window.openArcadeGame('pacman')")
    await pg.wait_for_timeout(450)
    n9b = await pg.evaluate(NOTICE_JS)
    arc_open = await pg.evaluate("() => window.__WT.arcade.state().open")
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(300)
    n9c = await pg.evaluate(NOTICE_JS)
    chk('E4 팝업이 떠 있는 채로 오락실을 열면 팝업은 닫히고 오락실만 표시 · 오락실을 닫아도 팝업은 되살아나지 않음',
        n9['on'] and (not n9b['on']) and arc_open and (not n9c['on']) and (not n9c['open']),
        {'before': n9['on'], 'whileArcade': n9b['on'], 'arcadeOpen': arc_open, 'afterArcade': n9c['on']})

    await pg.evaluate("() => window.__atticArcadeNotice.reset()")
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(300)
    await enter_attic(pg)
    n10 = await pg.evaluate(NOTICE_JS)
    await pg.evaluate("() => window.__WT.atticExit()")
    await pg.wait_for_timeout(350)
    n10b = await pg.evaluate(NOTICE_JS)
    chk('E5 팝업이 떠 있는 채로 다락방을 나가면(1층) 팝업 자동 닫힘', n10['on'] and (not n10b['on']) and (not n10b['open']),
        {'before': n10['on'], 'afterExit': {k: n10b.get(k) for k in ('on', 'display', 'open')}})

    # ============================================================ F. 회귀 — 기존 다락방·오락실 흐름
    await pg.evaluate("() => window.__atticArcadeNotice.reset()")
    await enter_attic(pg, 900)
    n11 = await pg.evaluate(NOTICE_JS)
    # 팝업 닫고 3D 모니터 톡 → 오락실(영업팀 pacman)
    await pg.click('#attic-arcade-ok')
    await pg.wait_for_timeout(250)
    mons = await pg.evaluate("() => window.__WT.world.atticOfficeMonitors.map((m) => ({ kind: m.kind, label: m.label }))")
    chk('F1 회귀: 다락방 직원 모니터 3대 그대로 (영업팀 pacman · 기획팀 jump · 개발팀 galaga) · 입장 팝업이 새로 떠도 기존 오락실 UI와 공존',
        [(m['kind'], m['label']) for m in mons] == [('pacman', '영업팀'), ('jump', '기획팀'), ('galaga', '개발팀')] and n11['on'], mons)

    # 3D 톡 (모니터 0) → pacman 오픈
    await pg.evaluate("""() => { const W = window.__WT, w = W.world; const m = w.atticOfficeMonitors[0];
        m.scr.updateWorldMatrix(true, false); const e = m.scr.matrixWorld.elements; const tx = e[12], ty = e[13], tz = e[14];
        const c = W.camera; c.position.set(tx + m.faceX * 2.7, ty + 0.12, tz + m.faceZ * 2.7); c.lookAt(tx, ty, tz); c.updateMatrixWorld(true);
        const v = W.player.pos.clone().set(tx, ty, tz).project(c); const sx = (v.x * 0.5 + 0.5) * innerWidth, sy = (-v.y * 0.5 + 0.5) * innerHeight; W.tapAt(sx, sy); }""")
    await pg.wait_for_timeout(500)
    stx = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('F2 회귀: 영업팀 모니터 3D 톡 → 🟡 팩맨 오락실 팝업 오픈 (game=pacman · 탭 pacman · HUD ❤❤❤/STAGE 1 · 236쿠키)',
        stx['open'] and stx['game'] == 'pacman' and stx['tab'] == 'pacman' and stx['hud']['life'] == '❤❤❤'
        and stx['hud']['level'] == 'STAGE 1' and stx['pelletsLeft'] == 236, {k: stx[k] for k in ('open', 'game', 'tab', 'hud', 'pelletsLeft')})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(300)

    # 상황 버튼(기획팀 레트로 점프) 회귀
    await pg.evaluate("([x,z]) => { const W=window.__WT; const OY=W.world.atticOriginY; W.player.pos.set(x, OY+0.04, z); W.player.baseY = OY+0.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }", [14.6, 6.05])
    ctx_show = await wait_js(pg, "() => document.getElementById('ctx-arcade-jump').classList.contains('show') ? document.getElementById('ctx-arcade-jump').textContent.trim() : null", 9, 0.2)
    await pg.evaluate("() => document.getElementById('ctx-arcade-jump').click()")
    await pg.wait_for_timeout(450)
    stj = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('F3 회귀: 기획팀 책상 근처 [점프 게임 하기] 상황 버튼 → 레트로 점프 팝업 오픈 · 입장 팝업이 다시 끼어들지 않음',
        bool(ctx_show) and '점프 게임 하기' in (ctx_show or '') and stj['open'] and stj['game'] == 'jump' and (not (await pg.evaluate("() => window.__atticArcadeNotice.isOpen()"))),
        {'ctx': ctx_show, 'game': stj['game'], 'open': stj['open']})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(250)

    chk('G1 데스크톱 콘솔 pageerror 0 · console error 0 · 4xx/5xx 0 · Supabase POST 0건(닉네임 승이(테스트) · DB 쓰기 없음)',
        len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0 and not any('winter_snow' in b for b in bodies),
        {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3], 'posts': posts[:3]})
    await pg.screenshot(path=SH + 'desktop_final.png')
    await ctx.close()
    await br.close()

    fails = [r for r in RES if not r[1]]
    print('\n==== am65 QA (desktop) SUMMARY: %d/%d PASS, %d FAIL ====' % (len(RES) - len(fails), len(RES), len(fails)), flush=True)
    for f in fails:
        print('FAILED:', f[0], '|', str(f[2])[:600], flush=True)
    await p.stop()
    sys.exit(0 if not fails else 1)


asyncio.run(main())

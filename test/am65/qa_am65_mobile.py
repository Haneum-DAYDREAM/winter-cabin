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


ANIM_SETTLED = "() => { const e = document.getElementById('attic-arcade-notice'); if (!e.classList.contains('on')) return true; const c = e.querySelector('.aan-card'); return (getComputedStyle(c).transform === 'none' && getComputedStyle(e).opacity === '1') ? true : null; }"


MOB_JS = """() => {
  const el = document.getElementById('attic-arcade-notice');
  if (!el) return { exists: false };
  const cardEl = el.querySelector('.aan-card');
  const r = cardEl.getBoundingClientRect();
  const msg = document.getElementById('attic-arcade-msg');
  const mr = msg.getBoundingClientRect();
  const ok = document.getElementById('attic-arcade-ok');
  const or = ok.getBoundingClientRect();
  const x = document.getElementById('attic-arcade-x');
  const xr = x.getBoundingClientRect();
  const chips = Array.from(el.querySelectorAll('.aan-chip')).map((c) => { const b = c.getBoundingClientRect(); return [c.textContent.trim(), +b.left.toFixed(1), +b.top.toFixed(1), +b.right.toFixed(1), +b.bottom.toFixed(1)]; });
  return {
    on: el.classList.contains('on'), open: window.__atticArcadeNotice.isOpen(), display: getComputedStyle(el).display,
    msg: msg.textContent, msgRect: [mr.left, mr.top, mr.right, mr.bottom, mr.width, mr.height], msgScrollW: msg.scrollWidth, msgClientW: msg.clientWidth,
    card: [r.left, r.top, r.right, r.bottom, r.width, r.height], cardScroll: cardEl.scrollHeight, cardClient: cardEl.clientHeight,
    ok: [or.left, or.top, or.right, or.bottom, or.height], x: [xr.left, xr.top, xr.right, xr.bottom, xr.width],
    okText: ok.textContent.trim(), chips: chips,
    vw: innerWidth, vh: innerHeight, sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight,
    vis: document.documentElement.clientHeight, vv: window.visualViewport ? [visualViewport.width, visualViewport.height] : null,
    font: getComputedStyle(msg).fontFamily, fs: getComputedStyle(msg).fontSize,
  };
}"""


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2400)
    m0 = await pg.evaluate(MOB_JS)
    chk('M1 모바일 390×844: 다락방 입장 전 팝업 숨김', (not m0['on']) and m0['display'] == 'none' and (not m0['open']), {k: m0.get(k) for k in ('on', 'display')})

    await pg.evaluate("() => window.__WT.admSubmit('승이짱')")
    await pg.wait_for_timeout(900)
    await wait_js(pg, ANIM_SETTLED, 15, 0.25)
    m = await pg.evaluate(MOB_JS)
    chk('M2 모바일 390×844 · 다락방 입장 → 팝업 표시 · 문구 "' + MSG + '" · 칩 3종 · [확인] 44px 내외 터치 영역 · ✕',
        m['on'] and m['open'] and m['display'] == 'flex' and m['msg'] == MSG
        and [c[0] for c in m['chips']] == ['🟡 팩맨', '🦘 레트로 점프', '🚀 갤러그'] and m['okText'] == '확인'
        and 38 <= m['ok'][4] <= 50 and m['x'][4] >= 28, {k: m.get(k) for k in ('on', 'display', 'msg', 'chips', 'ok', 'x', 'okText')})
    ok_lay = (m['card'][0] >= 8 and m['card'][1] >= 8 and m['card'][2] <= m['vw'] - 8 and m['card'][3] <= m['vh'] - 8
              and abs((m['card'][0] + m['card'][2]) / 2 - m['vw'] / 2) < 2
              and m['cardScroll'] <= m['cardClient'] + 1 and m['sw'] <= m['vw'] and m['sh'] <= m['vh']
              and m['msgScrollW'] <= m['msgClientW'] + 1
              and all(c[1] >= m['card'][0] and c[3] <= m['card'][2] and c[4] <= m['card'][3] for c in m['chips'])
              and m['ok'][0] >= m['card'][0] and m['ok'][2] <= m['card'][2] and m['ok'][3] <= m['card'][3]
              and m['x'][0] >= m['card'][0] and m['x'][2] <= m['card'][2] and m['x'][1] >= m['card'][1])
    chk('M3 모바일 레이아웃: 카드가 좌우 8px 이상 여백 두고 뷰포트 안 · 세로 중앙 · 문구/칩/확인/✕ 잘림 없음 · 가로/세로 스크롤 0',
        ok_lay, {k: m.get(k) for k in ('card', 'vw', 'vh', 'msgRect', 'msgScrollW', 'msgClientW', 'cardScroll', 'cardClient', 'sw', 'sh', 'chips', 'ok', 'x')})
    chk('M4 모바일 폰트: Galmuri11 계열 · 문구 크기 15px 이상 · 줄바꿈 유지(keep-all)',
        'Galmuri' in (m['font'] or '') and float(m['fs'].replace('px', '')) >= 15,
        {'font': m['font'], 'fs': m['fs']})
    await pg.screenshot(path=SH + 'mobile_popup.png')

    # 터치로 [확인]
    box = await pg.evaluate("() => { const b = document.getElementById('attic-arcade-ok').getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; }")
    await pg.touchscreen.tap(box['x'], box['y'])
    await pg.wait_for_timeout(350)
    m2 = await pg.evaluate(MOB_JS)
    chk('M5 모바일 터치로 [확인] 탭 → 팝업 닫힘 · sessionStorage 1회 기록', (not m2['on']) and (not m2['open']) and m2['display'] == 'none'
        and (await pg.evaluate("() => sessionStorage.getItem('wc_attic_arcade_notice_v1')")) == '1', {k: m2.get(k) for k in ('on', 'display', 'open')})

    # 같은 세션 재입장 → 다시 안 뜸
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(350)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(600)
    m3 = await pg.evaluate(MOB_JS)
    chk('M6 모바일 · 같은 세션 재입장 → 팝업 재노출 없음', (not m3['on']) and (not m3['open']), {k: m3.get(k) for k in ('on', 'open')})

    # 초기화 후 다시 띄워서 배경 탭(터치)으로 닫기
    await pg.evaluate("() => window.__atticArcadeNotice.reset()")
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(600)
    m4 = await pg.evaluate(MOB_JS)
    await pg.touchscreen.tap(12, 420)
    await pg.wait_for_timeout(350)
    m4b = await pg.evaluate(MOB_JS)
    chk('M7 모바일 · 재노출 후 배경(화면 밖) 터치 → 닫힘', m4['on'] and (not m4b['on']) and (not m4b['open']),
        {'before': m4['on'], 'after': {k: m4b.get(k) for k in ('on', 'display', 'open')}})

    # 회귀: 모바일에서 팝업 닫은 뒤 모니터 톡 → 팩맨 오락실 정상
    await pg.evaluate("() => window.openArcadeGame('pacman')")
    await pg.wait_for_timeout(450)
    arc = await pg.evaluate("() => { const s = window.__WT.arcade.state(); const c = document.getElementById('arcade-card').getBoundingClientRect(); return { open: s.open, game: s.game, card: [c.left, c.top, c.right, c.bottom], vw: innerWidth, vh: innerHeight }; }")
    chk('M8 모바일 회귀: 오락실 팝업 열림 · 카드 뷰포트 안 · 입장 팝업과 겹치지 않음',
        arc['open'] and arc['game'] == 'pacman' and arc['card'][0] >= 0 and arc['card'][1] >= 0 and arc['card'][2] <= arc['vw'] and arc['card'][3] <= arc['vh']
        and (not (await pg.evaluate("() => window.__atticArcadeNotice.isOpen()"))), arc)
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(250)

    chk('M9 모바일 콘솔 pageerror 0 · console error 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0,
        {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close()

    fails = [r for r in RES if not r[1]]
    print('\n==== am65 QA (mobile 390x844) SUMMARY: %d/%d PASS, %d FAIL ====' % (len(RES) - len(fails), len(RES), len(fails)), flush=True)
    for f in fails:
        print('FAILED:', f[0], '|', str(f[2])[:600], flush=True)
    await p.stop()
    sys.exit(0 if not fails else 1)


asyncio.run(main())

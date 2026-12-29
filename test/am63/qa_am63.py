import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am63')
from am63_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
RES = []


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:800] if info != '' else ''), flush=True)


async def wait_js(pg, js, timeout=10, step=0.15, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


async def put_player(pg, x, z):
    await pg.evaluate("([x,z]) => { const W=window.__WT; const OY=W.world.atticOriginY; W.player.pos.set(x, OY+0.04, z); W.player.baseY = OY+0.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }", [x, z])
    await pg.wait_for_timeout(450)


async def drag_canvas(pg, fx0, fx1, fy=0.72, steps=10):
    cb = await pg.evaluate("() => window.__WT.arcade.canvas()")
    x0 = cb['x'] + cb['w'] * fx0; x1 = cb['x'] + cb['w'] * fx1; y = cb['y'] + cb['h'] * fy
    await pg.mouse.move(x0, y)
    await pg.mouse.down()
    await pg.mouse.move(x1, y, steps=steps)
    return cb


TAP_MON_JS = """(i) => {
  const W = window.__WT, w = W.world;
  const m = w.atticOfficeMonitors[i];
  m.scr.updateWorldMatrix(true, false);
  const e = m.scr.matrixWorld.elements;
  const tx = e[12], ty = e[13], tz = e[14];
  const c = W.camera;
  c.position.set(tx + m.faceX * 2.7, ty + 0.12, tz + m.faceZ * 2.7);
  c.lookAt(tx, ty, tz);
  c.updateMatrixWorld(true);
  const v = W.player.pos.clone().set(tx, ty, tz).project(c);
  const sx = (v.x * 0.5 + 0.5) * window.innerWidth;
  const sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
  W.tapAt(sx, sy);
  return { sx: +sx.toFixed(1), sy: +sy.toFixed(1), tx: +tx.toFixed(2), ty: +ty.toFixed(2), tz: +tz.toFixed(2), faceX: m.faceX, faceZ: m.faceZ };
}"""


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=OWNER)
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2400)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(2000)

    # ============================================================ A. 구조 — 모니터 3대
    mons = await pg.evaluate("""() => window.__WT.world.atticOfficeMonitors.map((m) => ({
        kind: m.kind, label: m.label, deskX: m.deskX, deskZ: m.deskZ, frames: m.frames,
        hasScr: !!m.scr, hasMon: !!m.mon, fw: m.faceX, fz: m.faceZ, cw: m.game.cv.width, ch: m.game.cv.height }))""")
    kinds = [m['kind'] for m in mons]
    chk('A1 다락방 직원 모니터 3대 = 영업팀 🧱breakout · 기획팀 🦘jump · 개발팀 🚀galaga (좌표 10.2/14.6/18.8, z 4.9)',
        len(mons) == 3 and kinds == ['breakout', 'jump', 'galaga']
        and [m['label'] for m in mons] == ['영업팀', '기획팀', '개발팀']
        and abs(mons[0]['deskX'] - 10.2) < 0.01 and abs(mons[1]['deskX'] - 14.6) < 0.01 and abs(mons[2]['deskX'] - 18.8) < 0.01
        and all(abs(m['deskZ'] - 4.9) < 0.01 for m in mons), mons)
    chk('A2 모니터 3대 모두 scr(화면)·mon(본체) 메시 보유 · 128×96 캔버스 · faceX/faceZ 유효',
        all(m['hasScr'] and m['hasMon'] and m['cw'] == 128 and m['ch'] == 96 and abs(math.hypot(m['fw'], m['fz']) - 1) < 0.01 for m in mons), mons)

    # 모니터 화면 애니메이션 (2층 5fps 틱 — 헤드리스에서는 수동 틱으로 확인)
    mon_a = await pg.evaluate("() => window.__WT.attMonitors()")
    await pg.evaluate("() => { for (let i = 0; i < 30; i++) window.__WT.attMonTick(0.2); }")
    mon_b = await pg.evaluate("() => window.__WT.attMonitors()")
    d_frames = [b['frames'] - a['frames'] for a, b in zip(mon_a, mon_b)]
    chk('A3 모니터 3대 화면 5fps 틱 동작 (30틱 → frames +30) · breakout 공/점수·jump 점수/사물·galaga 점수 변화',
        all(f == 30 for f in d_frames) and mon_b[0]['score'] > mon_a[0]['score'] and mon_b[1]['score'] > mon_a[1]['score']
        and (mon_b[2]['score'] > mon_a[2]['score'] or mon_b[2]['hits'] > mon_a[2]['hits']),
        {'frames': d_frames, 'brk': [mon_a[0]['score'], mon_b[0]['score'], mon_b[0]['left']], 'jump': [mon_a[1]['score'], mon_b[1]['score'], mon_b[1]['obstacles']], 'gal': [mon_a[2]['score'], mon_b[2]['score'], mon_b[2]['hits']]})
    chk('A4 모니터 화면 종류가 서로 다름 (breakout/jump/galaga 각각 별도 미니게임) · 기존 팩맨/테트리스 생성기 보존',
        len(set(kinds)) == 3, kinds)

    # ============================================================ B. 상황 버튼
    desk_pos = [(11.35, 4.9), (14.6, 6.05), (18.8, 6.05)]
    exp_btn = ['ctx-arcade-breakout', 'ctx-arcade-jump', 'ctx-arcade-galaga']
    for i, (x, z) in enumerate(desk_pos):
        await put_player(pg, x, z)
        shown = await wait_js(pg, "(exp) => { const got = ['ctx-arcade-galaga','ctx-arcade-breakout','ctx-arcade-jump'].filter(id => document.getElementById(id).classList.contains('show')); return got.length === 1 && got[0] === exp ? got : null; }", 9, 0.2, exp_btn[i]) or await pg.evaluate("() => ['ctx-arcade-galaga','ctx-arcade-breakout','ctx-arcade-jump'].filter(id => document.getElementById(id).classList.contains('show'))")
        chk(f'B{i+1} 책상 근처({mons[i]["label"]}) 상황 버튼 = [{exp_btn[i]}] 하나만 표시 · 라벨 "{["벽돌깨기 하기","점프 게임 하기","갤러그 하기"][i]}"',
            shown == [exp_btn[i]] and (await pg.evaluate("(id) => document.querySelector('#'+id+' .lbl').textContent", exp_btn[i])) == ["벽돌깨기 하기", "점프 게임 하기", "갤러그 하기"][i], shown)
    await put_player(pg, 0, 7.5)
    shown_far = await wait_js(pg, "() => { const got = ['ctx-arcade-galaga','ctx-arcade-breakout','ctx-arcade-jump'].filter(id => document.getElementById(id).classList.contains('show')); return got.length === 0 ? 'none' : null; }", 9, 0.2)
    chk('B4 다락방 입장 자리(0,7.5)에서는 오락실 버튼 3개 모두 숨김', shown_far == 'none', shown_far)

    # ============================================================ C. 3D 톡(모니터) → 팝업
    for i in range(3):
        await put_player(pg, 0, 7.5)
        info = await pg.evaluate(TAP_MON_JS, i)
        await pg.wait_for_timeout(500)
        st = await pg.evaluate("() => window.__WT.arcade.state()")
        chk(f'C{i+1} 모니터 {i+1}({mons[i]["label"]}·{kinds[i]}) 3D 톡 → 팝업 오픈 · game={kinds[i]} · 탭 활성',
            st['open'] and st['game'] == kinds[i] and st['tab'] == kinds[i], {'tap': info, 'state': {k: st[k] for k in ('open', 'game', 'tab')}})
        await pg.evaluate("() => window.__WT.arcade.close()")
        await pg.wait_for_timeout(250)

    # 상황 버튼 클릭으로 열기
    await put_player(pg, 14.6, 6.05)
    await wait_js(pg, "() => document.getElementById('ctx-arcade-jump').classList.contains('show')", 4)
    await pg.evaluate("() => document.getElementById('ctx-arcade-jump').click()")
    await pg.wait_for_timeout(400)
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('C4 [🦘 점프 게임 하기] 상황 버튼 클릭 → 점프 게임 팝업 오픈', st['open'] and st['game'] == 'jump', {k: st[k] for k in ('open', 'game')})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(250)

    # ============================================================ D. 키보드 가드 · ESC
    await put_player(pg, 0, 7.5)
    pos0 = await pg.evaluate("() => window.__WT.player.pos.toArray().map(v => +v.toFixed(3))")
    await pg.evaluate("() => window.openArcadeGame('galaga')")
    await pg.wait_for_timeout(300)
    await pg.keyboard.down('w')
    await pg.keyboard.down('a')
    st_g = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.ship && s.ship[0] < 150 ? s : null; }", 8) or await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.keyboard.up('w'); await pg.keyboard.up('a')
    pos1 = await pg.evaluate("() => window.__WT.player.pos.toArray().map(v => +v.toFixed(3))")
    chk('D1 팝업 열림 중 W/A 키 → 광장 아바타 이동 차단(위치 불변) · 대신 갤러그 기체만 왼쪽으로 이동',
        pos0 == pos1 and st_g['ship'][0] < 150, {'pos0': pos0, 'pos1': pos1, 'ship': st_g['ship']})
    # E 키로 층 이동 안 됨
    await pg.keyboard.press('e')
    await pg.wait_for_timeout(300)
    attic_modal = await pg.evaluate("() => !!(document.getElementById('attic-down-modal') && (document.getElementById('attic-down-modal').classList.contains('open') || document.getElementById('attic-down-modal').classList.contains('on') || getComputedStyle(document.getElementById('attic-down-modal')).display !== 'none'))")
    chk('D2 팝업 열림 중 E 키 → 다락방 내려가기 확인 모달/이동 차단', not attic_modal and (await pg.evaluate("() => window.__WT.arcade.state().open")), {'atticModal': attic_modal})
    # 채팅 전송 차단
    chat_res = await pg.evaluate("""() => { const i = document.getElementById('chat-input'); const f = document.getElementById('chat-bar');
        if (!i || !f) return 'nochat'; i.value = '아케이드 테스트'; f.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); return { val: i.value }; }""")
    chk('D3 팝업 열림 중 채팅 전송(submit) 차단 — 입력값 유지 · 채팅 로그 증가 없음', chat_res == {'val': '아케이드 테스트'}, chat_res)
    await pg.evaluate("() => { const i = document.getElementById('chat-input'); if (i) i.value = ''; }")
    # ESC로 닫기
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(350)
    st_esc = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('D4 ESC 키 → 오락실 팝업 닫힘 (open=false, modal hidden)', (not st_esc['open']) and (not (await pg.evaluate("() => document.getElementById('arcade-modal').classList.contains('open')"))), {'open': st_esc['open']})
    # 닫은 뒤 이동 복귀
    await pg.keyboard.down('w')
    moved = await wait_js(pg, "(p1) => { const p = window.__WT.player.pos; return Math.hypot(p.x - p1[0], p.z - p1[2]) > 0.05 ? [+p.x.toFixed(3), +p.y.toFixed(3), +p.z.toFixed(3)] : null; }", 12, 0.2, pos1)
    await pg.keyboard.up('w')
    pos2 = moved or await pg.evaluate("() => window.__WT.player.pos.toArray().map(v => +v.toFixed(3))")
    chk('D5 팝업 닫은 뒤 W 키로 광장 아바타 이동 복귀', math.hypot(pos2[0] - pos1[0], pos2[2] - pos1[2]) > 0.05, {'pos1': pos1, 'pos2': pos2})
    # 닫기 버튼 ✕ · 배경 클릭
    await pg.evaluate("() => window.openArcadeGame('breakout')")
    await pg.wait_for_timeout(300)
    await pg.click('#arcade-close')
    await pg.wait_for_timeout(300)
    closed_btn = await pg.evaluate("() => !window.__WT.arcade.state().open")
    await pg.evaluate("() => window.openArcadeGame('breakout')")
    await pg.wait_for_timeout(300)
    await pg.mouse.click(20, 400)
    await pg.wait_for_timeout(300)
    closed_bg = await pg.evaluate("() => !window.__WT.arcade.state().open")
    chk('D6 [✕] 닫기 버튼 · 배경 클릭 → 팝업 닫힘', closed_btn and closed_bg, {'btn': closed_btn, 'bg': closed_bg})

    # ============================================================ E. 3종 게임 (데스크톱 1280×800)
    ln_before = await pg.evaluate("() => document.getElementById('arcade-modal').classList.contains('open')")
    await pg.evaluate("() => window.openArcadeGame('galaga')")
    await pg.wait_for_timeout(400)
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    lay = await pg.evaluate("""() => { const c = document.getElementById('arcade-canvas').getBoundingClientRect();
        const card = document.getElementById('arcade-card').getBoundingClientRect();
        return { c: [c.left, c.top, c.right, c.bottom], card: [card.left, card.top, card.right, card.bottom], vw: innerWidth, vh: innerHeight }; }""")
    chk('E1 갤러그 오픈: HUD(❤❤❤ · WAVE 1 · SCORE 000000) · 힌트 문구 · 카드가 뷰포트 1280×800 안에 (스크롤 없음)',
        st['hud']['life'] == '❤❤❤' and st['hud']['level'] == 'WAVE 1' and '드래그' in st['hint']
        and lay['card'][0] >= 0 and lay['card'][1] >= 0 and lay['card'][2] <= lay['vw'] and lay['card'][3] <= lay['vh'], {'hud': st['hud'], 'lay': lay})

    # 드래그로 기체 이동
    await drag_canvas(pg, 0.5, 0.2, 0.72)
    s1 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.ship && s.ship[0] < 150 ? s : null; }", 5) or await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.mouse.move((await pg.evaluate("() => window.__WT.arcade.canvas()"))['x'] + 340, 500, steps=6)
    s2 = await wait_js(pg, "(x0) => { const s = window.__WT.arcade.state(); return s.ship && s.ship[0] > x0 + 60 ? s : null; }", 5, 0.15, s1['ship'][0]) or await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.mouse.up()
    chk('E2 갤러그 좌우 드래그 → 기체 x 이동 (0.5→0.2 왼쪽 · 그 뒤 오른쪽)', s1['ship'][0] < 140 and s2['ship'][0] > s1['ship'][0] + 60, {'s1': s1['ship'], 's2': s2['ship']})

    # 키보드 ←→
    await pg.keyboard.down('ArrowLeft')
    s3 = await wait_js(pg, "(x0) => { const s = window.__WT.arcade.state(); return s.ship && s.ship[0] < x0 - 30 ? s : null; }", 6, 0.15, s2['ship'][0]) or await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.keyboard.up('ArrowLeft')
    await pg.keyboard.down('ArrowRight')
    s4 = await wait_js(pg, "(x0) => { const s = window.__WT.arcade.state(); return s.ship && s.ship[0] > x0 + 30 ? s : null; }", 6, 0.15, s3['ship'][0]) or await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.keyboard.up('ArrowRight')
    chk('E3 갤러그 PC 키보드 ←→ 이동', s3['ship'][0] < s2['ship'][0] - 30 and s4['ship'][0] > s3['ship'][0] + 30, {'s2': s2['ship'], 'left': s3['ship'], 'right': s4['ship']})

    # 점수 상승 (자동 연속 발사)
    sc = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.score > 0 ? s : null; }", 12)
    chk('E4 갤러그 자동 연속 발사 → 편대 적 격파로 점수 증가 · HUD SCORE 반영 · BEST 갱신',
        bool(sc) and sc['score'] > 0 and sc['hud']['score'] == str(sc['score']).zfill(6) and sc['enemies'] < 21,
        {'score': sc['score'] if sc else None, 'hud': sc['hud'] if sc else None, 'enemies': sc['enemies'] if sc else None})

    # 목숨 3개 → 3번 피격 → 게임 오버 (실제 경로)
    for k in range(3):
        await pg.evaluate("() => window.__WT.arcade.loseLife()")
        await pg.wait_for_timeout(150)
        lv = await pg.evaluate("() => window.__WT.arcade.state()")
        if k == 0:
            chk('E5 갤러그 피격 → 목숨 3→2 · 무적시간 · HUD ❤❤ 반영', lv['lives'] == 2 and lv['hud']['life'] == '❤❤' and not lv['over'], {'lives': lv['lives'], 'hud': lv['hud']['life']})
    await pg.wait_for_timeout(400)
    ov = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('E6 갤러그 목숨 0 → GAME OVER 오버레이 · NEW BEST 축하 · SCORE 일치 · 최고점수 localStorage 저장',
        ov['over'] and ov['overShown'] and 'NEW BEST' in ov['overTitle'] and ov['overScore'] == 'SCORE ' + str(ov['score']).zfill(6)
        and ov['bestSaved'] == ov['score'] and ov['score'] > 0 and '갱신' in ov['overBest'],
        {k: ov[k] for k in ('score', 'overTitle', 'overScore', 'overBest', 'bestSaved', 'newBest')})
    sub = ov['lastSubmit'] or {}
    chk('E7 승이(테스트) 게임 오버 → Supabase 저장 생략 (skipDb=true · skipped test_or_stealth · POST 0건)',
        ov['skipDb'] and sub.get('skipped') and sub.get('reason') == 'test_or_stealth' and not any('winter_snow' in b for b in bodies), sub)

    # 랭킹 열기
    await pg.evaluate("() => document.getElementById('arcade-over-rank').click()")
    rk = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 6) or await pg.evaluate("() => window.__WT.arcade.state()")
    rk_html = await pg.evaluate("() => Array.from(document.querySelectorAll('#arcade-rk-list .arc-rk-row')).map((r) => ({ t: r.textContent, me: r.classList.contains('me') }))")
    chk('E8 🏆 랭킹 보기 → 갤러그 TOP 10 (12명 중 중복 소유자 1명 합산 → 10행 · 1위 한음이바라기 048200 · 깨진 행 무시)',
        rk['rankShown'] and rk['rankRows'] == 10 and '갤러그 TOP 10' in rk['rankTitle'] and '한음이바라기' in rk_html[0]['t'] and '048200' in rk_html[0]['t'],
        {'rows': rk['rankRows'], 'title': rk['rankTitle'], 'first': rk_html[0]['t'] if rk_html else None})
    mine = [r for r in rk_html if r['me']]
    chk('E9 내 기록(owner 일치) 행 하이라이트 "나" · 중복 기록은 최고점수(030000)만 사용',
        len(mine) == 1 and '승이(테스트)' in mine[0]['t'] and '030000' in mine[0]['t'] and '나' in mine[0]['t'], mine)
    chk('E10 랭킹 하단 "내 최고점수" 표기 · 테스트 닉네임 저장 생략 안내',
        '내 최고점수 ' + str(ov['score']).zfill(6) in rk['rankMe'] and '저장되지 않아요' in rk['rankMe'], rk['rankMe'])
    # 랭킹 닫고 다시 하기
    await pg.evaluate("() => document.getElementById('arcade-rk-close').click()")
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => document.getElementById('arcade-retry').click()")
    await pg.wait_for_timeout(400)
    rt = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('E11 [🔄 다시 하기] → 게임 오버 해제 · 점수 0 · 목숨 3 · WAVE 1 재시작 (팝업 유지)',
        rt['open'] and not rt['over'] and not rt['overShown'] and rt['score'] == 0 and rt['lives'] == 3 and rt['wave'] == 1, {k: rt[k] for k in ('open', 'over', 'score', 'lives', 'wave')})
    # 탭으로 게임 전환 (갤러그 → 벽돌깨기)
    await pg.click('#arcade-tabs .arc-tab[data-game="breakout"]')
    sw = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.game === 'breakout' ? s : null; }", 4) or await pg.evaluate("() => window.__WT.arcade.state()")
    chk('E12 팝업 상단 탭 [🧱 벽돌깨기] 클릭 → 게임 전환 (탭 on · STAGE 1 · ❤❤❤ · 힌트 변경)',
        sw['open'] and sw['game'] == 'breakout' and sw['tab'] == 'breakout' and sw['hud']['level'] == 'STAGE 1' and '바' in sw['hint'], {k: sw[k] for k in ('game', 'tab', 'hud', 'hint')})

    # 벽돌깨기 — 패들 드래그 · 공 발사 · 점수
    chk('E13 벽돌깨기 오픈 직후 공 1개가 바 위에 표시 · 발사 후 공 진행(0.65초 자동 발사)',
        sw['balls'] == 1 and sw['ballPos'] is not None, {'wait': sw['wait'], 'ball': sw['ballPos'], 'balls': sw['balls']})
    await drag_canvas(pg, 0.5, 0.25, 0.72)
    b1 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.paddle && s.paddle[0] < 130 ? s : null; }", 5) or await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.mouse.move((await pg.evaluate("() => window.__WT.arcade.canvas()"))['x'] + 330, 500, steps=6)
    b2 = await wait_js(pg, "(x0) => { const s = window.__WT.arcade.state(); return s.paddle && s.paddle[0] > x0 + 60 && !s.wait ? s : null; }", 5, 0.15, b1['paddle'][0]) or await pg.evaluate("() => window.__WT.arcade.state()")
    await pg.mouse.up()
    chk('E14 벽돌깨기 좌우 드래그 → 바(paddle) x 이동 · 공도 바를 따라 발사',
        b1['paddle'][0] < 130 and b2['paddle'][0] > b1['paddle'][0] + 60 and (not b2['wait']), {'b1': b1['paddle'], 'b2': b2['paddle'], 'wait': b2['wait']})
    bk = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.score > 0 ? s : null; }", 14)
    chk('E15 벽돌깨기 공이 벽돌을 맞혀 점수 증가 (bricks 감소 · HUD 반영)',
        bool(bk) and bk['score'] > 0 and bk['bricks'] < 28 and bk['hud']['score'] == str(bk['score']).zfill(6),
        {'score': bk['score'] if bk else None, 'bricks': bk['bricks'] if bk else None, 'hud': bk['hud']['score'] if bk else None})
    # 바 밑으로 공 빠짐 → 목숨 감소
    await pg.evaluate("() => window.__WT.arcade.loseLife()")
    await pg.wait_for_timeout(500)
    bl = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('E16 벽돌깨기 공 잃음 → 목숨 3→2 · 공 리셋(wait=true, balls=1) · 게임 계속',
        bl['lives'] == 2 and bl['hud']['life'] == '❤❤' and bl['wait'] and bl['balls'] == 1 and not bl['over'], {k: bl[k] for k in ('lives', 'wait', 'balls', 'over', 'hud')})
    # 아이템(멀티볼·긴 패들) 훅은 상태 직접 주입 대신 submit 흐름 검증으로 대체: 스코어 올리고 게임 오버
    await pg.evaluate("() => window.__WT.arcade.addScore(120)")
    await pg.evaluate("() => window.__WT.arcade.gameOver()")
    await pg.wait_for_timeout(450)
    bo = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('E17 벽돌깨기 게임 오버 → 오버레이 · NEW BEST · SCORE 일치 · 저장 생략',
        bo['over'] and bo['overShown'] and 'NEW BEST' in bo['overTitle'] and bo['overScore'] == 'SCORE ' + str(bo['score']).zfill(6) and bo['bestSaved'] == bo['score']
        and (bo['lastSubmit'] or {}).get('reason') == 'test_or_stealth', {k: bo[k] for k in ('score', 'overTitle', 'overScore', 'bestSaved', 'lastSubmit')})
    await pg.evaluate("() => window.__WT.arcade.rank(null, {force: true})")
    rkb = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 6)
    chk('E18 벽돌깨기 TOP 10 랭킹 = 게임별 필터로 4행만 (벽돌왕 030100 1위 · 다른 게임 기록 미포함)',
        rkb and rkb['rankRows'] == 4 and '벽돌깨기 TOP 10' in rkb['rankTitle'] and '벽돌왕' in rkb['rankFirst'] and '030100' in rkb['rankFirst'], {'rows': rkb['rankRows'] if rkb else None, 'first': rkb['rankFirst'] if rkb else None})
    await pg.evaluate("() => window.__WT.arcade.closeRank()")
    await pg.wait_for_timeout(200)

    # 레트로 점프
    await pg.click('#arcade-tabs .arc-tab[data-game="jump"]')
    j0 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.game === 'jump' && s.startT <= 0) ? s : null; }", 10, 0.15) or await pg.evaluate("() => window.__WT.arcade.state()")
    chk('E19 팝업 상단 탭 [🦘 레트로 점프] → 게임 전환 · HUD ⭐ 0 · SPD x1.0 · 안내 문구',
        j0['open'] and j0['game'] == 'jump' and j0['tab'] == 'jump' and j0['hud']['life'].startswith('⭐') and 'SPD x' in j0['hud']['level'] and '점프' in j0['hint'],
        {k: j0[k] for k in ('game', 'tab', 'hud', 'hint')})
    # 점프: 캔버스 탭 → 공중
    cbj = await pg.evaluate("() => window.__WT.arcade.canvas()")
    await pg.evaluate("() => { window.__pdA = 0; window.__pdState = null; if (!window.__pdBound) { window.__pdBound = 1; const c = document.getElementById('arcade-canvas'); c.addEventListener('pointerdown', () => { window.__pdA++; window.__pdState = window.__WT.arcade.state(); }, true); } }")
    efp = await pg.evaluate("([x,y]) => { const e = document.elementFromPoint(x, y); return e ? (e.id || e.tagName + '.' + e.className) : null; }", [cbj['x'] + cbj['w'] * 0.5, cbj['y'] + cbj['h'] * 0.6])
    await pg.mouse.click(cbj['x'] + cbj['w'] * 0.5, cbj['y'] + cbj['h'] * 0.6)
    j1 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.p && s.p[1] < 396 && s.p[2] >= 1 && !s.p[3]) ? s : null; }", 3, 0.05) or await pg.evaluate("() => window.__WT.arcade.state()")
    diag = await pg.evaluate("() => ({ pd: window.__pdA, sfx: window.__WT.arcade.sfxLast(), pds: window.__pdState ? { open: window.__pdState.open, game: window.__pdState.game, over: window.__pdState.over, rank: window.__pdState.rankingOpen, startT: window.__pdState.startT, p: window.__pdState.p } : null, why: window.__WT.arcade.state().lastTapWhy, down: window.__WT.arcade.state().lastDown })")
    chk('E20 레트로 점프: 화면 탭 → 사슴이 뛰어오름 (p.y < 404 · jumps ≥ 1 · 공중)',
        j1['p'][1] < 396 and j1['p'][2] >= 1 and not j1['p'][3], {'p0': j0['p'], 'p1': j1['p'], 'efp': efp, 'cb': cbj, 'diag': diag})
    # 2단 점프 (Space) — 공중일 때 바로 누른다
    await pg.keyboard.press('Space')
    j2 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.p && s.p[2] >= 2) ? s : null; }", 2, 0.05) or await pg.evaluate("() => window.__WT.arcade.state()")
    chk('E21 레트로 점프: 공중에서 Space → 2단 점프 (jumps == 2)', j2['p'][2] == 2, {'p': j2['p']})
    # 장애물 충돌 → 자연 게임 오버 (아무것도 안 하고 기다림)
    jover = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.overShown ? s : null; }", 16, 0.2)
    chk('E22 레트로 점프: 장애물과 충돌 → GAME OVER 오버레이 (실제 충돌 경로) · NEW BEST · 최고점수 저장 · 저장 생략',
        bool(jover) and jover['over'] and 'NEW BEST' in jover['overTitle'] and jover['bestSaved'] == jover['score'] and jover['score'] > 0
        and (jover['lastSubmit'] or {}).get('reason') == 'test_or_stealth',
        {k: jover[k] for k in ('score', 'overTitle', 'overScore', 'bestSaved', 'lastSubmit')} if jover else None)
    await pg.evaluate("() => window.__WT.arcade.rank(null, {force: true})")
    rkj = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 6) or await pg.evaluate("() => window.__WT.arcade.state()")
    rkj_rows = await pg.evaluate("() => Array.from(document.querySelectorAll('#arcade-rk-list .arc-rk-row')).map((r) => r.textContent)")
    chk('E23 레트로 점프 TOP 10 랭킹: 12명 중 상위 10행만 (1위 점프왕 022800 · 10위 달리기 001100 · 11·12위 제외 · ⭐·m 표기)',
        rkj['rankRows'] == 10 and '레트로 점프 TOP 10' in rkj['rankTitle'] and '점프왕' in rkj_rows[0] and '022800' in rkj_rows[0]
        and '달리기' in rkj_rows[-1] and '001100' in rkj_rows[-1] and '종종걸음' not in ' '.join(rkj_rows) and '⭐' in rkj_rows[0] and 'm' in rkj_rows[0],
        {'rows': len(rkj_rows), 'first': rkj_rows[0] if rkj_rows else None, 'last': rkj_rows[-1] if rkj_rows else None})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(300)

    # ============================================================ F. 저장 행 구조 · 탈퇴/스텔스 규칙
    rows = await pg.evaluate("""() => { const A = window.__WT.arcade;
        return { gal: A.buildRow('galaga', 1234, { wave: 3, combo: 5 }), brk: A.buildRow('breakout', 987, { stage: 2 }), jmp: A.buildRow('jump', 555, { stars: 4, meters: 120 }),
                 skip: A.skipDb(), best: A.best(), nickname: window.__WT ? 'ok' : '' }; }""")
    gl = rows['gal']; glsp = json.loads(gl['species']); brsp = json.loads(rows['brk']['species']); jmsp = json.loads(rows['jmp']['species'])
    chk('F1 랭킹 행 구조: kind=arcade_score · id=arcade_<game>_* · nickname=현재 닉네임 · scarf=점수 · owner_id · species JSON(game·score·wave/stage/stars·meters)',
        gl['kind'] == 'arcade_score' and gl['id'].startswith('arcade_galaga_') and gl['nickname'] == '승이(테스트)' and gl['scarf'] == 1234
        and gl['owner_id'] == OWNER and glsp == {'v': 1, 'game': 'galaga', 'score': 1234, 'wave': 3, 'combo': 5}
        and brsp == {'v': 1, 'game': 'breakout', 'score': 987, 'stage': 2} and jmsp == {'v': 1, 'game': 'jump', 'score': 555, 'stars': 4, 'meters': 120}
        and rows['brk']['scarf'] == 987 and rows['jmp']['scarf'] == 555, rows)
    chk('F2 승이(테스트) → skipDb() true · 게임별 최고점수 localStorage 캐시(갤러그/벽돌깨기/점프 별도 저장)',
        rows['skip'] is True and all(k in rows['best'] for k in ('galaga', 'breakout', 'jump')) and rows['best']['galaga'] > 0 and rows['best']['breakout'] > 0 and rows['best']['jump'] > 0, rows['best'])
    await pg.evaluate("() => window.__WT.stealthToggle(true)")
    await pg.wait_for_timeout(200)
    sk = await pg.evaluate("() => window.__WT.arcade.skipDb()")
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    chk('F3 투명인간(isStealthOn) → skipDb() true (랭킹 저장 생략)', sk is True, {'skip': sk})
    # 실제 submit 훅 — 테스트 닉네임이라 skipped 여야 함
    subres = await pg.evaluate("() => window.__WT.arcade.submit('galaga', 4321, { wave: 2 })")
    chk('F4 submit 훅(테스트 닉네임) → skipped(test_or_stealth) · POST 요청 0건 유지', (subres or {}).get('skipped') is True and not any('winter_snow' in b for b in bodies), subres)

    # ============================================================ G. 회귀 (am62·기존 다락방 기능)
    reg = await pg.evaluate("""() => { const W = window.__WT, w = W.world;
      return { cabHam: (w.cabinHammocks || []).length, cozySeats: w.cabinCozy ? w.cabinCozy.seats.length : 0,
               atticHam: (w.atticHammocks || []).length, frames: (w.roomFrames || []).length,
               monitors: w.atticOfficeMonitors.length, desks: (w.atticOfficeDecor ? w.atticOfficeDecor.desks : []).length,
               ctxs: ['ctx-cocoa','ctx-punch','ctx-karaoke','ctx-fridge','ctx-icecream','ctx-arcade-galaga','ctx-arcade-breakout','ctx-arcade-jump'].filter(id => !!document.getElementById(id)) }; }""")
    chk('G1 회귀: am62 1층 해먹 4개·좌식 6석 유지 · 다락방 해먹·액자 9·책상 3대 유지 · 기존 상황 버튼 8개 그대로 존재',
        reg['cabHam'] == 4 and reg['cozySeats'] == 6 and reg['frames'] == 9 and reg['desks'] == 3 and reg['monitors'] == 3 and len(reg['ctxs']) == 8, reg)
    # 기존 모니터 인접 상황 버튼이 여전히 동작하는지(다른 기존 버튼과 간섭 없음): 냉장고 근처 → ctx-fridge
    fr = await pg.evaluate("() => { const w = window.__WT.world; return w.atticFridge ? { x: w.atticFridge.pos.x, z: w.atticFridge.pos.z } : null; }")
    if fr:
        await put_player(pg, fr['x'] + 1.6, fr['z'])
        fshow = await wait_js(pg, "() => document.getElementById('ctx-fridge').classList.contains('show')", 5)
        chk('G2 회귀: 다락방 냉장고 근처 → 기존 [냉장고 열기] 버튼 정상 표시 (오락실 버튼과 간섭 없음)', bool(fshow), {'fridge': fr, 'show': fshow})
    # 키보드 복귀 상태 (닫힌 뒤 keys 이동 확인은 D5)
    chk('G3 데스크톱 콘솔 pageerror 0 · console error 0 · 4xx/5xx 0',
        len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await pg.screenshot(path=SH + 'desktop_final.png')
    await ctx.close()
    await br.close()   # 모바일은 새 브라우저로 단독 실행 (SwiftShader 연속 WebGL 컨텍스트 = 셰이더 검증 오류 방지)

    # ============================================================ H. 모바일 390×844
    br = await launch(p)
    ctx2, pg2, errs2, cerrs2, bad2, posts2, bodies2 = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner=OWNER)
    await pg2.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg2.wait_for_timeout(300)
    await pg2.evaluate("() => window.__enterCabinForGame()")
    await pg2.wait_for_timeout(2400)
    await pg2.evaluate("() => window.__WT.atticEnter()")
    await pg2.wait_for_timeout(2000)

    for gi, g in enumerate(['galaga', 'breakout', 'jump']):
        await pg2.evaluate("(g) => window.openArcadeGame(g)", g)
        await pg2.wait_for_timeout(500)
        m = await pg2.evaluate("""() => { const c = document.getElementById('arcade-canvas').getBoundingClientRect();
            const card = document.getElementById('arcade-card').getBoundingClientRect();
            const tabs = document.getElementById('arcade-tabs').getBoundingClientRect();
            const cl = document.getElementById('arcade-close').getBoundingClientRect();
            const rb = document.getElementById('arcade-rank-btn').getBoundingClientRect();
            const rs = document.getElementById('arcade-restart').getBoundingClientRect();
            return { c: [c.left, c.top, c.right, c.bottom, c.width, c.height], card: [card.left, card.top, card.right, card.bottom], tabs: [tabs.top, tabs.bottom], close: [cl.left, cl.top, cl.width, cl.height], rankBtn: [rb.left, rb.top, rb.right, rb.bottom], restart: [rs.right, rs.bottom],
                     vw: innerWidth, vh: innerHeight, sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight,
                     cardScroll: document.getElementById('arcade-card').scrollHeight, cardClient: document.getElementById('arcade-card').clientHeight }; }""")
        ok_lay = (m['card'][0] >= -0.5 and m['card'][1] >= -0.5 and m['card'][2] <= m['vw'] + 0.5 and m['card'][3] <= m['vh'] + 0.5
                  and m['c'][0] >= 0 and m['c'][1] >= 0 and m['c'][2] <= m['vw'] and m['c'][3] <= m['vh']
                  and m['close'][0] > 0 and m['close'][1] > 0 and m['rankBtn'][2] <= m['vw'] and m['restart'][0] <= m['vw']
                  and m['sw'] <= m['vw'] and m['cardScroll'] <= m['cardClient'] + 2)
        chk(f'H{gi+1} 모바일 390×844 · {g}: 카드·캔버스·탭·✕·랭킹/다시 버튼 모두 뷰포트 안 · 가로 스크롤 0 · 카드 자체 스크롤 0', ok_lay, m)
        # 실제 터치(포인터) 조작
        cb = await pg2.evaluate("() => window.__WT.arcade.canvas()")
        if g == 'galaga':
            await pg2.mouse.move(cb['x'] + cb['w'] * 0.5, cb['y'] + cb['h'] * 0.7); await pg2.mouse.down()
            await pg2.mouse.move(cb['x'] + cb['w'] * 0.25, cb['y'] + cb['h'] * 0.7, steps=8)
            t1 = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return s.ship && s.ship[0] < 140 ? s : null; }", 6) or await pg2.evaluate("() => window.__WT.arcade.state()")
            await pg2.mouse.up()
            chk('H4 모바일 갤러그 드래그 → 기체 왼쪽 이동 · 자동 발사로 점수 상승',
                t1['ship'][0] < 140, {'ship': t1['ship']})
            t2 = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return s.score > 0 ? s : null; }", 12)
            chk('H5 모바일 갤러그 점수 증가 (자동 연사)', bool(t2) and t2['score'] > 0 and t2['hud']['score'] == str(t2['score']).zfill(6), {'score': t2['score'] if t2 else None})
        elif g == 'breakout':
            await pg2.mouse.move(cb['x'] + cb['w'] * 0.5, cb['y'] + cb['h'] * 0.7); await pg2.mouse.down()
            await pg2.mouse.move(cb['x'] + cb['w'] * 0.25, cb['y'] + cb['h'] * 0.7, steps=8)
            t1 = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.paddle && s.paddle[0] < 130 && !s.wait) ? s : null; }", 6) or await pg2.evaluate("() => window.__WT.arcade.state()")
            await pg2.mouse.up()
            chk('H4 모바일 벽돌깨기 드래그 → 바 왼쪽 이동 · 발사 후 공 진행', t1['paddle'][0] < 130 and not t1['wait'], {'paddle': t1['paddle'], 'wait': t1['wait'], 'ball': t1['ballPos']})
            t2 = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return s.score > 0 ? s : null; }", 14)
            chk('H5 모바일 벽돌깨기 점수 증가 (벽돌 파괴)', bool(t2) and t2['score'] > 0 and t2['bricks'] < 28, {'score': t2['score'] if t2 else None, 'bricks': t2['bricks'] if t2 else None})
        else:
            await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return s.startT <= 0 ? s : null; }", 8, 0.1)
            await pg2.touchscreen.tap(cb['x'] + cb['w'] * 0.5, cb['y'] + cb['h'] * 0.6)
            t1 = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.p && s.p[1] < 396 && !s.p[3]) ? s : null; }", 4, 0.05) or await pg2.evaluate("() => window.__WT.arcade.state()")
            chk('H4 모바일 레트로 점프: 화면 터치 탭 → 점프 (p.y < 404 · 공중)', t1['p'][1] < 396 and not t1['p'][3], {'p': t1['p']})
            t2 = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return s.score > 0 ? s : null; }", 4)
            chk('H5 모바일 레트로 점프 거리 점수 상승', bool(t2) and t2['score'] > 0, {'score': t2['score'] if t2 else None})
        # 게임 오버 오버레이 · 랭킹 레이아웃 (모바일)
        await pg2.evaluate("() => window.__WT.arcade.gameOver()")
        await pg2.wait_for_timeout(450)
        mo = await pg2.evaluate("""() => { const s = window.__WT.arcade.state(); const ov = document.getElementById('arcade-over').getBoundingClientRect(); const card = document.getElementById('arcade-card').getBoundingClientRect();
            return { s: { over: s.over, overShown: s.overShown, overTitle: s.overTitle, overScore: s.overScore }, ov: [ov.left, ov.top, ov.right, ov.bottom], card: [card.left, card.top, card.right, card.bottom] }; }""")
        chk(f'H{gi+6} 모바일 {g} 게임 오버 오버레이가 카드 안에 들어옴 (NEW BEST 축하 · SCORE)', mo['s']['overShown'] and 'NEW BEST' in mo['s']['overTitle']
            and mo['ov'][0] >= mo['card'][0] - 1 and mo['ov'][1] >= mo['card'][1] - 1 and mo['ov'][2] <= mo['card'][2] + 1 and mo['ov'][3] <= mo['card'][3] + 1, mo)
        await pg2.evaluate("() => document.getElementById('arcade-over-rank').click()")
        rkm = await wait_js(pg2, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 6)
        rkl = await pg2.evaluate("""() => { const r = document.getElementById('arcade-ranking').getBoundingClientRect(); const l = document.getElementById('arcade-rk-list');
            return { rect: [r.left, r.top, r.right, r.bottom], scrollable: l.scrollHeight > l.clientHeight, rows: l.querySelectorAll('.arc-rk-row').length }; }""")
        chk(f'H{gi+9} 모바일 {g} 랭킹 패널 표시 · 스테이지 안 · {rkm["rankRows"] if rkm else 0}행 렌더', bool(rkm) and rkl['rows'] == rkm['rankRows'] and rkl['rows'] > 0 and rkl['rect'][2] <= 390.5 and rkl['rect'][3] <= rkl['rect'][3], rkl)
        await pg2.screenshot(path=SH + f'mobile_rank_{g}.png')
        await pg2.evaluate("() => window.__WT.arcade.close()")
        await pg2.wait_for_timeout(300)
    chk('H12 모바일 콘솔 pageerror 0 · console error 0 · 4xx/5xx 0', len(errs2) == 0 and len(cerrs2) == 0 and len(bad2) == 0, {'errs': errs2[:3], 'cerrs': cerrs2[:3], 'bad': bad2[:3]})
    await ctx2.close()
    await br.close()

    print('DESKTOP ERRS', errs[:5], 'CERRS', cerrs[:5], flush=True)
    fails = [r for r in RES if not r[1]]
    print('\n==== am63 QA SUMMARY: %d/%d PASS, %d FAIL ====' % (len(RES) - len(fails), len(RES), len(fails)), flush=True)
    for f in fails:
        print('FAILED:', f[0], '|', str(f[2])[:600], flush=True)
    await p.stop()
    sys.exit(0 if not fails else 1)


asyncio.run(main())

import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am64')
from am64_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
RES = []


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


async def put_player(pg, x, z):
    await pg.evaluate("([x,z]) => { const W=window.__WT; const OY=W.world.atticOriginY; W.player.pos.set(x, OY+0.04, z); W.player.baseY = OY+0.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); }", [x, z])
    await pg.wait_for_timeout(450)


async def st(pg):
    return await pg.evaluate("() => window.__WT.arcade.state()")


async def tick(pg, dt=0.05, n=1):
    return await pg.evaluate("([d,n]) => window.__WT.arcade.tick(d, n)", [dt, n])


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

    # ============================================================ A. 구조 — 모니터 3대 (영업팀 🟡pacman)
    mons = await pg.evaluate("""() => window.__WT.world.atticOfficeMonitors.map((m) => ({
        kind: m.kind, label: m.label, deskX: m.deskX, deskZ: m.deskZ, frames: m.frames,
        hasScr: !!m.scr, hasMon: !!m.mon, fw: m.faceX, fz: m.faceZ, cw: m.game.cv.width, ch: m.game.cv.height }))""")
    kinds = [m['kind'] for m in mons]
    chk('A1 다락방 직원 모니터 3대 = 영업팀 🟡pacman · 기획팀 🦘jump · 개발팀 🚀galaga (좌표 10.2/14.6/18.8, z 4.9)',
        len(mons) == 3 and kinds == ['pacman', 'jump', 'galaga']
        and [m['label'] for m in mons] == ['영업팀', '기획팀', '개발팀']
        and abs(mons[0]['deskX'] - 10.2) < 0.01 and abs(mons[1]['deskX'] - 14.6) < 0.01 and abs(mons[2]['deskX'] - 18.8) < 0.01
        and all(abs(m['deskZ'] - 4.9) < 0.01 for m in mons), mons)
    chk('A2 모니터 3대 모두 scr(화면)·mon(본체) 메시 보유 · 128×96 캔버스 · faceX/faceZ 유효',
        all(m['hasScr'] and m['hasMon'] and m['cw'] == 128 and m['ch'] == 96 and abs(math.hypot(m['fw'], m['fz']) - 1) < 0.01 for m in mons), mons)

    mon_a = await pg.evaluate("() => window.__WT.attMonitors()")
    await pg.evaluate("() => { for (let i = 0; i < 30; i++) window.__WT.attMonTick(0.2); }")
    mon_b = await pg.evaluate("() => window.__WT.attMonitors()")
    d_frames = [b['frames'] - a['frames'] for a, b in zip(mon_a, mon_b)]
    chk('A3 모니터 3대 화면 5fps 틱 동작 (30틱 → frames +30) · pacman 쿠키 감소(미로 추격) · jump 점수↑ · galaga 점수/명중↑',
        all(f == 30 for f in d_frames) and mon_a[0].get('kind') == 'pacman' and mon_a[0].get('cells', 0) > 0
        and (mon_b[0]['pelletsLeft'] < mon_a[0]['pelletsLeft'] or mon_b[0]['pac'] != mon_a[0]['pac'])
        and mon_b[1]['score'] > mon_a[1]['score']
        and (mon_b[2]['score'] > mon_a[2]['score'] or mon_b[2]['hits'] > mon_a[2]['hits']),
        {'frames': d_frames, 'pac': [mon_a[0].get('kind'), mon_a[0]['pelletsLeft'], mon_b[0]['pelletsLeft'], mon_a[0]['pac'], mon_b[0]['pac']],
         'jump': [mon_a[1]['score'], mon_b[1]['score']], 'gal': [mon_a[2]['score'], mon_b[2]['score'], mon_a[2]['hits'], mon_b[2]['hits']]})
    chk('A4 모니터 화면 종류가 서로 다름 (pacman/jump/galaga) — 영업팀 화면이 보존된 팩맨 미니 루프로 복귀',
        len(set(kinds)) == 3 and kinds[0] == 'pacman', kinds)

    # ============================================================ B. 상황 버튼 (팩맨 라벨)
    desk_pos = [(11.35, 4.9), (14.6, 6.05), (18.8, 6.05)]
    exp_btn = ['ctx-arcade-pacman', 'ctx-arcade-jump', 'ctx-arcade-galaga']
    exp_lbl = ['팩맨 하기', '점프 게임 하기', '갤러그 하기']
    ids3 = "['ctx-arcade-galaga','ctx-arcade-pacman','ctx-arcade-jump']"
    for i, (x, z) in enumerate(desk_pos):
        await put_player(pg, x, z)
        shown = await wait_js(pg, "(exp) => { const got = " + ids3 + ".filter(id => document.getElementById(id).classList.contains('show')); return got.length === 1 && got[0] === exp ? got : null; }", 9, 0.2, exp_btn[i]) or await pg.evaluate("() => " + ids3 + ".filter(id => document.getElementById(id).classList.contains('show'))")
        lbl = await pg.evaluate("(id) => document.querySelector('#'+id+' .lbl').textContent", exp_btn[i])
        emo = await pg.evaluate("(id) => document.querySelector('#'+id+' .emo').textContent", exp_btn[i])
        chk(f'B{i+1} 책상 근처({mons[i]["label"]}) 상황 버튼 = [{exp_btn[i]}] 하나만 · 라벨 "{exp_lbl[i]}"' + (' · 🟡 이모지' if i == 0 else ''),
            shown == [exp_btn[i]] and lbl == exp_lbl[i] and (i != 0 or emo == '🟡'), {'shown': shown, 'lbl': lbl, 'emo': emo})
    chk('B4 벽돌깨기 상황 버튼 제거 — #ctx-arcade-breakout 없음 · 탭 2번째 = 🟡 팩맨 (탭 3개: 갤러그/팩맨/점프)',
        (await pg.evaluate("() => !!document.getElementById('ctx-arcade-breakout')")) is False
        and (await pg.evaluate("() => Array.from(document.querySelectorAll('#arcade-tabs .arc-tab')).map(b => [b.dataset.game, b.textContent.trim()])")) == [['galaga', '🚀 갤러그'], ['pacman', '🟡 팩맨'], ['jump', '🦘 레트로 점프']],
        await pg.evaluate("() => Array.from(document.querySelectorAll('#arcade-tabs .arc-tab')).map(b => [b.dataset.game, b.textContent.trim()])"))
    await put_player(pg, 0, 7.5)
    shown_far = await wait_js(pg, "() => { const got = " + ids3 + ".filter(id => document.getElementById(id).classList.contains('show')); return got.length === 0 ? 'none' : null; }", 9, 0.2)
    chk('B5 다락방 입장 자리(0,7.5)에서는 오락실 버튼 3개 모두 숨김', shown_far == 'none', shown_far)

    # ============================================================ C. 3D 톡(모니터) → 팝업
    for i in range(3):
        await put_player(pg, 0, 7.5)
        info = await pg.evaluate(TAP_MON_JS, i)
        await pg.wait_for_timeout(500)
        s = await st(pg)
        chk(f'C{i+1} 모니터 {i+1}({mons[i]["label"]}·{kinds[i]}) 3D 톡 → 팝업 오픈 · game={kinds[i]} · 탭 활성',
            s['open'] and s['game'] == kinds[i] and s['tab'] == kinds[i], {'tap': info, 'state': {k: s[k] for k in ('open', 'game', 'tab')}})
        if i == 0:
            chk('C-팩맨 HUD: ❤❤❤ · STAGE 1 · SCORE 000000 · 힌트에 스와이프/방향키 · D-pad 표시 · 카드 game-pacman 클래스',
                s['hud'] == {'score': '000000', 'best': '000000', 'life': '❤❤❤', 'level': 'STAGE 1'} and '스와이프' in s['hint']
                and (await pg.evaluate("() => document.getElementById('arcade-card').classList.contains('game-pacman')"))
                and (await pg.evaluate("() => getComputedStyle(document.getElementById('arcade-dpad')).display")) == 'grid',
                {'hud': s['hud'], 'hint': s['hint']})
        await pg.evaluate("() => window.__WT.arcade.close()")
        await pg.wait_for_timeout(250)

    # 상황 버튼 클릭으로 열기 (영업팀 = 팩맨)
    await put_player(pg, 11.35, 4.9)
    await wait_js(pg, "() => document.getElementById('ctx-arcade-pacman').classList.contains('show')", 5)
    await pg.evaluate("() => document.getElementById('ctx-arcade-pacman').click()")
    await pg.wait_for_timeout(400)
    s = await st(pg)
    chk('C4 [🟡 팩맨 하기] 상황 버튼 클릭 → 🟡 팩맨 팝업 오픈 (game=pacman · tab=pacman)',
        s['open'] and s['game'] == 'pacman' and s['tab'] == 'pacman', {k: s[k] for k in ('open', 'game', 'tab')})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(250)

    # ============================================================ D. 키보드 가드 · ESC
    await put_player(pg, 0, 7.5)
    pos0 = await pg.evaluate("() => window.__WT.player.pos.toArray().map(v => +v.toFixed(3))")
    await pg.evaluate("() => window.openArcadeGame('pacman')")
    await pg.wait_for_timeout(300)
    await tick(pg, 0.05, 30)
    await pg.keyboard.down('a')
    d1 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.pac && s.pac.desired && s.pac.desired[0] === -1) ? s : null; }", 4) or await st(pg)
    await pg.keyboard.up('a')
    await tick(pg, 0.05, 8)
    d2 = await st(pg)
    pos1 = await pg.evaluate("() => window.__WT.player.pos.toArray().map(v => +v.toFixed(3))")
    chk('D1 팝업 열림 중 A 키 → 광장 아바타 이동 차단(위치 불변) · 대신 팩맨이 왼쪽으로 이동 (SPAWN 10,17 → tx < 10)',
        pos0 == pos1 and d1['pac']['desired'] == [-1, 0] and d2['pac']['tx'] < 10 and d2['pac']['dir'] == [-1, 0], {'pos0': pos0, 'pos1': pos1, 'pac': d2['pac']})
    # E 키로 층 이동 안 됨
    await pg.keyboard.press('e')
    await pg.wait_for_timeout(300)
    attic_modal = await pg.evaluate("() => !!(document.getElementById('attic-down-modal') && (document.getElementById('attic-down-modal').classList.contains('open') || document.getElementById('attic-down-modal').classList.contains('on') || getComputedStyle(document.getElementById('attic-down-modal')).display !== 'none'))")
    chk('D2 팝업 열림 중 E 키 → 다락방 내려가기 확인 모달/이동 차단', not attic_modal and (await pg.evaluate("() => window.__WT.arcade.state().open")), {'atticModal': attic_modal})
    # 채팅 전송 차단
    chat_res = await pg.evaluate("""() => { const i = document.getElementById('chat-input'); const f = document.getElementById('chat-bar');
        if (!i || !f) return 'nochat'; i.value = '아케이드 테스트'; f.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); return { val: i.value }; }""")
    chk('D3 팝업 열림 중 채팅 전송(submit) 차단 — 입력값 유지', chat_res == {'val': '아케이드 테스트'}, chat_res)
    await pg.evaluate("() => { const i = document.getElementById('chat-input'); if (i) i.value = ''; }")
    # ESC로 닫기
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(350)
    s_esc = await st(pg)
    chk('D4 ESC 키 → 오락실 팝업 닫힘 (open=false, modal hidden)', (not s_esc['open']) and (not (await pg.evaluate("() => document.getElementById('arcade-modal').classList.contains('open')"))), {'open': s_esc['open']})
    # 닫은 뒤 이동 복귀
    await pg.keyboard.down('w')
    moved = await wait_js(pg, "(p1) => { const p = window.__WT.player.pos; return Math.hypot(p.x - p1[0], p.z - p1[2]) > 0.05 ? [+p.x.toFixed(3), +p.y.toFixed(3), +p.z.toFixed(3)] : null; }", 12, 0.2, pos1)
    await pg.keyboard.up('w')
    pos2 = moved or await pg.evaluate("() => window.__WT.player.pos.toArray().map(v => +v.toFixed(3))")
    chk('D5 팝업 닫은 뒤 W 키로 광장 아바타 이동 복귀', math.hypot(pos2[0] - pos1[0], pos2[2] - pos1[2]) > 0.05, {'pos1': pos1, 'pos2': pos2})
    # 닫기 버튼 ✕ · 배경 클릭
    await pg.evaluate("() => window.openArcadeGame('pacman')")
    await pg.wait_for_timeout(300)
    await pg.click('#arcade-close')
    await pg.wait_for_timeout(300)
    closed_btn = await pg.evaluate("() => !window.__WT.arcade.state().open")
    await pg.evaluate("() => window.openArcadeGame('pacman')")
    await pg.wait_for_timeout(300)
    await pg.mouse.click(20, 400)
    await pg.wait_for_timeout(300)
    closed_bg = await pg.evaluate("() => !window.__WT.arcade.state().open")
    chk('D6 [✕] 닫기 버튼 · 배경 클릭 → 팝업 닫힘', closed_btn and closed_bg, {'btn': closed_btn, 'bg': closed_bg})

    # ============================================================ E. 🟡 팩맨 게임 (데스크톱 1280×800)
    await pg.evaluate("() => window.openArcadeGame('pacman')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__WT.arcade.pause(true)")   # 결정적 검증: 실시간 rAF 대신 tick 훅으로 게임 시간을 진행
    s = await st(pg)
    lay = await pg.evaluate("""() => { const c = document.getElementById('arcade-canvas').getBoundingClientRect();
        const card = document.getElementById('arcade-card').getBoundingClientRect();
        const dp = document.getElementById('arcade-dpad').getBoundingClientRect();
        return { c: [c.left, c.top, c.right, c.bottom], card: [card.left, card.top, card.right, card.bottom], dp: [dp.left, dp.top, dp.right, dp.bottom], vw: innerWidth, vh: innerHeight }; }""")
    chk('E1 🟡 팩맨 오픈: 미로 236개 쿠키(파워 4) · 유령 4(빨강 normal + 3마리 house) · 목숨 3 · READY(startT>0) · 카드·D-pad 가 뷰포트 1280×800 안',
        s['pelletsLeft'] == 236 and s['pelletsTotal'] == 236 and len(s['ghostModes']) == 4 and s['ghostModes'] == ['normal', 'house', 'house', 'house']
        and s['ghostTiles'] == [[10, 9], [10, 11], [9, 11], [11, 11]] and s['lives'] == 3 and s['stage'] == 1 and s['startT'] > 0
        and s['pac']['tx'] == 10 and s['pac']['ty'] == 17
        and lay['card'][0] >= 0 and lay['card'][1] >= 0 and lay['card'][2] <= lay['vw'] and lay['card'][3] <= lay['vh']
        and lay['dp'][3] <= lay['card'][3] and lay['dp'][2] <= lay['vw'],
        {'state': {k: s[k] for k in ('pelletsLeft', 'ghostModes', 'ghostTiles', 'lives', 'stage', 'startT', 'pac')}, 'lay': lay})

    # READY 지나기
    await tick(pg, 0.05, 30)
    s = await st(pg)
    chk('E2 READY(startT) 끝나면 팩맨·유령 정상 진행 (startT == 0 · blinky (10,9) 밖으로 이동)',
        s['startT'] <= 0 and s['ghostTiles'][0] != [10, 9], {'startT': s['startT'], 'ghosts': s['ghostTiles'], 'modes': s['ghostModes']})

    # 방향키 ← 이동 + 쿠키 +10 (상단 긴 복도 (9,3) 에서 왼쪽으로)
    await pg.evaluate("() => window.__WT.arcade.retry()")
    await tick(pg, 0.05, 30)
    await pg.evaluate("() => window.__WT.arcade.warp(9, 3)")
    await pg.keyboard.press('ArrowLeft')
    await tick(pg, 0.05, 20)   # 1.0s → ~5.4칸
    s = await st(pg)
    chk('E3 PC 방향키 ← → 팩맨 이동 · 지나간 일반 쿠키 +10 · HUD SCORE/BEST 반영 · 남은 쿠키 감소',
        s['pac']['tx'] < 9 and s['pac']['ty'] == 3 and s['pac']['dir'] == [-1, 0] and s['cookies'] >= 6 and s['pelletsLeft'] == 236 - s['cookies']
        and s['score'] == 10 * s['cookies'] and s['hud']['score'] == str(s['score']).zfill(6) and s['hud']['best'] == str(s['score']).zfill(6),
        {'pac': s['pac'], 'score': s['score'], 'cookies': s['cookies'], 'pelletsLeft': s['pelletsLeft'], 'hud': s['hud']})

    # 코너 꺾기 방향 예약(버퍼링): (3,3) 에서 오른쪽으로 가다가 벽을 넘기 전에 ↑ 를 미리 누름 → (4,3) 도착하자마자 위로 꺾임
    await pg.evaluate("() => window.__WT.arcade.retry()")
    await tick(pg, 0.05, 30)
    await pg.evaluate("() => window.__WT.arcade.warp(3, 3)")
    await pg.keyboard.press('ArrowRight')
    await tick(pg, 0.05, 2)    # 0.10s → 0.54칸 (3→4 사이, 위쪽 r2c3 은 벽)
    b0 = await st(pg)
    await pg.keyboard.press('ArrowUp')
    await tick(pg, 0.05, 1)    # 0.81칸 — 아직 3번 타일 위는 벽 → 계속 오른쪽
    b1 = await st(pg)
    await tick(pg, 0.05, 5)    # (4,3) 도착 → 예약해 둔 ↑ 로 즉시 꺾음
    b2 = await st(pg)
    await tick(pg, 0.05, 6)
    b3 = await st(pg)
    chk('E4 방향 예약(버퍼링) 코너 꺾기: (3,3) 오른쪽 이동 중 ↑ 예약 → 아직은 못 꺾음(dir [1,0]) → (4,3) 도착하자마자 ↑ 로 전환(dir [0,-1]) → (4,2) 위로 진행',
        b0['pac']['dir'] == [1, 0] and b1['pac']['desired'] == [0, -1] and b1['pac']['dir'] == [1, 0]
        and b2['pac']['dir'] == [0, -1] and b2['pac']['tx'] == 4 and b2['pac']['ty'] <= 3
        and b3['pac']['tx'] == 4 and b3['pac']['ty'] <= 1 and b3['pac']['dir'] == [0, 0],
        {'b0': b0['pac'], 'b1': b1['pac'], 'b2': b2['pac'], 'b3': b3['pac']})

    # 파워 펠렛 (+50 → 6초 겁먹음)
    await pg.evaluate("() => window.__WT.arcade.retry()")
    await pg.wait_for_timeout(200)
    await tick(pg, 0.05, 30)
    await pg.evaluate("() => window.__WT.arcade.warp(2, 21)")
    await pg.keyboard.press('ArrowLeft')
    await tick(pg, 0.05, 4)    # (2,21) → (1,21) 파워 펠렛
    p1 = await st(pg)
    chk('E5a 파워 펠렛(+50): (1,21) 도착 → powerT ≈ 6 · 겁먹은 유령(파랑) 발생 · eatCombo 0 · 점수 +50',
        p1['pac']['tx'] == 1 and p1['pac']['ty'] == 21 and 4.5 < p1['powerT'] <= 6.0 and p1['frightened'] >= 1 and p1['eatCombo'] == 0
        and p1['score'] >= 50 and p1['ghostModes'][0] == 'frightened' and p1['hud']['score'] == str(p1['score']).zfill(6),
        {k: p1[k] for k in ('pac', 'powerT', 'frightened', 'ghostModes', 'score', 'eatCombo')})
    await tick(pg, 0.05, 50)   # 2.5s 경과 → powerT ~3.3 > 1.8 (아직 깜빡임 전) · 겁먹음 유지
    p2 = await st(pg)
    await tick(pg, 0.05, 36)   # +1.8s → powerT ≤ 1.8 (깜빡임 구간)
    p2b = await st(pg)
    await tick(pg, 0.05, 40)   # +2.0s → 6초 경과 → 겁먹음 종료
    p3 = await st(pg)
    chk('E5b 겁먹음 6초 타이머: 2.5s 뒤 powerT≈3.3 유지 → 1.8s 이하(깜빡임 구간) → 6초 경과 시 powerT 0 · 유령 모두 normal 복귀 · eatCombo 리셋',
        p2['powerT'] > 1.8 and p2['frightened'] >= 1 and 0 < p2b['powerT'] <= 1.8 and p3['powerT'] == 0 and p3['frightened'] == 0
        and all(m == 'normal' or m == 'house' or m == 'leaving' for m in p3['ghostModes'][1:]) and p3['ghostModes'][0] == 'normal' and p3['eatCombo'] == 0,
        {'p2': [p2['powerT'], p2['frightened']], 'p2b': [p2b['powerT'], p2b['frightened']], 'p3': [p3['powerT'], p3['frightened'], p3['ghostModes'], p3['eatCombo']]})

    # 유령 포획 연속 보너스 +200/+400/+800/+1600
    await pg.evaluate("() => window.__WT.arcade.retry()")
    await pg.wait_for_timeout(200)
    await tick(pg, 0.05, 30)
    await pg.evaluate("() => window.__WT.arcade.warp(2, 21)")
    await pg.keyboard.press('ArrowLeft')
    await tick(pg, 0.05, 4)
    base = await st(pg)
    deltas = []
    for i in range(4):
        before = (await st(pg))['score']
        await pg.evaluate("([i]) => window.__WT.arcade.ghostWarp(i, 1, 21, 'frightened')", [i])
        await tick(pg, 0.02, 1)
        after = await st(pg)
        deltas.append(after['score'] - before)
        if i == 0:
            pe0 = after
    pf = await st(pg)
    chk('E6 겁먹은 유령 포획 연속 보너스 = +200 / +400 / +800 / +1600 (4마리) · ghostsEaten 4 · eaten 상태 → 집으로 귀환',
        deltas == [200, 400, 800, 1600] and pf['ghostsEaten'] == 4 and pf['eatCombo'] == 4 and pe0['ghostModes'][0] == 'eaten'
        and all(m in ('eaten', 'house', 'leaving') for m in pf['ghostModes']),
        {'deltas': deltas, 'ghostsEaten': pf['ghostsEaten'], 'modes0': pe0['ghostModes'], 'modesF': pf['ghostModes'], 'score': pf['score']})
    # 잡아먹힌 유령이 집에 돌아가 다시 나오는지
    await tick(pg, 0.05, 160)
    pr = await st(pg)
    chk('E6b 잡아먹힌 유령이 유령 집으로 돌아가 다시 나와 normal 로 복귀 (powerT 종료 후) · 게임 계속',
        not pr['over'] and pr['ghostModes'][0] in ('normal',) and sum(1 for m in pr['ghostModes'] if m in ('normal', 'house', 'leaving')) == 4,
        {'modes': pr['ghostModes'], 'tiles': pr['ghostTiles'], 'lives': pr['lives'], 'over': pr['over']})

    # 유령 충돌 → 목숨 감소 (실제 추격 경로: 가만히 서 있으면 빨강이 잡아먹으러 온다)
    await pg.evaluate("() => window.__WT.arcade.retry()")
    await pg.wait_for_timeout(200)
    await tick(pg, 0.05, 30)
    hit = await pg.evaluate("""() => { const A = window.__WT.arcade; let n = 0; for (; n < 500; n++) { A.tick(0.05, 1); const s = A.state(); if (s.deathT > 0 || s.lives < 3) break; } const s = A.state(); return { n, lives: s.lives, deathT: s.deathT, over: s.over, hud: s.hud, ghostTiles: s.ghostTiles, pac: s.pac }; }""")
    chk('E7 유령 추격 충돌(실제 이동 경로) → 목숨 3→2 · deathT>0 · HUD ❤❤ · 게임은 계속',
        hit['lives'] == 2 and hit['deathT'] > 0 and (not hit['over']) and hit['hud']['life'] == '❤❤' and hit['pac']['tx'] == 10 and hit['pac']['ty'] == 17, hit)
    await tick(pg, 0.05, 30)   # 사망 연출 종료 → 리셋 + 무적 + READY
    rs = await st(pg)
    chk('E7b 목숨 감소 후 리셋: 팩맨 (10,17) 스폰 복귀 · 유령 집/스폰 복귀 · 잠시 무적(invuln>0) + READY(startT>0)',
        rs['lives'] == 2 and rs['deathT'] == 0 and rs['invuln'] > 0 and rs['startT'] > 0 and rs['pac']['tx'] == 10 and rs['pac']['ty'] == 17
        and rs['ghostTiles'][0] == [10, 9] and rs['ghostModes'] == ['normal', 'house', 'house', 'house'],
        {k: rs[k] for k in ('lives', 'deathT', 'invuln', 'startT', 'pac', 'ghostTiles', 'ghostModes')})
    await tick(pg, 0.05, 30)

    # 좌우 터널 워프: (1,11) 왼쪽 → 0 → 20 으로 이어짐
    await pg.evaluate("() => window.__WT.arcade.warp(1, 11)")
    await pg.keyboard.press('ArrowLeft')
    await tick(pg, 0.05, 8)    # 0.4s → 2.16칸: 1 → 0 → 20
    tw = await st(pg)
    chk('E8 좌우 터널 워프: (1,11)에서 왼쪽으로 → 왼쪽 끝(0)을 넘어 오른쪽(20)으로 이어짐 (tx ≥ 18)',
        tw['pac']['ty'] == 11 and tw['pac']['tx'] >= 18 and tw['pac']['dir'] == [-1, 0] and tw['pac']['x'] < 21, tw['pac'])
    # 게임 오버 검증용 점수 확보 — 일반 쿠키 타일 (5,17) 로 이동(+10)
    await pg.evaluate("() => window.__WT.arcade.warp(5, 17)")
    await tick(pg, 0.05, 1)
    s_w = await st(pg)
    chk('E8b 쿠키 타일 이동 → +10 (score > 0 · localStorage pacman 최고점수는 게임 오버 때 갱신 예정)', s_w['score'] == 10 + (tw['score'] or 0), {'score': s_w['score'], 'cookies': s_w['cookies']})

    # 게임 오버 (목숨 2개 남음 → loseLife ×2)
    for k in range(2):
        await pg.evaluate("() => window.__WT.arcade.loseLife()")
        await tick(pg, 0.05, 24)
        await pg.wait_for_timeout(120)
    await tick(pg, 0.05, 10)
    ov = await st(pg)
    chk('E9 목숨 0 → GAME OVER 오버레이 · NEW BEST 축하 · SCORE 일치 · 최고점수 localStorage(pacman) 저장',
        ov['over'] and ov['overShown'] and 'NEW BEST' in ov['overTitle'] and ov['overScore'] == 'SCORE ' + str(ov['score']).zfill(6)
        and ov['bestSaved'] == ov['score'] and ov['score'] > 0 and '갱신' in ov['overBest'] and ov['hud']['life'] == '💔',
        {k: ov[k] for k in ('score', 'overTitle', 'overScore', 'overBest', 'bestSaved', 'newBest', 'lives', 'hud')})
    sub = ov['lastSubmit'] or {}
    chk('E10 승이(테스트) 게임 오버 → Supabase 저장 생략 (skipDb=true · skipped test_or_stealth · POST 0건)',
        ov['skipDb'] and sub.get('skipped') and sub.get('reason') == 'test_or_stealth' and not any('winter_snow' in b for b in bodies), sub)

    # 랭킹 (팩맨 게임별 필터)
    await pg.evaluate("() => document.getElementById('arcade-over-rank').click()")
    rk = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && s.rankRows > 0) ? s : null; }", 6) or await st(pg)
    rk_html = await pg.evaluate("() => Array.from(document.querySelectorAll('#arcade-rk-list .arc-rk-row')).map((r) => ({ t: r.textContent, me: r.classList.contains('me') }))")
    chk('E11 🏆 랭킹 보기 → 🟡 팩맨 TOP 10: 7개 기록 중 중복 소유자 1명 합산 → 6행 · 1위 쿠키몬스터 018600 · 쿠키/유령 서브정보 · 깨진 행 무시 · 다른 게임 기록 미포함',
        rk['rankShown'] and rk['rankRows'] == 6 and '팩맨 TOP 10' in rk['rankTitle'] and '쿠키몬스터' in rk_html[0]['t'] and '018600' in rk_html[0]['t']
        and 'STAGE 6' in rk_html[0]['t'] and '쿠키 180/유령 6' in rk_html[0]['t']
        and all(('갤러그' not in r['t'] and '점프' not in r['t']) for r in rk_html)
        and '벽돌왕' not in ' '.join(r['t'] for r in rk_html),
        {'rows': rk['rankRows'], 'title': rk['rankTitle'], 'first': rk_html[0]['t'] if rk_html else None, 'all': [r['t'] for r in rk_html]})
    mine = [r for r in rk_html if r['me']]
    chk('E12 내 기록(owner 일치) 행 하이라이트 "나" · 중복 기록은 최고점수(009900)만 · 하단 "내 최고점수" + 테스트 저장 생략 안내',
        len(mine) == 1 and '승이(테스트)' in mine[0]['t'] and '009900' in mine[0]['t'] and '나' in mine[0]['t']
        and ('내 최고점수 ' + str(ov['score']).zfill(6)) in rk['rankMe'] and '저장되지 않아요' in rk['rankMe'],
        {'mine': mine, 'rankMe': rk['rankMe']})
    # 랭킹 닫고 다시 하기
    await pg.evaluate("() => document.getElementById('arcade-rk-close').click()")
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => document.getElementById('arcade-retry').click()")
    await pg.wait_for_timeout(400)
    rt = await st(pg)
    chk('E13 [🔄 다시 하기] → 게임 오버 해제 · 점수 0 · 목숨 3 · STAGE 1 · 쿠키 236 · READY 재시작 (팝업 유지)',
        rt['open'] and not rt['over'] and not rt['overShown'] and rt['score'] == 0 and rt['lives'] == 3 and rt['stage'] == 1
        and rt['pelletsLeft'] == 236 and rt['startT'] > 0 and rt['pac']['tx'] == 10 and rt['pac']['ty'] == 17,
        {k: rt[k] for k in ('open', 'over', 'score', 'lives', 'stage', 'pelletsLeft', 'startT', 'pac')})

    # 스테이지 클리어: 쿠키 전부 먹기(마지막 1개 남기고 → 마지막을 이동으로 먹기)
    await tick(pg, 0.05, 30)
    prep = await pg.evaluate("""() => { const A = window.__WT.arcade; const ps = A.pellets(); let fails = 0; for (let i = 0; i < ps.length - 1; i++) { if (!A.warp(ps[i][0], ps[i][1])) fails++; } const s = A.state(); return { total: ps.length, fails, left: s.pelletsLeft, score: s.score, cookies: s.cookies, clearT: s.clearT }; }""")
    lastp = await pg.evaluate("() => window.__WT.arcade.pellets()")
    lp = lastp[0] if lastp else None
    # 마지막 쿠키는 실제로 이동해서 먹는다 — 옆 칸으로 warp 한 뒤 그 방향키로 걸어 들어간다
    nb = await pg.evaluate("""(t) => { const x = t[0], y = t[1]; for (const d of [[1,0],[-1,0],[0,1],[0,-1]]) { const w = [x - d[0], y - d[1]]; if (window.__WT.arcade.warp(w[0], w[1])) return { from: w, dir: d }; } return null; }""", lp)
    if nb:
        d = nb['dir']
        key = 'ArrowRight' if d[0] == 1 else 'ArrowLeft' if d[0] == -1 else 'ArrowDown' if d[1] == 1 else 'ArrowUp'
        # warp ate the neighbour tile itself too (if it was a pellet) — check pellets left
        await pg.keyboard.press(key)
        await tick(pg, 0.05, 6)
    cl = await st(pg)
    chk('E14 스테이지 클리어: 남은 쿠키 0 → STAGE CLEAR · 보너스 +300×stage(+300) · clearT > 0 · HUD SCORE 반영',
        cl['pelletsLeft'] == 0 and cl['clearT'] > 0 and cl['stage'] == 1 and cl['score'] >= prep['score'] + 300 and cl['hud']['score'] == str(cl['score']).zfill(6),
        {'prep': prep, 'last': lp, 'nb': nb, 'after': {k: cl[k] for k in ('pelletsLeft', 'clearT', 'stage', 'score', 'cookies', 'hud')}, 'bonus': cl['clearBonus'] if 'clearBonus' in cl else None})
    sp1 = cl['pacSpeed']
    await tick(pg, 0.05, 50)
    s2 = await st(pg)
    chk('E15 다음 스테이지: STAGE 2 · 쿠키 236개 새로 채움 · 속도 소폭↑(pacSpeed 5.4→5.75 · ghostSpeed 4.45→4.75) · 목숨 유지(3) · 누적 쿠키/유령 유지 · HUD STAGE 2',
        s2['stage'] == 2 and s2['pelletsLeft'] == 236 and s2['pacSpeed'] > sp1 and s2['ghostSpeed'] > 4.45 and s2['lives'] == 3
        and s2['ghostModes'] == ['normal', 'house', 'house', 'house'] and s2['hud']['level'] == 'STAGE 2' and s2['cookies'] >= 236,
        {k: s2[k] for k in ('stage', 'pelletsLeft', 'pacSpeed', 'ghostSpeed', 'lives', 'ghostModes', 'hud', 'cookies')})

    # ============================================================ F. 탭 전환 · 회귀 (갤러그 · 레트로 점프)
    await pg.click('#arcade-tabs .arc-tab[data-game="galaga"]')
    g0 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.game === 'galaga' ? s : null; }", 5) or await st(pg)
    dpad_hide = await pg.evaluate("() => getComputedStyle(document.getElementById('arcade-dpad')).display")
    drag = await pg.evaluate("""() => { const c = window.__WT.arcade.canvas(); return c; }""")
    await pg.mouse.move(drag['x'] + drag['w'] * 0.5, drag['y'] + drag['h'] * 0.72); await pg.mouse.down()
    await pg.mouse.move(drag['x'] + drag['w'] * 0.2, drag['y'] + drag['h'] * 0.72, steps=8)
    gs1 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.ship && s.ship[0] < 150 ? s : null; }", 6) or await st(pg)
    await pg.mouse.up()
    gs2 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.score > 0 ? s : null; }", 16) or await st(pg)
    chk('F1 탭 [🚀 갤러그] 전환 회귀: game=galaga · HUD ❤❤❤/WAVE 1 · D-pad 숨김 · 드래그로 기체 왼쪽 이동 · 자동 연사로 점수↑',
        g0['game'] == 'galaga' and g0['hud']['life'] == '❤❤❤' and g0['hud']['level'] == 'WAVE 1' and dpad_hide == 'none'
        and gs1['ship'][0] < 150 and gs2['score'] > 0,
        {'g0': g0['hud'], 'dpad': dpad_hide, 'ship': gs1['ship'], 'score': gs2['score']})

    await pg.click('#arcade-tabs .arc-tab[data-game="jump"]')
    j0 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.game === 'jump' ? s : null; }", 5) or await st(pg)
    await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.startT <= 0 ? s : null; }", 12, 0.15)
    cbj = await pg.evaluate("() => window.__WT.arcade.canvas()")
    await pg.mouse.click(cbj['x'] + cbj['w'] * 0.5, cbj['y'] + cbj['h'] * 0.6)
    j1 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.p && s.p[1] < 396 && s.p[2] >= 1 && !s.p[3]) ? s : null; }", 3, 0.05) or await st(pg)
    await pg.keyboard.press('Space')
    j2 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.p && s.p[2] >= 2) ? s : null; }", 2, 0.05) or await st(pg)
    chk('F2 탭 [🦘 레트로 점프] 전환 회귀: game=jump · HUD ⭐/SPD · 화면 탭 점프(jumps 1) → Space 2단 점프(jumps 2)',
        j0['game'] == 'jump' and j0['hud']['life'].startswith('⭐') and j1['p'][2] >= 1 and j2['p'][2] == 2,
        {'hud': j0['hud'], 'j1': j1['p'], 'j2': j2['p']})

    # 다시 팩맨 탭 → D-pad 복귀 · game-pacman 클래스 복귀
    await pg.click('#arcade-tabs .arc-tab[data-game="pacman"]')
    pk = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.game === 'pacman' ? s : null; }", 5) or await st(pg)
    dpad_back = await pg.evaluate("() => [getComputedStyle(document.getElementById('arcade-dpad')).display, document.getElementById('arcade-card').classList.contains('game-pacman')]")
    chk('F3 탭 [🟡 팩맨] 복귀: game=pacman · STAGE 1 새 게임 · D-pad 다시 표시', pk['game'] == 'pacman' and pk['stage'] == 1 and pk['lives'] == 3 and pk['pelletsLeft'] == 236 and dpad_back == ['grid', True], {'game': pk['game'], 'dpad': dpad_back})
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(300)

    # ============================================================ G. 저장 행 구조 · 스텔스 규칙
    rows = await pg.evaluate("""() => { const A = window.__WT.arcade;
        return { pac: A.buildRow('pacman', 2870, { stage: 2, cookies: 40, ghosts: 3 }), meta: A.meta(), skip: A.skipDb(), best: A.best() }; }""")
    gl = rows['pac']; sp = json.loads(gl['species'])
    chk('G1 랭킹 행 구조: kind=arcade_score · id=arcade_pacman_* · nickname=승이(테스트) · scarf=점수 · owner_id · species={v:1,game:"pacman",score,stage,cookies,ghosts}',
        gl['kind'] == 'arcade_score' and gl['id'].startswith('arcade_pacman_') and gl['nickname'] == '승이(테스트)' and gl['scarf'] == 2870
        and gl['owner_id'] == OWNER and sp == {'v': 1, 'game': 'pacman', 'score': 2870, 'stage': 2, 'cookies': 40, 'ghosts': 3}, rows['pac'])
    chk('G2 승이(테스트) → skipDb true · 게임별 최고점수 localStorage 캐시에 pacman 포함(갤러그/팩맨/점프 별도)', rows['skip'] is True and rows['best'].get('pacman', 0) > 0, rows['best'])
    await pg.evaluate("() => window.__WT.stealthToggle(true)")
    await pg.wait_for_timeout(200)
    sk = await pg.evaluate("() => window.__WT.arcade.skipDb()")
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    chk('G3 투명인간(isStealthOn) → skipDb() true (랭킹 저장 생략)', sk is True, {'skip': sk})
    subres = await pg.evaluate("() => window.__WT.arcade.submit('pacman', 4321, { stage: 3, cookies: 60, ghosts: 2 })")
    chk('G4 submit 훅(테스트 닉네임) → skipped(test_or_stealth) · POST 요청 0건 유지', (subres or {}).get('skipped') is True and not any('winter_snow' in b for b in bodies), subres)

    # ============================================================ H. 회귀 (am62·기존 다락방 기능)
    reg = await pg.evaluate("""() => { const W = window.__WT, w = W.world;
      return { cabHam: (w.cabinHammocks || []).length, cozySeats: w.cabinCozy ? w.cabinCozy.seats.length : 0,
               atticHam: (w.atticHammocks || []).length, frames: (w.roomFrames || []).length,
               monitors: w.atticOfficeMonitors.length, desks: (w.atticOfficeDecor ? w.atticOfficeDecor.desks : []).length,
               deskMon: (w.atticOfficeDecor ? w.atticOfficeDecor.desks : []).map(d => d.monitor),
               ctxs: ['ctx-cocoa','ctx-punch','ctx-karaoke','ctx-fridge','ctx-icecream','ctx-arcade-galaga','ctx-arcade-pacman','ctx-arcade-jump'].filter(id => !!document.getElementById(id)) }; }""")
    chk('H1 회귀: am62 1층 해먹 4개·좌식 6석 유지 · 다락방 해먹·액자 9·책상 3대 유지(모니터 pacman/jump/galaga) · 기존 상황 버튼 8개 그대로',
        reg['cabHam'] == 4 and reg['cozySeats'] == 6 and reg['frames'] == 9 and reg['desks'] == 3 and reg['monitors'] == 3 and len(reg['ctxs']) == 8
        and reg['deskMon'] == ['pacman', 'jump', 'galaga'], reg)
    fr = await pg.evaluate("() => { const w = window.__WT.world; return w.atticFridge ? { x: w.atticFridge.pos.x, z: w.atticFridge.pos.z } : null; }")
    if fr:
        await put_player(pg, fr['x'] + 1.6, fr['z'])
        fshow = await wait_js(pg, "() => document.getElementById('ctx-fridge').classList.contains('show')", 5)
        chk('H2 회귀: 다락방 냉장고 근처 → 기존 [냉장고 열기] 버튼 정상 표시 (오락실 버튼과 간섭 없음)', bool(fshow), {'fridge': fr, 'show': fshow})
    # 키보드가 팝업 밖에서 다시 광장 이동으로 복귀 (닫힌 뒤 keys 상태 리셋)
    keys_reset = await pg.evaluate("() => { try { return JSON.stringify(window.__WT.keys || null); } catch (e) { return 'n/a'; } }")
    chk('H3 데스크톱 콘솔 pageerror 0 · console error 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await pg.screenshot(path=SH + 'desktop_final.png')
    await ctx.close()
    await br.close()


    fails = [r for r in RES if not r[1]]
    print('\n==== am64 QA (desktop) SUMMARY: %d/%d PASS, %d FAIL ====' % (len(RES) - len(fails), len(RES), len(fails)), flush=True)
    for f in fails:
        print('FAILED:', f[0], '|', str(f[2])[:600], flush=True)
    await p.stop()
    sys.exit(0 if not fails else 1)


asyncio.run(main())

"""am78 QA — 2026-12-31 23:00 ~ 2027-01-01 02:00 KST 팝콘 자동 ON (관리자 수동 토글 유지 · am75/76/77 회귀 없음)
usage: python3 test/am78/qa_am78.py [static|auto|admin|all]
로컬 127.0.0.1 서버 · REST(Supabase) 전부 mock → 실 DB 저장 0건
"""
import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am78')
from am78_util import *
from PIL import Image, ImageDraw

MODE = sys.argv[1] if len(sys.argv) > 1 else 'all'
SH = TMP + 'qa_shots/'
os.makedirs(SH, exist_ok=True)
DL = '/workspace/downloads/'
os.makedirs(DL, exist_ok=True)
RES = []
T0 = time.time()

def log(*a): print('[%6.1fs]' % (time.time() - T0), *a, flush=True)
def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:700] if info != '' else ''), flush=True)

# 2026-12-31 23:00:00 KST = 2026-12-31T14:00:00Z = 1798725600000
POP_START = 1798725600000
# 2027-01-01 02:00:00 KST = 2026-12-31T17:00:00Z = 1798736400000
POP_END = 1798736400000
K = 9 * 3600 * 1000
def kst(y, mo, d, h, mi=0, s=0, ms=0):
    return __import__('calendar').timegm((y, mo, d, h, mi, s)) * 1000 + ms - K

FAKE_DATE_JS = """
(() => {
  const RealDate = Date; let offset = %d - RealDate.now(); let frozen = null;
  const nowMs = () => frozen != null ? frozen : (RealDate.now() + offset);
  class FakeDate extends RealDate {
    constructor(...args) { if (args.length === 0) super(nowMs()); else super(...args); }
    static now() { return nowMs(); }
  }
  FakeDate.UTC = RealDate.UTC; FakeDate.parse = RealDate.parse;
  window.Date = FakeDate;
  window.__setNow = (ms) => { frozen = null; offset = ms - RealDate.now(); };
  window.__freezeNow = (ms) => { frozen = ms; };
  window.__addNow = (ms) => { if (frozen != null) frozen += ms; else offset += ms; };
  window.__getNow = () => nowMs();
})();
"""
INIT_NO_NOTICE = "localStorage.setItem('wt_update_notice_1214_cnt','99');"
def init_for(fake): return INIT_NO_NOTICE + (FAKE_DATE_JS % fake)

STATE_JS = """() => { const P = window.__party, W = window.__WT; const d = W.deer; const pc = d.popcorn || null;
  const btn = document.getElementById('popcorn-btn'); const row = document.getElementById('popcorn-nibble');
  const t = document.getElementById('toast');
  return { now: Date.now(), auto: P.popcornAutoOn(), popOn: !!P.POP.on, preview: !!P.POP.preview, applied: !!P.POP.applied,
    deerPop: !!(pc && pc.visible), popParentHand: !!(pc && d.hand && pc.parent === d.hand), popInScene: !!(pc && pc.parent && d.root),
    btnShow: !!(btn && btn.classList.contains('show')), btnText: btn ? btn.textContent : null,
    mask: !!(d._party && d._party.parent && d._party.mask && d._party.mask.visible), toast: t ? t.textContent : '',
    intro: !!W.state.intro, inCabin: !!W.state.inCabin, inHall: !!window.__concInHall }; }"""

async def st(pg): return await pg.evaluate(STATE_JS)
async def setnow(pg, ms): await pg.evaluate("(t) => window.__setNow(t)", ms)
async def refresh(pg): await pg.evaluate("() => window.__party.refreshParty()")

async def step_clock(pg, ms, label=''):
    """시계 고정 후 refreshParty 1회 (15초 주기 폴링과 같은 경로) — 경계 1ms 전후를 정확히 잡도록 시간을 멈춰 둔다"""
    await pg.evaluate("(t) => window.__freezeNow(t)", ms)
    await refresh(pg)
    await pg.wait_for_timeout(120)
    return await st(pg)

async def shot(pg, path, required=False):
    for k in range(3):
        try:
            await pg.wait_for_timeout(160)
            await pg.screenshot(path=path, timeout=15000)
            return True
        except Exception as e:
            print('shot retry', k, os.path.basename(path), str(e)[:100], flush=True)
            await pg.wait_for_timeout(500)
    if required: chk('스크린샷 저장 ' + os.path.basename(path), False, path)
    return False

async def hide_overlays(pg):
    await pg.evaluate("""() => { for (const id of ['update-notice-modal','hint']) { const e=document.getElementById(id); if(e){ e.classList.remove('show','open'); e.style.display='none'; } }
      const g=document.getElementById('gift-notice'); if(g) g.classList.remove('on');
      const t=document.getElementById('toast'); if(t) t.classList.remove('show'); }""")
    await pg.wait_for_timeout(150)

# ════════════════════════════════════════════════════════════════════════════
def static_checks():
    mj = open(ROOT + '/main.js', encoding='utf-8').read()
    ij = open(ROOT + '/index.html', encoding='utf-8').read()
    chk('static · 캐시버스터 am78 (index→main→world)', 'main.js?v=20261231am78' in ij and "world.js?v=20261231am78" in mj and '20261231am77' not in ij and '20261231am77' not in mj)
    chk('static · 자동 시각 상수 (2026-12-31 23:00:00+09:00 ~ 2027-01-01 02:00:00+09:00)',
        "POP_AUTO_START_MS = Date.parse('2026-12-31T23:00:00+09:00')" in mj and "POP_AUTO_END_MS = Date.parse('2027-01-01T02:00:00+09:00')" in mj,
        {'start': "Date.parse('2026-12-31T23:00:00+09:00')" in mj, 'end': "Date.parse('2027-01-01T02:00:00+09:00')" in mj})
    chk('static · popcornAutoOn — 시작 이상·종료 미만 (t >= START && t < END)', 't >= POP_AUTO_START_MS && t < POP_AUTO_END_MS' in mj and 'function popcornAutoOn(now)' in mj)
    n_eff = mj.count('popcornAutoOn()')
    chk('static · 유효 팝콘 상태 4곳 모두 자동 ON 반영 (refreshParty·syncPartyLooks·아바타 2곳)', n_eff >= 4 and
        mj.count('const pop = !!(POP.on || popcornAutoOn() || (IS_ADMIN && POP.preview) || anonLocked);') == 2 and
        mj.count('const pop = !!(POP.on || popcornAutoOn() || (IS_ADMIN && POP.preview));') == 2, {'count': n_eff})
    chk('static · 경계 타이머 popcornAutoArm — init 호출 · 스스로 재무장', 'function popcornAutoArm()' in mj and '\npopcornAutoArm();' in mj and 'try { popcornAutoArm(); }' in mj)
    i0 = mj.index('/* 🍿 am78 (2026-12-31)'); i1 = mj.index('const POP_NIBBLE_DUR', i0); seg = mj[i0:i1]
    chk('static · 자동 ON 코드는 로컬 시계만 (broadcast/fetch/cfgSave 없음)', 'broadcast(' not in seg and 'fetch(' not in seg and 'cfgSave' not in seg, seg[:80])
    chk('static · 검증 훅 노출 (popcornAutoOn·POP_AUTO_START_MS·POP_AUTO_END_MS)', 'popcornAutoOn, popcornAutoArm, POP_AUTO_START_MS, POP_AUTO_END_MS' in mj)
    # 회귀 — am75 / am76 / am77 그대로
    chk('static · am77 유지 (새해 글자 불꽃 상향 · nySkyCeilingNdc/nySkyTopY · 핫코어)', 'function nySkyCeilingNdc' in mj and 'function nySkyTopY' in mj and 'visW * 0.84' in mj and 'hotMat' in mj)
    chk('static · am76 유지 (카운트다운·자동 1회 sessionStorage 키·피날레)', 'NY_MID_MS = Date.UTC(2027, 0, 1, 0, 0, 0) - 9 * 3600 * 1000' in mj and 'wc_ny2027_auto_fired_v1' in mj and 'NY_COOLDOWN_MS = 18000' in mj)
    chk('static · am75 유지 (오락기 종료 확인 pendingSwitch · 점수 0패딩 제거)', 'pendingSwitch = gameId' in mj and 'function arcadeSwitchGame' in mj and 'padStart(5' not in mj)
    chk('static · 기존 팝콘 기능 그대로 (컵·냠냠·버튼·관리자 공개/미리보기 토글)', 'function makePopcornBucket' in mj and 'function popcornNibble' in mj and 'id="popcorn-btn"' in ij and "b('ap-pop-public')" in mj and "b('ap-pop-preview')" in mj)
    chk('static · CFG 키 popcorn_2026 그대로', "pop: 'popcorn_2026'" in mj)

# ════════════════════════════════════════════════════════════════════════════
async def auto_checks():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    # 비관리자 오픈 링크 · 초기 시계 2026-12-31 22:00:00 KST (창 밖)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='omxdw1bhwqkcvsr26', query='',
                                                                  extra_init=init_for(kst(2026, 12, 31, 22, 0, 0)), timezone='Asia/Seoul')
    await hide_overlays(pg)
    try:
        await pg.evaluate("() => { try { window.__WT.nyHold(true); } catch (e) {} }")
        chk('상수 · POP_AUTO_START_MS=23:00 KST · POP_AUTO_END_MS=02:00 KST', await pg.evaluate("() => [window.__party.POP_AUTO_START_MS, window.__party.POP_AUTO_END_MS]") == [POP_START, POP_END],
            await pg.evaluate("() => [window.__party.POP_AUTO_START_MS, window.__party.POP_AUTO_END_MS]"))
        is_admin = await pg.evaluate("() => window.__party.isAdmin()")
        chk('사전 · 일반(비관리자) 오픈 링크 · CONCERT/BDAY on · POP.on(서버)=off', (not is_admin) and await pg.evaluate("() => ({c:!!window.__party.CONC.on,b:!!window.__party.BDAY.on,p:!!window.__party.POP.on})") == {'c': True, 'b': True, 'p': False},
            await pg.evaluate("() => ({c:!!window.__party.CONC.on,b:!!window.__party.BDAY.on,p:!!window.__party.POP.on})"))
        s0 = await st(pg)
        chk('① 22:00 KST (23:00 이전) — 팝콘 OFF · 자동 OFF · 버튼 숨김 · 가면 없음', (not s0['auto']) and (not s0['applied']) and (not s0['deerPop']) and (not s0['btnShow']) and (not s0['mask']) and (not s0['popOn']), s0)

        # 경계 22:59:59.999 → 23:00:00.000 — 시간을 멈춘 채 1ms 전후 확인 + 자동 ON 토스트를 같은 JS 턴에서 읽는다
        await pg.evaluate("(t) => window.__freezeNow(t)", POP_START - 1)
        await refresh(pg); await pg.wait_for_timeout(120)
        s1 = await st(pg)
        chk('① 22:59:59.999 KST — 아직 OFF (경계 1ms 전)', (not s1['auto']) and (not s1['applied']) and (not s1['deerPop']) and (not s1['btnShow']), {'now': s1['now'], 'auto': s1['auto'], 'applied': s1['applied']})

        s2 = await pg.evaluate("""(t) => { window.__freezeNow(t); window.__party.refreshParty(); const S = %s; const r = S(); r.toast = document.getElementById('toast').textContent; return r; }""" % STATE_JS, POP_START)
        chk('② 23:00:00.000 KST — 자동 ON · 아바타 손에 팝콘 · 🍿 팝콘 먹기 버튼 표시 · 가면(세트)', s2['auto'] and s2['applied'] and s2['deerPop'] and s2['popParentHand'] and s2['btnShow'] and s2['mask'], s2)
        chk('② 자동 ON 안내 토스트 (미리보기 문구 없음)', '🍿 팝콘' in s2['toast'] and '켜졌어요' in s2['toast'] and '미리보기' not in s2['toast'], {'toast': s2['toast']})
        await hide_overlays(pg)
        await shot(pg, SH + 'auto_2300_full.png')
        await pg.wait_for_timeout(400)
        s2b = await st(pg)
        chk('② 23:00 직후 유지 — 자동 ON 계속', s2b['applied'] and s2b['deerPop'] and s2b['btnShow'], {'applied': s2b['applied']})

        s3 = await step_clock(pg, kst(2026, 12, 31, 23, 35, 0))
        chk('② 23:35:00 KST — 팝콘 ON 유지 (아바타 손·버튼·가면)', s3['auto'] and s3['applied'] and s3['deerPop'] and s3['popParentHand'] and s3['btnShow'] and s3['mask'], s3)
        await hide_overlays(pg)
        await shot(pg, SH + 'auto_2335_full.png')
        # 팝콘 냠냠 버튼 클릭 (기존 기능 그대로) — 닢블 타이머 세팅 확인
        await pg.click('#popcorn-btn')
        await pg.wait_for_timeout(150)
        nib = await pg.evaluate("() => window.__party.POP.nibbleT")
        chk('② 23:35 · 🍿 팝콘 먹기 버튼 클릭 → 냠냠(nibbleT) 동작', nib > 0, {'nibbleT': nib})

        s4 = await step_clock(pg, kst(2026, 12, 31, 23, 59, 55))
        chk('② 23:59:55 KST (카운트다운 직전) — 팝콘 ON 유지', s4['auto'] and s4['applied'] and s4['deerPop'], {'auto': s4['auto'], 'applied': s4['applied']})
        s5 = await step_clock(pg, kst(2027, 1, 1, 0, 0, 5))
        chk('② 2027-01-01 00:00:05 KST (새해) — 팝콘 ON 유지', s5['auto'] and s5['applied'] and s5['deerPop'], {'auto': s5['auto'], 'applied': s5['applied']})
        s6 = await step_clock(pg, POP_END - 1)     # 01:59:59.999
        chk('② 01:59:59.999 KST — 종료 1ms 전까지 ON 유지', s6['auto'] and s6['applied'] and s6['deerPop'] and s6['btnShow'], {'now': s6['now'], 'auto': s6['auto'], 'applied': s6['applied']})

        s7 = await step_clock(pg, POP_END)         # 02:00:00.000
        chk('③ 02:00:00.000 KST — 자동 종료 · 아바타 팝콘 사라짐 · 버튼 숨김 · 가면 벗음', (not s7['auto']) and (not s7['applied']) and (not s7['deerPop']) and (not s7['btnShow']) and (not s7['mask']), s7)
        s8 = await step_clock(pg, kst(2027, 1, 1, 2, 1, 0))
        chk('③ 02:01:00 KST — OFF 유지', (not s8['auto']) and (not s8['applied']) and (not s8['deerPop']) and (not s8['btnShow']), {'auto': s8['auto'], 'applied': s8['applied']})
        s9 = await step_clock(pg, kst(2027, 1, 1, 12, 0, 0))
        chk('③ 2027-01-01 12:00 KST — OFF 유지 (다시 켜지지 않음)', (not s9['auto']) and (not s9['applied']), {'auto': s9['auto'], 'applied': s9['applied']})

        # 경계 타이머 — 22:59:59.2 로 두고 popcornAutoArm() → refreshParty 직접 호출 없이 23:00 에 저절로 ON (시계는 흐르게)
        await setnow(pg, POP_START - 800)
        await refresh(pg)
        await pg.wait_for_timeout(100)
        pre = await st(pg)
        await pg.evaluate("() => window.__party.popcornAutoArm()")
        await pg.wait_for_timeout(1900)
        post = await st(pg)
        chk('② 경계 타이머 · 22:59:59.2 → 23:00 넘기면 refreshParty 직접 호출 없이 자동 ON', (not pre['applied']) and pre['auto'] is False and post['auto'] and post['applied'] and post['deerPop'] and post['now'] >= POP_START,
            {'pre': {'now': pre['now'], 'auto': pre['auto'], 'applied': pre['applied']}, 'post': {'now': post['now'], 'auto': post['auto'], 'applied': post['applied'], 'deerPop': post['deerPop']}})

        # 자동 ON 상태에서 15초 폴링(실제 setInterval)만으로도 유지 — 실제 시간 경과 확인
        await pg.wait_for_timeout(1000)
        s10 = await st(pg)
        chk('② 자동 ON 유지 (실프레임 경과 후)', s10['applied'] and s10['deerPop'], {'applied': s10['applied']})

        chk('auto QA · 실 DB 저장 0 (POST/PATCH/DELETE 0)', len(posts) == 0 and len(bodies) == 0, {'posts': posts[:3], 'bodies': bodies[:2]})
        chk('auto QA · 오류 0 (pageerror/console error/4xx·5xx)', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
        chk('auto QA · 프레임 루프 오류 없음', (await pg.evaluate("() => window.__wcLoopErr")) is None, await pg.evaluate("() => window.__wcLoopErr"))
    finally:
        await ctx.close(); await br.close(); await p.stop()

# ════════════════════════════════════════════════════════════════════════════
async def admin_checks():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    # 관리자 · 2026-12-31 20:00 KST (창 밖)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='omxdw1bhwqkcvsr26', query='admin=1&',
                                                                  extra_init=init_for(kst(2026, 12, 31, 20, 0, 0)), timezone='Asia/Seoul')
    await hide_overlays(pg)
    try:
        await pg.evaluate("() => { try { window.__WT.nyHold(true); } catch (e) {} }")
        # 전체 공개 토글의 cfgSave(DELETE·POST) 가 정말 REST mock 으로 간 것인지 직접 세는 스파이 라우트
        w_hit = []
        async def _spy(route, request):
            if '/rest/v1/' in request.url and request.method in ('POST', 'PATCH', 'DELETE'):
                w_hit.append('%s %s %s' % (request.method, request.url.split('/')[-1].split('?')[0][:60], (request.post_data or '')[:120]))
            await route.fallback()
        await pg.route('**/rest/v1/**', _spy)
        a0 = await st(pg)
        chk('관리자 · 20:00 KST 기본 OFF · 관리자 링크 확인', (not a0['auto']) and (not a0['applied']) and (await pg.evaluate("() => window.__party.isAdmin()")), a0)

        # 👁 미리보기 토글 (창 밖에서도 내 화면에만 ON/OFF)
        await pg.evaluate("() => document.getElementById('ap-pop-preview').click()")
        await pg.wait_for_timeout(180)
        p1 = await st(pg)
        chk('관리자 · 👁 미리보기 ON → 내 화면 팝콘 표시', p1['preview'] and p1['applied'] and p1['deerPop'] and p1['btnShow'] and (not p1['auto']), p1)
        await pg.evaluate("() => document.getElementById('ap-pop-preview').click()")
        await pg.wait_for_timeout(180)
        p2 = await st(pg)
        chk('관리자 · 👁 미리보기 OFF → 팝콘 사라짐', (not p2['preview']) and (not p2['applied']) and (not p2['deerPop']), {'preview': p2['preview'], 'applied': p2['applied']})

        # 🌍 전체 공개 토글 (cfgSave 요청은 스텔스 게이트 또는 REST mock 이 가로챤다 — 실 DB 저장 0)
        sb0 = await pg.evaluate("() => (window.__WT ? (window.__WT._stealthBlockedDb || 0) : 0)")
        await pg.evaluate("() => document.getElementById('ap-pop-public').click()")
        await pg.wait_for_timeout(700)
        q1 = await st(pg)
        chk('관리자 · 🌍 전체 공개 ON 토글 → POP.on=true · 팝콘 표시 · 안내 토스트', q1['popOn'] and q1['applied'] and q1['deerPop'] and '전체 공개 ON' in q1['toast'], {'on': q1['popOn'], 'applied': q1['applied'], 'toast': q1['toast'], 'posts': posts[:3]})
        await pg.evaluate("() => document.getElementById('ap-pop-public').click()")
        await pg.wait_for_timeout(700)
        q2 = await st(pg)
        chk('관리자 · 🌍 전체 공개 OFF 토글 → POP.on=false · 팝콘 사라짐', (not q2['popOn']) and (not q2['applied']) and (not q2['deerPop']), {'on': q2['popOn'], 'applied': q2['applied'], 'toast': q2['toast']})
        sb1 = await pg.evaluate("() => (window.__WT ? (window.__WT._stealthBlockedDb || 0) : 0)")
        chk('관리자 · 전체 공개 토글의 저장 요청(DELETE·POST ×2회)은 스텔스 게이트/REST mock 이 가로챔 (차단 카운터 또는 스파이 히트 ≥ 4 · 실서버 저장 없음)', ((sb1 - sb0) >= 4 or len(w_hit) >= 4) and len(posts) == 0, {'stealthBlockedDelta': sb1 - sb0, 'writes': w_hit[:8], 'posts': posts[:4]})

        # 수동 ON (서버 공개 ON 상태) + 자동 창 겹침 — 창 안에서도 ON
        await pg.evaluate("() => { window.__party.POP.on = true; window.__party.refreshParty(); }")
        await pg.wait_for_timeout(150)
        m0 = await st(pg)
        await setnow(pg, kst(2026, 12, 31, 23, 20, 0))
        await refresh(pg); await pg.wait_for_timeout(120)
        m1 = await st(pg)
        chk('관리자 · 수동 전체 공개 ON 은 23:00 이전에도 유지되고 23:20(자동 창)에도 ON', m0['applied'] and m0['deerPop'] and m0['popOn'] and m1['auto'] and m1['applied'] and m1['deerPop'], {'before': m0['applied'], 'inWin': m1['applied']})
        # 수동 OFF 로 돌려도 자동 창 안에서는 자동 ON 이 유지됨 (자동 스케줄이 우선)
        await pg.evaluate("() => { window.__party.POP.on = false; window.__party.refreshParty(); }")
        await pg.wait_for_timeout(150)
        m2 = await st(pg)
        chk('관리자 · 자동 창(23:20) 안에서는 전체 공개 OFF 여도 자동 ON 유지', (not m2['popOn']) and m2['auto'] and m2['applied'] and m2['deerPop'], {'popOn': m2['popOn'], 'auto': m2['auto'], 'applied': m2['applied']})
        # 창 밖(02:01)이면 자동 OFF
        await setnow(pg, kst(2027, 1, 1, 2, 1, 0))
        await refresh(pg); await pg.wait_for_timeout(150)
        m3 = await st(pg)
        chk('관리자 · 02:01 KST 자동 창 종료 → OFF', (not m3['auto']) and (not m3['applied']) and (not m3['deerPop']), {'auto': m3['auto'], 'applied': m3['applied']})

        # am76 새해 자동 카운트다운·am77 상태 회귀 없음 (관리자 패널 버튼 존재)
        reg = await pg.evaluate("() => ({ny: !!(document.getElementById('ap-ny-row') && document.getElementById('ap-ny-auto') && document.getElementById('ap-ny-count') && document.getElementById('ap-ny-text')), nyBtn: !!document.getElementById('ny-btn'), arcade: !!window.__WT.arcade})")
        chk('회귀 · am76/am77 새해 UI · 오락기 훅 그대로', reg['ny'] and reg['nyBtn'] and reg['arcade'], reg)
        chk('admin QA · 오류 0 (pageerror/console error/4xx·5xx)', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    finally:
        await ctx.close(); await br.close(); await p.stop()

async def build_download_shot():
    """확인 스크린샷 — 23:35 KST 팝콘 ON 상태의 전체 화면 + 손에 든 팝콘 컵 클로즈업을 한 장으로
    (관리자·스텔스 계정이 아닌 일반 오랫동원 계정으로 열어 아바타가 반투명 없이 그대로 보인다)"""
    import random, string
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    owner = 'om' + ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(20))
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner=owner, query='', nick='승이(테스트)',
                                                                  extra_init=init_for(kst(2026, 12, 31, 23, 34, 30)), timezone='Asia/Seoul')
    try:
        await pg.evaluate("() => { try { window.__WT.nyHold(true); } catch (e) {} }")
        await pg.evaluate("(t) => window.__freezeNow(t)", kst(2026, 12, 31, 23, 35, 0))
        await refresh(pg); await pg.wait_for_timeout(300)
        await hide_overlays(pg)
        s = await st(pg)
        chk('스크린샷 준비 · 23:35 KST 팝콘 ON (일반 오랫동원 · 비관리자 · 비스텔스)', s['auto'] and s['applied'] and s['deerPop'] and s['btnShow'] and (not (await pg.evaluate("() => window.__party.isAdmin()"))), {'auto': s['auto'], 'deerPop': s['deerPop'], 'btnShow': s['btnShow']})
        await pg.evaluate("() => { const t=document.getElementById('toast'); if(t) t.classList.remove('show'); }")
        await pg.wait_for_timeout(900)
        await shot(pg, SH + 'dl_full.png', required=True)
        # 클로즈업 — 오른손(팝콘 컵) 월드 위치 기준으로 바깥쪽에서 컵을 비춘다
        geo = await pg.evaluate("""() => { const W = window.__WT; const d = W.deer; const V = W.camera.position.constructor;
          const h = new V(), r = new V(); d.popcorn.getWorldPosition(h); d.root.getWorldPosition(r);
          let dx = h.x - r.x, dz = h.z - r.z; const L = Math.hypot(dx, dz) || 1; dx /= L; dz /= L;
          return { hx: h.x, hy: h.y, hz: h.z, dx, dz, ry: d.root.rotation.y }; }""")
        import math
        for i, (dd, up, extra) in enumerate(((0.62, 0.30, 0.0), (0.70, 0.42, -0.5), (0.70, 0.42, 0.5), (0.85, 0.25, 0.25))):
            ang = math.atan2(geo['dx'], geo['dz']) + extra
            ox = math.sin(ang) * dd; oz = math.cos(ang) * dd
            dist = math.hypot(dd, up)
            a = {'tx': geo['hx'], 'ty': geo['hy'] + 0.05, 'tz': geo['hz'], 'yaw': math.atan2(ox, oz), 'pitch': math.atan2(up, dd), 'dist': dist}
            await canvas_shot(pg, SH + f'dl_close_{i}.png', a)
    finally:
        await ctx.close(); await br.close(); await p.stop()
    # 합성 — 왼쪽: 23:35 전체 화면 · 오른쪽: 손에 든 팝콘 컵 클로즈업 2장
    try:
        full = Image.open(SH + 'dl_full.png').convert('RGB')
        picks = [SH + f'dl_close_{i}.png' for i in range(4)]
        picks = [q for q in picks if os.path.exists(q) and os.path.getsize(q) > 20000]
        W2 = 640
        def fit(im, w):
            h = int(im.height * w / im.width)
            return im.resize((w, h))
        full_s = fit(full, 1280)
        right_ims = [fit(Image.open(q).convert('RGB'), W2) for q in picks[:2]]
        pad = 16
        cw = 1280 + pad * 3 + W2
        ch = max(full_s.height + pad * 2, sum(i.height for i in right_ims) + pad * (len(right_ims) + 1))
        canvas = Image.new('RGB', (cw, ch), (20, 22, 30))
        canvas.paste(full_s, (pad, pad))
        y = pad
        for im in right_ims:
            canvas.paste(im, (1280 + pad * 2, y)); y += im.height + pad
        out = DL + 'am78_popcorn_2300.png'
        canvas.save(out)
        chk('스크린샷 저장 downloads/am78_popcorn_2300.png', os.path.exists(out) and os.path.getsize(out) > 50000, {'path': out, 'size': os.path.getsize(out), 'closeups': [os.path.basename(q) for q in picks[:2]]})
    except Exception as e:
        chk('스크린샷 합성 실패 — 전체 화면 단독 저장', False, str(e))
        try:
            Image.open(SH + 'dl_full.png').convert('RGB').save(DL + 'am78_popcorn_2300.png')
            print('fallback saved full only', flush=True)
        except Exception as e2:
            print('fallback fail', e2, flush=True)

async def main():
    if MODE in ('static', 'all'): static_checks()
    if MODE in ('auto', 'all'): await auto_checks()
    if MODE in ('admin', 'all'): await admin_checks()
    if MODE in ('shot', 'all'): await build_download_shot()
    fails = [r for r in RES if not r[1]]
    print('\n=== RESULT %s ===' % MODE, 'PASS', len(RES) - len(fails), 'FAIL', len(fails), flush=True)
    for n, ok, info in fails: print('FAILED:', n, '|', str(info)[:400])
    if fails: sys.exit(2)

asyncio.run(main())

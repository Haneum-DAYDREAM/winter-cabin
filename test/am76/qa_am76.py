"""am76 QA — 2027 새해 카운트다운·글자 불꽃 피날레 + 다락방 미니게임 안내 1회 노출
usage: python3 test/am76/qa_am76.py [static|desk|auto|mobile|guide|all]
로컬 127.0.0.1 서버 · REST(Supabase) 전부 mock → 실 DB 저장 0건
"""
import sys, asyncio, json, os, time, re, shutil
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am76')
from am76_util import *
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

# 2026-12-31 21:37:00 KST — 자동 이벤트(정각·자정) 없음 · 밤하늘
FAKE_EVENING = 1798719420000  # 2026-12-31T12:37:00Z
FAKE_235930 = 1798728600000   # 2026-12-31T14:50:00Z = 23:50:00 KST (로딩·캔버스 워밍업 여유)
FAKE_235952 = 1798729192000   # 14:59:52Z = 23:59:52 KST
FAKE_2359591 = 1798729199100  # 14:59:59.1Z
FAKE_000020 = 1798729220000   # 15:00:20Z = 00:00:20 KST
FAKE_CATCH = 1798729230000    # 15:00:30Z = 00:00:30 KST
FAKE_MANUAL = 1798734600000   # 16:30:00Z = 2027-01-01 01:30 KST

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
def init_for(fake):
    return INIT_NO_NOTICE + (FAKE_DATE_JS % fake)

async def state(pg): return await pg.evaluate("() => window.__WT.nyState()")

async def step(pg, n=1, dt=0.05):
    return await pg.evaluate("([d,n]) => window.__WT.nyStep(d,n)", [dt, n])

async def step_until(pg, pred_js, max_steps=400):
    """한 번의 evaluate 안에서 0.05s 씩 전진 + 조건 확인 (실프레임 지연으로 시간창을 놓치지 않게)"""
    r = await pg.evaluate("""([predSrc,maxSteps]) => { const pred=eval(predSrc); let s=window.__WT.nyState(); let n=0; const saw=new Set(); let lastT=null;
      while(n<maxSteps && !pred(s)){ for(const x of (s.systems||[])) saw.add(x.kind); lastT=s.finale?s.finale.t:null; window.__WT.nyStep(0.05,1); s=window.__WT.nyState(); n++; }
      if(!pred(s)) console.warn('STEP_UNTIL_TIMEOUT', JSON.stringify({n,pred:predSrc,f:s.finale&&{t:s.finale.t,mode:s.finale.mode},kinds:s.systems.map(x=>x.kind),saw:[...saw],lastT,hold:window.__party.NY.qaHold}));
      return {s, n, err:window.__wcLoopErr||null, saw:[...saw]}; }""", [pred_js, max_steps])
    if r.get('err'):
        print('step_until loopErr', r['err'][:300], flush=True)
    if r.get('n', 0) >= max_steps:
        print('step_until TIMEOUT', {'pred': pred_js, 'n': r.get('n'), 'saw': r.get('saw'), 'fin': r['s'].get('finale'), 'systems': r['s'].get('systems')}, flush=True)
    return r['s'], r['n']

async def hide_banner_and_panel(pg):
    await pg.evaluate("""() => { const b=document.getElementById('ny-banner'); if(b) b.classList.remove('on'); if(window.__party && window.__party.NY) window.__party.NY.bannerUntil=0;
      const p=document.getElementById('admin-panel'); if(p) p.classList.remove('open','on'); const o=document.getElementById('ny-overlay'); if(o) o.classList.remove('on'); }""")

async def render_now(pg):
    await pg.evaluate("""() => { const W=window.__WT; if(!W) return; W.camera.updateMatrixWorld(true); try { W.renderer.render(W.scene, W.camera); } catch(e) {} }""")
    await pg.wait_for_timeout(80)

async def shot(pg, path, required=False):
    for k in range(3):
        try:
            await pg.wait_for_timeout(120)
            await pg.screenshot(path=path, timeout=15000)
            return True
        except Exception as e:
            print('shot retry', k, os.path.basename(path), str(e)[:100], flush=True)
            await pg.wait_for_timeout(500)
    if required:
        chk('스크린샷 저장 ' + os.path.basename(path), False, path)
    return False

async def projection_bounds(pg):
    return await pg.evaluate("""() => { const W=window.__WT; W.camera.updateMatrixWorld(true); const V=new (W.camera.position.constructor)(); const out={};
      for(const s of window.__party.NY.systems){ let mnx=9,mxx=-9,mny=9,mxy=-9; const pos=s.pos; for(let i=0;i<pos.length;i+=3){ V.set(pos[i],pos[i+1],pos[i+2]); V.project(W.camera); if(V.x<mnx)mnx=V.x; if(V.x>mxx)mxx=V.x; if(V.y<mny)mny=V.y; if(V.y>mxy)mxy=V.y; }
        out[s.kind]={minX:+mnx.toFixed(3),maxX:+mxx.toFixed(3),minY:+mny.toFixed(3),maxY:+mxy.toFixed(3),n:s.tx?s.tx.length:0,t:+s.t.toFixed(2)}; }
      return out; }""")

async def hold_ny(pg):
    try: await pg.evaluate("() => { try { window.__WT.nyHold(true); } catch(e) {} }")
    except Exception as e: print('hold_ny skipped', str(e)[:100], flush=True)

async def warm_ny_canvas(pg):
    """헤드리스 swiftshader 의 첫 캔버스 글자 그리기 지연(≈8~10초)을 시간 민감 테스트 전에 미리 소화한다."""
    try:
        await pg.evaluate("() => { try { window.__party.nyCanvasURL('bambiz'); window.__party.nyShapeURL('heart'); } catch(e) {} }")
    except Exception as e:
        print('warm_ny_canvas skipped', str(e)[:100], flush=True)

async def close_update_modal(pg):
    await pg.evaluate("""() => { const m=document.getElementById('update-notice-modal'); if(m){ m.classList.remove('open'); m.style.display='none'; } }""")
    await pg.wait_for_timeout(200)

async def enter_cabin_attic(pg):
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(700)
    return await pg.evaluate("() => { const el=document.getElementById('attic-arcade-notice'); return {on:!!(el&&el.classList.contains('on')), display: el?getComputedStyle(el).display:null, open:!!(window.__atticArcadeNotice&&window.__atticArcadeNotice.isOpen()), seen:!!(window.__atticArcadeNotice&&window.__atticArcadeNotice.seen()), ls:localStorage.getItem('wc_attic_minigame_guide_v1'), ss:sessionStorage.getItem('wc_attic_arcade_notice_v1')}; }")

# ════════════════════════════════════════════════════════════════════════════
def static_checks():
    mj = open(ROOT + '/main.js', encoding='utf-8').read()
    ij = open(ROOT + '/index.html', encoding='utf-8').read()
    chk('static · 캐시버스터 am76 (index→main→world)', 'main.js?v=20261231am76' in ij and "world.js?v=20261231am76" in mj)
    chk('static · 철자 BAMBIZ / HANEUM (BAMIZ 오타 없음)', "['HAPPY NEW YEAR,', 'BAMBIZ!']" in mj and "['HAPPY NEW YEAR,', 'HANEUM!']" in mj and 'BAMIZ!' not in mj)
    chk('static · KST 자정 타임스탬프 · 자동 1회 sessionStorage 키', "Date.UTC(2027, 0, 1, 0, 0, 0) - 9 * 3600 * 1000" in mj and "wc_ny2027_auto_fired_v1" in mj and "wc_ny2027_auto_v1" in mj)
    i0 = mj.index('const NY_AUTO_LS ='); i1 = mj.index('/* 🍰 케이크 먹기 모션', i0); seg = mj[i0:i1]
    chk('static · 새해 코드는 로컬 전용 (broadcast/fetch/cfgSave 없음)', 'broadcast(' not in seg and 'fetch(' not in seg and 'cfgSave' not in seg)
    chk('static · 관리자 패널 2027 섹션 3버튼 (자동 토글·10초 테스트·글자 즉시)', all(x in ij for x in ['ap-ny-row', 'ap-ny-auto', 'ap-ny-count', 'ap-ny-text', '🎆 2027 새해 불꽃 테스트']))
    chk('static · 수동 버튼 #ny-btn + 18초 쿨다운', 'id="ny-btn"' in ij and 'NY_COOLDOWN_MS = 18000' in mj and 'id="ny-dusk"' in ij)
    chk('static · 다락방 미니게임 안내 localStorage 1회 키', "ATTIC_ARCADE_NOTICE_LS = 'wc_attic_minigame_guide_v1'" in mj and "localStorage.getItem(ATTIC_ARCADE_NOTICE_LS) === '1'" in mj and "localStorage.setItem(ATTIC_ARCADE_NOTICE_LS, '1')" in mj and "sessionStorage.setItem(ATTIC_ARCADE_NOTICE_SS" not in mj)
    chk('static · am75 유지 (종료 확인 pendingSwitch · 점수 0패딩 제거)', 'pendingSwitch = gameId' in mj and 'function arcadeSwitchGame' in mj and 'padStart(5' not in mj)
    chk('static · 기존 폭죽 버튼・firework broadcast 유지', "btnFw.addEventListener('click'" in mj and "broadcast('firework'" in mj)

# ════════════════════════════════════════════════════════════════════════════
async def desk_checks():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='admin=1&', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
    await close_update_modal(pg); await warm_ny_canvas(pg); await hold_ny(pg)
    try:
        s0 = await state(pg)
        chk('관리자 · 기본 자동 카운트다운 ON (기본 ON) · 로컬 저장값 없음 · 12/31 낮 수동버튼 숨김', s0['autoStored'] is None and s0['autoEnabled'] and '기본 ON' in s0['autoLabel'] and 'ON (기본 ON)' in s0['adminBtnLabels']['auto'] and not s0['btnShow'], {'labels':s0['adminBtnLabels'],'btnShow':s0['btnShow']})
        # open admin panel and scroll to 2027 row
        await pg.evaluate("() => document.getElementById('admin-fab').click()")
        await pg.wait_for_timeout(350)
        await pg.evaluate("() => { const r=document.getElementById('ap-ny-row'); if(r) r.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(350)
        await shot(pg, SH+'admin_on_full.png')
        # toggle OFF
        await pg.click('#ap-ny-auto')
        await pg.wait_for_timeout(250)
        s1 = await state(pg)
        ls1 = await pg.evaluate("() => localStorage.getItem('wc_ny2027_auto_v1')")
        chk('관리자 · 자동 카운트다운 ON→OFF 토글: 로컬 localStorage off · 라벨 OFF', (not s1['autoEnabled']) and s1['autoStored'] == 'off' and ls1 == 'off' and 'OFF' in s1['autoLabel'] and 'OFF' in s1['adminBtnLabels']['auto'], {'ls':ls1,'label':s1['autoLabel'],'btn':s1['adminBtnLabels']['auto']})
        await shot(pg, SH+'admin_off_full.png')
        # composite panel ON/OFF
        try:
            rect = await pg.evaluate("() => { const r=document.getElementById('admin-panel').getBoundingClientRect(); return {x:r.left,y:r.top,w:r.width,h:r.height}; }")
            im1 = Image.open(SH+'admin_on_full.png'); im2 = Image.open(SH+'admin_off_full.png')
            pad=12; x0=max(0,int(rect['x'])-pad); y0=max(0,int(rect['y'])-pad); x1=min(im1.width,int(rect['x']+rect['w'])+pad); y1=min(im1.height,int(rect['y']+rect['h'])+pad)
            a=im1.crop((x0,y0,x1,y1)); b=im2.crop((x0,y0,x1,y1))
            W=a.width+b.width+30; H=max(a.height,b.height)+20
            c=Image.new('RGB',(W,H),(22,18,38)); c.paste(a,(10,10)); c.paste(b,(a.width+20,10)); c.save(DL+'am76_admin_toggle.png')
            chk('관리자 · ON/OFF 비교 스크린샷 저장', os.path.exists(DL+'am76_admin_toggle.png'), DL+'am76_admin_toggle.png')
        except Exception as e:
            chk('관리자 · ON/OFF 비교 스크린샷 저장', False, str(e))
        # toggle back ON
        await pg.click('#ap-ny-auto'); await pg.wait_for_timeout(200)
        s2 = await state(pg)
        chk('관리자 · 자동 카운트다운 OFF→ON 토글: 로컬 ON 저장', s2['autoEnabled'] and s2['autoStored'] == 'on' and 'ON' in s2['adminBtnLabels']['auto'], {'ls':s2['autoStored'],'label':s2['autoLabel']})

        # 10s countdown test
        await pg.click('#ap-ny-count')
        await pg.wait_for_timeout(180)
        sc = await state(pg)
        chk('관리자 · 10초 카운트다운 테스트 시작: countdown(test) n=10 · 테스트 칩 표시', sc['countdown'] and sc['countdown']['mode']=='test' and sc['countdown']['n'] in (9,10) and sc['countVisible'] and sc['countdown']['chip'], sc['countdown'])
        await shot(pg, SH+'desk_count_test.png')
        # advance 9.8s → 1, then 0.4s → finish → quick finale
        sc1 = await pg.evaluate("""() => { const cd=window.__party.NY.countdown; window.__setNow(cd.deadline - 1000); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }""")
        chk('관리자 · 10초 카운트다운 1초 전 표시', sc1['countdown'] and sc1['countdown']['n']==1 and sc1['countdown']['num']=='1', sc1['countdown'])
        sf = await pg.evaluate("""() => { const cd=window.__party.NY.countdown; if(cd) window.__setNow(cd.deadline + 300); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }""")
        chk('관리자 · 카운트다운 종료 → 2027 배너 + 테스트 피날레 자동 시작', sf['countdown'] is None and sf['finale'] and sf['finale']['mode']=='test' and sf['finale']['quick'] and sf['banner'] and sf['bannerChip'] and sf['testActive'] and sf['started']['test']==1, {'finale':sf['finale'],'banner':sf['banner'],'chip':sf['bannerChip'],'started':sf['started']})
        # quick sequence: BAMBIZ → HANEUM → shapes → volley
        sb, used1 = await step_until(pg, "s => s.systems.some(x=>x.kind==='bambiz' && x.t>=1.0)", max_steps=120)
        chk('관리자 · 즉시 테스트: HAPPY NEW YEAR, BAMBIZ! 2줄 글자 불꽃 형성 (n≥4000)', any(x['kind']=='bambiz' and x['n']>=4000 and x['t']>=1.0 for x in sb['systems']), [x for x in sb['systems'] if x['kind']=='bambiz'])
        await render_now(pg); await shot(pg, SH+'desk_quick_bambiz.png')
        sh, used2 = await step_until(pg, "s => s.systems.some(x=>x.kind==='haneum' && x.t>=1.0)", max_steps=130)
        chk('관리자 · 즉시 테스트: HAPPY NEW YEAR, HANEUM! 글자 불꽃 형성', any(x['kind']=='haneum' and x['n']>=4000 for x in sh['systems']), [x for x in sh['systems'] if x['kind']=='haneum'])
        await render_now(pg); await shot(pg, SH+'desk_quick_haneum.png')
        ss, used3 = await step_until(pg, "s => s.systems.some(x=>x.kind==='heart' && x.t>=0.8) && s.systems.some(x=>x.kind==='cat')", max_steps=130)
        chk('관리자 · 즉시 테스트: 하트 + 고양이 얼굴 도형 불꽃', any(x['kind']=='heart' for x in ss['systems']) and any(x['kind']=='cat' for x in ss['systems']), [x['kind'] for x in ss['systems']])
        await render_now(pg); await shot(pg, SH+'desk_quick_shapes.png')
        sv, used4 = await step_until(pg, "s => !!(s.volley && s.volley.next>=1 && (s.fwNy.rockets+s.fwNy.shells+s.fwNy.sparks)>0)", max_steps=150)
        chk('관리자 · 즉시 테스트: 다발 피날레 폭죽 발사 (ny 태그 로켓/셸)', bool(sv['volley'] and sv['volley']['total']>=3 and (sv['fwNy']['rockets']+sv['fwNy']['shells']+sv['fwNy']['sparks'])>0), {'volley':sv['volley'],'fwNy':sv['fwNy'],'steps':[used1,used2,used3,used4]})
        # wait until finish & cleanup
        se, used5 = await step_until(pg, "s => s.finale===null && s.aliveCount===0 && s.fwNy.rockets+s.fwNy.shells+s.fwNy.sparks===0", max_steps=220)
        chk('관리자 · 피날레 종료 후 파티클·폭죽·배지 정리 (systems 0 · fwNy 0)', se['finale'] is None and se['aliveCount']==0 and se['pointCount']==0 and sum(se['fwNy'].values())==0 and not se['testActive'], {'alive':se['aliveCount'],'fwNy':se['fwNy'],'testActive':se['testActive'],'steps':used5})

        # immediate text fire / stop toggle
        await pg.click('#ap-ny-text'); await pg.wait_for_timeout(150)
        si = await state(pg)
        chk('관리자 · 글자 불꽃 즉시 발사 버튼 → quick 피날레 시작 · 버튼 "중지"로 전환', si['finale'] and si['finale']['quick'] and si['finale']['mode']=='test' and '중지' in si['adminBtnLabels']['text'], {'finale':si['finale'],'btn':si['adminBtnLabels']['text']})
        await pg.click('#ap-ny-text'); await pg.wait_for_timeout(200)
        stp = await state(pg)
        chk('관리자 · 글자 불꽃 중지 버튼 → 즉시 종료·전부 해제', stp['finale'] is None and stp['aliveCount']==0 and sum(stp['fwNy'].values())==0 and not stp['banner'] and not stp['testActive'], {'finale':stp['finale'],'fwNy':stp['fwNy'],'banner':stp['banner']})
        # auto toggle live override at 23:59:55 (no countdown when OFF, countdown when ON, OFF cancels)
        await pg.click('#ap-ny-auto'); await pg.wait_for_timeout(100)  # now OFF
        so = await pg.evaluate("""() => { window.__setNow(Date.UTC(2026,11,31,14,59,55)); window.__WT.nyStep(0.05,2); return window.__WT.nyState(); }""")
        chk('관리자 · 자동 카운트다운 OFF 로컬 오버라이드: 카운트다운 미표시', (not so['autoEnabled']) and so['countdown'] is None and not so['countVisible'], {'auto':so['autoEnabled'],'cd':so['countdown']})
        await pg.click('#ap-ny-auto'); await pg.wait_for_timeout(100)  # ON
        son = await pg.evaluate("""() => { window.__setNow(Date.UTC(2026,11,31,14,59,55)); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }""")
        chk('관리자 · 자동 카운트다운 ON: 23:59:55 KST 즉시 5 카운트다운 표시', son['autoEnabled'] and son['countdown'] and son['countdown']['mode']=='auto' and son['countdown']['n']==5 and son['countVisible'], son['countdown'])
        await pg.click('#ap-ny-auto'); await pg.wait_for_timeout(120)  # OFF cancels auto countdown
        soc = await state(pg)
        chk('관리자 · 자동 카운트다운 OFF로 전환 시 진행 중 자동 카운트다운 취소', (not soc['autoEnabled']) and soc['countdown'] is None and not soc['countVisible'], soc['countdown'])

        # existing ordinary firework button regression
        # ensure BDAY applied → firework button visible
        await pg.evaluate("() => window.__setNow(%d)" % FAKE_EVENING)
        await step(pg, 2)
        fw_st = await pg.evaluate("() => window.__WT.fireworkState()")
        btn_show = await pg.evaluate("() => document.getElementById('firework-btn').classList.contains('show')")
        if btn_show:
            rem0 = fw_st['rem']
            await pg.click('#firework-btn'); await pg.wait_for_timeout(350)
            fw_st2 = await pg.evaluate("() => window.__WT.fireworkState()")
            rockets = await pg.evaluate("() => window.__party.FIREWORK.rockets.length")
            chk('기존 🎆 폭죽 버튼 회귀 없음 (남은 개수 차감·로켓 발사)', fw_st2['rem'] == rem0 - 1 and rockets > 0, {'rem0':rem0,'rem2':fw_st2['rem'],'rockets':rockets})
        else:
            chk('기존 🎆 폭죽 버튼 회귀 없음 (버튼 숨김 상태)', True, {'btn':btn_show,'firework':fw_st})
        chk('관리자/테스트 중 실 DB 저장 요청 0건', len(posts)==0 and len(bodies)==0, {'posts':posts,'bodies':bodies[:2]})
        chk('로컬 QA 오류 0 (pageerror/console error/4xx·5xx)', len(errs)==0 and len(cerrs)==0 and len(bad)==0, {'errs':errs[:3],'cerrs':cerrs[:3],'bad':bad[:3]})
        chk('프레임 루프 오류 없음', (await pg.evaluate("() => window.__wcLoopErr")) is None, await pg.evaluate("() => window.__wcLoopErr"))
    finally:
        await ctx.close(); await br.close(); await p.stop()

# ════════════════════════════════════════════════════════════════════════════
async def visual_desktop():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
    await close_update_modal(pg); await warm_ny_canvas(pg); await hold_ny(pg)
    try:
        await pg.evaluate("() => window.__WT.nyStartFull('test')")
        await hide_banner_and_panel(pg)
        # shapes
        ss, _ = await step_until(pg, "s => s.systems.some(x=>x.kind==='heart' && x.t>=1.0) && s.systems.some(x=>x.kind==='cat' && x.t>=1.0)", max_steps=80)
        chk('시각(데스크톱) · 하트·고양이 도형 불꽃 렌더', any(x['kind']=='heart' for x in ss['systems']) and any(x['kind']=='cat' for x in ss['systems']), [x['kind'] for x in ss['systems']])
        await render_now(pg); await shot(pg, DL+'am76_shapes_heart_cat.png', required=True)
        # BAMBIZ
        sb, _ = await step_until(pg, "s => s.systems.length===1 && s.systems[0].kind==='bambiz' && s.systems[0].t>=1.25", max_steps=120)
        pb = await projection_bounds(pg)
        chk('시각(데스크톱) · BAMBIZ! 글자 불꽃 · 화면 안(NDC -0.9..0.9)', any(x['kind']=='bambiz' for x in sb['systems']) and pb.get('bambiz',{}).get('minX',-9)>-0.95 and pb.get('bambiz',{}).get('maxX',9)<0.95 and pb.get('bambiz',{}).get('minY',-9)>-0.9 and pb.get('bambiz',{}).get('maxY',9)<0.9, pb)
        await render_now(pg); await shot(pg, DL+'am76_firework_bambiz.png', required=True)
        # HANEUM
        sh, _ = await step_until(pg, "s => s.systems.length===1 && s.systems[0].kind==='haneum' && s.systems[0].t>=1.25", max_steps=130)
        ph = await projection_bounds(pg)
        chk('시각(데스크톱) · HANEUM! 글자 불꽃 · 화면 안', any(x['kind']=='haneum' for x in sh['systems']) and ph.get('haneum',{}).get('minX',-9)>-0.95 and ph.get('haneum',{}).get('maxX',9)<0.95 and ph.get('haneum',{}).get('minY',-9)>-0.9 and ph.get('haneum',{}).get('maxY',9)<0.9, ph)
        await render_now(pg); await shot(pg, DL+'am76_firework_haneum.png', required=True)
        # volley
        sv, _ = await step_until(pg, "s => s.fwNy.shells>=2", max_steps=150)
        chk('시각(데스크톱) · 다발 피날레 셸 폭발', sv['fwNy']['shells']>=2, {'fwNy':sv['fwNy'],'volley':sv['volley']})
        await render_now(pg); await shot(pg, SH+'desk_volley.png')
        chk('시각(데스크톱) · 실 DB 저장 0 · 오류 0', len(posts)==0 and len(bodies)==0 and len(errs)==0 and len(cerrs)==0 and len(bad)==0, {'errs':errs[:2],'bad':bad[:2]})
    finally:
        await ctx.close(); await br.close(); await p.stop()

# ════════════════════════════════════════════════════════════════════════════
async def auto_checks():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_235930), timezone='Asia/Seoul')
    await close_update_modal(pg); await warm_ny_canvas(pg); await hold_ny(pg)
    try:
        s0 = await pg.evaluate("""() => { window.__setNow(Date.UTC(2026,11,31,14,59,52)); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }""")
        chk('자동 · 23:59:52 KST 자동 카운트다운 표시 (8) · overlay pointer-events none', s0['countdown'] and s0['countdown']['mode']=='auto' and s0['countdown']['n']==8 and s0['countVisible'] and s0['countdown']['chip']==False, s0['countdown'])
        pe = await pg.evaluate("() => getComputedStyle(document.getElementById('ny-overlay')).pointerEvents")
        chk('자동 · 카운트다운 오버레이가 채팅·버튼 입력을 막지 않음 (pointer-events:none)', pe=='none', {'pointerEvents':pe})
        s1 = await pg.evaluate("""() => { window.__setNow(Date.UTC(2026,11,31,14,59,53,600)); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }""")
        chk('자동 · 카운트다운 감소 (8 → 7)', s1['countdown'] and s1['countdown']['n']==7, {'before':s0['countdown']['n'],'after':s1['countdown'] and s1['countdown']['n']})
        # set to 1 sec before midnight
        s2 = await pg.evaluate("""() => { window.__setNow(Date.UTC(2026,11,31,14,59,59,100)); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }""")
        chk('자동 · 23:59:59 KST 카운트다운 1 표시', s2['countdown'] and s2['countdown']['n']==1 and s2['countdown']['num']=='1', s2['countdown'])
        s3 = await pg.evaluate("""() => { window.__setNow(Date.UTC(2026,11,31,15,0,0,250)); window.__WT.nyStep(0.05,2); return window.__WT.nyState(); }""")
        chk('자동 · 2027-01-01 00:00:00 KST 정각: 배너 + 자동 피날레 1회 시작', s3['countdown'] is None and s3['banner'] and s3['finale'] and s3['finale']['mode']=='auto' and s3['started']['auto']==1 and s3['autoFiredKey'] and s3['sess']=='1', {'finale':s3['finale'],'banner':s3['banner'],'started':s3['started'],'sess':s3['sess']})
        ss, _ = await step_until(pg, "s => s.systems.some(x=>x.kind==='heart') && s.systems.some(x=>x.kind==='cat')", max_steps=20)
        chk('자동 · 자동 피날레 첫 장면 하트·고양이 불꽃', any(x['kind']=='heart' for x in ss['systems']) and any(x['kind']=='cat' for x in ss['systems']), [x['kind'] for x in ss['systems']])
        # banner fades after 4.1s
        sbf = await pg.evaluate("""() => { window.__setNow(window.__getNow()+4500); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }""")
        chk('자동 · 2027 HAPPY NEW YEAR! 배너 4초 뒤 페이드아웃', not sbf['banner'], {'banner':sbf['banner']})
        await render_now(pg); await shot(pg, SH+'auto_finale_shapes.png')
        # Let the auto finale progress and finish quickly through hook
        se, _ = await step_until(pg, "s => s.finale===null && s.aliveCount===0 && s.fwNy.rockets+s.fwNy.shells+s.fwNy.sparks===0", max_steps=650)
        chk('자동 · 피날레 약 23초 시퀀스 종료·정리', se['finale'] is None and se['aliveCount']==0 and sum(se['fwNy'].values())==0, {'alive':se['aliveCount'],'fwNy':se['fwNy']})
        # reload within 00:00:00~00:02:00 — sessionStorage prevents duplicate
        await pg.reload(wait_until='load', timeout=120000)
        await pg.wait_for_timeout(2200)
        # start if intro persists
        try:
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        for _ in range(40):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(500)
        await close_update_modal(pg); await hold_ny(pg)
        await pg.evaluate("(t)=>window.__setNow(t)", FAKE_000020)
        await step(pg, 30)
        sr = await state(pg)
        chk('자동 · 00:00:20 새로고침(재로드) 시 중복 자동 발사 없음 (sessionStorage 기억)', sr['autoFiredKey'] and sr['sess']=='1' and sr['finale'] is None and sr['started']['auto']==0, {'autoFired':sr['autoFiredKey'],'finale':sr['finale'],'started':sr['started'],'sess':sr['sess']})
        chk('자동 QA · 실 DB 저장 0 · 오류 0', len(posts)==0 and len(bodies)==0 and len(errs)==0 and len(cerrs)==0 and len(bad)==0, {'posts':posts[:3],'errs':errs[:2],'bad':bad[:2]})
    finally:
        await ctx.close(); await br.close(); await p.stop()

    # fresh context: first open already within 00:00:30 catch-up window → once, then reload no dup
    p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_CATCH), timezone='Asia/Seoul')
    await close_update_modal(pg); await hold_ny(pg)
    try:
        await step(pg, 2)
        c1 = await state(pg)
        chk('자동 · 00:00:30 첫 입장(세션 키 없음) 시 1회 자동 피날레', c1['finale'] and c1['finale']['mode']=='auto' and c1['started']['auto']==1 and c1['sess']=='1', {'finale':c1['finale'],'started':c1['started'],'sess':c1['sess']})
        await pg.reload(wait_until='load', timeout=120000); await pg.wait_for_timeout(2200)
        try:
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        for _ in range(40):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(500)
        await close_update_modal(pg); await hold_ny(pg)
        await pg.evaluate("(t)=>window.__setNow(t)", FAKE_CATCH + 8000); await step(pg, 5)
        c2 = await state(pg)
        chk('자동 · 00:00:38 새로고침 시 중복 없음 (같은 탭 sessionStorage)', c2['sess']=='1' and c2['finale'] is None and c2['started']['auto']==0, {'finale':c2['finale'],'started':c2['started'],'sess':c2['sess']})
        chk('자동 catch-up · 실 DB 저장 0 · 오류 0', len(posts)==0 and len(bodies)==0 and len(errs)==0 and len(cerrs)==0 and len(bad)==0, {'posts':posts[:3],'errs':errs[:2],'bad':bad[:2]})
    finally:
        await ctx.close(); await br.close(); await p.stop()

# ════════════════════════════════════════════════════════════════════════════
async def mobile_checks():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':390,'height':844}, mobile=True, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
    await close_update_modal(pg); await warm_ny_canvas(pg); await hold_ny(pg)
    try:
        await pg.evaluate("() => window.__WT.nyStartFull('test')")
        await hide_banner_and_panel(pg)
        ss, _ = await step_until(pg, "s => s.systems.some(x=>x.kind==='heart' && x.t>=1.0) && s.systems.some(x=>x.kind==='cat' && x.t>=1.0)", max_steps=80)
        pshape = await projection_bounds(pg)
        chk('모바일 390×844 · 하트·고양이 도형이 화면 안에 들어옴', pshape.get('heart',{}).get('minX',-9)>-0.98 and pshape.get('cat',{}).get('maxX',9)<0.98 and pshape.get('heart',{}).get('minY',-9)>-0.98 and pshape.get('heart',{}).get('maxY',9)<0.98, pshape)
        await render_now(pg); await shot(pg, SH+'mobile_shapes.png')
        sb, _ = await step_until(pg, "s => s.systems.length===1 && s.systems[0].kind==='bambiz' && s.systems[0].t>=1.25", max_steps=130)
        pb = await projection_bounds(pg)
        chk('모바일 390×844 · BAMBIZ! 글자 불꽃 화면 밖 잘림 없음', any(x['kind']=='bambiz' for x in sb['systems']) and pb.get('bambiz',{}).get('minX',-9)>-0.98 and pb.get('bambiz',{}).get('maxX',9)<0.98 and pb.get('bambiz',{}).get('minY',-9)>-0.98 and pb.get('bambiz',{}).get('maxY',9)<0.98, pb)
        # chat bar overlap check (text bottom should stay above chat bar top)
        geo = await pg.evaluate("() => { const c=document.getElementById('chat-bar'); const r=c?c.getBoundingClientRect():null; return r?{top:r.top,bottom:r.bottom}:null; }")
        # NDC bottom Y -> screen y
        bb = pb.get('bambiz',{}); y_top_px = (0.5 - bb.get('maxY',0)*0.5)*844 if bb else None; y_bottom_px = (0.5 - bb.get('minY',0)*0.5)*844 if bb else None
        chk('모바일 · 글자 불꽃이 채팅 입력창보다 위에 표시됨 (글자 아래끝 ≤ 채팅창 위끝)', geo is not None and y_bottom_px is not None and y_bottom_px <= geo['top']+6, {'ndc':bb,'textBottomPx':None if y_bottom_px is None else round(y_bottom_px,1),'chat':geo})
        await render_now(pg); await shot(pg, SH+'mobile_bambiz.png')
        sh, _ = await step_until(pg, "s => s.systems.length===1 && s.systems[0].kind==='haneum' && s.systems[0].t>=1.25", max_steps=130)
        ph = await projection_bounds(pg)
        chk('모바일 390×844 · HANEUM! 글자 불꽃 화면 밖 잘림 없음', any(x['kind']=='haneum' for x in sh['systems']) and ph.get('haneum',{}).get('minX',-9)>-0.98 and ph.get('haneum',{}).get('maxX',9)<0.98 and ph.get('haneum',{}).get('minY',-9)>-0.98 and ph.get('haneum',{}).get('maxY',9)<0.98, ph)
        await render_now(pg); await shot(pg, SH+'mobile_haneum.png')
        # mobile countdown overlay fits viewport
        await pg.evaluate("() => window.__WT.nyStopFinale()")
        await pg.evaluate("(t)=>window.__setNow(t)", FAKE_235952); await step(pg, 1)
        await pg.wait_for_timeout(150)
        rc = await pg.evaluate("() => { const e=document.getElementById('ny-count'); const r=e.getBoundingClientRect(); return {l:r.left,t:r.top,r:r.right,b:r.bottom,w:innerWidth,h:innerHeight,on:e.classList.contains('on')}; }")
        chk('모바일 390×844 · 자동 카운트다운 오버레이 화면 안에 들어옴', rc['on'] and rc['l']>=0 and rc['r']<=rc['w'] and rc['t']>=0 and rc['b']<=rc['h'], rc)
        await shot(pg, SH+'mobile_countdown.png')
        chk('모바일 QA · 실 DB 저장 0 · 오류 0', len(posts)==0 and len(bodies)==0 and len(errs)==0 and len(cerrs)==0 and len(bad)==0, {'errs':errs[:2],'cerrs':cerrs[:2],'bad':bad[:2]})
    finally:
        await ctx.close(); await br.close(); await p.stop()

# ════════════════════════════════════════════════════════════════════════════
async def manual_checks():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_MANUAL), timezone='Asia/Seoul')
    await close_update_modal(pg); await warm_ny_canvas(pg); await hold_ny(pg)
    try:
        await pg.evaluate("(t) => window.__freezeNow(t)", FAKE_MANUAL)
        s0 = await state(pg)
        chk('수동 · 2027-01-01 00:00 이후 새해 글자 불꽃 버튼 표시 · 자동 피날레 없음', s0['btnShow'] and s0['btnLabel']=='🎊 새해 글자 불꽃' and s0['finale'] is None and s0['countdown'] is None, {'btn':s0['btnLabel'],'show':s0['btnShow'],'finale':s0['finale']})
        geo = await pg.evaluate("""() => { const a=document.getElementById('firework-btn'), b=document.getElementById('ny-btn'); const ra=a.getBoundingClientRect(), rb=b.getBoundingClientRect(); return {fshow:a.classList.contains('show'), ftop:ra.top, fbottom:ra.bottom, ntop:rb.top, nbottom:rb.bottom, w:innerWidth}; }""")
        chk('수동 · 버튼 위치 겹침 없음 (기존 왼쪽 위 버튼들 아래)', (not geo['fshow']) or geo['ntop'] >= geo['fbottom']+4, geo)
        await pg.click('#ny-btn'); await pg.wait_for_timeout(220)
        await step(pg, 1)   # QA hold 중 실프레임 대신 한 스텝(버튼 라벨·쿨다운 페인트)
        s1 = await state(pg)
        chk('수동 · 버튼 클릭 → 새해 글자 불꽃 피날레 시작 · 배너 표시 · 18초 쿨다운', s1['finale'] and s1['finale']['mode']=='manual' and s1['banner'] and 16000 <= s1['cooldownLeft'] <= 18000 and s1['started']['manual']==1 and '초' in s1['btnLabel'], {'fin':s1['finale'],'cd':s1['cooldownLeft'],'btn':s1['btnLabel'],'started':s1['started']})
        await pg.evaluate("() => document.getElementById('ny-btn').click()"); await pg.wait_for_timeout(120)
        s2 = await state(pg)
        aria_dis = await pg.evaluate("() => document.getElementById('ny-btn').getAttribute('aria-disabled')")
        chk('수동 · 쿨다운 중 재클릭 무시 (중복 발사 없음 · aria-disabled=true)', s2['started']['manual']==1 and s2['cooldownLeft']>0 and aria_dis=='true', {'started':s2['started'],'cd':s2['cooldownLeft'],'aria':aria_dis})
        s3 = await pg.evaluate("""() => { window.__addNow(18100); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }""")
        chk('수동 · 18초 뒤 쿨다운 해제 · 버튼 라벨 복귀', s3['cooldownLeft']==0 and s3['btnLabel']=='🎊 새해 글자 불꽃', {'cd':s3['cooldownLeft'],'btn':s3['btnLabel']})
        await pg.click('#ny-btn'); await pg.wait_for_timeout(180)
        await step(pg, 1)
        s4 = await state(pg)
        chk('수동 · 쿨다운 후 재발사 성공', s4['started']['manual']==2 and s4['finale'] and s4['finale']['mode']=='manual', {'started':s4['started'],'fin':s4['finale']})
        await pg.evaluate("() => window.__WT.nyStopFinale()")
        chk('수동 QA · 실 DB 저장 0 · 오류 0', len(posts)==0 and len(bodies)==0 and len(errs)==0 and len(cerrs)==0 and len(bad)==0, {'posts':posts[:3],'errs':errs[:2],'bad':bad[:2]})
    finally:
        await ctx.close(); await br.close(); await p.stop()

# ════════════════════════════════════════════════════════════════════════════
async def guide_checks():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
    await close_update_modal(pg)
    try:
        g0 = await pg.evaluate("() => ({ls:localStorage.getItem('wc_attic_minigame_guide_v1'), seen:window.__atticArcadeNotice&&window.__atticArcadeNotice.seen()})")
        chk('다락방 안내 · 첫 방문(키 없음) 상태', g0['ls'] is None and g0['seen']==False, g0)
        a = await enter_cabin_attic(pg)
        chk('다락방 안내 · 첫 입장 시 팝업 1회 노출 + localStorage 키 "1" 저장', a['on'] and a['display']=='flex' and a['open'] and a['seen'] and a['ls']=='1', a)
        await shot(pg, SH+'guide_first.png')
        await pg.click('#attic-arcade-ok'); await pg.wait_for_timeout(250)
        closed = await pg.evaluate("() => ({on:!!(document.getElementById('attic-arcade-notice').classList.contains('on')), open:!!(window.__atticArcadeNotice&&window.__atticArcadeNotice.isOpen())})")
        chk('다락방 안내 · [확인]으로 닫힘', not closed['on'] and not closed['open'], closed)
        # exit and re-enter same session
        await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(500)
        re1 = await enter_cabin_attic(pg)
        chk('다락방 안내 · 같은 세션 재입장 시 미노출', (not re1['on']) and ('none'==re1['display'] or not re1['open']) and re1['ls']=='1' and re1['seen'], re1)
        # reload and enter again
        await pg.reload(wait_until='load', timeout=120000); await pg.wait_for_timeout(2200)
        try:
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        for _ in range(40):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(500)
        await close_update_modal(pg)
        # ensure not already in cabin from saved state; enter again
        incab = await pg.evaluate("() => !!window.__WT.state.inCabin")
        if incab:
            await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(600)
        else:
            re2 = await enter_cabin_attic(pg)
        re2 = await pg.evaluate("() => { const el=document.getElementById('attic-arcade-notice'); return {on:!!(el&&el.classList.contains('on')), display: el?getComputedStyle(el).display:null, open:!!(window.__atticArcadeNotice&&window.__atticArcadeNotice.isOpen()), seen:!!(window.__atticArcadeNotice&&window.__atticArcadeNotice.seen()), ls:localStorage.getItem('wc_attic_minigame_guide_v1')}; }")
        chk('다락방 안내 · 새로고침 후 재입장에도 미노출 (localStorage 유지)', (not re2['on']) and ('none'==re2['display'] or not re2['open']) and re2['ls']=='1' and re2['seen'], dict(re2, inCab=incab))
        # force show still works (debug hook unaffected)
        showf = await pg.evaluate("() => window.__atticArcadeNotice.show(true)")
        chk('다락방 안내 · 관리/디버그 force 노출은 유지', showf is True, {'force':showf})
        # am75 quit confirm untouched: open an attic game and close -> quit confirmation appears
        await pg.evaluate("() => window.__atticArcadeNotice.hide()")
        op = await pg.evaluate("() => { try { window.__WT.arcade.open('pacman',{venue:'attic'}); return true; } catch(e) { return String(e); } }")
        await pg.wait_for_timeout(400)
        st = await pg.evaluate("() => window.__WT.arcade.state()")
        chk('am75 회귀 없음 · 오락기 게임 열림 · 종료 확인 상태 유지 (open/quitConfirm 필드 존재)', st['open'] and 'quitConfirm' in st and 'pendingSwitch' in st, {k:st.get(k) for k in ('open','game','quitConfirm','pendingSwitch')})
        # close game safely via stop (local test, DB skip due to 테스트 nickname)
        await pg.evaluate("() => { try { window.__WT.arcade.close(true); } catch(e) {} }")
        chk('다락방 안내 QA · 실 DB 저장 0 · 오류 0', len(posts)==0 and len(bodies)==0 and len(errs)==0 and len(cerrs)==0 and len(bad)==0, {'posts':posts[:3],'errs':errs[:2],'bad':bad[:2]})
    finally:
        await ctx.close(); await br.close(); await p.stop()

async def main():
    if MODE in ('static','all'): static_checks()
    if MODE in ('desk','all'): await desk_checks(); await visual_desktop()
    if MODE in ('auto','all'): await auto_checks()
    if MODE in ('mobile','all'): await mobile_checks()
    if MODE in ('manual','all'): await manual_checks()
    if MODE in ('guide','all'): await guide_checks()
    fails=[r for r in RES if not r[1]]
    print('\n=== RESULT %s ===' % MODE, 'PASS', len(RES)-len(fails), 'FAIL', len(fails), flush=True)
    for n,ok,info in fails: print('FAILED:', n, '|', str(info)[:400])
    if fails: sys.exit(2)

asyncio.run(main())

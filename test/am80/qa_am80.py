"""am80 QA — 연말결산 상영회·새해 글자 불꽃·관리자 풀 업데이트
usage: python3 test/am80/qa_am80.py [static|desk|visual|auto|manual|mobile|visitor|all]
로컬 127.0.0.1 서버 · REST(Supabase) 전부 mock → 실 DB 저장 0건
"""
import sys, asyncio, json, os, time, shutil
from datetime import datetime, timezone, timedelta
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am80')
import am80_util as U
from am80_util import *
from PIL import Image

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

KST = timezone(timedelta(hours=9))
def kms(y, m, d, hh, mm, ss=0):
    return int(datetime(y, m, d, hh, mm, ss, tzinfo=KST).timestamp() * 1000)
FAKE_EVENING = kms(2026, 12, 31, 21, 37, 0)
FAKE_232800 = kms(2026, 12, 31, 23, 28, 0)
FAKE_232959 = kms(2026, 12, 31, 23, 29, 59)
FAKE_233000 = kms(2026, 12, 31, 23, 30, 0)
FAKE_233020 = kms(2026, 12, 31, 23, 30, 20)
FAKE_235930 = kms(2026, 12, 31, 23, 59, 30)
FAKE_235952 = kms(2026, 12, 31, 23, 59, 52)
FAKE_000001 = kms(2027, 1, 1, 0, 0, 1)
FAKE_000020 = kms(2027, 1, 1, 0, 0, 20)
FAKE_MANUAL = kms(2027, 1, 1, 1, 30, 0)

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
    r = await pg.evaluate("""([predSrc,maxSteps]) => { const pred=eval(predSrc); let s=window.__WT.nyState(); let n=0; const saw=new Set();
      while(n<maxSteps && !pred(s)){ for(const x of (s.systems||[])) saw.add(x.kind); window.__WT.nyStep(0.05,1); s=window.__WT.nyState(); n++; }
      return {s, n, err:window.__wcLoopErr||null, saw:[...saw]}; }""", [pred_js, max_steps])
    if r.get('err'):
        print('step_until loopErr', r['err'][:300], flush=True)
    if r.get('n', 0) >= max_steps:
        print('step_until TIMEOUT', {'pred': pred_js, 'n': r.get('n'), 'saw': r.get('saw'), 'fin': r['s'].get('finale'), 'systems': r['s'].get('systems')}, flush=True)
    return r['s'], r['n']

async def render_now(pg):
    await pg.evaluate("""() => { const W=window.__WT; if(!W) return; W.camera.updateMatrixWorld(true); try { W.renderer.render(W.scene, W.camera); } catch(e) {} }""")
    await pg.wait_for_timeout(80)

def img_mean(path):
    try:
        im = Image.open(path).convert('RGB').resize((64, 40))
        px = list(im.getdata())
        return sum(sum(p) for p in px) / (len(px) * 3)
    except Exception:
        return 0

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

async def shot_sky(pg, path, tries=5, min_mean=45):
    for k in range(tries):
        try:
            lost = await pg.evaluate("() => { const r = window.__WT && window.__WT.renderer; return !!(r && r.getContext && r.getContext().isContextLost && r.getContext().isContextLost()); }")
        except Exception:
            lost = False
        if lost:
            print('shot context lost — 복구 대기', k, flush=True)
            await pg.wait_for_timeout(1800)
            continue
        await render_now(pg)
        await shot(pg, path)
        m = img_mean(path)
        if m >= min_mean:
            return True
        print('shot blank retry', k, os.path.basename(path), round(m, 1), flush=True)
        await pg.wait_for_timeout(1500)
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
    try:
        await pg.evaluate("() => { try { window.__party.nyCanvasURL('bambiz'); window.__party.nyShapeURL('heart'); } catch(e) {} }")
    except Exception as e:
        print('warm_ny_canvas skipped', str(e)[:100], flush=True)

async def close_update_modal(pg):
    await pg.evaluate("""() => { const m=document.getElementById('update-notice-modal'); if(m){ m.classList.remove('open'); m.style.display='none'; } }""")
    await pg.wait_for_timeout(200)

async def ny_mat_state(pg):
    return await pg.evaluate("""() => { const s = window.__party.NY.systems[0]; if (!s) return null;
      return { core: +s.coreMat.opacity.toFixed(2), halo: +s.haloMat.opacity.toFixed(2), hot: s.hotMat ? +s.hotMat.opacity.toFixed(2) : null, shadow: +s.shadowMat.opacity.toFixed(2),
        haloK: +(s.haloMat.size / s.coreSize).toFixed(2), shadowK: +(s.shadowMat.size / s.coreSize).toFixed(2), hotK: s.hotMat ? +(s.hotMat.size / s.coreSize).toFixed(2) : null,
        hotBlend: s.hotMat ? s.hotMat.blending : null, coreBlend: s.coreMat.blending, coreSize: s.coreSize, spark: !!s.spark, glit: s.gtx ? s.gtx.length : 0,
        tex: s.coreMat.map === window.__party.NY ? null : null }; }""")

HUD_RECTS_JS = """() => { const ids = ['btn-tree-jump','online-pill','snow-pill','orn-pill','btn-arena','btn-photo','btn-profile','btn-sound','concert-btn','concert-song-btn','concert-tv-btn'];
  const out = {};
  for (const id of ids) { const e = document.getElementById(id); if (!e) continue; const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) continue;
    const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
    out[id] = [r.left, r.top, r.right, r.bottom]; }
  const cb = document.getElementById('chat-bar'); if (cb) { const r = cb.getBoundingClientRect(); if (r.width>1) out['chat-bar'] = [r.left, r.top, r.right, r.bottom]; }
  return out; }"""

def px_rect(b, W, H):
    return [(b['minX']+1)/2*W, (0.5 - b['maxY']*0.5)*H, (b['maxX']+1)/2*W, (0.5 - b['minY']*0.5)*H]

def rect_hit(a, b, pad=1.0):
    return a[0] < b[2]-pad and a[2] > b[0]+pad and a[1] < b[3]-pad and a[3] > b[1]+pad

def hud_top_for(hud, x0, x1, H):
    tops = [hr[3] for hr in hud.values() if hr[1] < H*0.15 and hr[0] < x1 and hr[2] > x0]
    return max(tops or [0])

def sky_fraction(img_path, box):
    im = Image.open(img_path).convert('RGB'); px = im.load(); W, H = im.size
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(W, x1); y1 = min(H, y1)
    tot = 0; sky = 0
    for y in range(y0, y1, 3):
        for x in range(x0, x1, 3):
            r, g, b = px[x, y]; tot += 1
            if b > 40 and b >= r + 25 and r < 45 and g < 60 and b > g: sky += 1
    return sky / max(1, tot)

TV_YE_SEQ = ['bambiz_yearend_opening_v3.mp4', 'tv_yearend_01.mp4', 'tv_yearend_02.mp4', 'tv_yearend_03.mp4', 'tv_yearend_05.mp4',
             'tv_yearend_06.mp4', 'tv_yearend_07.mp4', 'tv_yearend_08.mp4', 'tv_yearend_09.mp4', 'tv_yearend_10.mp4',
             'tv_yearend_11.mp4', 'tv_yearend_12.mp4', 'tv_yearend_13.mp4', 'tv_yearend_14.mp4']

# ════════════════════════════════════════════════════════════════════════════
def static_checks():
    mj = open(ROOT + '/main.js', encoding='utf-8').read()
    ij = open(ROOT + '/index.html', encoding='utf-8').read()
    chk('static · 캐시버스터 am80 (index→main→world · am79 없음)', 'main.js?v=20261231am80' in ij and "world.js?v=20261231am80" in mj and '20261231am79' not in ij and '20261231am79' not in mj)
    # item 1 — big banner removed
    chk('static · 큰 #ny-banner 비표시 CSS(display:none) · nyShowBanner 는 classList.add("on") 안 함', '#ny-banner { display:none !important; }' in ij and 'function nyShowBanner(test)' in mj and "nyBannerEl.classList.add('on')" not in mj)
    chk('static · #ny-count 카운트다운 숫자 유지', 'id="ny-count"' in ij and "nyCountEl.classList.toggle('on'" in mj)
    # item 2 — sparkler
    chk('static · 글자 불꽃 싱글-스트로크 외곽선 · 자간 확대 (nyDrawTrackedStroke · strokeText 만 · tracking 0.16/0.10)',
        'function nyDrawTrackedStroke' in mj and 'nyDrawTrackedStroke(g, lines[0], W / 2, 92, 98, 888, fam, 0.16,' in mj and 'nyDrawTrackedStroke(g, lines[1], W / 2, 252, 200, 880, fam, 0.10,' in mj and 'fillText' not in mj[mj.index('function nyMakeTextCanvas'):mj.index('function nyDrawTrackedStroke')])
    chk('static · 스파클러 점 크기 축소(coreSize 0.135/0.15) · 헤일로 1.90 · 받침 1.15·0.14 · 핫코어 0.66 · 점 텍스처 nySparkTex · spark:true',
        'coreSize: portrait ? 0.135 : 0.15, spark: true' in mj and 'const haloK = spark ? 1.90 : 2.30' in mj and 'const shadowK = spark ? 1.15 : 1.50' in mj and 'const hotK = spark ? 0.66 : 0.46' in mj and 'const nySparkTex' in mj and 'spark ? (0.14 * alpha' not in mj and '(spark ? 0.14 : 0.30) * alpha' in mj)
    chk('static · 글자 샘플 상한 상향(모바일 4400 · 데스크톱 6500) · am77 밤하늘 배치 유지(14.6/0.84/nySkyTopY)',
        'portrait ? 4400 : 6500' in mj and 'visW * 0.84' in mj and 'visW * 0.66, 14.6' in mj and 'nySkyTopY(' in mj and 'function nySkyCeilingNdc' in mj)
    # item 3 — admin hide + global toggles
    chk('static · 관리자 3개 카드 UI 숨김 (.ap-hide-am80 CSS + 3개 행 class · 버튼 ID 전부 잔존)',
        '#admin-panel .ap-row.ap-hide-am80 { display:none !important; }' in ij and ij.count('ap-row ap-hide-am80') == 3
        and all(f'id="{x}"' in ij for x in ['ap-xmas-row', 'ap-hour-row', 'ap-rt-row', 'ap-xmas-preview', 'ap-xmas-hour-test', 'ap-anon-toggle', 'ap-gdance-toggle', 'ap-editpub-toggle'])
        and "b('ap-xmas-preview').addEventListener" in mj and "b('ap-anon-toggle').addEventListener" in mj)
    chk('static · 기존 로컬 테스트 3버튼 유지 · 신규 전원 버튼 2개(ap-ny-gcount / ap-ny-gtext) 추가',
        all(f'id="{x}"' in ij for x in ['ap-ny-auto', 'ap-ny-count', 'ap-ny-text', 'ap-ny-gcount', 'ap-ny-gtext'])
        and '🌍 전원 카운트다운 시작' in ij and '🌍 전원 글자 불꽃 발사' in ij and '🌍 전원 카운트다운 중지' in mj and '🌍 전원 글자 불꽃 중지' in mj)
    chk('static · 전원 토글은 Realtime broadcast(ny_global) · DB 저장 없음 · STEALTH.force 허용',
        "broadcast('ny_global', { k: 'cd', on: true, ms: NY_GLOBAL_CD_MS }, { force: true })" in mj and "broadcast('ny_global', { k: 'fw', on: true }, { force: true })" in mj
        and "ev === 'ny_global'" in mj and 'function nyGlobalApply(p)' in mj and 'if (STEALTH.on && !(opts && opts.force))' in mj)
    # item 4 — tv yearend list
    chk('static · TV_YE_LIST 14편 = 오프닝 + y01,02,03,05~14 (y04 없음) · 오프닝 1번이 맨 앞',
        "bambiz_yearend_opening_v3.mp4" in mj and 'const TV_YE_LIST = [' in mj and mj.count("cat: 'yearend'") == 14 and 'tv_yearend_04' not in mj and 'tv_yearend_11.mp4' in mj and 'tv_yearend_12.mp4' in mj and 'tv_yearend_13.mp4' in mj and 'tv_yearend_14.mp4' in mj and 'TV_YE_DURS.y14' in mj and "title: '밤비즈 연말결산 상영회 · 오프닝'" in mj)
    chk('static · 연말결산 토글(ap-tvye-toggle) · cfg tv_yearend_2026 · 기본 OFF · 에딧 공개와 상호 보호(applyEditPublic TV_YE.on return)',
        'id="ap-tvye-toggle"' in ij and "📺 재생목록: 연말결산 에딧만 보기 OFF" in ij and "tvye: 'tv_yearend_2026'" in mj and "if (TV_YE.on) return;" in mj
        and "k: 'tvye'" in mj and 'function tvYeToggleAdmin()' in mj and 'function tvApplyYearend(on, startAt)' in mj and 'const TV_BASE_LIST = TV_CHANNELS.slice();' in mj)
    # item 5 — 23:30 auto fireworks
    chk('static · 2026-12-31 23:30:00 KST 자동 축하 폭죽 (NY_SCREEN_MS · sessionStorage 1회 · nyScreeningTick · 다발 폭죽 재사용 nyLaunchVolleyWave)',
        'const NY_SCREEN_MS = Date.UTC(2026, 11, 31, 23, 30, 0) - 9 * 3600 * 1000;' in mj and "const NY_SCREEN_SS = 'wc_ny2027_screening_fw_v1';" in mj
        and 'function nyScreeningTick(now)' in mj and 'function nyStartSoloVolley(dur)' in mj and 'nyScreeningTick(now);' in mj and 'nySoloTick(dt);' in mj and 'nyLaunchVolleyWave(s.next, s.waves.length' in mj)
    # regression static
    chk('static · am76/am77 회귀 없음 (자정 타임스탬프 · 자동 1회 키 · 18초 쿨다운 · ny-dusk 모바일 버튼 숨김)',
        "Date.UTC(2027, 0, 1, 0, 0, 0) - 9 * 3600 * 1000" in mj and "wc_ny2027_auto_fired_v1" in mj and 'NY_COOLDOWN_MS = 18000' in mj and 'max-aspect-ratio: 18/25' in ij)
    chk('static · am78 팝콘 자동 ON · am75 · am79 코드 유지', 'function popcornAutoOn(now)' in mj and 'pendingSwitch = gameId' in mj)

# ════════════════════════════════════════════════════════════════════════════
async def desk_checks():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='admin=1&', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
    await close_update_modal(pg); await warm_ny_canvas(pg); await hold_ny(pg)
    try:
        s0 = await state(pg)
        chk('desk · 기본 상태: 큰 배너 비표시(display none · class on 없음) · 자동 카운트다운 기본 ON', s0['banner'] is False and s0['bannerDisplay'] is False and s0['autoEnabled'], {'banner': s0['banner'], 'disp': s0['bannerDisplay']})
        # ---- admin panel
        await pg.evaluate("() => document.getElementById('admin-fab').click()")
        await pg.wait_for_timeout(400)
        panel = await pg.evaluate("""() => {
          const cs = (id) => { const e = document.getElementById(id); if (!e) return null; const c = getComputedStyle(e); const r = e.getBoundingClientRect(); return { display: c.display, vis: c.visibility, w: r.width, h: r.height }; };
          const out = { rows: {}, btns: {}, labels: {} };
          for (const id of ['ap-xmas-row', 'ap-hour-row', 'ap-rt-row', 'ap-ny-row', 'ap-tvye-row', 'ap-pop-row']) out.rows[id] = cs(id);
          for (const id of ['ap-xmas-preview', 'ap-xmas-hour-test', 'ap-anon-toggle', 'ap-gdance-toggle', 'ap-editpub-toggle', 'ap-ny-auto', 'ap-ny-count', 'ap-ny-text', 'ap-ny-gcount', 'ap-ny-gtext', 'ap-tvye-toggle']) { const e = document.getElementById(id); out.btns[id] = e ? { exists: true, text: e.textContent, rect: (() => { const r = e.getBoundingClientRect(); return { w: r.width, h: r.height }; })() } : { exists: false }; }
          out.titles = Array.from(document.querySelectorAll('#admin-panel .ap-row')).filter((r) => getComputedStyle(r).display !== 'none').map((r) => (r.querySelector('.ap-title') || {}).textContent || '');
          return out; }""")
        hid = all(panel['rows'][k] and panel['rows'][k]['display'] == 'none' for k in ('ap-xmas-row', 'ap-hour-row', 'ap-rt-row'))
        chk('관리자 · 3개 카드(산타·루돌프 / 매시 정각 1분 / 실시간 토글 3종) UI 숨김(display none)', hid, {k: panel['rows'][k] for k in ('ap-xmas-row', 'ap-hour-row', 'ap-rt-row')})
        chk('관리자 · 숨긴 카드의 버튼·핸들러는 DOM 에 그대로 잔존(복원 가능)', all(panel['btns'][k]['exists'] for k in ('ap-xmas-preview', 'ap-xmas-hour-test', 'ap-anon-toggle', 'ap-gdance-toggle', 'ap-editpub-toggle')), {k: panel['btns'][k]['exists'] for k in ('ap-xmas-preview', 'ap-anon-toggle')})
        chk('관리자 · 보이는 카드 목록에 숨긴 3개 없음 · 2027 새해 불꽃 카드 · 전광판 재생목록 카드 있음', all('산타' not in t and '매시 정각' not in t and '실시간 토글 3종' not in t for t in panel['titles']) and any('2027 새해 불꽃' in t for t in panel['titles']) and any('전광판 재생목록' in t for t in panel['titles']), panel['titles'])
        chk('관리자 · 로컬 테스트 3버튼 유지 + 신규 전원 버튼 2개 라벨', panel['btns']['ap-ny-auto']['text'].startswith('⏱') and panel['btns']['ap-ny-count']['text'] == '⏳ 10초 카운트다운 테스트' and panel['btns']['ap-ny-text']['text'] == '🎇 글자 불꽃 즉시 발사' and panel['btns']['ap-ny-gcount']['text'] == '🌍 전원 카운트다운 시작' and panel['btns']['ap-ny-gtext']['text'] == '🌍 전원 글자 불꽃 발사', {k: panel['btns'][k]['text'] for k in ('ap-ny-auto', 'ap-ny-count', 'ap-ny-text', 'ap-ny-gcount', 'ap-ny-gtext')})
        chk('관리자 · 연말결산 에딧만 보기 토글 존재 · 기본 OFF 라벨', panel['btns']['ap-tvye-toggle']['text'] == '📺 재생목록: 연말결산 에딧만 보기 OFF' and 'OFF' in s0['adminBtnLabels']['tvye'], panel['btns']['ap-tvye-toggle']['text'])
        chk('관리자 · 신규 버튼 실제로 보임(rect > 0)', all(panel['btns'][k]['rect']['w'] > 20 and panel['btns'][k]['rect']['h'] > 10 for k in ('ap-ny-gcount', 'ap-ny-gtext', 'ap-tvye-toggle')), {k: panel['btns'][k]['rect'] for k in ('ap-ny-gcount', 'ap-ny-gtext', 'ap-tvye-toggle')})

        # ---- global countdown
        posts0 = len(posts); bc0 = await pg.evaluate("() => (window.__WT._bcLog || []).length")
        await pg.click('#ap-ny-gcount'); await pg.wait_for_timeout(300)
        sg = await state(pg)
        bc = await pg.evaluate("() => (window.__WT._bcLog || []).slice(-3)")
        hasCd = any(x['ev'] == 'ny_global' and x['p'].get('k') == 'cd' and x['p'].get('on') is True and x['p'].get('ms') == 10000 for x in bc)
        chk('🌍 전원 카운트다운 시작 → 내 화면 countdown(global · 10초 · 테스트칩 없음) + broadcast ny_global{cd,on,ms:10000}',
            sg['countdown'] and sg['countdown']['mode'] == 'global' and sg['countdown']['n'] in (9, 10) and sg['countVisible'] and not sg['countdown']['chip'] and sg['gcdOn'] and hasCd and sg['adminBtnLabels']['gcount'] == '🌍 전원 카운트다운 중지',
            {'cd': sg['countdown'], 'gcdOn': sg['gcdOn'], 'btn': sg['adminBtnLabels']['gcount'], 'bc': bc[-1]})
        chk('🌍 전원 카운트다운 · DB 저장 0 (broadcast 만)', len(posts) == posts0 and len(bodies) == 0, {'posts': posts[posts0:]})
        # finish countdown → global finale
        sf = await pg.evaluate("""() => { const cd = window.__party.NY.countdown; window.__setNow(cd.deadline + 250); window.__WT.nyStep(0.05, 2); return window.__WT.nyState(); }""")
        chk('🌍 전원 카운트다운 종료 → 전원 글자 불꽃 피날레(global · 24초 · non-quick) 시작 · 배너 없음',
            sf['countdown'] is None and sf['finale'] and sf['finale']['mode'] == 'global' and sf['finale']['quick'] is False and abs(sf['finale']['dur'] - 24.0) < 0.01 and sf['banner'] is False and sf['gcdOn'] and sf['started']['global'] == 1,
            {'finale': sf['finale'], 'banner': sf['banner'], 'gcdOn': sf['gcdOn'], 'started': sf['started']})
        ss, _ = await step_until(pg, "s => s.systems.some(x=>x.kind==='heart' && x.t>=0.8) && s.systems.some(x=>x.kind==='cat')", max_steps=40)
        chk('🌍 전원 피날레 첫 장면 하트·고양이 도형 불꽃 형성', any(x['kind'] == 'heart' for x in ss['systems']) and any(x['kind'] == 'cat' for x in ss['systems']), [x['kind'] for x in ss['systems']])
        # stop
        await pg.click('#ap-ny-gcount'); await pg.wait_for_timeout(250)
        st = await state(pg); bc = await pg.evaluate("() => (window.__WT._bcLog || []).slice(-2)")
        hasStop = any(x['ev'] == 'ny_global' and x['p'].get('k') == 'cd' and x['p'].get('on') is False for x in bc)
        chk('🌍 전원 카운트다운 중지 → broadcast{cd,on:false} · 내 화면 피날레·파티클 즉시 종료 · 라벨 원복',
            (not st['gcdOn']) and st['countdown'] is None and st['finale'] is None and st['aliveCount'] == 0 and hasStop and st['adminBtnLabels']['gcount'] == '🌍 전원 카운트다운 시작',
            {'gcdOn': st['gcdOn'], 'fin': st['finale'], 'alive': st['aliveCount'], 'btn': st['adminBtnLabels']['gcount'], 'bc': bc[-1]})

        # ---- global text firework
        await pg.click('#ap-ny-gtext'); await pg.wait_for_timeout(250)
        gt = await state(pg); bc = await pg.evaluate("() => (window.__WT._bcLog || []).slice(-2)")
        hasFw = any(x['ev'] == 'ny_global' and x['p'].get('k') == 'fw' and x['p'].get('on') is True for x in bc)
        chk('🌍 전원 글자 불꽃 발사 → broadcast{fw,on:true} · 내 화면 global 피날레 즉시 시작 · 라벨 중지',
            gt['finale'] and gt['finale']['mode'] == 'global' and gt['finale']['quick'] is False and gt['gfwOn'] and hasFw and gt['adminBtnLabels']['gtext'] == '🌍 전원 글자 불꽃 중지' and gt['banner'] is False,
            {'fin': gt['finale'], 'gfwOn': gt['gfwOn'], 'btn': gt['adminBtnLabels']['gtext']})
        sb, _ = await step_until(pg, "s => s.systems.some(x=>x.kind==='bambiz' && x.t>=0.8)", max_steps=120)
        chk('🌍 전원 글자 불꽃: BAMBIZ! 글자 불꽃 형성(스파클러)', any(x['kind'] == 'bambiz' for x in sb['systems']) and any(x['kind'] == 'bambiz' and x['n'] >= 4000 for x in sb['systems']), [x for x in sb['systems'] if x['kind'] == 'bambiz'])
        await pg.click('#ap-ny-gtext'); await pg.wait_for_timeout(250)
        stp = await state(pg); bc = await pg.evaluate("() => (window.__WT._bcLog || []).slice(-2)")
        hasStop = any(x['ev'] == 'ny_global' and x['p'].get('k') == 'fw' and x['p'].get('on') is False for x in bc)
        chk('🌍 전원 글자 불꽃 중지 → broadcast{fw,on:false} · 즉시 종료 · 라벨 원복', (not stp['gfwOn']) and stp['finale'] is None and stp['aliveCount'] == 0 and hasStop and stp['adminBtnLabels']['gtext'] == '🌍 전원 글자 불꽃 발사', {'gfwOn': stp['gfwOn'], 'fin': stp['finale'], 'btn': stp['adminBtnLabels']['gtext'], 'bc': bc[-1]})

        # ---- visitor receive path (relayInject)
        r = await pg.evaluate("() => { window.__WT.relayInject('ny_global', { id: 'adm', k: 'cd', on: true, ms: 10000 }); return window.__WT.nyState(); }")
        chk('손님 수신 경로 · ny_global{cd,on} 받으면 countdown(global) 시작 · gcdOn', r['countdown'] and r['countdown']['mode'] == 'global' and r['gcdOn'], r['countdown'])
        r = await pg.evaluate("() => { window.__WT.relayInject('ny_global', { id: 'adm', k: 'cd', on: false }); return window.__WT.nyState(); }")
        chk('손님 수신 경로 · ny_global{cd,off} → 카운트다운·피날레 중지', r['countdown'] is None and r['finale'] is None and (not r['gcdOn']), {'cd': r['countdown'], 'fin': r['finale']})
        r = await pg.evaluate("() => { window.__WT.relayInject('ny_global', { id: 'adm', k: 'fw', on: true }); return window.__WT.nyState(); }")
        chk('손님 수신 경로 · ny_global{fw,on} → 글자 불꽃 피날레 즉시 시작 · gfwOn', r['finale'] and r['finale']['mode'] == 'global' and r['gfwOn'], r['finale'])
        r = await pg.evaluate("() => { window.__WT.relayInject('ny_global', { id: 'adm', k: 'fw', on: false }); return window.__WT.nyState(); }")
        chk('손님 수신 경로 · ny_global{fw,off} → 중지', r['finale'] is None and (not r['gfwOn']) and r['aliveCount'] == 0, {'fin': r['finale'], 'alive': r['aliveCount']})

        # ---- TV yearend toggle
        y0 = await pg.evaluate("() => ({ ye: window.__WT.tvYeState(), sync: window.__WT.tvSyncInfo() })")
        chk('전광판 · 기본 OFF — 원래 전체 채널 목록 그대로(기본+에딧 전체)', y0['ye']['on'] is False and y0['sync']['yeOn'] is False and y0['ye']['count'] == y0['sync']['base'] + y0['sync']['editCount'], {'count': y0['ye']['count'], 'base': y0['sync']['base'], 'edit': y0['sync']['editCount']})
        await pg.click('#ap-tvye-toggle'); await pg.wait_for_timeout(600)
        y1 = await pg.evaluate("() => ({ ye: window.__WT.tvYeState(), sync: window.__WT.tvSyncInfo(), bc: (window.__WT._bcLog || []).slice(-3) })")
        lst = y1['ye']['list']
        seq_ok = [x['src'] for x in lst] == TV_YE_SEQ
        post_ok = lst[0]['poster'] == 'assets/tv_yearend_opening_poster.jpg' and all(x['poster'] == f"edits/assets/posters/{x['src'].replace('.mp4','_poster.jpg')}" for x in lst[1:])
        chk('📺 연말결산 에딧만 보기 ON → 채널 목록 14편 = 오프닝 1번 + y01,y02,y03,y05~14 (y04 없음) · 순서 정확 · 포스터 경로',
            y1['ye']['on'] and y1['ye']['count'] == 14 and seq_ok and post_ok and all(x['cat'] == 'yearend' for x in lst) and all(x['dur'] > 0 for x in lst),
            {'srcs': [x['src'] for x in lst], 'posters': [x['poster'] for x in lst][:2]})
        chk('📺 ON — 라벨/설명 ON · broadcast admin_toggle{tvye,on,startAt} · cfg 저장(mock)',
            y1['ye']['btn'] == '📺 재생목록: 연말결산 에딧만 보기 ON' and '총 14편' in y1['ye']['sub'] and any(x['ev'] == 'admin_toggle' and x['p'].get('k') == 'tvye' and x['p'].get('on') is True and x['p'].get('startAt', 0) > 0 for x in y1['bc'])
            and any('tv_yearend_2026' in (b or '') for b in bodies),
            {'btn': y1['ye']['btn'], 'sub': y1['ye']['sub'], 'bc': y1['bc'][-1], 'bodies': [b[:120] for b in bodies[-2:]]})
        chk('📺 ON 직후 — 전광판 0번(오프닝 1번)부터 · 재생 소스가 오프닝 영상', y1['ye']['idx'] == 0 and y1['ye']['curSrc'] == 'bambiz_yearend_opening_v3.mp4' and y1['ye']['booted'] and y1['ye']['elCount'] >= 1, {k: y1['ye'][k] for k in ('idx', 'curSrc', 'booted', 'elCount', 'elSrc')})
        # clock positions
        pos = await pg.evaluate("""() => { const st = window.__WT.tvYeState().startAt; const P = window.__WT.tvYePosAt; const d = window.__WT.tvYeState().list.map(x => x.dur);
          let acc = 0; const out = [];
          out.push(P(st + 500)); out.push(P(st + d[0]*1000 + 1000)); out.push(P(st + (d[0]+d[1])*1000 + 500)); out.push(P(st + (d[0]+d[1]+d[2])*1000 + 30)); out.push(P(st + (d[0]+d[1]+d[2]+d[3]+d[4]+d[5]+d[6]+d[7]+d[8])*1000 + 1000)); out.push(P(st + d.reduce((a,b)=>a+b,0)*1000 + 50));
          return out; }""")
        chk('📺 전역 시계 위치 계산 — 오프닝→y01→y02→y03 … y10 다음엔 다시 오프닝(0) 순환', pos[0]['idx'] == 0 and pos[1]['idx'] == 1 and pos[2]['idx'] == 2 and pos[3]['idx'] == 3 and pos[4]['idx'] == 9 and pos[5]['idx'] == 0, pos)
        # sheet list
        await pg.evaluate("() => { try { window.__WT.openTvSheet(); } catch(e) {} }")
        await pg.wait_for_timeout(600)
        sh = await pg.evaluate("() => window.__WT.tvYeState()")
        chk('📺 채널 목록 시트: 14행 · 오프닝이 첫 행(CH 01) · 나머지 13편 연말결산 · 카테고리 탭 3개 숨김',
            len(sh['rows']) == 14 and sh['rows'][0] == '밤비즈 연말결산 상영회 · 오프닝' and all(sh['rows'][i].startswith('[연말결산]') for i in range(1, 14))
            and sh['rowNums'] == ['CH %02d' % (i + 1) for i in range(14)] and sh['tabHidden'] is True,
            {'rows': sh['rows'], 'nums': sh['rowNums'], 'tabHidden': sh['tabHidden']})
        # pick row 5 (tv_yearend_05) — local only, no DB
        posts1 = len(posts); bc1 = await pg.evaluate("() => (window.__WT._bcLog || []).length")
        await pg.evaluate("() => { const r = document.querySelector('#tk-list [data-tv-i=\"4\"]'); if (r) r.click(); }")
        await pg.wait_for_timeout(400)
        sel = await pg.evaluate("() => ({ ye: window.__WT.tvYeState(), bc: (window.__WT._bcLog || []).length })")
        chk('📺 시트에서 연말결산 편 고르면 그 편 재생(로컬) · YE 모드에선 DB tv_sync 쓰기·방송 없음',
            sel['ye']['idx'] == 4 and sel['ye']['curSrc'] == 'tv_yearend_05.mp4' and len(posts) == posts1 and sel['bc'] == bc1, {'idx': sel['ye']['idx'], 'src': sel['ye']['curSrc'], 'posts_delta': len(posts) - posts1})
        await pg.evaluate("() => { try { window.__WT.closeTvSheet(); } catch(e) {} }")
        # OFF → restore
        await pg.click('#ap-tvye-toggle'); await pg.wait_for_timeout(600)
        y2 = await pg.evaluate("() => ({ ye: window.__WT.tvYeState(), sync: window.__WT.tvSyncInfo(), bc: (window.__WT._bcLog || []).slice(-2) })")
        chk('📺 연말결산 에딧만 보기 OFF → 원래 전체 채널 목록 복귀(기본+에딧 전체) · 라벨 OFF · broadcast{tvye,off}',
            y2['ye']['on'] is False and y2['ye']['count'] == y2['sync']['base'] + y2['sync']['editCount'] and y2['ye']['btn'] == '📺 재생목록: 연말결산 에딧만 보기 OFF'
            and any(x['ev'] == 'admin_toggle' and x['p'].get('k') == 'tvye' and x['p'].get('on') is False for x in y2['bc']),
            {'count': y2['ye']['count'], 'btn': y2['ye']['btn'], 'bc': y2['bc'][-1]})
        # after OFF, sheet list restored (tabs visible, rows of a tab)
        await pg.evaluate("() => { try { window.__WT.openTvSheet(); } catch(e) {} }")
        await pg.wait_for_timeout(500)
        sh2 = await pg.evaluate("() => window.__WT.tvYeState()")
        n_edit = sum(1 for x in sh2['list'] if x['cat'] == 'edit')
        n_music = sum(1 for x in sh2['list'] if x['cat'] == 'music')
        chk('📺 OFF 후 채널 시트: 카테고리 탭 3개 모두 복귀(보임) · 시트를 열면 기본 🎤 팬콘 탭(에딧 편 수) · 연말결산 14편 목록 아님',
            sh2['tabHidden'] is False and sh2.get('tabsVisible') == 3 and len(sh2['rows']) == n_edit and len(sh2['rows']) != 14 and n_music > 0, {'rows': len(sh2['rows']), 'n_edit': n_edit, 'n_music': n_music, 'tabHidden': sh2['tabHidden'], 'tabsVisible': sh2.get('tabsVisible')})
        await pg.evaluate("() => { try { window.__WT.closeTvSheet(); } catch(e) {} }")
        # DB write audit: only config_writes (mocked) — no tv_sync & no other table writes
        only_cfg = all('winter_snow_creations' in b or True for b in bodies)  # bodies are POST post_data only
        chk('desk · DB 쓰기 감사 — 실서버 도달 0 (전부 mock) · tv_yearend_2026 config 만 · tv_sync_state 쓰기 0',
            all(('tv_yearend_2026' in (b or '')) for b in bodies) and not any('tv_sync_state' in (b or '') for b in bodies),
            {'posts': posts[-6:], 'nbodies': len(bodies)})
        chk('desk · 오류 0 (pageerror/console error/4xx·5xx)', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
        chk('desk · 프레임 루프 오류 없음', (await pg.evaluate("() => window.__wcLoopErr")) is None, await pg.evaluate("() => window.__wcLoopErr"))
    finally:
        await ctx.close(); await br.close(); await p.stop()

# ════════════════════════════════════════════════════════════════════════════
async def shot_admin_panel_page():
    p = await async_playwright().start(); br = await launch(p)
    try:
        ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='admin=1&', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
        try:
            await close_update_modal(pg); await hold_ny(pg)
            await pg.evaluate("() => document.getElementById('admin-fab').click()")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => { const r = document.getElementById('ap-tvye-row'); if (r) r.scrollIntoView({ block: 'end' }); }")
            await pg.wait_for_timeout(500)
            await shot(pg, SH + 'admin_panel_full.png')
            rect = await pg.evaluate("() => { const r = document.getElementById('admin-panel').getBoundingClientRect(); return {x:r.left, y:r.top, w:r.width, h:r.height}; }")
            im = Image.open(SH + 'admin_panel_full.png')
            pad = 6
            x0 = max(0, int(rect['x']) - pad); y0 = max(0, int(rect['y']) - pad)
            x1 = min(im.width, int(rect['x'] + rect['w']) + pad); y1 = min(im.height, int(rect['y'] + rect['h']) + pad)
            crop = im.crop((x0, y0, x1, y1))
            crop.save(DL + 'am80_admin_panel.png')
            return True, {'size': crop.size, 'mean': round(img_mean(DL + 'am80_admin_panel.png'), 1), 'errs': errs[:2], 'bad': bad[:2]}
        finally:
            await ctx.close()
    finally:
        await br.close(); await p.stop()

async def shot_tv_list_page():
    p = await async_playwright().start(); br = await launch(p)
    try:
        ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='admin=1&', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
        try:
            await close_update_modal(pg); await hold_ny(pg)
            await pg.evaluate("() => document.getElementById('admin-fab').click()")
            await pg.wait_for_timeout(400)
            await pg.click('#ap-tvye-toggle'); await pg.wait_for_timeout(700)
            await pg.evaluate("() => { try { window.__WT.openTvSheet(); } catch(e) {} }")
            await pg.wait_for_timeout(900)
            await shot(pg, SH + 'tv_yearend_full.png')
            rect = await pg.evaluate("() => { const r = document.getElementById('tk-panel').getBoundingClientRect(); return {x:r.left, y:r.top, w:r.width, h:r.height}; }")
            im = Image.open(SH + 'tv_yearend_full.png')
            pad = 4
            x0 = max(0, int(rect['x']) - pad); y0 = max(0, int(rect['y']) - pad)
            x1 = min(im.width, int(rect['x'] + rect['w']) + pad); y1 = min(im.height, int(rect['y'] + rect['h']) + pad)
            crop = im.crop((x0, y0, x1, y1))
            crop.save(DL + 'am80_tv_yearend_list.png')
            st = await pg.evaluate("() => ({ ye: window.__WT.tvYeState(), open: (() => { const m = document.getElementById('tiktok-modal'); return !!(m && getComputedStyle(m).display !== 'none'); })() })")
            return True, {'size': crop.size, 'mean': round(img_mean(DL + 'am80_tv_yearend_list.png'), 1), 'rows': len(st['ye']['rows']), 'open': st['open'], 'errs': errs[:2]}
        finally:
            await ctx.close()
    finally:
        await br.close(); await p.stop()

async def visitor_checks():
    """손님(비관리자) 화면: cfg tv_yearend_2026=on@startAt → 부팅 때 10편 목록 · broadcast 수신으로 즉시 ON/OFF · 원래 목록 복귀"""
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    start_at = FAKE_EVENING - 120000
    U.CFG.append({'nickname': 'tv_yearend_2026', 'species': f'on@{start_at}', 'created_at': '2026-12-31T12:00:00Z'})
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='guest_am80_01', query='', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
    try:
        await close_update_modal(pg); await hold_ny(pg)
        await pg.wait_for_timeout(600)
        y = await pg.evaluate("() => ({ ye: window.__WT.tvYeState(), sync: window.__WT.tvSyncInfo(), adm: window.__party.isAdmin() })")
        chk('손님 · cfg tv_yearend_2026=on → 부팅 직후 10편 연말결산 목록 · startAt 기준 시계 위치(오프닝 지나 y01 재생 중)',
            (not y['adm']) and y['ye']['on'] is True and y['ye']['count'] == 14 and [x['src'] for x in y['ye']['list']] == TV_YE_SEQ
            and y['ye']['idx'] == 1 and y['ye']['curSrc'] == 'tv_yearend_01.mp4' and y['ye']['pos'] and y['ye']['pos']['idx'] == 1 and 100 < y['ye']['pos']['off'] < 200,
            {'idx': y['ye']['idx'], 'curSrc': y['ye']['curSrc'], 'pos': y['ye']['pos'], 'count': y['ye']['count']})
        await pg.evaluate("() => window.__WT.relayInject('admin_toggle', { id: 'adm', k: 'tvye', on: false })")
        await pg.wait_for_timeout(400)
        y2 = await pg.evaluate("() => ({ ye: window.__WT.tvYeState(), sync: window.__WT.tvSyncInfo() })")
        chk('손님 · broadcast admin_toggle{tvye,off} 수신 즉시 원래 전체 목록 복귀', y2['ye']['on'] is False and y2['ye']['count'] == y2['sync']['base'] + y2['sync']['editCount'], {'count': y2['ye']['count'], 'base': y2['sync']['base'], 'edit': y2['sync']['editCount']})
        await pg.evaluate("() => window.__WT.relayInject('admin_toggle', { id: 'adm', k: 'tvye', on: true, startAt: window.__getNow() })")
        await pg.wait_for_timeout(400)
        y3 = await pg.evaluate("() => ({ ye: window.__WT.tvYeState() })")
        chk('손님 · broadcast admin_toggle{tvye,on,startAt} 수신 즉시 14편 재생목록 전환 · 오프닝 1번부터', y3['ye']['on'] and y3['ye']['count'] == 14 and y3['ye']['idx'] == 0 and y3['ye']['curSrc'] == 'bambiz_yearend_opening_v3.mp4', {'idx': y3['ye']['idx'], 'src': y3['ye']['curSrc']})
        chk('손님 · 오류 0 · tv_sync_state 쓰기 0 (일반 손님의 방문·체류 기록은 mock 으로만 · 실 DB 도달 0)', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0 and not any('tv_sync_state' in p for p in posts), {'posts': posts[:5], 'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2]})
    finally:
        try: U.CFG.pop()
        except Exception: pass
        await ctx.close(); await br.close(); await p.stop()

# ════════════════════════════════════════════════════════════════════════════
async def clean_shot(br, name, vp, mobile=False):
    c0, p0, e0, ce0, b0, po0, bo0 = await open_page(br, vp=vp, mobile=mobile, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
    try:
        await close_update_modal(p0)
        await p0.evaluate("() => { document.body.classList.add('ny-dusk'); const h=document.getElementById('hint'); if(h) h.classList.remove('show'); }")
        await p0.wait_for_timeout(1000)
        for k in range(3):
            await shot(p0, SH + name)
            if img_mean(SH + name) >= 30: break
            await p0.wait_for_timeout(900)
    finally:
        await c0.close()

async def shot_crisp_page(p, path):
    br = await launch(p)
    try:
        ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
        try:
            await close_update_modal(pg); await warm_ny_canvas(pg); await hold_ny(pg)
            await pg.evaluate("() => window.__WT.nyStartFull('test')")
            await pg.evaluate("() => { const h=document.getElementById('hint'); if(h) h.classList.remove('show'); const p=document.getElementById('admin-panel'); if(p) p.classList.remove('open','on'); }")
            s, _ = await step_until(pg, "s => s.systems.length===1 && s.systems[0].kind==='bambiz' && s.systems[0].t>=1.25", max_steps=140)
            ok = await shot_sky(pg, path)
            return ok and bool(s.get('systems')), {'systems': [x['kind'] for x in s.get('systems', [])], 'errs': errs[:2], 'bad': bad[:2], 'banner': s.get('banner')}
        finally:
            await ctx.close()
    finally:
        await br.close()

async def visual_desktop():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    W, H = 1280, 800
    try:
        await clean_shot(br, 'desk_clean_dusk.png', {'width':1280,'height':800})
        chk('기준샷 desk_clean_dusk.png (불꽃 없는 밤하늘 무드)', img_mean(SH + 'desk_clean_dusk.png') >= 30, {'mean': round(img_mean(SH + 'desk_clean_dusk.png'), 1)})
        ok, info = False, {}
        for attempt in range(3):
            ok, info = await shot_crisp_page(p, DL + 'am80_firework_crisp.png')
            if ok and os.path.exists(DL + 'am80_firework_crisp.png') and img_mean(DL + 'am80_firework_crisp.png') >= 45:
                break
            print('crisp shot 재시도', attempt, round(img_mean(DL + 'am80_firework_crisp.png'), 1), flush=True)
            await asyncio.sleep(1.5)
        chk('스크린샷 downloads/am80_firework_crisp.png 저장 (빈 캔버스 아님 · 배너 없음)', ok and os.path.exists(DL + 'am80_firework_crisp.png') and img_mean(DL + 'am80_firework_crisp.png') >= 45 and info.get('banner') is False, dict(info, mean=round(img_mean(DL + 'am80_firework_crisp.png'), 1)))

        ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
        await close_update_modal(pg); await warm_ny_canvas(pg); await hold_ny(pg)
        try:
            await pg.evaluate("() => window.__WT.nyStartFull('test')")
            await pg.evaluate("() => { const h=document.getElementById('hint'); if(h) h.classList.remove('show'); const p=document.getElementById('admin-panel'); if(p) p.classList.remove('open','on'); }")
            hud = await pg.evaluate(HUD_RECTS_JS)
            sb, _ = await step_until(pg, "s => s.systems.length===1 && s.systems[0].kind==='bambiz' && s.systems[0].t>=1.25", max_steps=140)
            mb = await ny_mat_state(pg)
            chk('시각 · BAMBIZ! 스파클러 소재 — spark:true · coreSize 0.15 · 헤일로 1.90(옅게) · 받침 1.15/0.14 · 핫코어 0.66(흰-골드 가산) · 불티 잔상 230개',
                bool(mb and mb['spark'] and abs(mb['coreSize'] - 0.15) < 1e-6 and mb['haloK'] == 1.9 and mb['shadowK'] == 1.15 and 0.60 <= mb['hotK'] <= 0.72 and mb['glit'] == 230 and mb['hot'] >= 0.4 and mb['halo'] <= 0.25 and mb['shadow'] <= 0.2), mb)
            pb = await projection_bounds(pg)
            bb = pb.get('bambiz', {})
            br_ = px_rect(bb, W, H) if bb else [0,0,0,0]
            bcy = (bb.get('minY', 0) + bb.get('maxY', 0)) / 2
            bhud_top = hud_top_for(hud, br_[0], br_[2], H) if bb else 0
            chk('시각 · BAMBIZ! am77 밤하늘 높이 유지 (중심 NDC y ≥ 0.60 · 윗끝이 상단 HUD 바로 아래 12px 여유 · 화면 안)',
                bool(bb) and bcy >= 0.60 and br_[1] >= bhud_top - 1 and br_[1] <= bhud_top + 22 and bb.get('minX', -9) > -0.95 and bb.get('maxX', 9) < 0.95,
                {'centerY': round(bcy, 3), 'topPx': round(br_[1], 1), 'bottomPx': round(br_[3], 1), 'hud_bottom_under': bhud_top, 'bounds': bb})
            hits = [hid for hid, hr in hud.items() if bb and rect_hit(br_, hr)]
            chk('시각 · BAMBIZ! 가 상단 HUD·채팅창과 겹치지 않음', len(hits) == 0, {'hits': hits})
            sf = sky_fraction(SH + 'desk_clean_dusk.png', br_) if bb else 0
            chk('시각 · BAMBIZ! 뒤 배경이 위쪽 짙은 밤하늘 (하늘 비율 ≥ 0.55)', sf >= 0.55, {'skyFraction': round(sf, 2), 'box': [round(v) for v in br_]})
            # letter spacing — canvas grid: blank columns between letters in the big line band
            gap = await pg.evaluate("""() => { const d = window.__party.nySampleDebug('bambiz'); const g = d.grid; const GH = g.length, GW = g[0].length;
              // big line band = rows where bottom-half ink exists
              let top = GH, bot = -1;
              for (let y = Math.floor(GH*0.5); y < GH; y++) { if (g[y].includes('#')) { if (y < top) top = y; bot = y; } }
              let runs = 0, cur = false; const blanks = [];
              for (let x = 0; x < GW; x++) { let any = false; for (let y = top; y <= bot; y++) if (g[y][x] === '#') { any = true; break; }
                if (!any) { if (!cur) { runs++; cur = true; } } else cur = false; }
              const ink = []; for (let x = 0; x < GW; x++) { let c = 0; for (let y = top; y <= bot; y++) if (g[y][x] === '#') c++; ink.push(c); }
              return { top, bot, runs, samples: d.samples, bbox: d.bbox }; }""")
            chk('시각 · 글자 자간 확대 — 큰 글자 줄에서 글자 사이 빈 세로줄 6개 이상(BAMBIZ! 7글자 사이)', gap['runs'] >= 6, gap)
            # HANEUM also forms
            sh, _ = await step_until(pg, "s => s.systems.length===1 && s.systems[0].kind==='haneum' && s.systems[0].t>=1.25", max_steps=140)
            ph = await projection_bounds(pg)
            hb = ph.get('haneum', {})
            hcy = (hb.get('minY', 0) + hb.get('maxY', 0)) / 2
            chk('시각 · HANEUM! 글자 불꽃도 같은 스파클러로 형성 · 상향 배치 · 화면 안', any(x['kind'] == 'haneum' for x in sh['systems']) and hcy >= 0.60 and hb.get('minX', -9) > -0.95 and hb.get('maxX', 9) < 0.95, {'centerY': round(hcy, 3), 'bounds': hb})
            chk('시각 · 실 DB 저장 0 · 오류 0', len(posts) == 0 and len(bodies) == 0 and len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:2], 'bad': bad[:2]})
        finally:
            await ctx.close()
    finally:
        await br.close(); await p.stop()

# ════════════════════════════════════════════════════════════════════════════
async def auto_checks():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_232800), timezone='Asia/Seoul')
    await close_update_modal(pg); await warm_ny_canvas(pg); await hold_ny(pg)
    try:
        s0 = await pg.evaluate("() => { window.__setNow(%d); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }" % (FAKE_232959 + 500))
        chk('자동 · 23:29:59.5 KST — 아직 23:30 자동 폭죽 없음 · sessionStorage 키 없음', s0['screenFwFired'] is False and s0['solo'] is None and s0['screenKey'] is None and s0['finale'] is None, {'fired': s0['screenFwFired'], 'solo': s0['solo'], 'key': s0['screenKey'], 'win': s0['screenWindow']})
        pop = await pg.evaluate("() => ({ auto: window.__party.popcornAutoOn(), on: !!window.__party.POP.on })")
        chk('자동 · 23:30 am78 팝콘 자동 ON 시간대 (popcornAutoOn true) — 충돌 없음', pop['auto'] is True, pop)
        s1 = await pg.evaluate("() => { window.__setNow(%d); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }" % (FAKE_233000 + 60))
        chk('자동 · 2026-12-31 23:30:00 KST 정각 → 축하 다발 폭죽 1회 자동 발사 시작 (sessionStorage 키 저장)',
            s1['screenFwFired'] is True and s1['screenKey'] == '1' and s1['solo'] is not None and s1['solo']['total'] >= 5, {'solo': s1['solo'], 'key': s1['screenKey'], 'win': s1['screenWindow']})
        sv, _ = await step_until(pg, "s => (s.fwAll.rockets + s.fwAll.shells + s.fwAll.sparks) > 0", max_steps=80)
        chk('자동 · 23:30 폭죽 실제 로켓·셸·스파크 생성 (FW 엔진 재사용)', (sv['fwAll']['rockets'] + sv['fwAll']['shells'] + sv['fwAll']['sparks']) > 0, {'fwAll': sv['fwAll'], 'solo': sv['solo']})
        se, _ = await step_until(pg, "s => s.solo === null", max_steps=260)
        chk('자동 · 23:30 다발 폭죽 스케줄러 자연 종료(약 9초 · finale 없이 동작)', se['solo'] is None and se['finale'] is None, {'solo': se['solo'], 'fin': se['finale']})
        # continue into 23:59:52 countdown
        s2 = await pg.evaluate("() => { window.__setNow(%d); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }" % FAKE_235952)
        chk('자동 · 이어서 23:59:52 KST 자동 카운트다운 정상 표시 (8 · auto 모드 · 23:30 폭죽과 충돌 없음)', s2['countdown'] and s2['countdown']['mode'] == 'auto' and s2['countdown']['n'] == 8 and s2['countVisible'], s2['countdown'])
        s2b = await pg.evaluate("() => { window.__setNow(%d); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }" % (kms(2026,12,31,23,59,59) + 100))
        chk('자동 · 23:59:59.1 KST 카운트다운 1 표시', s2b['countdown'] and s2b['countdown']['n'] == 1 and s2b['countdown']['num'] == '1', s2b['countdown'])
        s3 = await pg.evaluate("() => { window.__setNow(%d); window.__WT.nyStep(0.05,2); return window.__WT.nyState(); }" % (kms(2027,1,1,0,0,0) + 250))
        chk('자동 · 2027-01-01 00:00:00 KST → 자동 피날레 1회 시작 · 큰 배너는 뜨지 않음(display none)',
            s3['countdown'] is None and s3['finale'] and s3['finale']['mode'] == 'auto' and s3['started']['auto'] == 1 and s3['autoFiredKey'] and s3['sess'] == '1' and s3['banner'] is False and s3['bannerDisplay'] is False,
            {'finale': s3['finale'], 'banner': s3['banner'], 'disp': s3['bannerDisplay'], 'started': s3['started']})
        # the #ny-banner DOM must be hidden
        bd = await pg.evaluate("() => { const b = document.getElementById('ny-banner'); if (!b) return null; const cs = getComputedStyle(b); return { display: cs.display, vis: cs.visibility, on: b.classList.contains('on') }; }")
        chk('자동 · #ny-banner 요소는 DOM 에 남아 있되 display:none · on 클래스 없음 (카운트다운 #ny-count 만)', bd is not None and bd['display'] == 'none' and bd['on'] is False, bd)
        ss, _ = await step_until(pg, "s => s.systems.some(x=>x.kind==='heart' && x.t>=0.6) && s.systems.some(x=>x.kind==='cat')", max_steps=30)
        chk('자동 · 자동 피날레 첫 장면 하트·고양이 불꽃', any(x['kind'] == 'heart' for x in ss['systems']) and any(x['kind'] == 'cat' for x in ss['systems']), [x['kind'] for x in ss['systems']])
        sbf = await pg.evaluate("""() => { window.__setNow(window.__getNow()+4500); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }""")
        chk('자동 · 4.5초 뒤에도 배너 없음 (banner false)', sbf['banner'] is False and sbf['bannerDisplay'] is False, {'banner': sbf['banner']})
        sfin, _ = await step_until(pg, "s => s.finale===null && s.aliveCount===0 && s.fwNy.rockets+s.fwNy.shells+s.fwNy.sparks===0", max_steps=700)
        chk('자동 · 피날레 시퀀스 자연 종료·정리(약 24초 · systems 0 · fwNy 0)', sfin['finale'] is None and sfin['aliveCount'] == 0 and sum(sfin['fwNy'].values()) == 0, {'alive': sfin['aliveCount'], 'fwNy': sfin['fwNy']})
        # reload within 00:00:20 → no duplicate
        await pg.reload(wait_until='load', timeout=120000); await pg.wait_for_timeout(2200)
        try:
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        for _ in range(40):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(500)
        await close_update_modal(pg); await hold_ny(pg)
        await pg.evaluate("(t)=>window.__setNow(t)", FAKE_000020); await step(pg, 20)
        sr = await state(pg)
        chk('자동 · 00:00:20 새로고침 시 중복 자동 발사 없음 (sessionStorage 기억)', sr['autoFiredKey'] and sr['sess'] == '1' and sr['finale'] is None and sr['started']['auto'] == 0 and sr['screenFwFired'] and sr['screenKey'] == '1' and sr['solo'] is None, {'autoFired': sr['autoFiredKey'], 'fin': sr['finale'], 'screen': sr['screenFwFired'], 'solo': sr['solo']})
        chk('자동 QA · 실 DB 저장 0 · 오류 0', len(posts) == 0 and len(bodies) == 0 and len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'posts': posts[:3], 'errs': errs[:2], 'bad': bad[:2]})
    finally:
        await ctx.close(); await br.close(); await p.stop()

    # fresh context opened INSIDE the 23:30 catch window → fires once; reload → no dup
    p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':1280,'height':800}, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_233020), timezone='Asia/Seoul')
    await close_update_modal(pg); await hold_ny(pg)
    try:
        await step(pg, 2)
        c1 = await state(pg)
        chk('자동 · 23:30:20 첫 입장(세션 키 없음) → 23:30 창(90초) 안이라 자동 축하 폭죽 1회 발사', c1['screenFwFired'] and c1['solo'] is not None and c1['screenKey'] == '1', {'fired': c1['screenFwFired'], 'solo': c1['solo']})
        await pg.reload(wait_until='load', timeout=120000); await pg.wait_for_timeout(2200)
        try:
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        for _ in range(40):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(500)
        await close_update_modal(pg); await hold_ny(pg)
        await pg.evaluate("(t)=>window.__setNow(t)", FAKE_233020 + 8000); await step(pg, 2)
        c2 = await state(pg)
        chk('자동 · 23:30:28 새로고침 → 중복 발사 없음 (sessionStorage 키 기억)', c2['screenFwFired'] and c2['screenKey'] == '1' and c2['solo'] is None, {'fired': c2['screenFwFired'], 'solo': c2['solo'], 'key': c2['screenKey']})
        chk('자동 catch-up · 실 DB 저장 0 · 오류 0', len(posts) == 0 and len(bodies) == 0 and len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'posts': posts[:3], 'errs': errs[:2], 'bad': bad[:2]})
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
        chk('수동 · 2027-01-01 00:00 이후 🎊 새해 글자 불꽃 버튼 표시 · 자동 피날레 없음', s0['btnShow'] and s0['btnLabel'] == '🎊 새해 글자 불꽃' and s0['finale'] is None and s0['countdown'] is None, {'btn': s0['btnLabel'], 'show': s0['btnShow']})
        await pg.click('#ny-btn'); await pg.wait_for_timeout(220)
        await step(pg, 1)
        s1 = await state(pg)
        chk('수동 · 버튼 클릭 → 피날레 시작 · 배너 없음 · 18초 쿨다운', s1['finale'] and s1['finale']['mode'] == 'manual' and s1['banner'] is False and 16000 <= s1['cooldownLeft'] <= 18000 and s1['started']['manual'] == 1 and '초' in s1['btnLabel'], {'fin': s1['finale'], 'cd': s1['cooldownLeft'], 'btn': s1['btnLabel']})
        await pg.evaluate("() => document.getElementById('ny-btn').click()"); await pg.wait_for_timeout(120)
        s2 = await state(pg)
        chk('수동 · 쿨다운 중 재클릭 무시', s2['started']['manual'] == 1 and s2['cooldownLeft'] > 0, {'started': s2['started']})
        s3 = await pg.evaluate("""() => { window.__addNow(18100); window.__WT.nyStep(0.05,1); return window.__WT.nyState(); }""")
        chk('수동 · 18초 뒤 쿨다운 해제 · 라벨 복귀', s3['cooldownLeft'] == 0 and s3['btnLabel'] == '🎊 새해 글자 불꽃', {'cd': s3['cooldownLeft'], 'btn': s3['btnLabel']})
        await pg.click('#ny-btn'); await pg.wait_for_timeout(180); await step(pg, 1)
        s4 = await state(pg)
        chk('수동 · 쿨다운 후 재발사 성공', s4['started']['manual'] == 2 and s4['finale'] and s4['finale']['mode'] == 'manual', {'started': s4['started']})
        await pg.evaluate("() => window.__WT.nyStopFinale()")
        chk('수동 QA · 실 DB 저장 0 · 오류 0', len(posts) == 0 and len(bodies) == 0 and len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'posts': posts[:3], 'errs': errs[:2], 'bad': bad[:2]})
    finally:
        await ctx.close(); await br.close(); await p.stop()

# ════════════════════════════════════════════════════════════════════════════
async def mobile_checks():
    serve(PORT); p = await async_playwright().start(); br = await launch(p)
    W, H = 390, 844
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width':390,'height':844}, mobile=True, owner='omxdw1bhwqkcvsr26', query='', extra_init=init_for(FAKE_EVENING), timezone='Asia/Seoul')
    await close_update_modal(pg); await warm_ny_canvas(pg); await hold_ny(pg)
    try:
        await pg.evaluate("() => window.__WT.nyStartFull('test')")
        await pg.evaluate("() => { const h=document.getElementById('hint'); if(h) h.classList.remove('show'); }")
        await pg.wait_for_timeout(600)
        hud = await pg.evaluate(HUD_RECTS_JS)
        hud_top = max([r[3] for r in hud.values() if r[1] < H*0.15] or [0])
        sb, _ = await step_until(pg, "s => s.systems.length===1 && s.systems[0].kind==='bambiz' && s.systems[0].t>=1.25", max_steps=140)
        pb = await projection_bounds(pg)
        bb = pb.get('bambiz', {})
        mb = await ny_mat_state(pg)
        chk('모바일 390×844 · BAMBIZ! 스파클러(coreSize 0.135) 화면 안 · 상단 HUD 비가림 · 중심 NDC y ≥ 0.60',
            any(x['kind'] == 'bambiz' for x in sb['systems']) and mb and abs(mb['coreSize'] - 0.135) < 1e-6 and mb['spark'] and bb.get('minX', -9) > -0.98 and bb.get('maxX', 9) < 0.98 and bb.get('minY', -9) > -0.98 and bb.get('maxY', 9) < 0.98 and ((bb.get('minY', 0) + bb.get('maxY', 0)) / 2) >= 0.60,
            {'bounds': bb, 'mat': mb})
        bm = px_rect(bb, W, H)
        chk('모바일 · 글자 윗끝이 상단 HUD 바로 아래 · HUD 와 겹치지 않음 · 채팅창 위', bm[1] >= hud_top - 1 and bm[1] <= hud_top + 22 and len([hid for hid, hr in hud.items() if rect_hit(bm, hr)]) == 0, {'top': round(bm[1], 1), 'hud_top': hud_top, 'hits': [hid for hid, hr in hud.items() if rect_hit(bm, hr)]})
        chk('모바일 QA · 실 DB 저장 0 · 오류 0', len(posts) == 0 and len(bodies) == 0 and len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2]})
    finally:
        await ctx.close(); await br.close(); await p.stop()

async def main():
    if MODE in ('static','all'): static_checks()
    if MODE in ('desk','all'): await desk_checks()
    if MODE in ('visitor','all'): await visitor_checks()
    if MODE in ('visual','all'):
        await visual_desktop()
        ok, info = await shot_admin_panel_page()
        chk('스크린샷 downloads/am80_admin_panel.png 저장', ok and os.path.exists(DL + 'am80_admin_panel.png') and img_mean(DL + 'am80_admin_panel.png') > 8, info)
        ok2, info2 = await shot_tv_list_page()
        chk('스크린샷 downloads/am80_tv_yearend_list.png 저장', ok2 and os.path.exists(DL + 'am80_tv_yearend_list.png') and img_mean(DL + 'am80_tv_yearend_list.png') > 8, info2)
    if MODE in ('auto','all'): await auto_checks()
    if MODE in ('manual','all'): await manual_checks()
    if MODE in ('mobile','all'): await mobile_checks()
    fails = [r for r in RES if not r[1]]
    print('\n=== RESULT %s ===' % MODE, 'PASS', len(RES) - len(fails), 'FAIL', len(fails), flush=True)
    for n, ok, info in fails: print('FAILED:', n, '|', str(info)[:400])
    if fails: sys.exit(2)

asyncio.run(main())

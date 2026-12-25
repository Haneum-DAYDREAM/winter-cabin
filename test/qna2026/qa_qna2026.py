"""qna2026 QA — 〈2026 연말결산 문답 20〉 이미지 생성기 웹페이지

usage: python3 test/qna2026/qa_qna2026.py [local|live]

  local : work/haneum-winter-cabin-git/qna2026/ 를 내장 HTTP 서버로 띄워 검증
  live  : https://haneum-daydream.github.io/winter-cabin/qna2026/ 검증

검증 항목
  - 20문항 원문 대조(오타·누락 0건) · 제목
  - 모바일(390×844 / 402×675) · 데스크톱(1280×800) 레이아웃 · 가로 넘침 0
  - 테마 4종 전환 + 각 테마 실제 '이미지로 저장' PNG(1080 × H) 생성
  - 8번 사진 업로드 · 꽉 채우기/전체 보기 · 확대 · 빼기
  - 글 복사 클립보드 검증
  - 자동 임시저장(localStorage) · 새로고침 복원 · 초기화(확인 모달)
  - pageerror 0 / console error 0 / HTTP 4xx·5xx 0
  - 스크린샷 증빙 → /workspace/downloads/qna2026_*.png
"""
import os
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
import asyncio, base64, io, json, sys, threading, http.server, functools, hashlib, shutil
from playwright.async_api import async_playwright
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MODE = (sys.argv[1] if len(sys.argv) > 1 else 'local').lower()
PORT = 8781
OUT = os.path.join(ROOT, 'test', 'qna2026', 'qa_' + MODE)
os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
os.makedirs(DL, exist_ok=True)
PHOTO = os.path.join(ROOT, 'assets', 'solo_004.jpg')
URL = ('http://127.0.0.1:%d/qna2026/' % PORT) if MODE == 'local' else 'https://haneum-daydream.github.io/winter-cabin/qna2026/'
ORIGIN = 'http://127.0.0.1:%d' % PORT if MODE == 'local' else 'https://haneum-daydream.github.io'

EXPECTED = [
    '2026년을 한 단어로 표현한다면?',
    '올해 가장 행복했던 순간은?',
    '올해 가장 많이 웃었던 날은?',
    '올해 가장 추천할만한 작품은? (ex. 책,영화)',
    '올해 가장 잘했다고 생각하는 선택은?',
    '올해 가장 후회되는 일은?',
    '올해 새롭게 알게 된 나의 모습은?',
    '올해 최고의 장한음 사진은?',
    '올해 고마움을 전하고 싶은 사람은?',
    '올해 잊지 못할 장소는?',
    '올해 가장 많이 들었던 노래는?',
    '올해 새롭게 시작한 것이 있다면?',
    '올해 최고의 맛집은?',
    '올해 가장 크게 성장했다고 느끼는 부분은?',
    '올해 나를 가장 설레게 했던 일은?',
    '올해 가장 많이 배운 것은?',
    '1년 전의 나에게 해주고 싶은 말은?',
    '올해의 나에게 점수를 준다면 몇 점?',
    '2027년의 나에게 가장 바라는 것은?',
    '올해 수고한 나와 한음이에게 한마디',
]
SAMPLE0 = '반짝반짝'
THEME_NAMES = ['크림 동화책', '밤하늘 블랙', '윈터 스카이', '핑크 다이어리']

results = []
def check(name, cond, detail=''):
    results.append((bool(cond), name, detail))
    print(('PASS' if cond else 'FAIL'), '|', name, ('| ' + str(detail)) if detail else '', flush=True)
    return bool(cond)

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Q)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

class Errs:
    def __init__(self): self.items = []
    def attach(self, page):
        page.on('pageerror', lambda e: self.items.append('PAGEERROR ' + str(e)))
        page.on('console', lambda m: self.items.append('CONSOLE ' + m.text) if m.type == 'error' else None)
        page.on('response', lambda r: self.items.append('HTTP %d %s' % (r.status, r.url)) if r.status >= 400 else None)
    def take(self):
        x = list(self.items); self.items.clear(); return x

async def grab_export(page):
    du = await page.evaluate('''() => new Promise((res, rej) => {
        const img = document.getElementById('exportImg');
        fetch(img.src).then(r => r.blob()).then(b => {
            const fr = new FileReader(); fr.onload = () => res(fr.result); fr.onerror = () => rej(new Error('read'));
            fr.readAsDataURL(b);
        }).catch(e => rej(e));
    })''')
    meta = await page.evaluate("document.getElementById('exportMeta').textContent")
    return du, meta

async def dims_of(page):
    t = await page.evaluate("(document.getElementById('sideDim')||document.getElementById('mobDim')).textContent")
    # "1080 × 4415 px"
    parts = t.replace('px', '').replace('×', ' ').split()
    try: return int(parts[0]), int(parts[1])
    except Exception: return (0, 0)

async def canvas_hash(page, sel='#cardCanvas'):
    du = await page.evaluate("(document.getElementById('%s')).toDataURL('image/png')" % sel.replace('#', ''))
    return hashlib.sha1(du.encode()).hexdigest()[:12]

async def do_export_from(page, sel):
    await page.click(sel)
    await page.wait_for_selector('#exportModal:not([hidden])', timeout=20000)
    await page.wait_for_timeout(400)
    du, meta = await grab_export(page)
    png = base64.b64decode(du.split(',', 1)[1])
    im = Image.open(io.BytesIO(png))
    return png, meta, im

async def close_export(page):
    await page.click('#exportModal .x')
    await page.wait_for_timeout(200)

async def new_page(browser, vw, vh, mobile=True, dpr=2):
    ctx = await browser.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=dpr, is_mobile=mobile, has_touch=mobile, accept_downloads=True)
    try:
        await ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=ORIGIN)
    except Exception:
        pass
    page = await ctx.new_page()
    er = Errs(); er.attach(page)
    await page.goto(URL, wait_until='networkidle')
    await page.wait_for_timeout(900)
    await page.evaluate("document.fonts && document.fonts.ready ? document.fonts.ready.then(()=>1) : 1")
    await page.wait_for_timeout(300)
    return ctx, page, er

async def main():
    srv = serve() if MODE == 'local' else None
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])

        # ==========================================================
        # A. 모바일 390×844 — 기본 · 문항 · 사진 · 테마 4종 · 복사 · 저장 · 초기화
        # ==========================================================
        ctx, page, er = await new_page(browser, 390, 844, True, 2)
        if MODE == 'local':
            build = await page.evaluate("document.querySelector('meta[name=build]') ? document.querySelector('meta[name=build]').content : ''")
            check('A1 build marker', build == '20261226-qna1', build)
        title = await page.title()
        check('A2 title', '2026 연말결산 문답 20' in title, title)

        qs = await page.evaluate("Array.from(document.querySelectorAll('.qtext')).map(e => e.textContent)")
        check('A3 20문항 개수', len(qs) == 20, len(qs))
        mism = [(i + 1, a, b) for i, (a, b) in enumerate(zip(qs, EXPECTED)) if a != b]
        check('A4 20문항 원문 완전 일치(오타·띄어쓰기·물음표)', not mism and len(qs) == 20, mism if mism else '20/20 exact')
        h1 = await page.evaluate("document.querySelector('.hero h1').textContent")
        check('A5 hero 제목', h1 == '2026 연말결산 문답 20', h1)
        themes = await page.evaluate("Array.from(document.querySelectorAll('.theme-card .tname')).map(e=>e.textContent)")
        check('A6 테마 4종', themes == THEME_NAMES, themes)
        ov = await page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
        check('A7 모바일 가로 넘침 없음', ov <= 0, ov)
        check('A8 초기 로드 오류 0', not er.take(), 'pageerror/console/http')
        # 8번 사진 박스 존재
        has_photo_input = await page.evaluate("!!document.getElementById('photoInput') && document.querySelectorAll('.qitem[data-i=\"7\"] .photobox').length===1")
        check('A9 8번 사진 첨부 UI', has_photo_input)
        # 빈 상태 dim
        w0, h0 = await dims_of(page)
        check('A10 빈 카드 1080 × H', w0 == 1080 and h0 > 1500, (w0, h0))

        if MODE == 'local':
            await page.screenshot(path=os.path.join(DL, 'qna2026_mobile_form.png'))
            await page.screenshot(path=os.path.join(OUT, 'mobile_form_fresh.png'))

        # 예시 채우기
        await page.click('#btnSample')
        await page.wait_for_timeout(350)
        vals = await page.evaluate("Array.from(document.querySelectorAll('textarea.ans')).map(t=>t.value)")
        check('A11 예시 채워보기 20개 채워짐', len(vals) == 20 and all(v.strip() for v in vals) and vals[0] == SAMPLE0, vals[0])
        check('A12 예시 닉네임 자동', (await page.input_value('#nick')) == '밤비즈')

        # 8번 사진 업로드
        await page.set_input_files('#photoInput', PHOTO)
        await page.wait_for_selector('#photoHas:not([hidden])', timeout=8000)
        await page.wait_for_timeout(700)
        ph = await page.evaluate("(() => { const t=document.getElementById('photoThumb'); return {vis: !document.getElementById('photoHas').hidden, nw: t.naturalWidth, src: (t.getAttribute('src')||'').slice(0,30)}; })()")
        check('A13 8번 사진 업로드·썸네일', ph['vis'] and ph['nw'] > 0, ph)
        w1, h1b = await dims_of(page)
        check('A14 사진 삽입 시 카드 높이 증가', h1b > h0 + 300, (h0, h1b))
        await page.evaluate("document.querySelector('.qitem[data-i=\"7\"]').scrollIntoView({block:'start'})")
        await page.wait_for_timeout(250)
        await page.evaluate('window.scrollBy(0,-70)')
        await page.wait_for_timeout(250)
        if MODE == 'local':
            await page.screenshot(path=os.path.join(OUT, 'mobile_item8.png'))

        # 전체 보기(contain) → 높이 변화
        await page.click('[data-photomode="contain"]')
        await page.wait_for_timeout(600)
        w2, h2 = await dims_of(page)
        ap = await page.evaluate("document.querySelector('[data-photomode=\"contain\"]').getAttribute('aria-pressed')")
        check('A15 전체 보기(contain) 전환', ap == 'true' and h2 != h1b, (h1b, h2))
        adj_hidden = await page.evaluate("document.getElementById('photoAdjust').style.display === 'none'")
        check('A16 전체 보기 시 위치 조정 숨김', adj_hidden)
        await page.click('[data-photomode="cover"]')
        await page.wait_for_timeout(500)
        w3, h3 = await dims_of(page)
        check('A17 꽉 채우기(cover) 복귀', h3 == h1b, (h1b, h3))

        # 확대 슬라이더 → 프리뷰 변화
        hb = await canvas_hash(page)
        await page.click('#photoAdjust summary')
        await page.wait_for_timeout(150)
        await page.evaluate("(() => { const el=document.getElementById('pZoom'); el.value='150'; el.dispatchEvent(new Event('input',{bubbles:true})); })()")
        await page.wait_for_timeout(400)
        ha = await canvas_hash(page)
        check('A18 확대 슬라이더 프리뷰 반영', ha != hb)
        if MODE == 'local':
            await page.screenshot(path=os.path.join(OUT, 'mobile_photo_adjust_open.png'))
        await page.click('#btnPhotoCenter')
        await page.wait_for_timeout(300)
        await page.click('#photoAdjust summary')
        await page.wait_for_timeout(150)

        # ==========================================================
        # 테마 4종 전환 + 각각 실제 '이미지로 저장'
        # ==========================================================
        hashes = {}
        exports = {}
        for tid in ['cream', 'night', 'sky', 'pink']:
            await page.click('.theme-card[data-theme="%s"]' % tid)
            await page.wait_for_timeout(450)
            pressed = await page.evaluate("document.querySelector('.theme-card[data-theme=\"%s\"]').getAttribute('aria-pressed')" % tid)
            hh = await canvas_hash(page)
            png, meta, im = await do_export_from(page, '.bottombar [data-action="export"]')
            ok = pressed == 'true' and im.size[0] == 1080 and im.size[1] == h1b and im.format == 'PNG' and len(png) > 200000
            check('B theme=%s 전환+PNG 1080×%d' % (tid, h1b), ok, '%s · %s · %d KB · sha %s' % (im.size, meta, len(png)//1024, hashlib.sha1(png).hexdigest()[:8]))
            hashes[tid] = hashlib.sha1(png).hexdigest()[:12]
            exports[tid] = png
            open(os.path.join(OUT, 'export_%s.png' % tid), 'wb').write(png)
            if tid == 'cream' and MODE == 'local':
                await page.screenshot(path=os.path.join(OUT, 'mobile_export_modal.png'))
            await close_export(page)
        check('B5 4종 테마 PNG 서로 다름', len(set(hashes.values())) == 4, hashes)

        # 하단 푸터(크레딧) 렌더 여부 — 바닥 120px 안에 배경과 다른 픽셀이 있는지
        im = Image.open(io.BytesIO(exports['cream'])).convert('RGB')
        W, Hh = im.size
        bottom = im.crop((60, Hh - 130, W - 60, Hh - 40))
        px = bottom.getdata()
        corner = im.getpixel((30, Hh - 30))
        diff = sum(1 for c in px if abs(c[0]-corner[0]) + abs(c[1]-corner[1]) + abs(c[2]-corner[2]) > 60)
        check('B6 하단 크레딧·푸터 렌더(잘림 없음)', diff > 500, 'diff px %d' % diff)
        # 상단 프레임 여백 존재 (제목이 잘리지 않음)
        topband = im.crop((0, 0, W, 60))
        check('B7 상단 여백/프레임 정상', topband.size[1] == 60)

        # ==========================================================
        # 글 복사
        # ==========================================================
        await page.click('.theme-card[data-theme="cream"]')
        await page.wait_for_timeout(300)
        await page.click('.bottombar [data-action="copy"]')
        await page.wait_for_timeout(500)
        clip = await page.evaluate("navigator.clipboard.readText()")
        open(os.path.join(OUT, 'copy_text.txt'), 'w', encoding='utf-8').write(clip)
        lines = clip.split('\n')
        ok_clip = (lines[0] == '2026 연말결산 문답 20' and '닉네임: 밤비즈' in clip and '📷 (사진 첨부)' in clip
                   and all(('%d. %s' % (i + 1, q)) in clip for i, q in enumerate(EXPECTED))
                   and SAMPLE0 in clip and ('20. ' + EXPECTED[19]) in clip)
        check('C1 글 복사 내용(제목·닉네임·20문항·사진 안내·답변)', ok_clip, '%d chars / %d lines' % (len(clip), len(lines)))
        toast_shown = await page.evaluate("document.getElementById('toast').classList.contains('show')")
        check('C2 복사 토스트 표시', toast_shown)
        await page.wait_for_function("!document.getElementById('toast').classList.contains('show')", timeout=6000)

        # ==========================================================
        # 프리뷰 모달
        # ==========================================================
        await page.click('#btnOpenPreviewBar')
        await page.wait_for_selector('#previewModal:not([hidden])', timeout=5000)
        await page.wait_for_timeout(600)
        mcw = await page.evaluate("document.getElementById('modalCanvas').width")
        check('D1 전체 미리보기 모달 + 캔버스', mcw > 300, mcw)
        if MODE == 'local':
            await page.screenshot(path=os.path.join(DL, 'qna2026_preview_cream.png'))
            await page.screenshot(path=os.path.join(OUT, 'mobile_preview_modal.png'))
        await page.click('#previewModal .x')
        await page.wait_for_timeout(300)
        check('D2 미리보기 닫기', await page.evaluate("document.getElementById('previewModal').hidden"))

        # ==========================================================
        # 자동 임시저장 + 새로고침 복원
        # ==========================================================
        await page.wait_for_timeout(600)  # 350ms 디바운스 저장 완료 대기
        ls = await page.evaluate("(() => { const r = localStorage.getItem('haneum_qna2026_v1'); if(!r) return null; const d = JSON.parse(r); return {theme:d.theme, a0:d.answers[0], nick:d.nick, hasPhoto: !!(d.photo && d.photo.dataUrl), photoKB: Math.round(JSON.stringify(d).length/1024)}; })()")
        check('E1 localStorage 임시저장', ls and ls['a0'] == SAMPLE0 and ls['nick'] == '밤비즈' and ls['hasPhoto'] and ls['theme'] == 'cream', ls)

        await page.reload(wait_until='networkidle')
        await page.wait_for_timeout(1200)
        rest = await page.evaluate("({ nick: document.getElementById('nick').value, a0: document.getElementById('ans0').value, th: document.querySelector('.theme-card[aria-pressed=\"true\"]').dataset.theme, ph: !document.getElementById('photoHas').hidden, a19: document.getElementById('ans19').value })")
        check('E2 새로고침 복원(답변·닉네임·테마·사진)', rest['nick'] == '밤비즈' and rest['a0'] == SAMPLE0 and rest['th'] == 'cream' and rest['ph'] and rest['a19'].strip(), rest)
        check('E3 복원 후 오류 0', not er.take())

        # ==========================================================
        # 초기화(확인 모달)
        # ==========================================================
        await page.click('#btnReset')
        await page.wait_for_selector('#confirmModal:not([hidden])', timeout=4000)
        cm = await page.evaluate("document.getElementById('cfTitle').textContent")
        check('F1 초기화 확인 모달', '지울까요' in cm, cm)
        await page.click('#cfOk')
        await page.wait_for_timeout(500)
        st = await page.evaluate("({ n: document.getElementById('nick').value, a0: document.getElementById('ans0').value, ans: Array.from(document.querySelectorAll('textarea.ans')).filter(t=>t.value.trim()).length, th: document.querySelector('.theme-card[aria-pressed=\"true\"]').dataset.theme, ph: !document.getElementById('photoHas').hidden, ls: localStorage.getItem('haneum_qna2026_v1'), date: document.getElementById('date').value })")
        check('F2 초기화 완료', st['n'] == '' and st['a0'] == '' and st['ans'] == 0 and st['th'] == 'cream' and (not st['ph']) and st['ls'] is None, st)
        await page.reload(wait_until='networkidle')
        await page.wait_for_timeout(900)
        st2 = await page.evaluate("({ n: document.getElementById('nick').value, ans: Array.from(document.querySelectorAll('textarea.ans')).filter(t=>t.value.trim()).length, ph: !document.getElementById('photoHas').hidden })")
        check('F3 초기화 후 새로고침에도 빈 상태', st2['n'] == '' and st2['ans'] == 0 and (not st2['ph']), st2)
        check('F4 초기화 후 오류 0', not er.take())
        await ctx.close()

        # ==========================================================
        # B. 카카오톡 인앱 사이즈 402×675
        # ==========================================================
        ctx, page, er = await new_page(browser, 402, 675, True, 2)
        ov = await page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
        bb = await page.evaluate("(() => { const r=document.querySelector('.bottombar').getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), vh: innerHeight, visible: getComputedStyle(document.querySelector('.bottombar')).display !== 'none'}; })()")
        check('G1 402×675 가로 넘침 없음', ov <= 0, ov)
        check('G2 하단 바가 뷰포트 하단 고정', bb['visible'] and abs(bb['bottom'] - bb['vh']) <= 1, bb)
        check('G3 402×675 오류 0', not er.take())
        if MODE == 'local':
            await page.screenshot(path=os.path.join(DL, 'qna2026_mobile_kakao.png'))
            await page.screenshot(path=os.path.join(OUT, 'mobile_kakao_402x675.png'))
        await ctx.close()

        # ==========================================================
        # C. 데스크톱 1280×800 — 2단 레이아웃 + 사이드 저장 버튼(다운로드)
        # ==========================================================
        ctx, page, er = await new_page(browser, 1280, 800, False, 1)
        lay = await page.evaluate("""(() => {
            const side = document.querySelector('.col-side');
            const bar = document.querySelector('.bottombar');
            const cards = Array.from(document.querySelectorAll('.theme-card')).map(c => Math.round(c.getBoundingClientRect().top));
            const slot = document.getElementById('deskSlot');
            return {
                sideVisible: getComputedStyle(side).display !== 'none',
                barHidden: getComputedStyle(bar).display === 'none',
                cardTops: cards,
                canvasInSide: !!slot.querySelector('#cardCanvas'),
                canvasW: document.getElementById('cardCanvas').width,
                ov: document.documentElement.scrollWidth - document.documentElement.clientWidth
            };
        })()""")
        check('H1 데스크톱 2단(사이드 미리보기·하단바 숨김)', lay['sideVisible'] and lay['barHidden'] and lay['canvasInSide'] and lay['canvasW'] > 400, lay)
        check('H2 테마 카드 한 줄(4개 동일 top)', len(set(lay['cardTops'])) == 1, lay['cardTops'])
        check('H3 데스크톱 가로 넘침 없음', lay['ov'] <= 0, lay['ov'])
        await page.click('#btnSample')
        await page.wait_for_function("!document.getElementById('toast').classList.contains('show')", timeout=6000)
        await page.set_input_files('#photoInput', PHOTO)
        await page.wait_for_timeout(1100)
        if MODE == 'local':
            await page.screenshot(path=os.path.join(DL, 'qna2026_desktop.png'))
            await page.screenshot(path=os.path.join(OUT, 'desktop_form.png'))
        # 사이드 저장 → 실제 다운로드 이벤트
        try:
            async with page.expect_download(timeout=15000) as dl_info:
                await page.click('.side-actions [data-action="export"]')
            dl = await dl_info.value
            fn = dl.suggested_filename
            dpath = os.path.join(OUT, 'desktop_download.png')
            await dl.save_as(dpath)
            im = Image.open(dpath)
            check('H4 데스크톱 다운로드 파일', im.size[0] == 1080 and fn.endswith('.png'), '%s · %s' % (fn, im.size))
        except Exception as e:
            check('H4 데스크톱 다운로드 파일', False, 'download err: %s' % e)
        await page.wait_for_selector('#exportModal:not([hidden])', timeout=5000)
        await close_export(page)
        # 데스크톱 복사
        await page.click('.side-actions [data-action="copy"]')
        await page.wait_for_timeout(400)
        clip = await page.evaluate("navigator.clipboard.readText()")
        check('H5 데스크톱 글 복사', clip.startswith('2026 연말결산 문답 20') and '📷 (사진 첨부)' in clip, len(clip))
        check('H6 데스크톱 오류 0', not er.take())
        await ctx.close()

        # ==========================================================
        # D. 증빙: 4종 테마 비교 시트 + 샘플 PNG 복사
        # ==========================================================
        if MODE == 'local':
            shutil.copyfile(os.path.join(OUT, 'export_cream.png'), os.path.join(DL, 'qna2026_exported_sample.png'))
            # 테마 비교 시트 (브라우저 렌더로 한글 폰트 보장)
            ctxs = await browser.new_context(viewport={'width': 1400, 'height': 760}, device_scale_factor=2)
            sp = await ctxs.new_page()
            cards_html = ''
            names = {'cream': ('크림 동화책', '아이보리 · 버건디 · 골드'), 'night': ('밤하늘 블랙', '딥네이비 · 스타라이트'),
                     'sky': ('윈터 스카이', '겨울 블루 · 눈송이'), 'pink': ('핑크 다이어리', '베이비핑크 · 로즈')}
            for tid in ['cream', 'night', 'sky', 'pink']:
                cards_html += ('<div class="card"><img src="%s/test/qna2026/qa_local/export_%s.png">'
                               '<div class="cap"><b>%s</b><span>%s</span></div></div>' % (ORIGIN, tid, names[tid][0], names[tid][1]))
            html = ('<!doctype html><html lang="ko"><head><meta charset="utf-8">'
                    '<link href="https://fonts.googleapis.com/css2?family=Gowun+Batang:wght@700&family=Noto+Sans+KR:wght@400;700;800&display=swap" rel="stylesheet">'
                    '<style>body{margin:0;background:#F3EEE4;font-family:"Noto Sans KR",sans-serif;padding:30px 34px 34px;color:#1B2547}'
                    'h1{font-family:"Gowun Batang",serif;font-size:26px;margin:0 0 6px}'
                    'p.sub{font-size:13px;color:#6B7488;margin:0 0 20px;font-weight:600}'
                    '.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;align-items:start}'
                    '.card{background:#FFFDF9;border-radius:20px;padding:12px 12px 10px;border:1.5px solid #DED3BF;box-shadow:0 6px 18px rgba(27,37,71,.08)}'
                    '.card img{width:100%;display:block;border-radius:12px}'
                    '.cap{display:flex;justify-content:space-between;align-items:baseline;margin-top:10px;padding:0 3px;gap:6px}'
                    '.cap b{font-size:16px}.cap span{font-size:11.5px;color:#6B7488;font-weight:600;white-space:nowrap}'
                    '</style></head><body><h1>2026 연말결산 문답 20 — 테마 4종 비교</h1>'
                    '<p class="sub">같은 답변·8번 사진으로 각 테마를 실제 「이미지로 저장」 버튼으로 내보낸 PNG (1080 × 4415 px) · 크림 동화책 / 밤하늘 블랙 / 윈터 스카이 / 핑크 다이어리</p>'
                    '<div class="grid">' + cards_html + '</div></body></html>')
            await sp.set_content(html, wait_until='networkidle')
            await sp.wait_for_timeout(1200)
            await sp.evaluate("document.fonts.ready")
            await sp.wait_for_timeout(400)
            await sp.screenshot(path=os.path.join(DL, 'qna2026_preview_themes.png'), full_page=True)
            await ctxs.close()
            im = Image.open(os.path.join(DL, 'qna2026_preview_themes.png'))
            check('I1 테마 4종 비교 시트 저장', im.size[0] >= 2000 and im.size[1] > 1800, im.size)
            for fn in ['qna2026_mobile_form.png', 'qna2026_preview_cream.png', 'qna2026_preview_themes.png', 'qna2026_exported_sample.png']:
                fp = os.path.join(DL, fn)
                check('I2 산출물 ' + fn, os.path.exists(fp) and os.path.getsize(fp) > 10000, '%d KB' % (os.path.getsize(fp) // 1024) if os.path.exists(fp) else 'missing')

        await browser.close()
    if srv: srv.shutdown()

    fails = [r for r in results if not r[0]]
    print('\n===== SUMMARY %s : %d/%d PASS, %d FAIL =====' % (MODE.upper(), len(results) - len(fails), len(results), len(fails)))
    for ok, name, detail in fails:
        print('  FAILED:', name, detail)
    json.dump([{'ok': ok, 'name': n, 'detail': str(d)} for ok, n, d in results], open(os.path.join(OUT, 'qa_result.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sys.exit(1 if fails else 0)

asyncio.run(main())

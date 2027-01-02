"""node 미설치 환경 대체 구문 검사: 브라우저(Chromium) ES 모듈 파서로 main.js·world.js 파싱 (실행 아님)
 - import 지정자만 절대 URL 로 치환 → 모듈로 import → SyntaxError 여부만 판별 (실제 코드 실행은 최소)
"""
import sys, asyncio, threading, http.server, functools, time
ROOT = '/workspace/work/haneum-winter-cabin-git'
PORT = 8598
import os
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer.allow_reuse_address = True
h = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT))
threading.Thread(target=h.serve_forever, daemon=True).start(); time.sleep(0.4)

JS = """async ([file, kind]) => {
  const txt = await (await fetch('/' + file + '?t=' + Date.now())).text();
  let code = txt.replace(/(from\\s*['"])(\\.\\/[^'"]+)(['"])/g, (m, a, b, c) => a + 'http://127.0.0.1:PORT/' + b.slice(2) + c);
  const res = { file, bytes: txt.length };
  try {
    if (kind === 'fn') {
      // main.js: import 문을 제거하고 함수 본문으로 컴파일 (구문만 검사)
      code = code.replace(/^import\\s+[\\s\\S]*?from\\s+['"][^'"]+['"];?\\s*$/gm, '');
      new Function(code);
      res.result = 'COMPILE_OK(function)';
    } else {
      const url = URL.createObjectURL(new Blob([code], { type: 'text/javascript' }));
      try { await import(url); res.result = 'RAN'; }
      catch (e) { res.result = e.name + ': ' + String(e.message).slice(0, 200); }
    }
  } catch (e) { res.result = 'SYNTAX_ERROR ' + e.name + ': ' + String(e.message).slice(0, 300) + ' @line ' + (e.lineNumber || ''); }
  return res;
}""".replace('PORT', str(PORT))

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(args=ARGS)
        pg = await (await br.new_context()).new_page()
        await pg.goto(f'http://127.0.0.1:{PORT}/test/am97/blank.html', wait_until='load')
        ok = True
        for f, k in [('world.js', 'mod'), ('characters.js', 'mod'), ('main.js', 'mod')]:
            r = await pg.evaluate(JS, [f, k])
            good = ('SYNTAX_ERROR' not in r['result']) and ('SyntaxError' not in r['result'])
            print(('PASS ' if good else 'FAIL ') + f + ' → ' + r['result'], flush=True)
            ok = ok and good
        await br.close()
    return 0 if ok else 1
sys.exit(asyncio.run(main()))

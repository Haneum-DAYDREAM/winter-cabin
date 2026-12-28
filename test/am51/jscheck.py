import sys, asyncio, re
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am51')
from am51_util import *

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--no-sandbox'])
        pg = await b.new_page()
        await pg.goto('about:blank')
        for f in sys.argv[1:] or ['world.js', 'main.js', 'characters.js']:
            src = open('/workspace/work/haneum-winter-cabin-git/' + f, encoding='utf-8').read()
            js = re.sub(r'^\s*import[\s\S]*?from\s+[\'"][^\'"\n]+[\'"];?', lambda m: '\n' * m.group(0).count('\n'), src, flags=re.M)
            js = re.sub(r'^\s*import\s+[\'"][^\'"\n]+[\'"];?', lambda m: '\n' * m.group(0).count('\n'), js, flags=re.M)
            js = re.sub(r'^(\s*)export\s+(default\s+)?', r'\1', js, flags=re.M)
            js = re.sub(r'^(\s*)export\s*\{[^}]*\};?', r'\1', js, flags=re.M)
            wrapped = '(async () => {' + js + '\n})'
            res = await pg.evaluate("(code) => { try { new Function(code); return 'ok'; } catch (e) { return (e && e.message) || String(e); } }", wrapped)
            print(f, '=>', res[:300], flush=True)
        await b.close()

asyncio.run(main())

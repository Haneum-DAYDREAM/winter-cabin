"""am79 — @neummm_ 261231 한음이 사진 24장을 액자용 JPEG 로 변환 (긴 변 1200px · 기존 ig_261229_* 규격과 동일)
소스: downloads/neummm_261231_haneum_only/*.jpg → assets/fancon_frames/neummm_261231_01~24.jpg
"""
import os
from PIL import Image

SRC = '/workspace/downloads/neummm_261231_haneum_only/'
DST = '/workspace/work/haneum-winter-cabin-git/assets/fancon_frames/'
NAMES = ['01_01', '01_02', '01_05', '01_06', '01_07', '01_08', '01_09', '01_12', '01_13', '01_14', '01_15', '01_16', '01_17',
         '02_01', '02_02', '02_03', '02_04', '02_05', '02_06', '02_09', '02_10', '02_11', '02_13', '02_14']
LONG = 1200


def main():
    tot = 0
    for i, nm in enumerate(NAMES, 1):
        im = Image.open(SRC + nm + '.jpg').convert('RGB')
        w, h = im.size
        k = LONG / max(w, h)
        if k < 1:
            nw, nh = (round(w * k), round(h * k)) if w >= h else (round(w * k), round(h * k))
            # 긴 변이 정확히 1200 이 되도록
            if w >= h:
                nh = round(LONG * h / w); nw = LONG
            else:
                nw = round(LONG * w / h); nh = LONG
            im = im.resize((nw, nh), Image.LANCZOS)
        out = DST + 'neummm_261231_%02d.jpg' % i
        im.save(out, 'JPEG', quality=86, optimize=True, progressive=True)
        sz = os.path.getsize(out)
        tot += sz
        print('%s ← %s  %dx%d  %dKB' % (os.path.basename(out), nm, im.size[0], im.size[1], sz // 1024))
    print('TOTAL %.2f MB' % (tot / 1048576))


if __name__ == '__main__':
    main()

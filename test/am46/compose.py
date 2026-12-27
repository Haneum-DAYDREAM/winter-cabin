from PIL import Image, ImageDraw, ImageFont
T = '/workspace/work/haneum-winter-cabin-git/test/am46/'
O = '/workspace/downloads/'
F = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
def font(sz): return ImageFont.truetype(F, sz)
def fit(im, w, h):
    im = im.convert('RGB'); r = min(w/im.width, h/im.height)
    return im.resize((int(im.width*r), int(im.height*r)), Image.LANCZOS)
def panel(canvas, im, x, y, w, h, label=None, bg=(18,18,22)):
    canvas.paste(bg, (x, y, x+w, y+h))
    f = fit(im, w, h)
    canvas.paste(f, (x+(w-f.width)//2, y+(h-f.height)//2))
    if label:
        d = ImageDraw.Draw(canvas)
        ft = font(30)
        tw = d.textlength(label, font=ft)
        tw = min(tw, w - 60)
        d.rectangle((x+10, y+10, x+10+tw+32, y+62), fill=(0,0,0))
        d.text((x+26, y+17), label, font=ft, fill=(255,240,200))

# 1 monitors
c = Image.new('RGB', (1920, 1800), (18,18,22))
panel(c, Image.open(T+'a2_wide.png'), 0, 0, 1920, 1200, 'ESN 사무실 직원 책상 2세트 — 벽에서 뜨게 이동 · 모니터 2대 5fps 픽셀 게임')
panel(c, Image.open(T+'a2_pac.png'), 0, 1200, 960, 600, '모니터① 팩맨풍 — 노란 팩맨 + 고스트 4마리 + 점')
panel(c, Image.open(T+'a_tet.png'), 960, 1200, 960, 600, '모니터② 테트리스풍 — 블록 쌓기·줄 삭제')
c.save(O+'am46_office_monitors.png', optimize=True)

# 2 office vs shelter
bo = Image.open(T+'b_office2.png'); bo = bo.crop((0, 0, int(bo.width*0.87), bo.height))
c = Image.new('RGB', (1920, 660), (18,18,22))
panel(c, bo, 0, 0, 960, 600, 'ESN 사무실 — 밝기 상향 (ambAttic 460 · officeLight 300 · east 335)')
panel(c, Image.open(T+'b_shelter.png'), 960, 0, 960, 600, '다락방 쉼터 — 주황 밤 무드 그대로 (shelterLight 14 · warm 20)')
c.save(O+'am46_office_vs_shelter.png', optimize=True)

# 3 icecream
c = Image.new('RGB', (1920, 1210), (18,18,22))
panel(c, Image.open(T+'c_sticker.png'), 0, 0, 960, 600, '아이스크림 통 스티커 — "아이스크림" 전체 표시(잘림 수정)')
panel(c, Image.open(T+'ice_eat2.png'), 960, 0, 960, 600, '아이스크림 훔쳐먹기 — 손에 큰 3D 콘 + 냠냠 모션')
panel(c, Image.open(T+'ice_dom2.png'), 480, 605, 960, 600, '아이스크림 훔쳐먹기 버튼 · "몰래 냠냠!" · 윤 이사 "어! 거기 제 건데!"')
c.save(O+'am46_icecream_fixed_and_cone.png', optimize=True)

# 4 frame 15x
c = Image.new('RGB', (1920, 660), (18,18,22))
panel(c, Image.open(T+'d_frame_like.png'), 0, 0, 960, 600, '가로형 영상 액자 1.5배 확대 — 창·오른쪽 액자와 겹침 없음')
panel(c, Image.open(T+'d_frame_wide.png'), 960, 0, 960, 600, '북쪽 벽 간격 (창 -20.6 | 확대 액자 -15.25 | 다음 액자 -9.5)')
c.save(O+'am46_video_frame_15x.png', optimize=True)

# 5 snowball
c = Image.new('RGB', (1920, 660), (18,18,22))
panel(c, Image.open(T+'e_shelter.png'), 0, 0, 960, 600, '다락방 쉼터(z<=0) — 눈덩이 버튼 숨김 · 던지기 차단')
panel(c, Image.open(T+'e_office.png'), 960, 0, 960, 600, 'ESN 사무실(z>0) — 눈덩이 버튼 표시 · 던지기 가능')
c.save(O+'am46_snowball_shelter_vs_office.png', optimize=True)

# 6 note removed
c = Image.new('RGB', (1280, 900), (18,18,22))
panel(c, Image.open(T+'f_note2.png'), 0, 0, 1280, 800, '다락방 노트 제거 — (-21.9, -22.9) 바닥 (소품·버튼·모달·저장 코드 삭제)')
c.save(O+'am46_note_removed.png', optimize=True)

# extras
Image.open(T+'kara_front.png').save(O+'am46_karaoke_sing_mic.png')
Image.open(T+'g_kara_ui.png').save(O+'am46_karaoke_sing_ui.png')
Image.open(T+'tae_sit.png').save(O+'am46_taeyang_sit_bubble.png')
print('done')

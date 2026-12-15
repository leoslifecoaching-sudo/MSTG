# MorningShow2Grow daily intro v4: v3 + cinematic touches (rack focus, push-in, light sweep, flare, shadow, grain, vignette). 9:16 1080x1920 @30fps
# usage: python3 intro_gfx3.py <out.mp4> "<date text>" [frames...]
import subprocess, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
T = 2.5; NF = int(T * FPS)
A = '/home/claude/intro/'; FD = '/home/claude/fonts/'
G = (11, 123, 69); G2 = (56, 146, 106); G3 = (207, 230, 218); G4 = (238, 246, 241); WH = (255, 255, 255)
BING = 0.60
import datetime, zoneinfo
def auto_date(d=None):  # e.g. 'TUE, DEC 15' for the posting day (Europe/Berlin)
    d = d or datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Berlin')).date()
    return d.strftime('%a, %b ').upper() + str(d.day)
DATE = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != 'auto' else auto_date()
LCX, LCY, LSZ = W // 2, 800, 520

def clamp(x): return max(0.0, min(1.0, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return 3 * x * x - 2 * x * x * x
def mont(s, w='SemiBold'):
    f = ImageFont.truetype(FD + 'Montserrat.ttf', s); f.set_variation_by_name(w); return f

lion = Image.open(A + 'assets_lion.png').convert('RGBA'); lion = lion.crop(lion.getbbox())
lion = lion.resize((1000, int(1000 * lion.height / lion.width)), Image.LANCZOS)
gl = Image.new('RGBA', lion.size, G + (0,)); gl.putalpha(lion.getchannel('A')); lion = gl
WMW = 860
wm0 = Image.open(A + 'assets_wm_green.png').convert('RGBA'); wm0 = wm0.resize((WMW, int(WMW * wm0.height / wm0.width)), Image.LANCZOS)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.clip(np.sqrt((xx - LCX) ** 2 + (yy - LCY) ** 2) / 1500, 0, 1)
bg = np.array(WH, np.float32) * (1 - r[..., None]) + np.array(G4, np.float32) * r[..., None]
v = np.clip(np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2), 0, 1.4)
bg = bg * (1 - 0.13 * np.clip(v - 0.45, 0, 1)[..., None] ** 1.6)
BG = Image.fromarray(bg.astype(np.uint8)).convert('RGBA'); del yy, xx, r, bg, v
grain = [np.random.default_rng(i).normal(0, 3.2, (H // 2, W // 2, 1)).astype(np.int16) for i in range(6)]
# shadow + sheen band
shadow_src = Image.new('L', (lion.width + 200, lion.height + 200), 0); shadow_src.paste(lion.getchannel('A'), (100, 100))
shadow_src = shadow_src.resize((shadow_src.width // 4, shadow_src.height // 4)).filter(ImageFilter.GaussianBlur(9))
band = Image.fromarray(np.tile((255 * np.sin(np.pi * np.linspace(0, 1, 220)) ** 3).astype(np.uint8), (2400, 1)))
band = band.rotate(-22, Image.BILINEAR, expand=True)


# tagline: letterspaced "DAILY NEWS · MON, DEC 15"
def spaced(txt, f, track):
    d = ImageDraw.Draw(Image.new('L', (1, 1)))
    w = sum(d.textlength(c, font=f) for c in txt) + track * (len(txt) - 1)
    im = Image.new('RGBA', (int(w) + 4, int(f.size * 1.4)), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); x = 2
    for c in txt:
        dd.text((x, im.height / 2), c, font=f, fill=G + (255,), anchor='lm'); x += d.textlength(c, font=f) + track
    return im
tag = spaced('DAILY NEWS  ·  ' + DATE.upper(), mont(34), 7)

def place(canvas, im, cx, cy, alpha=1.0):
    if alpha <= 0: return
    if alpha < 1:
        im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    canvas.alpha_composite(im, (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))))

def frame(n):
    t = n / FPS
    img = BG.copy()
    # lion glides in with a gentle turn, tiny settle on the bing
    k = eo(t / BING)
    s = 0.86 + 0.14 * k + (0.025 * math.exp(-(t - BING) * 8) * math.sin((t - BING) * 18) if t >= BING else 0)
    rot = -28 * (1 - k)
    li = lion.resize((int(LSZ * s), int(LSZ * s * lion.height / lion.width)), Image.BICUBIC).rotate(rot, Image.BICUBIC, expand=True)
    cy = LCY + 40 * (1 - k)
    # one soft ring on the bing
    if BING <= t < BING + 0.9:
        p = (t - BING) / 0.9; rad = 300 + 260 * eo(p)
        ring = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse((LCX - rad, cy - rad, LCX + rad, cy + rad), outline=G3 + (int(255 * (1 - p) ** 1.5),), width=4)
        img.alpha_composite(ring)
    # contact shadow
    sh = shadow_src.resize((int((lion.width + 200) * LSZ / 1000 * s), int((lion.height + 200) * LSZ / 1000 * s)), Image.BILINEAR)
    shc = Image.new('RGBA', sh.size, (6, 50, 28, 0)); shc.putalpha(sh.point(lambda v: int(v * 0.16 * clamp(t / 0.5))))
    place(img, shc, LCX + 10, cy + 26)
    # rack focus: lion starts soft, sharpens
    blur = 16 * (1 - eo(t / 0.55))
    if blur > 0.4: li = li.filter(ImageFilter.GaussianBlur(blur))
    place(img, li, LCX, cy, clamp(t / 0.35))
    # wordmark rises in (slight blur-in too)
    WT = BING + 0.12
    if t >= WT:
        p = eo((t - WT) / 0.4); wm = wm0
        if p < 0.9: wm = wm0.filter(ImageFilter.GaussianBlur(6 * (1 - p)))
        place(img, wm, W / 2, 1230 + 24 * (1 - p), p)
    # light sweep across lion + wordmark (masked by their shapes)
    ST = BING + 0.55
    if ST <= t < ST + 0.75:
        p = eio((t - ST) / 0.75)
        mask = Image.new('L', img.size, 0)
        la = li.getchannel('A'); mask.paste(la, (int(round(LCX - li.width / 2)), int(round(cy - li.height / 2))))
        wa = wm0.getchannel('A'); mask.paste(wa, (int(W / 2 - wm0.width / 2), int(1230 - wm0.height / 2)), wa)
        bl = Image.new('L', img.size, 0); bx = int(-400 + (W + 800) * p)
        bl.paste(band, (bx - band.width // 2, 1000 - band.height // 2))
        from PIL import ImageChops
        m = ImageChops.multiply(mask, bl).point(lambda v: int(v * 0.55))
        img.paste(Image.new('RGBA', img.size, (190, 235, 210, 255)), (0, 0), m)
    # anamorphic flare on the bing
    if BING - 0.03 <= t < BING + 0.5:
        p = clamp((t - (BING - 0.03)) / 0.53); a = (1 - p) ** 2
        fl = Image.new('L', (W // 4, 60), 0); fd = ImageDraw.Draw(fl)
        hw = int(W / 8 * (0.4 + 0.6 * eo(p * 3)))
        fd.rectangle((W // 8 - hw, 28, W // 8 + hw, 31), fill=int(255 * a))
        fl = fl.filter(ImageFilter.GaussianBlur(3)).resize((W, 240), Image.BILINEAR)
        fc = Image.new('RGBA', fl.size, (225, 248, 235, 0)); fc.putalpha(fl)
        img.alpha_composite(fc, (0, int(cy - 120)))
        core = Image.new('L', (100, 100), 0); ImageDraw.Draw(core).ellipse((30, 30, 70, 70), fill=int(200 * a))
        core = core.filter(ImageFilter.GaussianBlur(12)).resize((500, 500), Image.BILINEAR)
        cc = Image.new('RGBA', core.size, WH + (0,)); cc.putalpha(core); place(img, cc, LCX + 120, cy - 40)
    # thin rule draws from the center, then tagline
    RT = BING + 0.35
    if t >= RT:
        p = eio((t - RT) / 0.4); hw = 330 * p
        ImageDraw.Draw(img).rectangle((W / 2 - hw, 1305, W / 2 + hw, 1308), fill=G2 + (255,))
    TT = BING + 0.5
    if t >= TT:
        p = eo((t - TT) / 0.35); place(img, tag, W / 2, 1360 + 12 * (1 - p), p)
    # calm outro: fade to white
    OT = T - 0.3
    if t >= OT:
        img.alpha_composite(Image.new('RGBA', img.size, WH + (int(255 * eio((t - OT) / 0.27)),)))
    z = 1.0 + 0.045 * eio(t / T)
    img = img.convert('RGB').resize((int(W * z), int(H * z)), Image.BICUBIC)
    x0, y0 = (img.width - W) // 2, int((img.height - H) * 0.42)
    img = img.crop((x0, y0, x0 + W, y0 + H))
    a = np.asarray(img).astype(np.int16)
    g = grain[n % 6].repeat(2, 0).repeat(2, 1)
    return Image.fromarray(np.clip(a + g, 0, 255).astype(np.uint8))

if __name__ == '__main__':
    out = sys.argv[1]
    if len(sys.argv) > 3:
        for n in map(int, sys.argv[3:]): frame(n).save(out + f'_{n:03d}.jpg', quality=88)
        sys.exit()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for n in range(NF): p.stdin.write(frame(n).tobytes())
    p.stdin.close(); p.wait()

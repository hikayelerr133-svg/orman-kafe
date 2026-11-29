import os, math, wave, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.join(BASE, "scenes")
FONT_DIR = os.path.expanduser(
    "~/.local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf")

W, H, FPS = 1080, 1920, 30
DUR = [6.0, 6.0, 6.0, 6.0, 6.0]
XFADE = 0.5

BOLD = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")
REG = os.path.join(FONT_DIR, "DejaVuSans.ttf")

def font(sz, bold=True):
    return ImageFont.truetype(BOLD if bold else REG, sz)

CHAR_COLORS = {"ELİF": (120, 60, 140), "MERT": (30, 90, 140),
               "NİNE": (150, 60, 60)}

SCRIPT = [
    {"title": "NİNENİN ŞARTI", "sub": "BÖLÜM 1"},
    [{"name": "ELİF", "text": "Nine, ne oldu? Acil dedin..."}],
    [{"name": "NİNE", "text": "Evi size bırakıyorum!"},
     {"name": "MERT", "text": "Gerçekten mi Nine?!"}],
    [{"name": "NİNE", "text": "Ama bir şartım var..."},
     {"name": "ELİF", "text": "Ne... ne şartı?"}],
    [{"name": "", "text": "Zarfta ne var?"},
     {"name": "", "text": "BÖLÜM 2'DE DEVAM..."}],
]

def ease(t):
    return t * t * (3 - 2 * t)

def load_scene(i):
    return Image.open(os.path.join(SCENES, f"s{i+1}.jpg")).convert("RGB")

def rounded_card(img, radius=48):
    mask = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([0, 0, img.size[0] - 1, img.size[1] - 1],
                        radius=radius, fill=255)
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out

def draw_bubble(frame, draw, cx, cy, text, name, fs=46):
    f = font(fs)
    bbox = draw.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 44, 30
    bw, bh = tw + 2 * pad_x, th + 2 * pad_y + 14
    x0, y0 = cx - bw // 2, cy - bh // 2
    sh = Image.new("RGBA", (bw + 60, bh + 60), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle([30, 30, 30 + bw, 30 + bh], radius=34, fill=(0, 0, 0, 110))
    frame.alpha_composite(sh, (x0 - 30 + 6, y0 - 30 + 8))
    draw.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=34,
                           fill=(255, 255, 255, 245))
    draw.polygon([(cx - 26, y0 + bh - 2), (cx + 26, y0 + bh - 2),
                  (cx - 6, y0 + bh + 34)], fill=(255, 255, 255, 245))
    ty = y0 + pad_y - bbox[1] + 7
    if name:
        nf = font(34)
        nb = draw.textbbox((0, 0), name, font=nf)
        draw.text((cx, y0 + 16), name, font=nf,
                  fill=CHAR_COLORS.get(name, (40, 40, 40)), anchor="ma")
        ty = y0 + 16 + (nb[3] - nb[1]) + 18
    draw.text((cx, ty), text, font=f, fill=(30, 30, 30), anchor="ma")
    return y0 + bh + 40

def scene_frame(i, t):
    base = load_scene(i)
    sw, sh_ = base.size
    scale = max(W / sw, H / sh_) * 1.15
    big = base.resize((int(sw * scale), int(sh_ * scale)), Image.LANCZOS)
    big = big.filter(ImageFilter.GaussianBlur(42))
    big = Image.eval(big, lambda p: int(p * 0.5))
    z = 1.05 + 0.04 * t
    zw, zh = int(big.size[0] / z), int(big.size[1] / z)
    xoff = (big.size[0] - zw) // 2
    yoff = int((big.size[1] - zh) * (0.5 + 0.1 * math.sin(t * math.pi)))
    bg = big.crop((xoff, yoff, xoff + zw, yoff + zh)).resize((W, H), Image.LANCZOS)

    fh = int(1360 * (1.0 + 0.05 * ease(t)))
    fw = int(fh * sw / sh_)
    fg = base.resize((fw, fh), Image.LANCZOS)
    fg = rounded_card(fg)
    frame = bg.convert("RGBA")
    fx, fy = (W - fw) // 2, 120 + (1550 - fh) // 2
    shadow = Image.new("RGBA", (fw + 80, fh + 80), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shadow)
    ds.rounded_rectangle([40, 40, 40 + fw, 40 + fh], radius=48, fill=(0, 0, 0, 130))
    frame.alpha_composite(shadow, (fx - 40 + 10, fy - 40 + 14))
    frame.alpha_composite(fg, (fx, fy))

    draw = ImageDraw.Draw(frame)

    if i == 0:
        f1, f2 = font(110), font(52)
        y = H - 520
        sh = Image.new("RGBA", (W, 400), (0, 0, 0, 0))
        dsh = ImageDraw.Draw(sh)
        dsh.text((W // 2 + 5, y + 7), "NİNENİN ŞARTI", font=f1, fill=(0, 0, 0, 170), anchor="ma")
        dsh.text((W // 2 + 4, y + 175 + 5), "BÖLÜM 1", font=f2, fill=(0, 0, 0, 160), anchor="ma")
        frame.alpha_composite(sh, (0, 0))
        draw.text((W // 2, y), "NİNENİN ŞARTI", font=f1, fill=(255, 230, 200), anchor="ma",
                  stroke_width=6, stroke_fill=(40, 20, 10))
        draw.text((W // 2, y + 175), "BÖLÜM 1", font=f2, fill=(255, 255, 255),
                  anchor="ma", stroke_width=5, stroke_fill=(0, 0, 0))
    else:
        lines = SCRIPT[i]
        cy = H - 260
        for j, line in enumerate(lines):
            small = line["name"] == "" and j > 0
            draw_bubble(frame, draw, W // 2, cy, line["text"], line["name"],
                        fs=38 if small else 44)
            cy += 130 if small else 240

    return frame

def render():
    total = sum(DUR) - XFADE * (len(DUR) - 1)
    nframes = int(total * FPS)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    out_video = os.path.join(BASE, "video_silent.mp4")
    proc = subprocess.Popen(
        [ff, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
         "-crf", "20", "-pix_fmt", "yuv420p", out_video],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    bounds = []
    start = 0.0
    for d in DUR:
        bounds.append((start, start + d))
        start += d - XFADE

    def scene_at(t):
        for i, (a, b) in enumerate(bounds):
            if a <= t < b:
                return i, (t - a) / DUR[i]
        return len(bounds) - 1, 1.0

    for n in range(nframes):
        t = n / FPS
        i, frac = scene_at(t)
        img = scene_frame(i, frac)
        local = t - bounds[i][0]
        if i > 0 and local < XFADE:
            prev = scene_frame(i - 1, 1.0)
            a = ease(local / XFADE)
            img = Image.blend(prev, img, a)
        proc.stdin.write(img.convert("RGB").tobytes())
        if n % 150 == 0:
            print(f"frame {n}/{nframes}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("video done", "duration", total)

def make_music(path, total):
    sr = 44100
    n = int(sr * total)
    mix = np.zeros(n)
    bpm = 84
    beat = 60 / bpm
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63],
              [196.0, 246.94, 293.66], [164.81, 207.65, 246.94]]
    def tone(freq, t0, dur, amp):
        i0 = int(t0 * sr)
        L = min(int(dur * sr), n - i0)
        if L <= 0: return
        tt = np.arange(L) / sr
        env = np.exp(-tt * 2.5) * np.minimum(tt * 300, 1)
        s = (np.sin(2 * np.pi * freq * tt) * 0.75 +
             np.sin(2 * np.pi * freq * 2 * tt) * 0.15 +
             np.sin(2 * np.pi * freq * 3 * tt) * 0.05)
        mix[i0:i0 + L] += amp * env * s
    t = 0.0
    ci = 0
    while t < total:
        ch = chords[ci % 4]
        for k in range(4):
            bt = t + k * beat
            tone(ch[k % 3], bt, 1.1, 0.13)
            if k == 0 or k == 2:
                tone(ch[0] / 2, bt, 1.4, 0.16)
        t += 4 * beat
        ci += 1
    peak = np.abs(mix).max()
    if peak > 0:
        mix = mix / peak * 0.7
    fade = int(1.2 * sr)
    mix[:fade] *= np.linspace(0, 1, fade)
    mix[-fade:] *= np.linspace(1, 0, fade)
    pcm = (mix * 32767).astype(np.int16)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

def mux():
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    wav = os.path.join(BASE, "music.wav")
    make_music(wav, sum(DUR) - XFADE * (len(DUR) - 1))
    final = os.path.join(BASE, "ninenin_sarti_bolum1.mp4")
    subprocess.run([ff, "-y", "-i", os.path.join(BASE, "video_silent.mp4"),
                    "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", final], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("final:", final)

if __name__ == "__main__":
    render()
    mux()

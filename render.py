import os, math, wave, struct, subprocess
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

CHAR_COLORS = {"KEDİ": (66, 84, 120), "SİNCAP": (183, 121, 31),
               "KAPLUMBAĞA": (47, 133, 90)}

SCRIPT = [
    {"title": "ORMAN KAFE", "sub": "BÖLÜM 1: PAZARTESİ"},
    [{"name": "KEDİ", "text": "Pazartesi yine mi geldi?"}],
    [{"name": "SİNCAP", "text": "1 kahve, acelem var!"},
     {"name": "KEDİ", "text": "..."}],
    [{"name": "KAPLUMBAĞA", "text": "Kahveniz yolda..."},
     {"name": "", "text": "Servis hızı: kaplumbağa"}],
    [{"name": "", "text": "Takip et, yarın yeni bölüm!"},
     {"name": "", "text": "@orman.kafe"}],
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
        draw.text((cx, y0 + 16), name, font=nf, fill=CHAR_COLORS.get(name, (40, 40, 40)),
                  anchor="ma")
        ty = y0 + 16 + (nb[3] - nb[1]) + 18
    draw.text((cx, ty), text, font=f, fill=(30, 30, 30), anchor="ma")
    return y0 + bh + 40

def scene_frame(i, t):
    """t in [0,1] within the scene."""
    base = load_scene(i)
    bw_img = base.resize((2560, 1920), Image.LANCZOS).filter(
        ImageFilter.GaussianBlur(42))
    bw_img = Image.eval(bw_img, lambda p: int(p * 0.5))
    z = 1.06 + 0.05 * t
    zw, zh = int(2560 / z), int(1920 / z)
    xoff = int((2560 - zw) * (0.5 + 0.15 * math.sin(t * math.pi)))
    yoff = (1920 - zh) // 2
    bg = bw_img.crop((xoff, yoff, xoff + zw, yoff + zh)).resize((W, H), Image.LANCZOS)

    zoom = 1.0 + 0.07 * ease(t)
    fw = int(980 * zoom)
    fh = int(fw * base.size[1] / base.size[0])
    fg = base.resize((fw, fh), Image.LANCZOS)
    fg = rounded_card(fg)
    frame = bg.convert("RGBA")
    fx, fy = (W - fw) // 2, 300 + (H - 2 * 300 - fh) // 2
    shadow = Image.new("RGBA", (fw + 80, fh + 80), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shadow)
    ds.rounded_rectangle([40, 40, 40 + fw, 40 + fh], radius=48, fill=(0, 0, 0, 130))
    frame.alpha_composite(shadow, (fx - 40 + 10, fy - 40 + 14))
    frame.alpha_composite(fg, (fx, fy))

    draw = ImageDraw.Draw(frame)

    if i == 0:
        f1, f2 = font(120), font(52)
        y = H - 560
        sh = Image.new("RGBA", (W, 400), (0, 0, 0, 0))
        dsh = ImageDraw.Draw(sh)
        dsh.text((W // 2 + 5, y + 7), "ORMAN KAFE", font=f1, fill=(0, 0, 0, 160), anchor="ma")
        dsh.text((W // 2 + 4, y + 190 + 5), "BÖLÜM 1: PAZARTESİ", font=f2,
                 fill=(0, 0, 0, 150), anchor="ma")
        frame.alpha_composite(sh, (0, 0))
        draw.text((W // 2, y), "ORMAN KAFE", font=f1, fill=(255, 244, 214), anchor="ma",
                  stroke_width=6, stroke_fill=(60, 40, 20))
        draw.text((W // 2, y + 190), "BÖLÜM 1: PAZARTESİ", font=f2, fill=(255, 255, 255),
                  anchor="ma", stroke_width=5, stroke_fill=(0, 0, 0))
    else:
        lines = SCRIPT[i]
        cy = H - 300
        for j, line in enumerate(lines):
            small = line["name"] == "" and j > 0
            draw_bubble(frame, draw, W // 2, cy, line["text"], line["name"],
                        fs=38 if small else 46)
            cy += 150 if small else 260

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
    print("video done", out_video, "duration", total)

def make_music(path, total):
    sr = 44100
    n = int(sr * total)
    mix = np.zeros(n)
    bpm = 112
    beat = 60 / bpm
    chords = [[261.63, 329.63, 392.0], [196.0, 246.94, 392.0],
              [220.0, 261.63, 329.63], [174.61, 220.0, 261.63]]
    def pluck(freq, t0, dur, amp):
        i0 = int(t0 * sr)
        L = min(int(dur * sr), n - i0)
        if L <= 0: return
        tt = np.arange(L) / sr
        env = np.exp(-tt * 4.5) * np.minimum(tt * 400, 1)
        s = (np.sin(2 * np.pi * freq * tt) * 0.7 +
             np.sin(2 * np.pi * freq * 2 * tt) * 0.2 +
             np.sin(2 * np.pi * freq * 3 * tt) * 0.1)
        mix[i0:i0 + L] += amp * env * s
    t = 0.0
    ci = 0
    while t < total:
        ch = chords[ci % 4]
        for k in range(4):
            bt = t + k * beat
            pluck(ch[k % 3] * 2, bt, 0.5, 0.16)
            if k % 2 == 0:
                pluck(ch[0] / 2, bt, 0.7, 0.20)
            kick_t = int(bt * sr)
            L = min(int(0.09 * sr), n - kick_t)
            if L > 0:
                tt = np.arange(L) / sr
                mix[kick_t:kick_t + L] += 0.25 * np.sin(2 * np.pi * 60 * tt) * np.exp(-tt * 40)
            hat_t = int((bt + beat / 2) * sr)
            L = min(int(0.04 * sr), n - hat_t)
            if L > 0:
                tt = np.arange(L) / sr
                mix[hat_t:hat_t + L] += 0.05 * np.random.randn(L) * np.exp(-tt * 90)
        t += 4 * beat
        ci += 1
    peak = np.abs(mix).max()
    if peak > 0:
        mix = mix / peak * 0.75
    fade = int(1.0 * sr)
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
    final = os.path.join(BASE, "orman_kafe_bolum1.mp4")
    subprocess.run([ff, "-y", "-i", os.path.join(BASE, "video_silent.mp4"),
                    "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", final], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("final:", final)

if __name__ == "__main__":
    render()
    mux()

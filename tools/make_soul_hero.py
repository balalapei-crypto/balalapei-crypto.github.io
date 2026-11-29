"""Soul Breathing hero: the painted sky gets slow, looping blue ripples (the grass and the lettering stay still).

Needs numpy + Pillow + imageio-ffmpeg (a throw-away venv is enough; the site build itself needs none of them).
Usage: python tools/make_soul_hero.py  ->  assets-src/soul-breathing/hero-water.mp4 and hero-water.jpg (poster)
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "..", "assets-src", "soul-breathing")
SRC = os.path.join(OUT_DIR, "hero-image.jpg")
CROP_Y, CROP_H = 150, 1240      # of the 2048 x 2048 original: sky, horizon and lettering
W = 1600
FRAMES, FPS = 96, 24            # 4 s seamless loop


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def main():
    im = Image.open(SRC).convert("RGB").crop((0, CROP_Y, 2048, CROP_Y + CROP_H))
    h = round(W * CROP_H / 2048)
    h -= h % 2
    im = im.resize((W, h), Image.LANCZOS)
    im.save(os.path.join(OUT_DIR, "hero-water.jpg"), quality=86)
    a = np.asarray(im).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    sat = a.max(2) - a.min(2)
    mask = smoothstep(-10, 35, b - g) * smoothstep(45, 95, sat)          # blue, saturated = sky (not grass, not the white letters)
    mask = np.asarray(Image.fromarray((mask * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(10))).astype(np.float32) / 255
    mask = mask * smoothstep(0.35, 0.8, mask)
    letters = (a.min(2) > 205).astype(np.float32)                        # the white lettering stays perfectly still
    letters = np.asarray(Image.fromarray((letters * 255).astype("uint8")).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(12))).astype(np.float32) / 255
    mask = mask * (1 - np.clip(letters * 4, 0, 1))
    yy, xx = np.mgrid[0:h, 0:W].astype(np.float32)
    cmd = ["/private/tmp/cvenv/lib/python3.9/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, h), "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-crf", "27", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
           os.path.join(OUT_DIR, "hero-water.mp4")]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(FRAMES):
        t = 2 * math.pi * f / FRAMES
        dx = (7.0 * np.sin(yy / 46.0 + t) + 4.0 * np.sin(yy / 19.0 - 2 * t + xx / 210.0) + 3.0 * np.sin(xx / 90.0 + yy / 60.0 + t)) * mask
        dy = (4.0 * np.sin(xx / 70.0 - t) + 2.5 * np.sin(xx / 33.0 + yy / 41.0 + 2 * t)) * mask
        sx = np.clip(xx + dx, 0, W - 1.001)
        sy = np.clip(yy + dy, 0, h - 1.001)
        x0 = sx.astype(np.int32)
        y0 = sy.astype(np.int32)
        fx = (sx - x0)[..., None]
        fy = (sy - y0)[..., None]
        out = (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) +
               a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)
        shimmer = 1 + 0.045 * np.sin(yy / 38.0 + xx / 160.0 - t) * mask    # soft moving light on the water
        out = np.clip(out * shimmer[..., None], 0, 255).astype(np.uint8)
        p.stdin.write(out.tobytes())
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()

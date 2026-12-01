# -*- coding: utf-8 -*-
"""
Prepara a arte do hero enviada pelo cliente (fotos-dra/hero/banner-hero-corrigido.jpg, gerada por corrigir_bordado.py).
A arte entra inteira, sem corte e sem alteração: só o FUNDO é estendido
  - para cima (o menu não cobre o cabelo);
  - para os lados (a foto inteira cabe também em telas bem largas).
Saída: site/assets/img/dra/dra-hero.webp (computador) e dra-hero-m.webp (celular/tablet)
"""
import os
import cv2
import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "site", "assets", "img", "dra")
a = np.asarray(Image.open(os.path.join(ROOT, "fotos-dra", "hero", "banner-hero-corrigido.jpg")).convert("RGB")).astype(np.float32)
h, w = a.shape[:2]
PAD, SIDE = 215, 1100
GLOW_X, GLOW_Y = 2059, 115                          # centro do clarão na arte
rng = np.random.default_rng(3)

# ---- topo: continua a primeira linha e deixa o clarão se apagar para cima
row0 = cv2.GaussianBlur(a[:6].mean(0, keepdims=True), (0, 0), sigmaX=30, sigmaY=.1)[0]
low = cv2.GaussianBlur(a, (0, 0), 14)
xs = np.arange(w)
src = xs.copy()
src[xs < GLOW_X] = np.clip(2 * GLOW_X - xs[xs < GLOW_X], 0, w - 1)   # atrás do cabelo: espelha o lado direito
wx = np.clip((xs - 1150) / 420, 0, 1)[:, None]
ext = np.zeros((PAD, w, 3), np.float32)
for k in range(PAD):
    y = -(k + 1)
    d = low[min(2 * GLOW_Y - y, h - 1)][src] - low[2 * GLOW_Y][src]
    ext[PAD - 1 - k] = row0 + np.minimum(d, 0) * wx
ext = cv2.GaussianBlur(ext, (0, 0), sigmaX=16, sigmaY=6)
for i in range(8):
    t = (i + 1) / 9
    a[i] = row0 * (1 - t) + a[i] * t
for k in range(24):                                 # emenda do trecho estendido com a arte
    t = k / 24
    ext[PAD - 1 - k] = row0 * (1 - t) + ext[PAD - 1 - k] * t
full = np.vstack([ext, a])
H = full.shape[0]

# ---- laterais: prolonga a cor da borda, já suave
def side(cols):
    c = cv2.GaussianBlur(cols.mean(1, keepdims=True), (0, 0), sigmaX=.1, sigmaY=22)
    return np.repeat(c, SIDE, 1)
L, R = side(full[:, :10]), side(full[:, -10:])
for i in range(60):
    t = i / 60
    full[:, i] = L[:, 0] * (1 - t) + full[:, i] * t
    full[:, w - 1 - i] = R[:, 0] * (1 - t) + full[:, w - 1 - i] * t
wide = np.hstack([L, full, R])
noise = rng.normal(0, 1.0, (H, wide.shape[1], 1)).astype(np.float32)
noise[PAD:, SIDE:SIDE + w] = 0                      # grão só no fundo novo
wide = np.clip(wide + noise, 0, 255).astype(np.uint8)

im = Image.fromarray(wide)
im.save(os.path.join(OUT, "dra-hero.webp"), quality=90, method=6)
cw = round(w * .56); x0 = SIDE + (w - cw) // 2
im.crop((x0, 0, x0 + cw, H)).save(os.path.join(OUT, "dra-hero-m.webp"), quality=88, method=6)
for f in ("dra-hero.webp", "dra-hero-m.webp"):
    print(f, Image.open(os.path.join(OUT, f)).size, os.path.getsize(os.path.join(OUT, f)) // 1024, "KB")
im.resize((1466, round(H / 3)), Image.LANCZOS).save(os.path.join(os.environ.get("TEMP", "."), "hero_ext.jpg"), quality=90)

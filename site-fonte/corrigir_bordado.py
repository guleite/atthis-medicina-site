# -*- coding: utf-8 -*-
"""
Corrige o bordado do jaleco na arte do hero: "Dra. Aclair Dallagranna / Medicina de Família".
Reaproveita as próprias letras bordadas da arte (a, n) para manter linha, brilho e textura.
Nada além do bordado é alterado. Entrada e saída: fotos-dra/hero/
"""
import os
import cv2
import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(ROOT, "fotos-dra", "hero", "banner-hero-2880x1620.jpg")
DST = os.path.join(ROOT, "fotos-dra", "hero", "banner-hero-corrigido.jpg")
img = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)
X0, Y0, X1, Y1 = 1530, 1470, 1880, 1590
roi = img[Y0:Y1, X0:X1].copy()
h, w = roi.shape[:2]

ink = ((roi[..., 0] - roi[..., 2]) > 7).astype(np.uint8)
ink = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
ink = cv2.dilate(ink, np.ones((3, 3), np.uint8), iterations=2)
fabric = cv2.inpaint(np.clip(roi, 0, 255).astype(np.uint8)[:, :, ::-1], ink * 255, 5, cv2.INPAINT_TELEA)[:, :, ::-1].astype(np.float32)
fabric = cv2.GaussianBlur(fabric, (0, 0), 1.6)
ratio = np.clip(roi / np.maximum(fabric, 1), .15, 1.12)          # só a linha bordada, sem o tecido
grain = roi - cv2.GaussianBlur(roi, (0, 0), 1.2)
clean_area = grain[2:16, 20:90]
rng = np.random.default_rng(5)
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
out = roi.copy()


def poly(pts, soft):
    m = np.zeros((h * 4, w * 4), np.uint8)
    cv2.fillPoly(m, [np.int32([((x - X0) * 4, (y - Y0) * 4) for x, y in pts])], 255)
    return cv2.GaussianBlur(cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), soft)


def erase(pts):
    """apaga a linha bordada e devolve o tecido, com o grão da foto"""
    global out
    m = poly(pts, 1.0)[..., None]
    ty, tx = rng.integers(0, 10), rng.integers(0, 40)
    g = np.tile(clean_area, (h // 14 + 2, w // 70 + 2, 1))[ty:ty + h, tx:tx + w]
    out = out * (1 - m) + (fabric + g * .8) * m


def stamp(box, anchor, to, sx, sy, rot, shear=0.0, strength=1.0):
    """copia uma letra (box x0,y0,x1,y1) levando o ponto anchor para 'to', com escala/rotação"""
    global out
    x0, y0, x1, y1 = box
    mask = poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .5)
    r = 1 + (ratio - 1) * mask[..., None] * strength
    t = np.deg2rad(rot)
    A = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) @ np.array([[sx, shear], [0, sy]])
    a = np.array([anchor[0] - X0, anchor[1] - Y0]); b = np.array([to[0] - X0, to[1] - Y0])
    M = np.float32(np.hstack([A, (b - A @ a)[:, None]]))
    wr = cv2.warpAffine(r, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=(1, 1, 1))
    out = out * wr


# ---- linha 1: sai o fim deformado, entra "anna"
erase([(1794.2, 1500), (1812, 1503), (1850, 1508), (1852, 1538), (1838, 1535), (1812, 1531.5), (1806, 1528), (1795, 1527.5)])
A1 = (1667.6, 1505, 1683.4, 1527)      # "a" de Aclair
A2 = (1730.2, 1504, 1743.8, 1527)      # "a" de Dalla
N = (1655.6, 1542, 1674.2, 1564.5)     # "n" de Medicina
stamp(A1, (1675.5, 1525), (1801.0, 1523.4), .80, .98, 4)
stamp(N, (1665, 1562), (1813.2, 1525.2), .72, .98, 8)
stamp(N, (1665, 1562), (1826.2, 1527.4), .70, .98, 10)
stamp(A2, (1737.2, 1525), (1838.4, 1530.2), .74, .96, 12)

# ---- linha 2: acento agudo em "Família"
DOT = (1798.6, 1531.6, 1805.4, 1538.6)
erase([(1797.6, 1530.4), (1806.4, 1530.4), (1806.4, 1538.4), (1797.6, 1538.4)])
stamp(DOT, (1802, 1535), (1803.6, 1533.6), .72, 1.75, 34)

full = img.copy()
edge = poly([(X0 + 6, Y0 + 6), (X1 - 6, Y0 + 6), (X1 - 6, Y1 - 6), (X0 + 6, Y1 - 6)], 2)[..., None]
full[Y0:Y1, X0:X1] = roi * (1 - edge) + np.clip(out, 0, 255) * edge
res = np.clip(full, 0, 255).astype(np.uint8)
Image.fromarray(res).save(DST, quality=97, subsampling=0)
d = np.abs(res.astype(int) - np.clip(img, 0, 255).astype(int)).max(-1) > 2
ys, xs = np.where(d)
print("área alterada: x", xs.min(), "-", xs.max(), " y", ys.min(), "-", ys.max())

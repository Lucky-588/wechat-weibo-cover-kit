#!/usr/bin/env python3
"""subject.py — 主体检测与取景（纯 Pillow，numpy 可选加速）

核心思路：用梯度显著度找出「主体」，所有取景都以主体为基准，而不是画布中心。
- banner_frame: 横幅是宽条，从源图取以主体为中心的全宽条带，主体完整、背景原生连续
- square_frame: 方形 1:1，主体放得下就裁；放不下就左右裁背景 + 上下边缘延展（离线后备）
- 在线时优先用 ai_extend.ai_extend_square() 做真·背景延展
"""
from PIL import Image, ImageFilter


def subject_bbox(im: Image.Image, pad_ratio: float = 0.02):
    """返回主体 bbox (x0, y0, x1, y1)。梯度最高的 ~12% 像素视为主体。"""
    g = im.convert("L")
    scale = min(1.0, 600.0 / max(g.size))
    if scale < 1.0:
        g = g.resize((max(1, int(g.width * scale)), max(1, int(g.height * scale))), Image.BILINEAR)
    edges = g.filter(ImageFilter.FIND_EDGES)

    try:
        import numpy as np
        a = np.asarray(edges, dtype=np.float32)
        thr = np.percentile(a, 88)
        ys, xs = np.where(a > thr)
        if len(xs) < 100:
            return (0, 0, im.width, im.height)
        x0, x1 = np.percentile(xs, [2, 98])
        y0, y1 = np.percentile(ys, [2, 98])
    except Exception:
        hist = edges.histogram()
        total = sum(hist)
        acc, thr = 0, 0
        for v in range(255, -1, -1):
            acc += hist[v]
            if acc >= total * 0.12:
                thr = v
                break
        bb = edges.point(lambda p: 255 if p >= thr else 0).getbbox()
        if not bb:
            return (0, 0, im.width, im.height)
        x0, y0, x1, y1 = bb

    k = 1.0 / scale
    pad = int(min(im.size) * pad_ratio)
    return (max(0, int(x0 * k) - pad), max(0, int(y0 * k) - pad),
            min(im.width, int(x1 * k) + pad), min(im.height, int(y1 * k) + pad))


def cover_crop(img: Image.Image, size, center_y=None) -> Image.Image:
    """等比 cover 裁剪；center_y 给定时垂直以该点为中心（默认画布中心）"""
    tw, th = size
    sw, sh = img.size
    scale = max(tw / sw, th / sh)
    nw, nh = round(sw * scale), round(sh * scale)
    img = img.resize((nw, nh), Image.LANCZOS)
    left = (nw - tw) // 2
    top = (nh - th) // 2 if center_y is None else int(min(max(0, center_y * scale - th / 2), nh - th))
    return img.crop((left, top, left + tw, top + th))


def banner_frame(src: Image.Image, size, headroom: float = 0.06) -> Image.Image:
    """横幅取景：以主体为中心取目标比例的条带，主体完整可见且上方留 headroom。
    主体过高放不下时先等比缩小，绝不做模糊镜像补边。"""
    W, H = src.size
    tw, th = size
    A = tw / th
    bx0, by0, bx1, by1 = subject_bbox(src)
    sw, sh = bx1 - bx0, by1 - by0
    band_w, band_h = W, W / A
    if band_h > H:
        band_h, band_w = H, H * A
    s = 1.0
    if sh > band_h * (1 - headroom - 0.02):
        s = max(0.55, band_h * (1 - headroom - 0.02) / sh)
        src = src.resize((int(W * s), int(H * s)), Image.LANCZOS)
        W, H = src.size
        bx0, by0, bx1, by1 = bx0 * s, by0 * s, bx1 * s, by1 * s
        sw, sh = bx1 - bx0, by1 - by0
        band_w, band_h = W, W / A
        if band_h > H:
            band_h, band_w = H, H * A
    band_h, band_w = int(band_h), int(band_w)
    cy = (by0 + by1) / 2 - sh * headroom / 2      # 稍下移，给上方留空间
    y0 = int(min(max(0, cy - band_h / 2), H - band_h))
    cx = (bx0 + bx1) / 2
    x0 = int(min(max(0, cx - band_w / 2), W - band_w))
    return src.crop((x0, y0, x0 + band_w, y0 + band_h)).resize((tw, th), Image.LANCZOS)


def _edge_band(im: Image.Image, direction: str, height: int,
               src_rows: int = 60, blur: int = 20, far_dark: float = 0.2,
               decay: float = 2.0) -> Image.Image:
    """边缘延展带（离线后备）：拉伸边缘条带 + 虚化 + 向远端渐暗，读作暗场渐晕"""
    W, H = im.size
    if direction == "top":
        band = im.crop((0, 0, W, min(src_rows, H)))
        near = [i / (height - 1) if height > 1 else 1.0 for i in range(height)]
    else:
        band = im.crop((0, max(0, H - src_rows), W, H)).transpose(Image.FLIP_TOP_BOTTOM)
        near = [1 - i / (height - 1) if height > 1 else 0.0 for i in range(height)]
    band = band.resize((W, height), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur))
    black = Image.new("RGB", (W, height), (8, 8, 10))
    mask = Image.new("L", (1, height))
    px = mask.load()
    for i, n in enumerate(near):
        px[0, i] = int(255 * (far_dark + (1 - far_dark) * (n ** decay)))
    return Image.composite(band, black, mask.resize((W, height)))


def square_frame(src: Image.Image, side_px: int = 2048, center: float = 0.56) -> Image.Image:
    """方形取景（离线后备，无 AI 时使用）：
    主体放得下 → 1:1 裁切；过宽 → 左右裁背景至主体周围 + 上下边缘延展
    主体质心落在 center 比例高度：上方留空间、下方完整、上下均衡"""
    im = src.convert("RGB")
    W, H = im.size
    bx0, by0, bx1, by1 = subject_bbox(im)
    sw, sh = bx1 - bx0, by1 - by0
    if sw <= H * 0.96:
        cx = (bx0 + bx1) // 2
        x0 = min(max(0, cx - H // 2), W - H)
        return im.crop((x0, 0, x0 + H, H)).resize((side_px, side_px), Image.LANCZOS)
    s = 1.0
    if sh > H * 0.94:
        s = H * 0.94 / sh
        im = im.resize((int(W * s), int(H * s)), Image.LANCZOS)
        W, H = im.size
        bx0, by0, bx1, by1 = bx0 * s, by0 * s, bx1 * s, by1 * s
        sw, sh = bx1 - bx0, by1 - by0
    cw = int(min(max(sw * 1.2, sh * 1.25), W))
    x0 = int(min(max(0, (bx0 + bx1) / 2 - cw / 2), W - cw))
    im = im.crop((x0, 0, x0 + cw, H))
    W, H = im.size
    S = W
    pad = S - H
    cy = (by0 + by1) / 2
    cy_t = min(center * S, 0.97 * S - sh / 2)
    cy_t = max(cy_t, 0.03 * S + sh / 2)
    top = int(min(max(cy_t - cy, 0), pad))
    canvas = Image.new("RGB", (S, S), (8, 8, 10))
    if top > 0:
        canvas.paste(_edge_band(im, "top", top), (0, 0))
    bot = pad - top
    if bot > 0:
        canvas.paste(_edge_band(im, "bottom", bot, blur=26, far_dark=0.16, decay=2.2), (0, H + top))
    canvas.paste(im, (0, top))
    return canvas.resize((side_px, side_px), Image.LANCZOS)


def web_save(img: Image.Image, path: str, quality: int = 85) -> Image.Image:
    """web 体积 JPEG（progressive + optimize）"""
    if img.mode != "RGB":
        img = img.convert("RGB")
    img.save(path, "JPEG", quality=quality, optimize=True, progressive=True)
    return img

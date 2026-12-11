#!/usr/bin/env python3
"""compose.py — 版式合成（纯 Pillow，配置驱动，不含任何私有模板资产）

产出三件套：
1. WeChat 拼板  1529x1500：横幅 + 白色方形底板 + 底部渐隐 + 双水印
2. 网媒推广图  1200x800：满幅出血 + 暗角 + 左下水印
3. 缩略图      200x200

所有几何/颜色/水印均由 config 决定，换一套配置就能适配别家媒体模板。
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_CANDIDATES = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "C:/Windows/Fonts/msyh.ttc",
]

DEFAULTS = {
    "collage": {
        "size": [1529, 1500],
        "bg": "#f5f5f6",
        "banner": {"rect": [0, 0, 1529, 650], "radius": 0},
        "banner_fade": {"height": 180, "color": "#f5f5f6"},
        "square": {"board": [335, 649, 866, 852], "radius": 14, "inset": 14, "content_radius": 8},
        "shadow": {"offset": 10, "blur": 22, "alpha": 38},
    },
    "media": {"size": [1200, 800], "vignette": 0.22},
    "thumb": {"size": [200, 200]},
    "watermark": {
        "text": "图片 AI 生成",
        "brand": "",
        "size_ratio": 0.022,
        "color": "#ffffff",
        "shadow_alpha": 110,
        "banner_margin": [40, 44],
        "square_margin": [26, 24],
        "media_margin": [42, 34],
    },
    "jpeg": {"quality": 85},
}


def _merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in (override or {}).items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load_config(path: str | None) -> dict:
    import json
    if not path or not os.path.exists(path):
        return DEFAULTS
    with open(path, encoding="utf-8") as f:
        return _merge(DEFAULTS, json.load(f))


def _font(size: int) -> ImageFont.FreeTypeFont:
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _hex(c: str, alpha: int = 255):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)


def draw_watermark(canvas: Image.Image, text: str, pos_xy, anchor: str, wm: dict) -> None:
    """白字 + 半透明黑影（保证亮/暗背景都可读）"""
    if not text:
        return
    font = _font(max(12, int(canvas.width * wm["size_ratio"])))
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, y = pos_xy
    shadow = _hex(wm["color"], wm["shadow_alpha"])
    d.text((x + 1, y + 2), text, font=font, fill=shadow, anchor=anchor)
    d.text((x, y), text, font=font, fill=_hex(wm["color"], 235), anchor=anchor)
    canvas.alpha_composite(layer)


def rounded_mask(size, radius: int) -> Image.Image:
    m = Image.new("L", size, 0)
    if radius > 0:
        ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    else:
        m.paste(255, (0, 0, size[0], size[1]))
    return m


def make_collage(banner_img: Image.Image, square_img: Image.Image, cfg: dict, out_path: str) -> Image.Image:
    c = cfg["collage"]
    wm = cfg["watermark"]
    W, H = c["size"]
    canvas = Image.new("RGBA", (W, H), _hex(c["bg"]))

    # 1) 横幅
    bx, by, bw, bh = c["banner"]["rect"]
    banner = banner_img.convert("RGB").resize((bw, bh), Image.LANCZOS).convert("RGBA")
    banner.putalpha(rounded_mask((bw, bh), c["banner"]["radius"]))
    canvas.alpha_composite(banner, (bx, by))

    # 2) 横幅底部渐隐到背景色
    fh = min(c["banner_fade"]["height"], bh)
    if fh > 0:
        fade = Image.new("RGBA", (bw, fh), (0, 0, 0, 0))
        top = _hex(c["banner_fade"]["color"], 0)
        bot = _hex(c["banner_fade"]["color"], 255)
        d = ImageDraw.Draw(fade)
        for y in range(fh):
            t = (y / max(1, fh - 1)) ** 1.6
            d.line([(0, y), (bw, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(4)))
        canvas.alpha_composite(fade, (bx, by + bh - fh))

    # 3) 白色方形底板 + 内容
    s = c["square"]
    x, y, sw, sh = s["board"]
    shadow = c["shadow"]
    if shadow["blur"]:
        sh_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh_layer).rounded_rectangle(
            [x + shadow["offset"], y + shadow["offset"], x + sw + shadow["offset"], y + sh + shadow["offset"]],
            radius=s["radius"], fill=(0, 0, 0, shadow["alpha"]))
        canvas.alpha_composite(sh_layer.filter(ImageFilter.GaussianBlur(shadow["blur"])))
    board = Image.new("RGBA", (sw, sh), (255, 255, 255, 255))
    board.putalpha(rounded_mask((sw, sh), s["radius"]))
    canvas.alpha_composite(board, (x, y))

    inset = s["inset"]
    cw, ch = sw - inset * 2, sh - inset * 2
    sq = square_img.convert("RGB").resize((cw, ch), Image.LANCZOS).convert("RGBA")
    sq.putalpha(rounded_mask((cw, ch), s["content_radius"]))
    canvas.alpha_composite(sq, (x + inset, y + inset))

    # 4) 双水印
    mx, my = wm["banner_margin"]
    draw_watermark(canvas, wm["text"], (bx + bw - mx, by + my), "ra", wm)
    if wm.get("brand"):
        sx, sy = wm["square_margin"]
        draw_watermark(canvas, wm["brand"], (x + sw - sx, y + sh - sy), "rs", wm)

    out = canvas.convert("RGB")
    out.save(out_path, "JPEG", quality=cfg["jpeg"]["quality"], optimize=True, progressive=True)
    return out


def make_media(banner_img: Image.Image, cfg: dict, out_path: str) -> Image.Image:
    from subject import cover_crop
    m = cfg["media"]
    wm = cfg["watermark"]
    W, H = m["size"]
    canvas = cover_crop(banner_img.convert("RGB"), (W, H)).convert("RGBA")

    # 暗角
    if m["vignette"]:
        mask = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(mask)
        d.rectangle([0, 0, W, H], fill=255)
        d.ellipse([-W * 0.25, -H * 0.35, W * 1.25, H * 1.35], fill=0)
        dark = Image.new("RGBA", (W, H), (0, 0, 0, int(255 * m["vignette"])))
        dark.putalpha(mask.filter(ImageFilter.GaussianBlur(120)).point(lambda p: int(p * m["vignette"])))
        canvas.alpha_composite(dark)

    mx, my = wm["media_margin"]
    draw_watermark(canvas, wm["text"], (mx, H - my), "ls", wm)

    out = canvas.convert("RGB")
    out.save(out_path, "JPEG", quality=cfg["jpeg"]["quality"], optimize=True, progressive=True)
    return out


def make_thumb(banner_img: Image.Image, cfg: dict, out_path: str) -> Image.Image:
    from subject import cover_crop
    size = tuple(cfg["thumb"]["size"])
    out = cover_crop(banner_img.convert("RGB"), size)
    out.save(out_path, "JPEG", quality=cfg["jpeg"]["quality"], optimize=True, progressive=True)
    return out

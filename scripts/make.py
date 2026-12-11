#!/usr/bin/env python3
"""make.py — 一键出图：源图 → 微信拼板 1529×1500 + 网媒推广 1200×800 + 缩略图

用法：
  python3 scripts/make.py --image cover.png --keyword 有色金属 --out out
  python3 scripts/make.py --image cover.png --keyword 有色金属 --ai-extend     # 方形走 AI 真扩图
  python3 scripts/make.py --banner b.png --square s.png --keyword 有色金属      # 两张源图分别指定

主体感知取景：
  - 横幅：以主体为中心取全宽条带 → 主体完整、上方留白
  - 方形：放得下直接 1:1 裁；放不下时 --ai-extend 走即梦真扩图，否则降级本地边缘延展
"""
import argparse
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compose import load_config, make_collage, make_media, make_thumb  # noqa: E402
from subject import banner_frame, square_frame  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="财经配图三件套生成器")
    ap.add_argument("--image", help="单张源图（横幅+方形同源）")
    ap.add_argument("--banner", help="横幅源图")
    ap.add_argument("--square", help="方形源图")
    ap.add_argument("--keyword", required=True, help="成品文件名关键词")
    ap.add_argument("--out", default="out", help="输出目录")
    ap.add_argument("--config", help="版式配置 JSON（缺省用内置默认版式）")
    ap.add_argument("--ai-extend", action="store_true", help="方形前背景用即梦 AI 真扩图（需 CLI + 画布ID）")
    args = ap.parse_args()

    cfg = load_config(args.config)
    os.makedirs(args.out, exist_ok=True)

    src = args.banner or args.image
    if not src:
        sys.exit("需要 --image 或 --banner")

    bw, bh = cfg["collage"]["banner"]["rect"][2:]
    banner = banner_frame(Image.open(src).convert("RGB"), (bw, bh))

    if args.square:
        square = Image.open(args.square).convert("RGB")
        if square.width != square.height:
            square = square_frame(square, side_px=2048)
    elif args.ai_extend:
        try:
            from ai_extend import ai_extend_square
            tmp = os.path.join(args.out, f"_ai_square_{os.getpid()}.png")
            ai_extend_square(src, tmp)
            square = Image.open(tmp).convert("RGB")
        except Exception as e:
            print(f"[AI扩图] 不可用（{e}），降级本地边缘延展")
            square = square_frame(Image.open(src).convert("RGB"))
    else:
        square = square_frame(Image.open(src).convert("RGB"))

    c1 = os.path.join(args.out, f"{args.keyword}_wechat-collage_01.jpg")
    c2 = os.path.join(args.out, f"{args.keyword}_media_01.jpg")
    c3 = os.path.join(args.out, f"{args.keyword}_thumb_01.jpg")
    img1 = make_collage(banner, square, cfg, c1)
    img2 = make_media(banner, cfg, c2)
    img3 = make_thumb(banner, cfg, c3)
    for p, im in ((c1, img1), (c2, img2), (c3, img3)):
        print(f"[OK] {p}  {im.size}  {os.path.getsize(p) // 1024}KB")


if __name__ == "__main__":
    main()

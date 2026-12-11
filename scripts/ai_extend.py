#!/usr/bin/env python3
"""ai_extend.py — 可选：用即梦 CLI (dreamina-canvas) 做「真·背景延展」

方形图不是简单裁切，而是把 16:9 原图按目标位置铺进 1:1 画布，
上下留出待补区域，交给图像模型的 i2i 补全为真实延续的背景
（比拉伸/镜像/模糊自然得多，看不出接缝）。

前置条件：
  - 已安装并登录 dreamina-canvas CLI
  - 环境变量 DREAMINA_PROJECT_ID 指向一个可用画布（不写死在仓库里）
  - 未设置或调用失败时，调用方可降级到 subject.square_frame()

用法：
  DREAMINA_PROJECT_ID=xxx python3 scripts/ai_extend.py in.png out.png --prompt "AI扩图：..."
"""
import json
import os
import subprocess
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from subject import subject_bbox  # noqa: E402

DEFAULT_PROMPT = (
    "AI扩图：画面中间已有内容保持完全一致不变，把上下空白区域补全为真实延续的背景，"
    "与原图光照、质感、景深一致，无缝自然过渡，无接缝，无文字"
)


def _cli(args, timeout=300):
    return subprocess.run(["dreamina-canvas"] + args, capture_output=True, text=True, timeout=timeout)


def _json(stdout: str) -> dict:
    return json.loads(stdout[stdout.index("{"):])


def pad_to_square(src: str, pad_path: str, side: int = 2048, center: float = 0.56) -> tuple:
    """按主体质心把原图铺进 side×side 画布，返回 (pad_path, 上留白, 下留白)"""
    im = Image.open(src).convert("RGB")
    W, H = im.size
    bx0, by0, bx1, by1 = subject_bbox(im)
    s = side / W
    im2 = im.resize((side, int(H * s)), Image.LANCZOS)
    cy = (by0 + by1) / 2 * s
    top = int(min(max(0, center * side - cy), side - im2.height))
    canvas = Image.new("RGB", (side, side), (0, 0, 0))
    canvas.paste(im2, (0, top))
    canvas.save(pad_path)
    return pad_path, top, side - im2.height - top


def ai_extend_square(src: str, out_path: str, prompt: str = DEFAULT_PROMPT,
                     model: str = "seedream_5.0_lite", resolution: str = "2K") -> str:
    """上传底图 → i2i 补全 → 下载结果。项目 ID 读 DREAMINA_PROJECT_ID。"""
    proj = os.environ.get("DREAMINA_PROJECT_ID")
    if not proj:
        raise RuntimeError("未设置 DREAMINA_PROJECT_ID（即梦画布 UUID），跳过 AI 扩图")
    pad_path, top, bot = pad_to_square(src, out_path.replace(".png", "_pad.png"))
    print(f"[AI扩图] 底图 {os.path.basename(pad_path)} 上留白 {top}px / 下留白 {bot}px")

    up = _json(_cli(["resource", "upload", "--project-id", proj, "--file", pad_path,
                     "--import-kind", "local_upload", "--yes", "--format", "json"]).stdout)
    rid = up["data"]["resourceId"]

    gen = _json(_cli(["node", "create", "image", "--project-id", proj, "--mode", "i2i",
                      "--model", model, "--ratio", "1:1", "--resolution", resolution,
                      "--ref", f"res:{rid}", "--prompt", prompt,
                      "--run", "--wait", "--yes", "--format", "json"]).stdout)
    res = gen["data"]["submission"]["resources"][0]
    if res.get("state") != "succeeded":
        raise RuntimeError(f"i2i 未成功: {res.get('state')}")

    out = _cli(["resource", "download", res["resourceId"], "--project-id", proj,
                "-o", out_path, "--yes"])
    if not os.path.exists(out_path):
        dl = _json(out.stdout)
        os.replace(dl["data"]["path"], out_path)
    print(f"[AI扩图] 完成 → {out_path}")
    return out_path


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="即梦 AI 扩图：16:9 → 1:1 真背景延展")
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--model", default="seedream_5.0_lite")
    a = ap.parse_args()
    ai_extend_square(a.src, a.out, a.prompt, a.model)

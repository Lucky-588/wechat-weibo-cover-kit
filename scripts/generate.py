#!/usr/bin/env python3
"""generate.py — 可选：一句话主题 → 即梦文生图（dreamina-canvas CLI）

不写入任何账户信息；画布 UUID 由环境变量 DREAMINA_PROJECT_ID 提供。
模型可换：seedream_5.0_lite / seedream_4.7 / 其它 CLI 支持的标识；
默认挑低积分档（lite 通常为 0 积分，适合批量试稿）。

用法：
  DREAMINA_PROJECT_ID=xxx python3 scripts/generate.py "有色龙头 回调中的机会" --out out/
"""
import argparse
import json
import os
import subprocess
import sys

STYLE_SUFFIX = (
    "，证券财经编辑配图风格，强隐喻单一主体，深色暗调背景，虚化行情K线/行业语境，"
    "金色或冷色点缀，体积光与边缘光，电影级质感，三分构图，主体居中偏下，画面内无文字"
)


def _cli(args, timeout=600):
    return subprocess.run(["dreamina-canvas"] + args, capture_output=True, text=True, timeout=timeout)


def _json(s: str) -> dict:
    return json.loads(s[s.index("{"):])


def generate(topic: str, out_dir: str, model="seedream_5.0_lite",
             ratio="16:9", resolution="2K", style_suffix: str = STYLE_SUFFIX) -> str:
    proj = os.environ.get("DREAMINA_PROJECT_ID")
    if not proj:
        raise RuntimeError("未设置 DREAMINA_PROJECT_ID")
    os.makedirs(out_dir, exist_ok=True)
    prompt = topic.strip().rstrip("。") + style_suffix
    gen = _json(_cli(["node", "create", "image", "--project-id", proj, "--mode", "t2i",
                      "--model", model, "--ratio", ratio, "--resolution", resolution,
                      "--prompt", prompt, "--run", "--wait", "--yes", "--format", "json"]).stdout)
    quote = gen.get("data", {}).get("quote", {}).get("maxCredits")
    res = gen["data"]["submission"]["resources"][0]
    if res.get("state") != "succeeded":
        raise RuntimeError(f"生成未成功: {res.get('state')}")
    safe = "".join(c for c in topic if c not in '/\\:*?"<>| ')[:24] or "cover"
    out_path = os.path.join(out_dir, f"{safe}_{res['resourceId'][:8]}.png")
    dl = _cli(["resource", "download", res["resourceId"], "--project-id", proj,
               "-o", out_path, "--yes"])
    if not os.path.exists(out_path):
        os.replace(_json(dl.stdout)["data"]["path"], out_path)
    print(f"[生成] {out_path}  积分={quote}  model={model}")
    return out_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="即梦文生图：主题 → 财经配图源图")
    ap.add_argument("topic")
    ap.add_argument("--out", default="out")
    ap.add_argument("--model", default="seedream_5.0_lite")
    ap.add_argument("--ratio", default="16:9")
    ap.add_argument("--resolution", default="2K")
    a = ap.parse_args()
    generate(a.topic, a.out, a.model, a.ratio, a.resolution)

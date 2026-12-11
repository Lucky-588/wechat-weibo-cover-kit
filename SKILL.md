---
name: finance-cover-kit
description: Turn a finance/market topic or source image into publication-ready editorial covers — WeChat 3-in-1 collage (1529×1500), media promo (1200×800), and thumbnail (200×200) — with subject-aware framing and optional true AI background outpainting via the Jimeng (dreamina-canvas) CLI. Use when the user asks for 微信配图 / 财经配图 / 推广图 / 公众号封面 / media promo images.
---

# Finance Cover Kit

一次性把「一句话主题」或「一张源图」变成可直接发布的财经编辑配图三件套。

## 何时使用
- 用户给出财经/市场主题，要「微信配图」「公众号封面」「网媒推广图」
- 用户给一张 16:9 或任意比例的源图（AI 生成/摄影/截图），要适配多尺寸版式
- 用户要求画面主体完整、上方留白、禁止模糊拼接痕迹

## 工作流

### A. 有源图
```bash
cd <skill_dir>
python3 scripts/make.py --image <src.png> --keyword <关键词> --out out
# 方形想要真·背景延展（推荐，需要即梦 CLI）：
DREAMINA_PROJECT_ID=<canvas-uuid> python3 scripts/make.py --image <src.png> \
  --keyword <关键词> --ai-extend --out out
```

### B. 只有主题（可选，需即梦 CLI）
```bash
DREAMINA_PROJECT_ID=<canvas-uuid> python3 scripts/generate.py "有色龙头 回调中的机会" --out out
# 生成 16:9 2K 源图后，回到 A 流程出三件套
```

### C. 自定义版式
复制 `config.example.json` → `config.json`，改几何/颜色/水印文案，`--config config.json` 传入。
所有版式参数（拼板尺寸、横幅区域、方形底板、渐隐高度、水印文字与位置）均可配置，可适配任意媒体模板。

## 关键规则（不可违背）
1. **长图与方形必须是同一内容**，只允许变尺寸：能裁则裁；方的上下可扩背景
2. **横幅取景以主体为中心**：主体完整可见、上方留白、禁止模糊镜像占位
3. **方形扩图优先 AI 真扩图**（i2i 补全上下区域为真实延续背景）；离线时降级为「左右裁背景至主体周围 + 上下边缘延展渐暗」
4. **主体质心位于方形 56% 高度**：上留空间、下保完整、上下均衡；放不下等比缩小
5. 画面内**禁止出现文字与箭头**（水印由版式统一加）
6. 输出一律 **web 体积 JPEG**（quality 85, progressive）

## 提示词模式（生成源图时）
`【主体+材质】+【动作/状态】+【背景+虚化】+【行业语境】+ 风格后缀`
风格后缀已内置在 `generate.py` 的 `STYLE_SUFFIX`，详见 `references/style-guide.md`。

## 依赖
- Python 3.10+，`pip install pillow`（numpy 可选，加速主体检测）
- 可选：`dreamina-canvas` CLI（即梦画布），用于文生图与 AI 扩图；环境变量 `DREAMINA_PROJECT_ID` 指向自己的画布。**仓库不含任何账户信息。**

## 故障排查
- `未设置 DREAMINA_PROJECT_ID` → 跳过 AI 扩图，自动降级本地延展，不影响出图
- 中文字体缺失 → 自动回退 DejaVu/默认字体，水印可能变英文方块；安装任意 CJK 字体即可
- 方形出现拉伸条纹 → 底部实体纹理被拉伸所致，改用 `--ai-extend`

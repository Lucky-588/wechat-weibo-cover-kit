# Finance Cover Kit 💹

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![Pillow](https://img.shields.io/badge/Pillow-based-green.svg)](https://python-pillow.org/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](#contributing)

> **一句话主题 / 一张源图 → 可直接发布的财经编辑配图三件套。**
> 主体感知取景、可选 AI 真扩图、纯 Pillow 零 PS 依赖，版式全部由 JSON 配置驱动。

![三件套效果预览](assets/preview.png)

一款面向财经编辑、新媒体运营的配图流水线：把「选题 → 出图 → 拼版 → 水印」从手工 30 分钟压缩成一条命令。长图和方形**同一内容、只变尺寸**，主体永远完整、不被裁切。

## 适用场景

- 📰 公众号 / 微信推文首图（拼板 1529×1500）
- 📣 微博 / 媒体分发推广图（1200×800）
- 🗂 列表卡片缩略图（200×200）
- 🔁 需要批量、统一风格出图的财经内容团队

## 产出规格

| 产出 | 尺寸 | 用途 |
|------|------|------|
| WeChat 拼板 | 1529×1500 | 微信推文首图（横幅 + 方形底板 + 底部渐隐 + 双水印） |
| 网媒推广图 | 1200×800 | 媒体分发渠道推广位（满幅出血 + 暗角 + 水印） |
| 缩略图 | 200×200 | 列表 / 卡片场景 |

## 特性

- 🎯 **主体感知取景**：梯度显著度检测主体，横幅以主体为中心取条带（主体完整、上方留白），方形按主体质心定位在 56% 高度
- ✨ **AI 真扩图（可选）**：方形不是裁切 / 模糊拼接，而是把 16:9 原图铺进 1:1 画布后交给图像模型 i2i 补全上下背景——真实延续、零接缝；离线自动降级为「边缘延展渐暗」
- 🖌 **版式配置化**：尺寸、圆角、渐隐、阴影、水印文字 / 位置 / 字号全部 JSON 可调，换一套配置适配任意媒体模板
- 🪶 **Web 体积**：progressive JPEG，成品约 200KB 即可发布
- 🤖 **一句话生成源图（可选）**：接入 dreamina-canvas CLI 文生图，内置财经编辑风格提示词公式

## 快速开始

```bash
pip install pillow

# 场景 A：已有一张 16:9 源图 → 直接出三件套
python3 scripts/make.py --image cover.png --keyword 有色金属 --out out

# 场景 B：方形走 AI 真扩图（需 dreamina-canvas CLI 与自己的画布）
DREAMINA_PROJECT_ID=<your-canvas-uuid> \
python3 scripts/make.py --image cover.png --keyword 有色金属 --ai-extend --out out

# 场景 C：只有一个主题 → 先生成源图，再出三件套
DREAMINA_PROJECT_ID=<your-canvas-uuid> \
python3 scripts/generate.py "有色龙头 回调中的机会" --out out
```

输出示例：

```
out/
├── 有色金属_wechat-collage_01.jpg   # 微信拼板
├── 有色金属_media_01.jpg            # 网媒推广图
└── 有色金属_thumb_01.jpg            # 缩略图
```

> ✅ 本仓库**不包含、也不需要任何账户凭据**。`DREAMINA_PROJECT_ID` 由使用者自己提供，指向自己登录后的画布。AI 功能是**可选**的——不配置也能纯 Pillow 出图。

## 版式自定义

复制 `config.example.json` 为 `config.json` 后按需修改，例如换成竖版海报尺寸、修改水印文案为你的媒体名、调整方形底板位置等：

```bash
python3 scripts/make.py --image cover.png --keyword demo --config config.json
```

## 目录结构

```
finance-cover-kit/
├── SKILL.md                  # Agent 技能说明（供 AI 助手按此工作流执行）
├── config.example.json       # 版式配置样例
├── scripts/
│   ├── make.py               # 一键出图入口
│   ├── subject.py            # 主体检测 + 横幅 / 方形取景
│   ├── compose.py            # 配置驱动的版式合成
│   ├── ai_extend.py          # 可选：即梦 i2i 真扩图
│   └── generate.py           # 可选：一句话 → 财经风格源图
├── references/
│   ├── style-guide.md        # 财经配图风格公式
│   └── prompt-patterns.md    # 提示词模式与示例
└── assets/
    └── preview.png           # 效果预览图
```

## 在 WorkBuddy / AI 助手里用

本仓库同时是一个标准 Skill（见 `SKILL.md`）。把整个文件夹放进 `~/.workbuddy/skills/`，之后在对话里说「用财经配图 skill 出一版 XX 主题的图」即可自动调用。也适用于其他支持 SKILL.md 约定的 Agent 平台。

## 设计规则（为什么这样取景）

1. **长图与方形同一内容**，只变尺寸——能裁则裁，方的可上下扩背景
2. 横幅是宽条：以主体为中心取全宽条带，背景 100% 原生连续
3. 方形主体质心落在 **56% 高度**：上方留空间、下方完整不被裁、上下均衡
4. 扩图禁止模糊镜像占位——要么 AI 补全，要么边缘延展渐暗（暗场渐晕）
5. 画面内无文字、无箭头；水印由版式统一叠加
6. 输出 web 体积 JPEG（quality 85, progressive）

详见 [SKILL.md](SKILL.md) 与 [references/](references/)。

## FAQ

**Q：需要 Photoshop 吗？**
不需要。核心出图链是纯 Pillow，`pip install pillow` 后即可运行。

**Q：没有即梦账号能用吗？**
能。AI 文生图 / 真扩图都是可选功能；没有 `DREAMINA_PROJECT_ID` 时会自动降级——文生图部分可换成你自己的任意源图，方形扩图自动走本地边缘延展。

**Q：能改成别的媒体 / 别的尺寸吗？**
能。所有尺寸、圆角、渐隐、阴影、水印都写在 `config.example.json` 里，复制一份改即可。

**Q：出一张图要多久？**
纯拼版（有源图）是秒级；一句话生成源图取决于即梦 CLI 的响应时间。

## Contributing

欢迎提 Issue 或 PR —— 新的版式配置、更多取景策略、其他媒体的适配都很有价值。

## License

[MIT](LICENSE) © 2026 finance-cover-kit contributors

# 设计来源与复用边界

这次对照了 [CONNECT AI Blender](https://github.com/wonseokjung/connect-ai-blender) 的公开实现，作者为 CONNECT AI LAB，仓库提供 [MIT 许可](https://github.com/wonseokjung/connect-ai-blender/blob/main/LICENSE)。以下链接用于追溯设计思路。Inkbeat 独立实现了相应功能，没有复制对方的源码、预设文件、媒体、Skill 文本或资产库，也无需安装该项目。

| 参考入口 | Inkbeat 的实现与差异 |
| --- | --- |
| [按主体取景和希区柯克变焦](https://github.com/wonseokjung/connect-ai-blender/blob/main/blender/cab/recipes/camera.py) | `Target` 指定世界中心和参考直径。`Move` 在每个采样点求解位姿，Python 与 Blender 共享同一条路径。固定的是参考平面尺度，默认 35 → 85 mm |
| [单镜 JSON 示例](https://github.com/wonseokjung/connect-ai-blender/blob/main/catalog/camera/dolly-zoom/shot.json) | 采用可读的 `use` ID 和参数覆盖。Inkbeat 使用按拍排列的 `shots`，镜头内独立选择构图、动作和节奏。两种格式不能直接互读 |
| [离线验证](https://github.com/wonseokjung/connect-ai-blender/blob/main/lib/validate.mjs) 与 [审片检查](https://github.com/wonseokjung/connect-ai-blender/blob/main/lib/check.mjs) | 分成渲染前的参数、时间、投影检查和编码后的逐帧解码。不会自动判断人物表演或艺术质量 |
| [效果目录](https://wonseokjung.github.io/connect-ai-blender/) 与 [创作 Skill](https://github.com/wonseokjung/connect-ai-blender/blob/main/skill/SKILL.md) | 注册表生成可搜索的本地播放器、示例、参数和 CLI 检索。Agent 只加载相关条目 |

## 后续接入

能通过 Blender 自身 API、FFmpeg 或已有库调用的能力，优先使用原接口。相同手法在两个系统的视场角、时间单位和目标定义可能不同，先在共享参考场景里比较首中尾投影，核对参数的实际含义。需要引入第三方实现或资源时，记录来源、版本、作者、许可证、修改点及再分发要求，随分发保留必要声明。未核实的素材只提供外部参考链接。

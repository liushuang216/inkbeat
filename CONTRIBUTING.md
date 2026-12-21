# 贡献一项可复用的拍摄手法

先描述观众应该看到的变化，给出一个能检验的条件。以希区柯克变焦为例，主体中心平面的投影大小基本不变，背景参照物的投影尺度发生变化。厚物体的外轮廓可以有透视差。

## 接入手法库

1. 在[摄影](inkbeat/cinematography/)、[动作](inkbeat/animation/)或[剪辑与节奏](inkbeat/editing/)中选一项相近的工厂函数。为新函数加 `@preset("类别/短名", "中文名", avoid=..., check=...)`，用文档字符串描述适用意图。ID 稳定，同名注册会报错。新模块要从包入口显式导入。
2. SDK 可接收 `target`、`framing`、`duration` 等上下文，JSON 从项目和镜头注入它们。其余参数当前为具有默认值的有限数字，在 [library.py](inkbeat/library.py) 为新参数登记单位和示例，范围限制同步到 [schema.py](inkbeat/projects/schema.py) 和运行时检查。
3. 镜头返回可以乱序取样的 `Move`，构图返回 `Framing`，动作返回局部变换函数，节奏返回拍位映射。转场返回 `Transition`，在 [montage.json](inkbeat/projects/montage.json) 中提供一对相邻镜头，或在 `Technique.shots()` 绑定独立示例。保持单位一致，按拍位计算状态。涉及新类别时同步扩展编译器、命令和播放器筛选项。
4. 在 [tests](tests/) 加验证。至少比较起点、中点、终点和横竖画幅，用数值证明关键性质。涉及切点时检查两侧轨迹。对有意越界、无法兼容的组合或无效参数给出清晰提示。
5. 用 `python -m tools.catalog --render` 生成样片、目录和离线播放器。编辑 [播放器模板](tools/gallery.html)，生成物由脚本覆盖。只渲染转场时加 `--prefix transition/`。只更新说明或参数文案时用 `python -m tools.catalog`。生成过程需要先安装项目。
6. 一起提交代码、样片、测试和说明。涉及第三方实现、音乐、模型、字体或纹理时记录来源、修改范围和许可，遵循[复用原则](docs/references.md)与[仓库许可](LICENSE)。

## 本地核对

```sh
python -m pip install -e '.[dev]'
ruff check inkbeat examples tests tools
ruff format --check inkbeat examples tests tools
python -m unittest discover -s tests -v
python -m tools.catalog --verify
git diff --exit-code -- docs/gallery.html docs/catalog.md
```

`sh tools/montage.sh` 重建《逐日》的两个版本与封面。`sh tools/showcase.sh` 重建首页三镜对照、合成钟声和带声样片，需要带 drawtext 的 FFmpeg。`sh tools/previews.sh` 重建旧剪影样片。[Blender 测试](docs/blender.md)需要本机安装，Workbench 还依赖图形设备。

[CI](.github/workflows/ci.yml) 可在 PR 或手动触发时运行 CPU 测试、媒体检查和独立 wheel 安装验证。CI 只检查可复现的技术指标。提交前仍要检查构图、视线引导、遮挡、剪辑节奏和锐利切点。

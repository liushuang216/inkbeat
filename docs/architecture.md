# Inkbeat 的编排与渲染

一个仓库，一个 Python 包。编排代码描述某个拍位上有哪些物体、各自的变换和摄影机的位置。渲染器决定这些物体在画面中的外观。相同的镜头函数可以输出剪影或彩色预览。

```text
帧号 ─ Clock.beat ─► 绝对拍位 ─ Director / shot ─► Scene
                                                  │
                         ┌────────────────────────┴─────────────────┐
                         ▼                                          ▼
                SilhouetteRenderer                         WorkbenchRenderer
                  C++ → 灰度帧                             Blender → RGB 帧
                         └────────────────────────┬─────────────────┘
                                                  ▼
音轨 ─ soundtrack_args ──────────────────────► video / FFmpeg ─► MP4
```

## 修改一处镜头时，应该去哪里

| 要做的事 | 入口 | 约定 |
| --- | --- | --- |
| 组合场景和几何 | [core](../inkbeat/core.py)、[mesh](../inkbeat/mesh.py) | `Scene.instances` 按加入顺序提供几何、世界矩阵和组号。网格可复用，矩阵在加入时复制 |
| 修改出场顺序 | [director](../inkbeat/director.py) | 具名镜头从第 0 拍开始，切点属于下一镜。最后一镜到视频结束 |
| 校准拍位与帧号 | [timeline](../inkbeat/timeline.py) | 保留小数拍，按绝对时间转换。当前使用恒定 BPM |
| 调整运动 | [animation](../inkbeat/animation.py) | Z 轴朝上，角度用度，矩阵从右向左作用。三次插值可能越过关键值，需检查中间帧 |
| 调整机位和构图 | [camera](../inkbeat/camera.py) | 默认从负 Y 看向原点。投影坐标左上角为 (0, 0)，深度沿视轴计算 |
| 对齐跨镜头的圆 | [transitions](../inkbeat/transitions.py) | 保留正对各自镜头的圆片中心和投影半径。两镜画幅比例需一致 |
| 调整配乐和编码 | [audio](../inkbeat/audio.py)、[video](../inkbeat/video.py) | 音轨从零开始，按视频帧数补静音或截断。时间采样在两种后端共用 |
| 修改遮挡与留白 | [silhouette](../inkbeat/renderers/silhouette.py)、[光栅化](../inkbeat/renderers/raster.cpp) | `lines`、`paper`、`invert` 保留在场景描述中，按组展开查找表的逻辑归剪影后端 |
| 为分组上色 | [workbench](../inkbeat/renderers/workbench.py) | Blender 内部执行。组号映射到线性 RGB，0 为背景。剪影专用提示不参与着色 |
| 让 Agent 使用这些入口 | [项目 Skill](../.agents/skills/inkbeat/SKILL.md) | 在仓库根目录运行示例并核对输出 |

## 用钟摆转日出验证边界

在[原示例](../examples/match_cut.py)中，摆锤和太阳分别由两个函数生成。只想取某一帧时，不必先播放前面的镜头。

```python
from examples.match_cut import shot
from inkbeat import Renderer

assert shot.at(3.99).name == "pendulum"
assert shot.at(4).name == "sunrise"
image = Renderer(640, 360).render(shot(4))
```

让摆锤多停半拍，需要同时调整交接拍位、两侧动作曲线和投影匹配时刻。修改山脊留白只需调整后半段的分组规则。[边界测试](../tests/test_pipeline.py)把两侧的构图在同一拍渲染并逐像素比较。画面一致只能证明接缝对齐，运动是否顺畅还需观察前后帧。

## 增加后端

实现 [FrameRenderer](../inkbeat/renderers/__init__.py) 协议即可，无需注册或继承。提供 `width`、`height`、`pixel_format` 和 `render(scene)`。每次调用返回一张从上到下排列的 NumPy uint8 图像。

| 格式 | 数组形状 |
| --- | --- |
| `gray` | `(height, width)` |
| `rgb24` | `(height, width, 3)`，按 RGB 排列 |

后端从相机与实例读取状态，避免改动共享几何或推进时间。可选依赖延迟加载。输出层校验每个样本的形状和类型，失败会保留已有的成片。新后端至少用偏心构图、不同焦距、运动采样和导出测试核对画面。

## 兼容性和开发验证

`from inkbeat import Renderer` 仍选用剪影后端。旧的 `inkbeat.motion`、`inkbeat.render` 和 `Camera.match()` 保留为兼容入口。已有的单个 `shot(beat)` 回调照常可用。原来没有声明像素格式的自定义后端沿用灰度约定。

```sh
python -m pip install -e '.[dev]'
ruff check inkbeat examples tests tools
ruff format --check inkbeat examples tests tools
python -m unittest discover -s tests -v
```

另有[可选的 Blender 验证](blender.md)。打包改动需在仓库外安装 wheel，确认 C++ 源码随包分发，首次调用能完成编译。版本目标见 [Roadmap](../ROADMAP.md)。

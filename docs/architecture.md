# 一次编排，多种呈现

一个 Python 包，三个入口。开发者直接写 Python。CLI 调用同一个 SDK 执行可编辑项目。Agent 用 [Skill](../.agents/skills/inkbeat/SKILL.md) 查拍摄意图、组合参数、调用 CLI 或编写 Python。

```text
手法注册表 ─── catalog / schema ─── 离线播放器与示例
     │
shot.json ── compile_project ──┐
Python 回调 ──────────────────┴── Project
                                    │
帧号 ── Clock ── 绝对拍 ── Director ── 当前镜头
                                    │
                            局部节奏与动作
                                    │
                  主体 + 构图 + 轨迹 ─┬─ Camera ── Blender 相机关键帧
                                     │
                             Scene + 实例 → 相邻镜头的转场修正
                                     │
                 CPU 光栅化 或 Blender Workbench
                                     │
                        后期 ── 时间采样 ── FFmpeg + 音轨
```

## 五个创作领域

| 领域 | 当前代码 | 负责的决策 |
| --- | --- | --- |
| 摄影 | [cinematography](../inkbeat/cinematography/) | `Target` 的世界中心与参考直径，`Framing` 的占比和锚点，`Move` 如何随拍位生成透视相机。物理布光预设待建设 |
| 动画 | [animation](../inkbeat/animation/) | 局部动作与世界变换。矩阵按列向量从右向左作用，角度用度。`track` 为三次插值，检查关键点之间是否超调 |
| 剪辑 | [editing](../inkbeat/editing/) | 绝对拍位、具名镜头、局部时间重映射、圆形匹配和[四种转场](../inkbeat/editing/montage.py)。跨镜头组合示例放在 [projects](../inkbeat/projects/) |
| 视觉 | [visual](../inkbeat/visual/) | sRGB 调色板、暗角。剪影留白由 `Scene` 的深度分组描述。材质、特效和后期各自扩展 |
| 渲染 | [rendering](../inkbeat/rendering/) 与 [renderers](../inkbeat/renderers/) | 前者选择后端、采样档位、编码、音轨和视频检查。后者把三维场景变成像素，提供深度和组号缓冲 |

`core.Scene`、`Mesh`、[手法库](../inkbeat/library.py)和[项目编译器](../inkbeat/projects/recipe.py)是共享基础。只有已有实现才在 CLI 标为可选。Workbench 的 Studio、MatCap 属于预览照明，完整灯光、材质、模拟、多通道文件输出的计划见 [Roadmap](../ROADMAP.md)。

## 时间和投影

- `Director` 的第一个 `Shot` 从拍位 0 开始。切点归后一镜，回调收到绝对拍位。帧数由 `clock.frame(total_beats)` 一次换算。允许乱序和小数拍采样。
- JSON 每镜局部拍位为 `beat - start`。节奏函数先重映射局部拍位，再同时驱动动作和机位。星盘卫星用 `start + remapped` 保留跨镜相位。
- 参考平面上的可视宽度为 `span = diameter × max(1, aspect) / fill`。水平传感器宽 36 mm，`distance = span × lens / 36`。焦距变动而 `span` 保持时，主体中心平面的投影尺度不变。厚物体的前后边缘会有透视差。
- `Shot.transition` 声明入镜方式。`Director` 构造时按相邻镜头绑定，检测两侧时间窗是否重叠。`Director.sample(i, beat)` 可以在同一个切点分别读取两个镜头。匹配手法借助投影误差修正相机，遮挡加入近景网格，甩镜改变相机朝向。转场不改变总时长。[测试](../tests/test_montage.py)核对两侧的位置和速度、遮挡、方向和采样。
- `Project.cut_beats` 向编码器提供切点。一次曝光只平均与帧中心同属一个镜头的采样，全部超出时回到中心时刻。直接传入普通函数时请用 `Director` 明确切点。
- `match_disc` 在两个画幅一致的相机之间匹配圆心与投影半径。它不保证速度连续。[交接测试](../tests/test_pipeline.py)检查同拍像素，[轨迹测试](../tests/test_library.py)另外检查相机和姿态。
- `inkbeat.blender.bake_camera` 逐帧写入世界位置、四元数和焦距。原生场景与 Workbench 绘制临时网格是两个独立入口。详见 [Blender 指南](blender.md)。

## 渲染约定

`Scene.instances` 按加入顺序提供网格、世界变换和组号。变换在加入时复制，几何可共享。0 为背景，1 到 255 为物体组。剪影 `lines=[(back, front)]` 只在指定遮挡关系下留白，`paper` 组仍写深度。`FlatRenderer` 用同一套可见性结果映射组颜色。`visibility(scene)` 返回超采样尺寸的轴向逆深度和组号，背景均为 0。

实现 [FrameRenderer](../inkbeat/renderers/__init__.py) 协议即可接入自定义后端。提供 `width`、`height`、`pixel_format` 和 `render(scene)`。返回从上向下排列的 NumPy uint8 灰度 `(H,W)` 或 RGB `(H,W,3)` 图像。独立使用 `video` 时无需注册。要进入 CLI 还需在 [profiles](../inkbeat/rendering/profiles.py) 声明兼容的风格、采样和参数，在 CLI 暴露选择并补测试。编码先写暂存文件，成功后才替换目标 MP4。

## 兼容和分发

`Renderer` 仍指向剪影后端。`inkbeat.motion`、`inkbeat.render`、`inkbeat.camera`、`inkbeat.timeline`、`inkbeat.director`、`inkbeat.transitions`、`inkbeat.audio`、`inkbeat.video` 保留旧导入。`Camera.match()` 仍可调用。Python SDK 与 CLI 一起打入 wheel，附带 C++ 源码、三个 JSON 模板和许可。播放器、样片、示例和项目 Skill 随源码仓库获得。参见[贡献与验证](../CONTRIBUTING.md)。

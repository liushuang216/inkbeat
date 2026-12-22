# Blender 里的参数化运镜

创作者和 [Agent](../.agents/skills/inkbeat/SKILL.md) 使用同一条命令。已有场景直接留在 Blender 中，整个运镜过程只把跟踪点、参考直径、画幅和时间交给数学函数。

```text
inkbeat.sh 或 Blender -P → blender_cli.py → 参数、预设、JSON 报告
    inspect → Blender 打开 .blend 或导入 .glb → 场景、对象、骨骼、时间
    apply   → 每帧读取求值后的主体 → 构图与机位 → 写入原生相机
            → 独立试拍或按帧段绑定机位 → 另存 .blend
    update  → 按相机名恢复参数 → 核对镜头范围与关键帧 → 重算轨迹并另存
    preview → Blender 渲染该工程 → 内置 H.264 编码器 → 无声 MP4
```

- [命令入口](../inkbeat/blender_cli.py) 在 Blender 内置 Python 中运行，按路径只加载 Inkbeat 包。宿主的二进制依赖与 Blender 隔离。可选的 Python CLI 通过 [native.py](../inkbeat/native.py) 转发同一套参数，读取单独的 JSON 报告。
- [场景操作](../inkbeat/_blender_scene.py) 负责取景目标、检查和无覆盖输出。[相机写入](../inkbeat/blender.py) 将采样结果烘焙为可编辑关键帧。预览只调整当前后台进程里的渲染设置。
- [连续运镜](../inkbeat/cinematography/sequence.py) 用前一段的末端投影、焦距和姿态推导下一段起点，摄影机围绕同一个主体运动。[时间线](../inkbeat/_blender_timeline.py) 在每个切换区间取样，核对区间外相机。更新前检查机位独占性与原关键帧。
- [手法库](../inkbeat/library.py) 记录函数、参数、适用意图与验收条件。原生命令只暴露运镜与构图。跨镜头匹配需要指定两侧主体并组织动作。

[光庭原生示例](sun-court.md)读取同一注册表的 `court` 参数，使用 Blender 场景和 Cycles。相机轨迹由 Inkbeat 写成关键帧，转场由 `Director` 对相邻镜头采样。轻量 `shot.json` 保留便于离线预演的简化场景，两种入口各有参数文件。

## 创作决策和执行能力

1. **创作意图**。人或 Agent 说清主体、观众该注意什么、什么时候发生变化。
2. **影视手法**。[Skill 的镜头决策示例](../.agents/skills/inkbeat/references/shots.md)描述选择、反例和复看方法。一组镜头可以直接剪接，也可以调用几项几何工具。
3. **参数化执行**。摄影、投影、节奏和可见面积都能用输入与结果验证。`from inkbeat import matching` 后可调用 `matching.projection()` 对齐投影中心与尺度，或用 `matching.motion()` 同时匹配变化率。它们不会自动挑选物体、推理剧情或对齐整条轮廓。

## 完整源码中的模块

| 领域 | 当前代码 | 负责的决策 |
| --- | --- | --- |
| 摄影 | [cinematography](../inkbeat/cinematography/) | `Target` 的世界中心与参考直径，`Framing` 的占比和锚点，`Move` 如何随拍位生成透视相机。灯光由 Blender 工程提供 |
| 动画 | [animation](../inkbeat/animation/) | 局部动作与世界变换。矩阵按列向量从右向左作用，角度用度。`track` 为三次插值，检查关键点之间是否超调 |
| 剪辑 | [editing](../inkbeat/editing/) | 绝对拍位、具名镜头、局部时间重映射、[几何匹配](../inkbeat/editing/matching.py)、[遮挡与甩镜](../inkbeat/editing/transitions.py)。跨镜头组合示例放在 [projects](../inkbeat/projects/) |
| 视觉 | [visual](../inkbeat/visual/) | sRGB 调色板、暗角。剪影留白由 `Scene` 的深度分组描述。材质、特效和后期各自扩展 |
| 渲染 | [rendering](../inkbeat/rendering/) 与 [renderers](../inkbeat/renderers/) | 前者选择后端、采样档位、编码、音轨和视频检查。后者把三维场景变成像素，提供深度和组号缓冲 |

[轻量预演](../inkbeat/portable.py) 单独提供 Scene、Mesh、Project、简化渲染和编码。已有的几何遮挡回归测试、双镜头实验和剪影示例使用它。Blender 工具包不分发这些模块，也无需将模型转换为自定义网格。

## 时间和投影

- `Director` 的第一个 `Shot` 从拍位 0 开始。切点归后一镜，回调收到绝对拍位。帧数由 `clock.frame(total_beats)` 一次换算。允许乱序和小数拍采样。
- JSON 每镜局部拍位为 `beat - start`。节奏函数先重映射局部拍位，再同时驱动动作和机位。星盘卫星用 `start + remapped` 保留跨镜相位。
- 参考平面上的可视宽度为 `span = diameter × max(1, aspect) / fill`。水平传感器宽 36 mm，`distance = span × lens / 36`。焦距变动而 `span` 保持时，主体中心平面的投影尺度不变。厚物体的前后边缘会有透视差。
- `Shot.transition` 声明入镜方式。`Director` 构造时按相邻镜头绑定，检测两侧时间窗是否重叠。`Director.sample(i, beat)` 可以在同一个切点分别读取两个镜头。匹配手法借助投影误差修正相机，遮挡加入近景网格，甩镜改变相机朝向。转场不改变总时长。[测试](../tests/test_montage.py)核对两侧的位置和速度、遮挡、方向和采样。
- `Project.cut_beats` 向编码器提供切点。一次曝光只平均与帧中心同属一个镜头的采样，全部超出时回到中心时刻。直接传入普通函数时请用 `Director` 明确切点。
- `matching.disc` 在两个画幅一致的相机之间匹配圆心与投影半径。它不保证速度连续。[交接测试](../tests/test_pipeline.py)检查同拍像素，[轨迹测试](../tests/test_library.py)另外检查相机和姿态。
- `inkbeat.blender.bake_camera` 逐帧写入世界位置、四元数和焦距。原生场景与 Workbench 绘制临时网格是两个独立入口。详见 [Blender 指南](blender.md)。

## 轻量预演的渲染约定

`Scene.instances` 按加入顺序提供网格、世界变换和组号。变换在加入时复制，几何可共享。0 为背景，1 到 255 为物体组。剪影 `lines=[(back, front)]` 只在指定遮挡关系下留白，`paper` 组仍写深度。`FlatRenderer` 用同一套可见性结果映射组颜色。`visibility(scene)` 返回超采样尺寸的轴向逆深度和组号，背景均为 0。

实现 [FrameRenderer](../inkbeat/renderers/__init__.py) 协议即可接入自定义后端。提供 `width`、`height`、`pixel_format` 和 `render(scene)`。返回从上向下排列的 NumPy uint8 灰度 `(H,W)` 或 RGB `(H,W,3)` 图像。独立使用 `video` 时无需注册。要进入 CLI 还需在 [profiles](../inkbeat/rendering/profiles.py) 声明支持的风格、采样和参数，在 CLI 暴露选择并补测试。编码先写暂存文件，成功后才替换目标 MP4。

## 分发

Blender 工具包包含命令、摄影与时间函数、项目 Skill、快速上手和实渲样片。打包时传入 `--court` 可附带光庭工程。完整 wheel 包含 Python SDK、CLI、C++ 光栅器源码、JSON 模板、光庭配置和许可。试用包还提供可编辑场景、播放器、样片、示例和项目 Skill。参见[打包与验证](../CONTRIBUTING.md)。

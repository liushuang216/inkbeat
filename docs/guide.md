# 用完整 Python SDK 编排镜头

直接拍摄现有工程或 GLB 模型请从[Blender 工具包](blender-kit.md)开始。本文使用完整源码与可选的 Python 环境。

先决定观众在看谁、要感到什么、动作落在哪一拍。找最接近的手法，改一个参数，再对比首、中、尾三帧。安装步骤见 [README](../README.md)。

[光庭播放器](gallery.html)默认展示 Blender 三维样片。下载的 `*.court.json` 由[原生场景脚本](sun-court.md#复现全部手法)读取。本文的 `shot.json` 使用轻量预演场景。

已有工程可直接[添加原生机位](blender.md)。几何可见性和视频规格分别见[审片说明](review.md)。

## 选手法

| 想要的变化 | 起手选择 | 用什么判断 |
| --- | --- | --- |
| 空间突然压迫过来 | `camera/dolly-zoom` | 主体参考圆不变，远景变大。背景没有纵深时效果很弱 |
| 从全貌靠近细节 | `camera/dolly-in` | 前后景的相对位置变化，近处没有穿帮 |
| 固定机位放大 | `camera/zoom` | 主体和背景同比放大 |
| 先露侧面，再看清正面 | `camera/arc-in` | 推近幅度和环绕角度配合，末端不回摇 |
| 给画外即将出现的第二个人留位置 | `composition/negative-space` | 先确定视线朝向，再选择留白侧 |
| 在动作落点稍作停顿 | `rhythm/impact-hold` | 在强拍读得清动作，其余部分不忽然加速 |

```sh
inkbeat catalog 压迫
inkbeat catalog camera/orbit --json
inkbeat schema > shot.schema.json
inkbeat init out/study --use camera/arc-in --composition composition/thirds
inkbeat validate out/study
inkbeat render out/study -o out/study/draft.mp4 --preset draft
inkbeat check out/study out/study/draft.mp4
```

`catalog --json` 是可检索的列表。`preview` 相对仓库根目录，`court` 是这段三维样片的布景和参数，`shots` 给出轻量预演的镜头数组，转场示例有两镜。`example` 保留单镜信息，转场时指后一镜，`source` 是 Python 路径。`schema` 导出 JSON Schema 2020-12，供编辑器补全。`validate` 还会检查文件路径、跨字段约束、拍位和投影。

## 编排项目

下面的内容可以保存为 `shot.json`。一个项目文件可以包含多个镜头。

```json
{
  "version": 1,
  "size": [960, 540],
  "bpm": 120,
  "fps": 24,
  "shots": [
    {
      "name": "approach",
      "beats": 4,
      "camera": {"use": "camera/orbit", "az": -135, "degrees": 45, "el": 0, "lens": 35}
    },
    {
      "name": "discovery",
      "beats": 4,
      "composition": {"use": "composition/center", "fill": 0.52},
      "camera": {"use": "camera/dolly-zoom", "lens": 35, "end_lens": 70},
      "rhythm": {"use": "rhythm/impact-hold", "at": 0.875, "hold": 0.125}
    }
  ]
}
```

第一镜结束时方位角为 −90°、仰角为 0°、焦距为 35 mm，正好接住第二镜的起点。最后半拍同时停住相机和表演。整个镜头时长固定，停顿占用的时间由其余动作分摊。未指定转场时，相邻镜头的手法、参数和运动速度不会自动匹配。需要连续时，比较切点两侧的位置、焦距、锚点、姿态和速度。

| 字段 | 约定 |
| --- | --- |
| `version`、`shots` | 必填。版本为整数 1，镜头数组非空 |
| `size`、`bpm`、`fps` | 默认 960×540，120 BPM，24 fps。宽高为偶数，拍速为正，帧率为正整数 |
| `mesh` | 可选。用项目目录内的单个 `.npz` 替换星盘。按包围盒中心归零，最长边归一到 2，保留山谷布景 |
| `name`、`beats` | 每镜必填。名称唯一，时长为正拍数，局部时间从 0 开始 |
| `camera` 或 `stage` | 二选一。`camera` 选择星盘布景的机位。`stage` 使用《逐日》的整套表演和相机，不与 `mesh`、`camera`、`composition`、`motion`、`rhythm` 合用 |
| `transition` | 第二镜起可选，声明如何从前一镜接入。窗口占用已有拍位，不延长总时长 |
| `composition` | 默认居中，`fill=0.52`。`anchor` 使用左上角原点的屏幕比例。自定义点用 `composition/custom` 的 `x`、`y` |
| `motion` | 可选 `motion/turntable` 或 `motion/hover`。主体移动时镜头跟着中心走。后续镜头从各自的局部时间重新计算 |
| `rhythm` | 可选。`at` 和 `hold` 是时长比例，两者之和不超过 1。`beats`、`duration` 用拍，焦距用毫米，角度用度 |

一个分类每镜只能选一项。需要叠加多个动作、绑定骨骼或自定义布景，直接用 SDK。配置文件只选择已注册的手法，不导入外部代码。命令接受 JSON 文件或含 `shot.json` 的目录。相对模型路径以 JSON 所在目录为准，`--audio` 和 `-o` 相对工作目录。

## 编排一次蒙太奇

[《逐日》](montage.mp4)用五个 `stage` 演示四种手法。`sunset`、`engine`、`express`、`flight`、`beacon` 各自的运动按 `beats` 等比例伸缩。先从两镜开始。

```sh
inkbeat init out/wheel --use transition/motion
inkbeat validate out/wheel
inkbeat render out/wheel --preset smooth -o out/wheel.mp4
inkbeat check out/wheel out/wheel.mp4
```

双镜头样例每镜 4 拍，切点在 2 秒。整片每镜 6 拍。`window` 用拍表示。匹配类的窗口从切点向后延伸，遮挡和甩镜的窗口各有一半在切点之前。相邻窗口不能重叠。

| `transition.use` | 调整方法 | 复核重点 |
| --- | --- | --- |
| `transition/projection` | 选同形物体，匹配中心和参考直径，窗口末端恢复原机位 | 斜视的圆盘可能变成椭圆，需要另调姿态 |
| `transition/motion` | 选择桨尖等运动点，额外匹配中心速度和尺度变化率 | 看清转轴和整条轮廓的走向。一个点的速度相同也可能看成硬切 |
| `transition/occlusion` | `direction=-1` 让近景从右向左经过，`1` 相反。`group` 和 `trim` 分别控制主体和边线的组号 | 检查切点完全遮挡。自定义剪影注意 `paper` 分组 |
| `transition/whip-pan` | `travel` 是每侧扫过的水平画幅比例。正值向右转，负值向左转 | 保留画外布景。扫过时检查地平线和速度是否连续 |

### 车轮如何接成螺旋桨

[《逐日》车轮接螺旋桨的镜头](montage.mp4#t=8,11)的交接分三步。先让连杆留在后面三只车轮上，相机对准最前方的轮轴。再让两根带金色标记的轮辐变宽，轮缘越过画框。切点两侧共用同一对叶片和轴帽。继续转半圈，弧形挡片顺着桨叶打开，机翼和天空才露出来。

[场景脚本](../inkbeat/projects/journey.py)里的 `rotor` 和 `wheel_shell` 控制造型与显露过程。`matching.motion` 根据一个运动标记校正机位。转轴、角速度和叶片形状需要在两个场景里编排。当前两镜的原始动作已对齐，单独改变 `window` 几乎看不到差别。试着把两镜的 `beats` 一起改成 6，保持相同的转速比例。

### 标记自己的运动主体

Python 中让两镜的 `Scene.subject` 分别标记要交接的参照物。以下例子用一个运动的球和圆环演示自定义布景。

```python
from inkbeat import Camera, Director, Shot, Target, matching, move, rotate
from inkbeat.portable import Project, Scene, ring, sphere

ball, hoop = sphere(), ring()

def first(beat):
    point = (0.5 * (beat - 4), 0, 0)
    return Scene(Camera(span=6), subject=Target(point, 2)).add(ball, move(*point))

def second(beat):
    point = (0.3 * (beat - 4), 0, 0)
    return Scene(Camera(span=8), subject=Target(point, 2)).add(hoop, move(*point) @ rotate(x=90))

film = Project(Director(Shot("ball", 0, first),
                        Shot("hoop", 4, second, transition=matching.motion())), beats=8)
print(film.edits())
```

`validate` 的 `edits` 列出切点、后一镜首帧的编号和窗口起止拍。帧号从 0 开始。`center_error_px` 和 `diameter_error_px` 度量切点两侧参考中心及直径的差值。动作匹配还提供 `velocity_px_per_beat` 和速度差 `velocity_error_px_per_beat`。测量对象是参考平面，真实轮廓、遮挡和颜色仍需看成片。

整片第 12 秒甩镜会让飞机和灯塔的参考点短暂出画。剪影版的第 180、359 帧分别接近全黑和全白，来自桥柱完全遮挡和甩镜扫过天空。复核类似警告时检查前后帧能否接住运动。

## 用 Python 控制主体

```python
from inkbeat import Target, camera, composition

hero = Target((1, 0, 0), diameter=2)
path = camera.dolly_zoom(hero, framing=composition.thirds(), duration=6)
cam = path(3, aspect=9/16, target=(1.2, 0, 0))
print(cam.project((1.2, 0, 0)))
```

默认从负 Y 朝正 Y 拍摄，Z 轴向上。`camera.dolly_zoom` 返回可重复取样的轨迹，`path(3)` 表示第 3 拍。用 `target` 重设中心可跟随表演。`Target.diameter` 是参考尺寸。景别预设按这个尺寸裁切，不识别人脸或身体关节。`Scene(subject=...)` 让预检使用当前帧的真实参考中心。

- [镜头实验](../examples/lens_study.py) 使用自己的几何体和同一段 `Project` 编排。
- [钟摆转日出](../examples/match_cut.py) 使用 `Director` 与 `matching.disc` 做空间匹配。`Shot.build` 收到全片绝对拍位，调用轨迹前要减去镜头起点。
- [三段揭示](../examples/reveal.py) 用 `template("reveal")` 获得普通字典，调用 `compile_project(data)` 或 `load_project("shot.json")` 得到可取样的 `Project`。
- [原生 Blender](blender.md) 可保留现有工程中的模型与材质，给新相机写关键帧。

### 让自定义场景使用 CLI

在自己的脚本里定义模块变量 `project = Project(shot, beats=8)`，把直接运行时的导出逻辑放进 `if __name__ == "__main__"`。对可信代码使用 `inkbeat render --python film.py -o out/film.mp4`。同一选项可用于 `validate` 和 `check`。这些操作都执行脚本，默认 JSON 路径不会执行 Python。使用 Workbench 时脚本在 Blender 的 Python 环境里执行一次，需要该环境也能导入脚本依赖。外部文件路径建议基于 `Path(__file__)` 构造。

## 选择输出

| 参数 | CPU | Blender Workbench |
| --- | --- | --- |
| `--style` | `poster`、`dawn`、`silhouette` | `poster`、`dawn` |
| `--light` | `flat` | `flat`、`studio`、`matcap` |
| `--preset draft` | 单次空间采样 | FXAA |
| `--preset preview` | 2×2 空间采样 | 8 次抗锯齿采样 |
| `--preset smooth` | 2×2 空间采样，每帧 3 个时刻 | 16 次抗锯齿采样，每帧 3 个时刻 |

默认 `cpu / poster / flat / preview`。`--vignette 0.2` 增加暗角，范围 0 到 1。`--audio` 从第 0 拍开始，短音轨补静音，长音轨按帧数截断。音轨不会改变 BPM。对齐人声时先标出句尾和重音，再选关键动作。`smooth` 在 `Director` 声明的切点处截短曝光，避免同一帧混入另一镜。单一回调内部自行换景时，渲染器无法获知切点，可改用 `preview`。

## 检查和交付

`validate` 在每镜的起点、四分点、中点、四分之三和终点独立采样。`center` 和 `fill` 指参考平面投影。`check` 解码整段 MP4，核对尺寸、帧率、帧数，报告是否有音轨和接近纯色的帧。两者成功返回 0，错误返回非零。警告供复核，闪白、黑场和特写可能是有意的。

两项检查都无法判断完整轮廓是否被遮挡、前后帧是否自然、唱词是否合拍。交付前观看正常速度的实片，逐帧检查每个切点前后，保留可复现的脚本或 JSON。

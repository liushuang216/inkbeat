# 用 Inkbeat 在 Blender 里拍摄

[从《光庭》开始](blender-kit.md) · [四秒变焦样片](blender-dolly-zoom.mp4) · [重建光庭布景](sun-court.md)

## 直接改拍现有工程

在包含 `inkbeat.sh` 的目录运行。也可以用脚本的绝对路径，素材与输出相对于调用目录。只打开可信文件。后台启动关闭自动执行，依赖自定义驱动的动作应当单独核对。

~~~sh
sh inkbeat.sh doctor
sh inkbeat.sh inspect studio.blend --report out/objects.json
sh inkbeat.sh catalog camera/orbit
sh inkbeat.sh apply studio.blend --target Hero --camera orbit --degrees 120 --duration 4s --composition thirds-left -o out/hero.blend --report out/hero.json
sh inkbeat.sh preview out/hero.blend --engine cycles --width 640 -o out/hero.mp4
~~~

也可以将输入换为 `.glb`，由 Blender 导入空场景。第一次检查没有灯光的模型时用 `--engine workbench`。需要图形设备的 Workbench 和 EEVEE 在无图形环境中可能无法启动。Cycles 使用场景的灯光进行 CPU 预览。无声 H.264 预览跳过合成器和视频序列编辑器，预览设置不保存至工程。

如检测不到 Blender，请将环境变量 `BLENDER` 指向可执行文件。命令默认使用活动场景。先用 inspect 的 JSON 查找真实的对象名、集合、骨骼、帧率与相机切换，再把 `Hero` 换成主体名。`animation_sources` 会列出自身、父级、形态键和绑定骨架中带动画数据的对象。`animations` 给出活动 Action 和启用的 NLA 片段，约束、驱动和模拟仍需复看。详见[跟随与动作时长](blender-kit.md#固定机位和跟拍)。

| 希望跟踪 | 参数 |
| --- | --- |
| 一个网格的包围盒中心 | `--target Hero` |
| 包含多个网格的角色 | `--collection Character`，合并子集合里的网格 |
| 稳定跟踪点 | `--target Focus --diameter 1.84`，Focus 是空物体 |
| 角色头部骨骼原点 | `--target Rig --bone Head --diameter 0.4 --subject-mesh Face` |

- 直径使用场景单位。网格默认取首帧世界包围盒最长边，之后跟踪中心并锁定参考尺寸。用 `--diameter` 明确指定，避免道具影响取景。根集合名称也可从清单复制。新相机自定义属性 `inkbeat_shot` 保存拍摄参数，`inspect` 返回 `active_shot`。
- `--start` 使用文件内帧号，省略时取场景首帧。`--duration 4s` 和 `--duration 8b --bpm 120` 等长。按实际帧率取整，片尾多写一个衔接关键帧。
- `--camera` 和 `--composition` 可写完整 ID 或省去分类。查 `sh inkbeat.sh catalog camera/dolly-zoom` 得到参数，把 `end_lens` 写成 `--end-lens 85`。三分构图简写 `thirds-left`、`thirds-right` 的默认高度都是 0.5。
- 结果保存为新工程，原文件保持不动。已有切镜时，用 `apply --range 12:83` 在副本里保留多镜头时间线，结束后恢复原机位。明确要单独试拍才加 `--single-take`。用 `update --shot` 重算已有机位，`--sequence` 串联多段运镜。见[局部重拍](blender-kit.md#局部重拍)。
- 返回 JSON 的 `visibility` 给出中心射线异常与遮挡物名称。角色自身的其他网格可用多个 `--subject-mesh` 声明。确认是计划内遮挡后使用 `--allow-occlusion 12:18`。详见[检查边界](review.md)。`apply` 与 `preview` 可独立执行，方便多轮调整后再渲染。

## 通过 Blender Python 编排镜头

在仓库根目录运行。Linux 把第一行替换成 `BLENDER=blender`。

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/blender_check.py
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/blender_camera.py -- Cube out/camera.blend
```

[示例](../examples/blender_camera.py)以默认立方体为主体。打开新文件后切到相机视图，播放 4 秒。场景里保留原始相机，名为 Inkbeat 的新相机有位置、四元数和焦距关键帧。示例把副本活动相机和播放范围切到新镜头，输出路径必须未被占用。

使用自己的文件时，把 Hero 换成已有网格对象名称。

```sh
"$BLENDER" -b --disable-autoexec studio.blend --python-exit-code 1 -P examples/blender_camera.py -- Hero out/hero-preview.blend
```

在 Blender 自带的 Python 中导入仓库后，可以改用其他运镜。下面的调用只新建相机，不保存文件，也不切换活动相机。

```python
import bpy
from inkbeat import camera, composition
from inkbeat.blender import bounds, bake_camera

hero = bpy.context.scene.objects["Hero"]
path = camera.orbit(bounds(hero), duration=8, degrees=75,
                    framing=composition.full(fill=0.65))
new_camera = bake_camera(path, follow=hero, bpm=120)
```

参考直径取当前帧世界包围盒的最长边。`follow` 逐帧跟随已求值网格的包围盒中心，保持初始参考尺寸。也可以传入无参函数，每帧返回一个 Target，例如 `follow=lambda: mesh_bounds(parts)`，其中 `mesh_bounds` 从 `inkbeat.blender` 导入。形变、遮挡、相机穿模和镜头标记切换需要人工复核。最末端补一帧姿态给下一镜接续。原生场景的最终材质和照明由 Blender 工程决定。

## 可选的轻量预演与网格导出

以下流程使用完整源码里的 `inkbeat.portable`，仅在需要自定义几何测试或剪影示例时使用。

导出脚本在 Blender 内运行，使用当前场景中指定的一个网格物体。每帧取修改器和骨骼变形计算后的三角形，乘上物体世界矩阵，保存顶点与面索引。原始 .blend 不会被保存或修改。示例中的路径都相对仓库根目录。

## 先验证一帧

macOS 可以直接使用应用里的可执行文件。其他系统将第一行改为 `BLENDER=blender`。

```bash
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P tools/export_blender.py -- Cube out/cube.npz
python -m examples.turntable out/cube.npz
```

`out/turntable.mp4` 展示默认立方体的 360° 环绕。替换成自己的文件时，改用下面的命令，把 `Body` 换成对象名称。

```bash
"$BLENDER" -b --disable-autoexec scene.blend --python-exit-code 1 \
  -P tools/export_blender.py -- Body out/body.npz
python -m examples.turntable out/body.npz
```

转台示例会自动居中并缩放。多个物体需要保持原有的相对位置时，各自导出，使用同一个变换矩阵加载。比如身体和前景道具可写成下面这样。

```python
from inkbeat import Camera
from inkbeat.portable import Mesh, Scene

body = Mesh.load("out/body.npz")
prop = Mesh.load("out/prop.npz")
scene = Scene(Camera(target=(0, 0, 1), span=4), lines=[(1, 2)])
scene.add(body, group=1)
scene.add(prop, group=2)
```

## 导出一段变形动画

```bash
"$BLENDER" -b --disable-autoexec scene.blend --python-exit-code 1 \
  -P tools/export_blender.py -- Body out/body --frames 1 120
```

起止帧均包含，文件为 `000001.npz` 到 `000120.npz`。同名缓存会更新。下面假设动作是 30 fps，拍速 120 BPM。先在 Blender 里确认尺度与位置，按需要调整 `target` 和 `span`。

```python
from inkbeat import Camera, Clock
from inkbeat.portable import Mesh, SilhouetteRenderer, Scene, video

clock = Clock(bpm=120, fps=30)

def shot(beat):
    frame = 1 + clock.frame(beat)
    body = Mesh.load(f"out/body/{frame:06d}.npz")
    cam = Camera(target=(0, 0, 1), span=4, az=-90 + 12 * beat)
    return Scene(cam).add(body)

video("out/body.mp4", SilhouetteRenderer(), shot, beats=clock.beat(120), clock=clock)
```

每帧独立保存顶点和索引，适用于拓扑发生变化的网格。大场景建议先试十几帧评估缓存大小。需要交互留白时，将不同部件作为独立 Mesh 导出。脚本不导出骨架、贴图、实例集合或相机。依赖自定义 Python 驱动的场景在禁用自动执行后可能与编辑器中不同，先核对关键帧。

## 已有自己的网格

`Mesh(vertices, faces)` 接受 N×3 的有限浮点坐标和 M×3 从 0 开始的整数三角形索引。坐标系为 Z 轴向上。也可以从其他工具用 `numpy.savez_compressed(path, vertices=vertices, faces=faces)` 导出，再通过 `Mesh.load(path)` 读取。无需安装 Blender。

## 从 Inkbeat 到 Blender Workbench

也可以让 Blender 直接渲染 Inkbeat 提供的相机和网格。这个实验后端依赖 Blender 内置 Python 和可用的图形设备，需让后台进程能在 PATH 中找到 FFmpeg。这里的 `-b` 表示无窗口运行，Workbench 仍需图形设备。

在仓库根目录设置上面的 `BLENDER` 变量，然后执行下面的命令。

```sh
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/workbench.py -- --light FLAT --out out/flat.mp4
```

[示例](../examples/workbench.py)复用星轨仪的 `shot` 和钟声。参数 `--light` 支持 `FLAT`、`STUDIO` 和 `MATCAP`，默认 STUDIO。可加 `--beats 1` 快速检查起始镜头。脚本在临时场景里逐帧构建物体，读取显示变换后的 RGB 并清理场景。适合短预览，大网格和长片会有明显的逐帧构建与临时 PNG 读写开销。

```python
from inkbeat.renderers import WorkbenchRenderer

renderer = WorkbenchRenderer(
    640, 360, light="FLAT",
    palette={0: (0.02, 0.04, 0.08), 1: (0.92, 0.65, 0.27)},
)
```

组号 0 决定背景，未指定的组沿用组 1。颜色是 0 到 1 的线性 RGB。这里重建的是三角网格、物体变换和相机。原始 Blender 材质、灯光与骨骼没有随 NPZ 传入。剪影的 `paper` 组在这里是实际物体，可以给它分配独立的颜色。

### 验证与对照

```sh
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P tests/workbench_check.py
BLENDER="$BLENDER" sh tools/compare.sh
```

第一条检查三种模式的偏心投影和资源清理。在启用仓库 Python 环境后，第二条将相同的八拍镜头分别渲染并合成 `out/comparison/backends.mp4`。只给合成视频保留一条音轨。缺少 GPU 或 Metal 权限时，可独立运行 `python -m examples.orrery` 查看 CPU 剪影。

# 把 Inkbeat 接到 Blender

已有带材质和动作的场景时，可以直接在 Blender 给主体新增一台相机。需要 CPU 预演时再用下面的网格导出流程。Workbench 是从 Inkbeat 的三角网格临时重建彩色预演的另一条路径。

## 给现有场景新增可编辑相机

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

参考直径取当前帧世界包围盒的最长边。`follow` 逐帧跟随已求值网格的包围盒中心，保持初始参考尺寸。支持一个网格，组合角色可选一个稳定的参考网格。形变、遮挡、相机穿模和镜头标记切换需要人工复核。最末端补一帧姿态给下一镜接续。原生场景的最终材质和照明由 Blender 工程决定。

## 从 Blender 导出模型和动作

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
from inkbeat import Camera, Mesh, Scene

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
from inkbeat import Camera, Clock, Mesh, Renderer, Scene, video

clock = Clock(bpm=120, fps=30)

def shot(beat):
    frame = 1 + clock.frame(beat)
    body = Mesh.load(f"out/body/{frame:06d}.npz")
    cam = Camera(target=(0, 0, 1), span=4, az=-90 + 12 * beat)
    return Scene(cam).add(body)

video("out/body.mp4", Renderer(), shot, beats=clock.beat(120), clock=clock)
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

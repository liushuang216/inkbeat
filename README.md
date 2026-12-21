# Inkbeat

[MITNC-1.0 · MIT + NO CLAUDE](LICENSE) · 源码可用（Source Available）

用 Python 按节拍编排三维动画。写一次镜头函数，即可选择 CPU 黑白剪影或 Blender Workbench 彩色预演，最后用 FFmpeg 导出 MP4。

[快速开始](#先跑一遍) · [模块与开发验证](docs/architecture.md) · [Agent Skill](.agents/skills/inkbeat/SKILL.md) · [Roadmap](ROADMAP.md)

[![同一时刻的剪影、平涂、Studio 和 MatCap](docs/backends.jpg)](docs/backends.mp4)

**[播放四格对照样片](docs/backends.mp4)** · 4 秒，120 BPM。左上为剪影，右上为平涂，左下为 Studio，右下为 MatCap。四格共用[星轨仪镜头](examples/orrery.py)和拍位。参阅 [Blender 运行说明](docs/blender.md) 可在本地复现。

[![星轨仪，月牙前后穿行的行星](docs/orrery.gif)](docs/orrery.mp4)

**星轨仪** · 8 拍 · 120 BPM · [带声音的 720p / 60 fps 版本](docs/orrery.mp4) · [镜头源码](examples/orrery.py)

行星绕着月牙运动，摄影机也沿弧线移动。每一拍强调星芒和音符，轨道运动保持连续。示例几何、动作和钟声都由仓库里的代码生成。

## 先跑一遍

需要 Python 3.10+、C++17 编译器和带 libx264、AAC 的 FFmpeg。核心 Python 依赖只有 NumPy。默认剪影在 CPU 上运行，彩色预演需要 Blender 和图形设备。已在 Apple Silicon、Python 3.12、Apple Clang 和 Blender 5.3.1 上验证。

macOS 可用 `xcode-select --install` 和 `brew install ffmpeg` 补齐工具。Linux 可使用 g++ 和 FFmpeg，目前未实机验证。

```bash
gh repo clone liushuang216/inkbeat
cd inkbeat
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m examples.orrery
```

用已登录的 GitHub CLI 克隆私有库。已在仓库内时从创建虚拟环境开始。用 uv 也可以直接在仓库根目录运行 `uv run python -m examples.orrery`。

打开 **`out/orrery.mp4`**。首次渲染会将 [raster.cpp](inkbeat/renderers/raster.cpp) 编译到 `~/.cache/inkbeat`，后续复用本机缓存。可通过 `CXX` 指定编译器路径，通过 `INKBEAT_CACHE` 指定自己的可写缓存目录。每次成功导出会替换同名 MP4。

| 想看什么 | 在仓库根目录执行 | 输出 |
| --- | --- | --- |
| 最短的双球示例 | `python -m examples.basic` | `out/basic.mp4`，无声 |
| 星轨仪原画质 | `python -m examples.orrery --width 1280 --fps 60 --samples 2` | `out/orrery.mp4` |
| 关掉遮挡留白 | `python -m examples.orrery --no-lines --out out/solid.mp4` | `out/solid.mp4` |
| 钟摆变日出 | `python -m examples.match_cut` | `out/match.mp4` |
| 换自己的音乐 | `python -m examples.orrery --audio music.wav --bpm 138 --out out/music.mp4` | `out/music.mp4` |

音频从开头播放，素材的第一拍应放在第 0 秒。BPM 由你指定，音频原速播放，超出画面的部分截断，较短时补静音。变速歌曲或弱起可在镜头函数里自己映射时间。只想看画面可以加 `--silent`。用 `--help` 查看星轨仪的全部选项。

## 在 Agent 中使用

项目内置 [Inkbeat Skill](.agents/skills/inkbeat/SKILL.md)。在支持项目 Skill 的客户端打开仓库后，可以用下面的请求开始。其他 Agent 可以直接读取这个文件。

> 用 $inkbeat 把钟摆变日出示例的山脊留白减细，保持第 4 拍交接。另存预览，检查切点前后各两帧。

## 写第一个镜头

把下面内容保存成 `my_shot.py`，运行 `python my_shot.py`。这是 [basic.py](examples/basic.py) 的核心。

```python
from inkbeat import Camera, Clock, Renderer, Scene, move, rotate, scale, sphere, video

ball = sphere()

def shot(beat):
    scene = Scene(Camera(az=-90 + 9 * beat, el=12), lines=[(1, 2)])
    scene.add(ball)
    orbit = rotate(z=90 * beat) @ move(1.48, 0, 0)
    scene.add(ball, orbit @ scale(0.35), group=2)
    return scene

video("out/basic.mp4", Renderer(pen=3), shot, beats=8, clock=Clock(bpm=120))
```

- **时间**用拍表示。120 BPM 时 8 拍是 4 秒。每帧按绝对时间求小数拍，轨道每拍转 90°，相机每拍转 9°。改为 `rotate(z=45 * beat)`，小球就会在 8 拍内绕一圈。
- **空间**采用 Z 轴向上，默认相机从负 Y 看向原点。矩阵从右向左作用。这里先缩放小球，再移到轨道上，最后绕世界原点旋转。
- **构图**用 `Camera(span=6, az=-90, el=0, roll=0, lens=38, anchor=(.5,.5))` 控制。角度用度数，`span` 是目标平面的可见宽度，`lens` 对应 36 mm 画幅宽度下的焦距。设置 `anchor=(.33,.5)` 可把目标放在画面左三分之一处。
- **质量**用 `Renderer(1280, 720, ss=2, pen=3)` 控制。每个像素取 2×2 个空间样本，白边约 3 像素。给 `video` 传 `samples=2` 可增加时间采样，用于高速动作。输出视频的宽高必须是偶数。竖屏需同步指定 `Camera(aspect=9/16)` 与 `Renderer(540, 960)`。

## 让黑色物体在重叠时仍然可读

![同一帧，左边是纯黑剪影，右边只给前球遮挡后球的部分留白](docs/lines.png)

左边的两球连成一块。右边加了 `lines=[(1, 2)]`，白线只落在被 2 组遮住的 1 组边缘。两球分开后，线会消失。渲染器先用深度缓冲找出每个采样点最近的三角形，再检查相邻可见分组和深度，因此调换提交顺序也能保持前后关系。

- `group=1..255` 是物体分组，0 留给背景。相同分组会自然合并。
- `lines=[(1, 2), (2, 1)]` 表示前后关系交换时，两种方向都允许留白。细配件可以直接与主体同组。
- `paper=[4]` 让 4 组显示为纸色，同时保留遮挡。星轨仪用它从圆面中切出月牙。设置 `invert=True` 反转整个场景。

## 在同一拍，换掉整个场景

[![钟摆变成山间太阳](docs/match.gif)](docs/match.mp4)

**钟摆与日出** · [带声音的短片](docs/match.mp4) · [镜头源码](examples/match_cut.py)

在 `beat=4`，第一台相机拍到的摆锤变成第二台相机里的太阳。两边都使用正对各自镜头的圆片。把摆锤的世界坐标和半径交给新相机即可求出太阳的起始位置和半径。

```python
new_center, new_radius = new_camera.match(old_camera, old_center, old_radius)
```

这个计算会保留圆心的屏幕位置和投影半径。两个镜头的长宽比需要一致。任意立体物体还要匹配朝向、轮廓和速度。示例通过收起吊线、把刻度移出画面、再拉开前后景来完成交接。测试会把两边交接时刻的灰度帧逐像素对比。

## 将多个镜头交给 Director

```python
from examples.match_cut import swing, sunrise
from inkbeat import Director, Renderer, Shot, video

film = Director(Shot("pendulum", 0, swing), Shot("sunrise", 4, sunrise))
assert film.at(4).name == "sunrise"
video("out/two-shots.mp4", Renderer(), film, beats=8)
```

镜头函数收到的是全片绝对拍位。第 4 拍属于第二镜，函数收到的仍然是 4。可以通过 `film(4.5)` 单独取景。原有的单镜头函数与 `Renderer()` 用法继续支持。

## 再往下做

- [动画编排和剪影渲染分别改哪里](docs/architecture.md)
- [导入 Blender 的模型和动作](docs/blender.md) · [导出脚本](tools/export_blender.py) · [转台示例](examples/turntable.py)
- [动画](inkbeat/animation.py) · [相机](inkbeat/camera.py) · [节拍](inkbeat/timeline.py) · [基础几何](inkbeat/mesh.py) · [后端接口](inkbeat/renderers/__init__.py) · [视频输出](inkbeat/video.py)
- 要按拍设置镜头关键帧，可在 `shot(beat)` 里写 `az, span = track(beat, [(0,-90,7), (3,-30,5), (8,20,8)])`，然后把两个值传入 `Camera`。从 `inkbeat` 导入 `track`，它使用三次插值，区间外保持首尾值。
- 只需要单帧时，`Renderer().render(shot(2.5))` 会返回形状为 `(height, width)` 的 uint8 灰度数组。批量渲染直接向 FFmpeg 传帧，无需落盘图像序列。
- 在仓库根目录运行 `python -m unittest discover -s tests -v`。视频测试需要 ffprobe。用 `sh tools/previews.sh` 可重建剪影预览，会写入 `docs/`。四格对照另用 `sh tools/compare.sh` 生成到 `out/comparison/`。

### 适用范围

Inkbeat 适合反复调整机位、空间遮挡和音乐节奏。当前支持不透明三角网格、指定 BPM、手工编排和单音轨。分段缓存、自动节拍检测、骨骼绑定及完整材质管线仍在[规划](ROADMAP.md)中。仓库只包含通用代码和原创演示，未打包原片工程、角色模型或歌曲。

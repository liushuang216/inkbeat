# 光庭 · 同一段行走，三种运镜

[播放 12 秒样片](sun-court.mp4) · [打开本地对照页](sun-court.html) · [查看三组参数](../examples/sun_court.py#L8)

![同一位橙衣人从柱廊经过的三个视角](sun-court.jpg)

下载仓库后，在浏览器中打开 `docs/sun-court.html`。请让 `sun-court.mp4` 和 `sun-court-poses.js` 留在同一目录。暂停在迈步的某一帧，按 **1、2、3** 切换机位。空格播放或暂停，左右方向键逐帧查看。“连播”可切换为单镜循环。

| 时间 | Inkbeat 手法 | 观察重点 |
| --- | --- | --- |
| 0–4 秒 | `camera.orbit` · 31 mm | 绕行 162°，前排立柱和后排台阶的视差随角度变化。 |
| 4–8 秒 | `camera.crane_up` · 26 mm | 从步道上方 0.28 m 升到 4.75 m，观察人物脚下、水池和影子的相对位置。 |
| 8–12 秒 | `camera.dolly_zoom` · 17 → 88 mm | 机距从 2.05 m 增到约 10.59 m，圆门在人物身后放大。 |

每次拍摄都从同一帧起步。三台虚拟摄影机共用 96 帧的行走动画，24 fps，每镜 8 拍，120 BPM 用于换算时间。样片无声。视场示意以随人物匀速移动的跟踪点为原点，环绕和变焦从上方看，升镜从侧面看。机距是到跟踪点的直线距离，机高以步道为零点。每张图独立缩放。

## 把镜头用到自己的场景

在可导入 Inkbeat 的 Blender Python 环境中，把 `Focus` 换成场景里跟着角色移动的小网格对象。它的世界包围盒中心应在理想取景中心，设为渲染不可见。用独立参考点，可以让人物自然地上下起伏。

```python
import bpy
from inkbeat import Target, camera, composition
from inkbeat.blender import bake_camera

scene = bpy.context.scene
focus = scene.objects["Focus"]
move = camera.dolly_zoom(
    Target(diameter=1.84), duration=8, framing=composition.center(fill=0.755),
    lens=17, end_lens=88, az=-90,
)
scene.camera = bake_camera(move, follow=focus, bpm=120, name="Dolly zoom")
```

变焦保持跟踪点所在平面的取景范围。步幅、头盔、手脚离相机的远近仍在变化。想试温和的版本，可以只把 `end_lens` 改为 50，再检查背景放大幅度。

## 从公开模型复现

本例使用 [KinemIQ Free Game Animations](https://huggingface.co/datasets/Kinemiq/free-game-animations) 的 CC0 人偶和 Quaternius 步行动作。示例脚本给人偶配了头盔和运动服，用 Blender 几何体搭建石柱、圆门、步道和水池。Inkbeat 生成相机关键帧，Cycles 计算光照、景深、反射和运动模糊。脚本使用 Blender 5.3 的动作数据接口，在 Blender 5.3.1 验证。

从仓库根目录运行，使用新的输出目录。准备脚本校验示例包，再按骨骼名绑定其中的 `Walk_forwards`。它只处理这份已知的 GLB 包。

```sh
mkdir -p out/court
curl -fLsS 'https://huggingface.co/datasets/Kinemiq/free-game-animations/resolve/main/KinemIQ_Free_Animations_CC0_GLB.zip' -o out/court/kinemiq.zip
python3 examples/prepare_walk.py out/court/kinemiq.zip out/court/walk.glb

BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
dst=out/court/render
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/sun_court.py -- out/court/walk.glb "$dst" --samples 6 --percent 75 --render
```

Linux 上可设 `BLENDER=blender`。Apple Silicon 可追加 `--metal`。用 `--test` 替换 `--render` 只渲染每镜的首、中、尾帧。省略这两个选项就只生成工程和轨迹。工程保留 CPU 设置以便跨设备打开。

打开输出目录里的 `Sun Court.blend`，在场景属性中将活动相机选为 `01 Orbit`、`02 Crane` 或 `03 Dolly zoom`。第 0–95 帧是播放区间，第 96 帧保留终点关键帧。按小键盘 0 可切换相机视图，F12 查看 Cycles 渲染。

### 合成视频并打开本地对照页

渲染完整的三组帧后，在同一个终端中用 FFmpeg 合成。

```sh
ffmpeg -hide_banner -loglevel error -n \
  -framerate 24 -i "$dst/cam1/frame_%04d.jpg" \
  -framerate 24 -i "$dst/cam2/frame_%04d.jpg" \
  -framerate 24 -i "$dst/cam3/frame_%04d.jpg" \
  -filter_complex '[0:v][1:v][2:v]concat=n=3:v=1:a=0,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p' \
  -r 24 -c:v libx264 -crf 16 -preset medium -colorspace bt709 \
  -color_primaries bt709 -color_trc bt709 -movflags +faststart "$dst/sun-court.mp4"
cp docs/sun-court.html "$dst/"
```

用浏览器打开输出目录里的 `sun-court.html`。页面读取从 Blender 相机和跟踪点逐帧导出的坐标及焦距。示意图针对本例三台居中构图的相机设计，更换动作时长、取景方向或镜头种类时需同步调整页面。

## 复现全部手法

[互动播放器](gallery.html) · [32 个单项 MP4](catalog.md) · [四种转场连播](court-montage.mp4) · [头盔三镜对照](lenses.mp4) · [连续运镜](court-reveal.mp4)

这套短片共用上面的 `walk.glb`、柱廊、步道、水池和灯光。单项每条 96 帧，512 × 288。原始三镜的缩小版沿用已验收的 960 × 540 帧。重新渲染时，采样数与设备可能造成细节差异。

### 选择一个手法

从仓库根目录执行。默认只输出 `camera.blend`，带有可编辑的相机和名为 `Inkbeat.court.json` 的参数文本。转场的两台相机在第 48 帧通过时间线标记切换。F12 可查看材质、灯光和实际画面。

```sh
export BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/court_gallery.py -- out/court/walk.glb out/court/projects \
  --use camera/orbit composition/thirds transition/motion
```

省去 `--use` 和后面的 ID 可生成全部 32 个工程。追加 `--test` 可抽帧检查，`--render` 渲染完整 JPEG 帧序列。这两种模式下可加 `--save` 同时保存工程。Apple Silicon 可选 `--metal`。请选新的工程目录，避免盖掉已经调整过的文件。

### 修改下载的参数

在播放器中选一条，点“光庭参数”，保存到仓库根目录。下面以 `camera-orbit.court.json` 为例。可以将 `plan.camera.degrees` 从 162 改成 90，观察机位如何从前侧转至接近侧面。每条配置固定布景和手法，修改数值参数即可。要更换主体或手法，请从对应的示例开始。

```sh
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/court_gallery.py -- out/court/walk.glb out/court/edited \
  --recipe camera-orbit.court.json --save --render
ffmpeg -framerate 24 -i out/court/edited/camera-orbit/frame_%04d.jpg \
  -c:v libx264 -pix_fmt yuv420p -crf 17 -movflags +faststart out/court/orbit.mp4
```

播放器的“轻量预演 JSON”由 `inkbeat render` 读取，使用[轻量布景](portable.md)。在 `inkbeat catalog --json` 中，`court` 对应三维样片参数，`shots` 对应轻量预演。

### 布景、运动和切点

- `walk` 让摄影机跟随平稳的行走参考点，保留头部的自然起伏。`helmet` 将参考点抬高到头盔附近。`fixed` 和 `departure` 把参考点留在世界坐标中，便于区分相机移动和人物移动。
- `plinth` 把同一顶头盔从静止骨架上取下放上展台。转台和悬浮由 Inkbeat 物体变换驱动。冲击停顿对骨骼、脚底高度、跟踪点、相机和焦距应用同一条时间曲线。
- `pair` 的两个镜头各 4 拍。耳罩与钟面用圆心和直径匹配。钟针与风叶用旋转的金色尖端匹配，三片叶的开合及转轴由场景代码编排。遮挡物在两台相机局部坐标内分别生成，避免跨切点的运动模糊。甩镜在切点两边沿同方向转动。
- [所有参数](../inkbeat/projects/court.json) · [机位与导出](../examples/court_gallery.py) · [动作与重映射](../examples/court_props.py) · [转场标记和布景](../examples/court_edits.py)

### 维护仓库样片

以下命令会更新仓库中的预览。只重拍一个分类可加 `--prefix composition/`。可选 `--frames out/court/cache` 保留渲染帧以便再次编码。只传 `--verify` 时会检查已发布影片并刷新静态页面。

```sh
python -m tools.catalog --render --walk out/court/walk.glb
python -m tools.catalog --verify
python -m tools.court_reel
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/court_study.py -- out/court/walk.glb out/court/study
python -m tools.court_reel --study out/court/study
```

要额外生成带手法名的连播视频，请指定支持中文的字体，例如 macOS 上运行 `python -m tools.court_reel --out out/court --reel-font '/System/Library/Fonts/STHeiti Medium.ttc'`。只制作三镜对照和连续运镜也可运行 `sh tools/showcase.sh out/court/walk.glb`。

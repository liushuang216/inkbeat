# Inkbeat

**0.3 Alpha 3 · Blender 参数化运镜工具包**　[English](README.en.md) · [快速上手](docs/blender-kit.md) · [MITNC-1.0](LICENSE)

给一段已经做好的角色动画换个拍法。指定拍谁、人物占多大、镜头走几拍，Inkbeat 计算机位、朝向和焦距，把关键帧写进新的 Blender 工程。布景、角色动作、光影与渲染都交给 Blender。创作者可以直接用命令，也可以让 Agent 按 [Skill](.agents/skills/inkbeat/SKILL.md) 操作。

**[下载 Blender 工具包](https://github.com/liushuang216/inkbeat/releases/download/v0.3.0a3/inkbeat-0.3.0a3-blender.zip)** · [全部发布文件与校验和](https://github.com/liushuang216/inkbeat/releases/tag/v0.3.0a3)

第一次试用请下载上面的工具包，内含 `examples/sun-court.blend`、命令脚本和 Agent Skill。GitHub 自动生成的源码压缩包不含示例工程。

[![《光庭》的行走场景](docs/sun-court.jpg)](docs/blender-dolly-zoom.mp4)

## 给《光庭》改拍一个希区柯克变焦

[看 4 秒实渲](docs/blender-dolly-zoom.mp4) · [看环绕构图的改拍对照](docs/alpha-orbit.mp4) · [浏览全部 32 段案例](docs/catalog.md)

人物向前走，摄影机后退，焦距从 17 mm 拉到 88 mm。人物依然占画面短边约四分之三，背后的圆门逐渐放大。试着只改末端焦距，比较空间压迫感。

安装 Blender 后解压 Blender 工具包，在含 `inkbeat.sh` 的目录运行。实测 macOS 和 Blender 5.3.1。脚本使用 Blender 内置 Python、NumPy 和视频编码器，免装插件、外部 Python 环境和 FFmpeg。源码仓库可直接使用自己的文件，或[从头搭建光庭](docs/sun-court.md)。

```sh
sh inkbeat.sh doctor
sh inkbeat.sh catalog dolly-zoom
sh inkbeat.sh inspect examples/sun-court.blend --report out/objects.json
sh inkbeat.sh apply examples/sun-court.blend \
  --target "Tracking reference" --subject-mesh SuperHero_Male --diameter 1.84 \
  --camera dolly-zoom --lens 17 --end-lens 88 --az -90 --fill 0.755 \
  --duration 4s -o out/zoom.blend --report out/shot.json
sh inkbeat.sh preview out/zoom.blend --engine cycles --width 640 -o out/zoom.mp4
```

打开 `out/zoom.blend`，切到相机视图播放第 0–95 帧。原工程保留，副本使用新相机与播放范围。预览为无声 MP4，跳过合成器和视频序列编辑器。

## 只重拍中间三秒

[看原镜头和重拍对照](docs/blender-retake.mp4) · [三段运镜参数](examples/sequence.json) · [时间线与更新规则](docs/blender-kit.md#局部重拍)

《光庭》共有 96 帧。保留开头和结尾各 12 帧，中间用同一台相机完成弧线推进、希区柯克变焦和拉远。再把第二段的终点焦距从 64 mm 改成 82 mm，第三段继承新焦距。

```sh
sh inkbeat.sh apply examples/sun-court.blend --range 12:83 --name Reveal \
  --target "Tracking reference" --diameter 1.84 --subject-mesh SuperHero_Male \
  --sequence examples/sequence.json -o out/retake.blend
sh inkbeat.sh update out/retake.blend --shot Reveal --segment 2 --end-lens 82 \
  -o out/retake-82.blend --report out/retake-82.json
sh inkbeat.sh preview out/retake-82.blend --engine cycles --width 480 -o out/review.mp4
```

`--range` 含首尾两帧。已有切镜的工程须指定范围，只有明确加 `--single-take` 才会在副本里解除全部相机绑定。用 `inspect` 的 `bindings` 查切镜，按 `shots` 中的相机名更新。普通单段镜头更新时省去 `--segment`。每次输出到新路径。

## 换成自己的工程

```sh
sh inkbeat.sh inspect actor.glb
sh inkbeat.sh catalog orbit
sh inkbeat.sh apply actor.glb --target Hero --camera orbit --degrees 100 --composition thirds-left --duration 8b --bpm 120 -o out/orbit.blend
sh inkbeat.sh preview out/orbit.blend --engine workbench -o out/orbit.mp4
```

把 Hero 换成实际的网格名。`.blend` 直接使用活动场景，`.glb` 导入空场景。没有灯光时可用 Workbench 的工作室照明检查构图。只使用可信文件，自动执行默认关闭。可跟拍网格、集合、空物体或骨骼，参数与 Windows 调用见[快速上手](docs/blender-kit.md)。

**主体会动时**，固定机位、定机变焦和甩镜默认锁定首帧机位。用 `--tracking follow` 可以改成跟拍。若动作短于镜头，默认提示实际动作范围。用 `--animation trim` 裁短镜头，步态循环可用 `--animation loop --root-bone pelvis`，其中 pelvis 应替换成实际记录位移的骨骼名。[查看用法与限制](docs/blender-kit.md#动作比镜头短时)

**工具包直接提供 15 种运镜和 10 种构图。** 另外 7 段案例展示物体动画、节奏和双镜头交接，依赖示例布景与动作编排。比如对齐两段运动，需要创作者指定两边各跟踪哪个点。

[Blender 工作流](docs/blender.md) · [审片与遮挡检查](docs/review.md) · [Agent Skill](.agents/skills/inkbeat/SKILL.md) · [架构](docs/architecture.md) · [Roadmap](ROADMAP.md)

**《光庭》**　[12 秒三镜样片](docs/sun-court.mp4) · [本地互动对照](docs/sun-court.html) · [获取 CC0 人偶并复现](docs/sun-court.md) · [镜头参数](examples/sun_court.py#L8)

## 在同一个三维场景里比较 32 种手法

[打开本地播放器](docs/gallery.html) · [按名称直接播放](docs/catalog.md) · [下载参数后重新拍摄](docs/sun-court.md#复现全部手法)

在浏览器里打开 `docs/gallery.html`，保留旁边的 `clips/`。暂停在人物迈步的一帧，换成另一个镜头，观察圆门、柱子和倒影。可切换半速、三分线、逐帧查看。转场提供“看切点”按钮。GitHub 网页上可从[目录](docs/catalog.md)进入单条 MP4。

| 想看什么 | 示例 |
| --- | --- |
| 机位移动和镜头变焦 | [固定机位](docs/clips/camera-still.mp4) · [推镜](docs/clips/camera-dolly-in.mp4) · [定机变焦](docs/clips/camera-zoom.mp4) |
| 同一段步态的不同构图 | [全景](docs/clips/composition-full.mp4) · [中景](docs/clips/composition-medium.mp4) · [头盔特写](docs/clips/composition-close-up.mp4) |
| 物体运动 | [头盔转台](docs/clips/motion-turntable.mp4) · [悬浮](docs/clips/motion-hover.mp4) |
| 半拍停顿 | [人物和摄影机同时停下再继续](docs/clips/rhythm-impact-hold.mp4) |

[![头盔耳罩、钟面、风轮与步道](docs/court-montage.jpg)](docs/court-montage.mp4)

**[播放《光庭》四种转场连播](docs/court-montage.mp4)**　五个镜头共 10 秒。每个单项示例包含前后各 2 秒，连播时让相邻两段共用同一个镜头。

| 切点 | 单独播放 | 如何交接 |
| --- | --- | --- |
| 2 秒 | [投影匹配](docs/clips/transition-projection.mp4) | 头盔的耳罩推近，圆形外沿与钟面重合。 |
| 4 秒 | [运动标记匹配](docs/clips/transition-motion.mp4) | 钟针的金色尖端继续旋转，另外两片风叶从后面展开。 |
| 6 秒 | [遮挡转场](docs/clips/transition-occlusion.mp4) | 柱子横穿镜头，在遮满时从风轮切到人物侧面。 |
| 8 秒 | [甩镜衔接](docs/clips/transition-whip-pan.mp4) | 沿行走方向甩出，减速回到圆门前的人物。 |

[![头盔的希区柯克变焦、定机变焦和推镜对照](docs/lenses.gif)](docs/lenses.mp4)

**[同起点三镜对照](docs/lenses.mp4)**　头盔放在固定展台上，三台相机同机位、同构图、同为 28 mm。左边后退并拉长焦距，中间原地变焦，右边保持焦距向前推。中间与右边最终参考平面的取景范围相同，可以比较背景和头盔边缘的透视差。

**[连续运镜](docs/court-reveal.mp4)**　8 秒内用同一台相机拍头盔，依次做弧线推进、希区柯克变焦、短暂停顿和拉远。[镜头代码](examples/court_study.py)

## 在 Blender 里拍摄《光庭》

按[素材步骤](docs/sun-court.md)准备好 `out/court/walk.glb`，在仓库根目录执行。下面的命令会生成带相机和关键帧的可编辑工程。

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/court_gallery.py -- out/court/walk.glb out/court/first --use camera/orbit
```

把 `camera/orbit` 换成 `transition/motion` 可查看指针与风叶的双镜头工程。场景脚本布置道具和动作，Inkbeat 对齐标记的投影位置、尺寸与运动速度。修改配对、造型和旋转方向时仍需复核整个轮廓。

## 可选的 Python 开发与轻量预演

完整源码和试用包提供 Python SDK、离线播放器及额外的几何测试。轻量场景与 CPU 渲染的入口是 `inkbeat.portable`。只使用 Blender 工具包时可以跳过本节。

[轻量预演示例](docs/portable.md)包括镜头衔接、连续运镜和剪影渲染。

播放器里的 **光庭参数** 用于 [Blender 原生场景](docs/sun-court.md#复现全部手法)。另一个入口 **轻量预演 JSON** 可直接交给下面的 CLI，使用独立的简化布景，适合先试数值。

从仓库安装需要 Python 3.10+ 和 NumPy。CPU 出片需要 C++17 编译器和带 libx264 的 FFmpeg，审片还需要 ffprobe。macOS 可使用 Xcode Command Line Tools 和 Homebrew 的 ffmpeg。轻量预演可独立运行。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
inkbeat doctor
inkbeat catalog camera/dolly-zoom
inkbeat init out/first --use camera/dolly-zoom
inkbeat validate out/first
inkbeat render out/first -o out/first/preview.mp4
inkbeat check out/first out/first/preview.mp4
```

打开 `out/first/preview.mp4`。第一次 CPU 渲染会编译并缓存[光栅化代码](inkbeat/renderers/raster.cpp)。`CXX` 指定编译器，`INKBEAT_CACHE` 可改写默认缓存目录 `~/.cache/inkbeat`。`init` 拒绝覆盖已有配置。成功导出会替换同名 MP4。

试着把 `out/first/shot.json` 里的 `end_lens` 改成 `24` 再渲染，观察远景向相反方向变化。将 `size` 改成 `[540, 960]` 可以试竖屏。`fill` 指主体参考直径占画面短边的比例。

## 用 Python 创建轻量三维场景

```python
from inkbeat import Target, camera, composition, move, scale
from inkbeat.portable import Project, Scene, sphere

hero = Target(center=(0, 0, 0), diameter=2)
path = camera.dolly_zoom(hero, duration=8, lens=35, end_lens=85,
                         framing=composition.center(fill=0.52))
ball = sphere()

def shot(beat):
    scene = Scene(path(beat), subject=hero)
    scene.add(ball, group=1)
    scene.add(ball, move(3, 7, 1) @ scale(0.8), group=2)
    return scene

film = Project(shot, beats=8)
film.render("out/my-shot.mp4", style="poster")
```

`path(beat)` 返回真正的透视相机。`duration` 以拍为单位。默认 120 BPM、24 fps。改变 `end_lens` 时保持的是主体中心所在平面的投影尺度。厚物体、遮挡和非正面轮廓仍需审片。[对照示例](examples/lens_study.py)展示如何给同一个场景更换拍法。

把脚本里的成片对象命名为 `project`，可通过 CLI 运行自己写的场景。仅对可信脚本使用 `--python`，它会执行文件顶层代码。

```sh
inkbeat validate --python examples/lens_study.py
inkbeat render --python examples/lens_study.py -o out/study.mp4
inkbeat check --python examples/lens_study.py out/study.mp4
```

## 选择工作流

| 你手上有什么 | 从哪里开始 |
| --- | --- |
| 一个拍摄想法 | [离线手法库](docs/gallery.html)、`sh inkbeat.sh catalog 环绕` |
| 自己的动作与场景 | [Python SDK](docs/guide.md)、[镜头交接示例](examples/match_cut.py)、[星轨仪](examples/orrery.py) |
| 已经做好的 Blender 工程 | [直接给物体绑定新机位并另存副本](docs/blender.md)，或导出网格给 CPU |
| 对 Agent 的创意要求 | [项目 Skill](.agents/skills/inkbeat/SKILL.md) 按意图检索预设，编排、渲染、检查 |
| 希望增加新手法 | [贡献指南](CONTRIBUTING.md)、[模块边界](docs/architecture.md)、[设计参考](docs/references.md) |

## 许可

源码可用，采用 [MITNC-1.0 · MIT + NO CLAUDE](LICENSE)。《光庭》的人偶和行走动作使用 [KinemIQ 与 Quaternius 的 CC0 素材](https://huggingface.co/datasets/Kinemiq/free-game-animations)。场景和道具由示例代码搭建。引入自己的音乐、模型和贴图时，请核对相应授权。

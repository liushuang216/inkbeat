# Inkbeat

**Programmable Cinematography & Animation Toolkit**

给开发者和 AI Agent 的可编程影视创作工具库。选一个拍摄手法，告诉它拍谁、放在画面哪里、用几拍完成。用 Python 组合机位、动作、转场和节奏，再用同一份编排输出不同风格，或把运镜交给 Blender 继续精修。

[浏览 32 个手法](docs/catalog.md) · [入门与参数](docs/guide.md) · [Blender](docs/blender.md) · [Agent Skill](.agents/skills/inkbeat/SKILL.md) · [架构](docs/architecture.md) · [Roadmap](ROADMAP.md)

[![《逐日》从海面落日、火车、车轮到双翼飞机和海上灯塔](docs/montage.jpg)](docs/montage.mp4)

**《逐日》**　[彩色版](docs/montage.mp4) · [黑白剪影版](docs/montage-ink.mp4) · [可编辑的五镜编排](inkbeat/projects/montage.json) · [配乐与导出](examples/montage.py)

15 秒，120 BPM，每 6 拍换一景。先盯住太阳，再看车轮上的曲柄。两版使用同一组机位、动作和音乐。

| 切点 | 单独播放 | 画面如何衔接 |
| --- | --- | --- |
| 3 秒 | [形状匹配](docs/clips/transition-match-shape.mp4) | 金属圈收住落日，相机拉开，圆心变成车灯 |
| 6 秒 | [遮挡转场](docs/clips/transition-occlusion.mp4) | 桥柱擦过镜头，露出列车侧面 |
| 9 秒 | [动作匹配](docs/clips/transition-match-motion.mp4) | 车轮上的曲柄接成桨尖，运动方向和速度延续 |
| 12 秒 | [甩镜衔接](docs/clips/transition-whip-pan.mp4) | 顺着飞机扫过海面，减速落到灯塔 |

[![三个镜头左起分别为希区柯克变焦、定机变焦、推镜](docs/lenses.gif)](docs/lenses.mp4)

**[播放三镜对照](docs/lenses.mp4)**　同一个星盘，三个镜头都从 35 mm 开始。左边星盘的基准圆保持大小，远山和太阳靠近。中间镜头站在原地变焦。右边摄影机向前走，星盘最终和中间一样大，背景的比例却不同。

## 先看，再动手

在本地用浏览器打开 [docs/gallery.html](docs/gallery.html)，保留旁边的 `clips/`。可以搜索“压迫”“留白”“环绕”，播放 4 秒预览、查看参数和下载 `shot.json`。GitHub 网页上用[手法目录](docs/catalog.md)直接点开视频。

从仓库安装需要 Python 3.10+ 和 NumPy。CPU 出片需要 C++17 编译器和带 libx264 的 FFmpeg，审片还需要 ffprobe。macOS 可使用 Xcode Command Line Tools 和 Homebrew 的 ffmpeg。常规安装无需 Blender、Node、模型服务或 API 密钥。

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

## 试一处转场

```sh
inkbeat catalog transition/
inkbeat init out/pair --use transition/match-motion
inkbeat validate out/pair
inkbeat render out/pair -o out/pair.mp4
inkbeat init out/journey --template montage
inkbeat render out/journey --preset draft -o out/journey.mp4
```

前一份配置只有车轮和飞机。将第二镜的 `transition.window` 从 `0.8` 改成 `1.5`，比较摄影机回到原轨迹所需的时间。后一份包含完整五镜。[使用指南](docs/guide.md)解释如何标记自己的动作、读取切点误差和判断出画警告。

从源码仓库执行 `python -m examples.montage` 或 `python -m examples.montage --ink`，分别生成带原创配乐的 `out/montage.mp4` 和 `out/montage-ink.mp4`。脚本读取内置模板。CLI 可渲染你修改后的 JSON，默认静音。

## 一次编排，多种呈现

[![星盘从山谷上方出现，弧线推进接变焦，再拉远](docs/reveal.jpg)](docs/reveal.mp4)

**[播放《星盘》带声样片](docs/reveal.mp4)**　16 拍，8 秒。[三段机位](inkbeat/projects/reveal.json)依次用 6 拍弧线推进、6 拍希区柯克变焦、4 拍短暂停顿和拉远。两个交接点的相机、焦距和物体位置连续。[声音与导出脚本](examples/reveal.py)用合成钟声标注乐句。

```sh
inkbeat init out/film --template reveal
inkbeat render out/film --style dawn --preset draft -o out/dawn.mp4
inkbeat render out/film --style silhouette --preset preview -o out/ink.mp4
inkbeat render out/film --backend workbench --light studio -o out/studio.mp4
python -m examples.reveal
```

前两条渲染命令用 CPU。第三条需要可用的 Blender 和图形设备。最后一条生成带声音的 `out/reveal.mp4`。CLI 默认静音，可加 `--audio music.wav`。

## 在自己的三维场景里使用

```python
from inkbeat import Project, Scene, Target, camera, composition, move, sphere, scale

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
| 一个拍摄想法 | [离线手法库](docs/gallery.html)、`inkbeat catalog 环绕`、`inkbeat init` |
| 自己的动作与场景 | [Python SDK](docs/guide.md)、[镜头交接示例](examples/match_cut.py)、[星轨仪](examples/orrery.py) |
| 已经做好的 Blender 工程 | [直接给物体绑定新机位并另存副本](docs/blender.md)，或导出网格给 CPU |
| 对 Agent 的创意要求 | [项目 Skill](.agents/skills/inkbeat/SKILL.md) 按意图检索预设，编排、渲染、检查 |
| 希望增加新手法或后端 | [贡献指南](CONTRIBUTING.md)、[模块边界](docs/architecture.md)、[设计参考](docs/references.md) |

[钟摆转日出](docs/match.mp4) · [星轨仪](docs/orrery.mp4) · [四种外观对照](docs/backends.mp4)

## 范围与许可

当前是开发版。JSON 提供《逐日》的五个场景，以及可替换单个网格的星盘布景，自定义世界使用 Python 或 Blender。音乐使用明确的 BPM 和手工拍位。自动识别乐句、通用骨骼表演和原生 Cycles 成片管线见 [Roadmap](ROADMAP.md)。

源码可用，采用 [MITNC-1.0 · MIT + NO CLAUDE](LICENSE)。示例几何和声音由仓库脚本生成。引入自己的音乐、模型和贴图时，请核对相应授权。

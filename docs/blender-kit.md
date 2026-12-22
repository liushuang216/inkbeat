# Inkbeat 0.3 Alpha 3 · Blender 运镜工具包

在 Blender 里给现成的场景或模型加一个可编辑镜头。指定主体、构图、轨迹和时长，得到带关键帧的新工程。先看包内的 `docs/blender-dolly-zoom.mp4`。四秒内，人物在画面中大小大致不变，背后的圆门逐渐放大。

在 macOS 的 Blender 5.3.1 上验证。使用 Blender 内置的 Python、NumPy 和视频编码器，无需安装插件、pip 包或外部 FFmpeg。只打开可信素材。运行时关闭了脚本自动执行，依赖驱动的动画需要复看。

[下载带《光庭》工程的 Blender 工具包](https://github.com/liushuang216/inkbeat/releases/download/v0.3.0a3/inkbeat-0.3.0a3-blender.zip)。在源码仓库中可使用自己的工程，或按《光庭》制作说明生成示例。

## 第一次拍摄

解压后在含 `inkbeat.sh` 的目录执行。macOS 和 Linux 可用下面的命令。优先查找环境变量 `BLENDER` 指向的程序，然后查找 PATH 中的 blender 和 macOS 默认安装位置。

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

打开 `out/zoom.blend`，切到相机视图播放第 0–95 帧。选中相机 Inkbeat，可以继续改位置、旋转与焦距。把 `--end-lens 88` 改成 `--end-lens 40`，换一组输出路径重跑最后两条命令，比较圆门放大的幅度。每轮都可以从同一源文件重新拍。

Windows 或直接调用 Blender 时，把每条命令的 `sh inkbeat.sh` 换成下方命令中截至 `--` 的部分，必要时使用可执行文件的完整路径。

```sh
blender -b -q --factory-startup --disable-autoexec --python-exit-code 1 -P inkbeat/blender_cli.py -- doctor
```

## 拍自己的模型

源码仓库或未附模型的发行包可以直接从这里开始。对已有灯光、动作和材质的项目用 `.blend`。只有 `.glb` 时，Blender 会将它导入空场景。用 Workbench 的工作室照明检查构图，后续在 Blender 内补布景与灯光。

```sh
sh inkbeat.sh inspect actor.glb
sh inkbeat.sh catalog orbit
sh inkbeat.sh apply actor.glb --target Hero --camera orbit --degrees 100 --composition thirds-left --duration 8b --bpm 120 -o out/orbit.blend
sh inkbeat.sh preview out/orbit.blend --engine workbench -o out/orbit.mp4
```

把 Hero 换成 inspect 返回的网格名称。顶层集合也可以直接传给 `--collection`。检查 `animation_sources` 和 `animations` 中的骨架、动作与 NLA 片段范围。场景播放区间可能比实际动作长。按需用 `--start` 指定第一帧。需要更换动作时可先在 Blender 中选好并另存工程。

## 局部重拍

[对比原镜头与局部重拍](../docs/blender-retake.mp4)。解压版可直接打开包内的 `docs/blender-retake.mp4`。下面以《光庭》24 fps 的 0–95 帧为例。先运行 `inspect`，检查场景帧范围、`bindings` 的相机与标记、`shots` 的全部 Inkbeat 镜头。当前播放帧可能在另一台相机上。

```sh
sh inkbeat.sh apply examples/sun-court.blend --range 12:83 --name Reveal \
  --target "Tracking reference" --diameter 1.84 --subject-mesh SuperHero_Male \
  --sequence examples/sequence.json -o out/retake.blend
sh inkbeat.sh update out/retake.blend --shot Reveal --segment 2 --end-lens 82 \
  -o out/retake-82.blend --report out/retake-82.json
sh inkbeat.sh preview out/retake-82.blend --engine cycles --width 480 -o out/review.mp4
```

`examples/sequence.json` 中的每一项指定一个预设和时长。默认 120 BPM，每段 2 拍共 72 帧，在同一台摄影机上完成。

```json
[
  {"camera": "arc-in", "duration": "2b", "lens": 32, "az": -132, "el": 5, "degrees": 42, "end_fill": 0.76},
  {"camera": "dolly-zoom", "duration": "2b", "end_lens": 64},
  {"camera": "dolly-out", "duration": "2b", "end_fill": 0.65}
]
```

- `apply --range 12:83` 在新副本里只重拍第 12 至 83 帧。区间内原有切镜标记保留名字和位置，绑定改为新相机。必要时在片头、起点和结束后一帧补标记，恢复区间外的原机位。播放范围、预览范围、当前帧和原相机关键帧保留。检查 `marker_edits`、`bindings`、本镜 `frames` 与全片 `scene_frames`。同一帧有多处相机绑定时先在 Blender 里消除歧义。
- 一段运镜直接传 `--camera orbit --degrees 60`。多段传 `--sequence`，各段可以混用 `1s` 和 `2b`。从第二段起继承上一段的机位、朝向、投影和焦距，省略 `az`、`el`、`lens`。允许调整 `end_lens` 等终点。每段按各自预设缓动，接点可有减速。主体在交接时须在画内。整条序列默认跟拍一个目标，固定参考点可选 `--tracking fixed`。
- `--range` 只用于已有 `.blend`，与 `--start`、`--duration`、裁短或循环动作互斥。序列总时长按实际帧率取整后须与区间等长。报告中的 `shot.move_starts` 是各段起点。省略范围时，序列总时长决定试拍时长。
- `update --shot Reveal --segment 2 --end-lens 82` 读取相机中保存的方案，按原帧段重算整条轨迹，后续动作继承新的终点。段号从 1 开始。可用 `--sequence` 换成等长的新序列。更新单段时省略段号，例如 `sh inkbeat.sh update out/zoom.blend --shot Inkbeat --end-lens 40 -o out/shorter.blend`。目标动画改过以后，也可以只指定镜头名重新求值。相机名与切镜绑定不变，毋需原来的 JSON。
- 相机被多个镜头共用、切镜范围变化、相机带约束或检测到保存后的关键帧改动时，改用 `apply --range` 创建新机位，旧机位仍可在 Blender 里编辑。更新不会合并手调关键帧。
- 检查前后切镜可在 `preview` 加 `--range 8:87`。对照 `visibility.events` 复看实拍。若末段退到门后，增大该段 `--end-fill` 可缩短后退距离。

## 固定机位和跟拍

默认 `--tracking auto` 下，`still`、`zoom` 和 `whip-pan` 使用首帧确定机位，主体离开画面仍会触发检查。其他镜头默认跟随主体。用 `--tracking follow` 明确跟拍，或用 `--tracking fixed` 让运镜围绕首帧位置进行。比如人物穿过画面用 `--camera still`，摄影机与人物保持距离一起移动用 `--camera still --tracking follow`。

推镜、弧线推进、拉镜的终点占比分别为起始 `fill` 的 1.5、1.4、0.5 倍。用 `--end-fill` 指定绝对终点。明确要求反向或零位移时会按参数执行，并在报告中提示。

## 动作比镜头短时

| 参数 | 结果 |
| --- | --- |
| `--animation warn` | 默认保留原动作与镜头时长。请求帧超出已知动画范围时给出警告 |
| `--animation keep` | 有意保留原工程的外推方式和停顿，不报告时长差异 |
| `--animation trim` | 将拍摄区间裁到与所选主体动画相交的部分，在裁短的时间内完成全部运镜 |
| `--animation loop` | 复制一个活动动作并添加 Blender 的循环曲线修改器。适用于已经适合首尾衔接的动作 |

例如拍摄原始 KinemIQ 行走 GLB，动作的前进位移记录在 pelvis 骨骼中，可执行下面的命令。这里的 `walk.glb` 指原始素材，包内《光庭》已处理步态，无需再次循环。

```sh
sh inkbeat.sh apply walk.glb --target SuperHero_Male --camera orbit --az -82 --degrees 124 --lens 42 --fill .74 --el 4 --duration 4s --animation loop --root-bone pelvis -o out/walk.blend
```

`--root-bone` 让指定骨骼的水平位移逐周期累加，并消除上下漂移。原地动作可以省略。只支持单个活动动作，位移骨骼需要三个位置通道。混合 NLA、多层动作、已有曲线修改器等复杂情况请先在 Blender 里处理。检查结果依据关键帧和片段的起止范围，无法判断每个中间姿势是否在动。请复看跨步接缝。

`inspect` 的 `active_shot` 可以读回新相机保存的拍摄参数。每次改拍建议用同一源文件，输出到新路径。

| 拍摄选择 | 用法 |
| --- | --- |
| 选择镜头 | `sh inkbeat.sh catalog` 查看 15 个机位手法和 10 个构图预设。参数名里的下划线在命令行写成连字符 |
| 确定主体 | 网格用 `--target Hero`，整组网格用 `--collection Character`，空物体用 `--target Focus --diameter 1.8`，骨骼用 `--target Rig --bone Head --diameter 0.4` |
| 稳定取景 | 选择躯干附近的稳定控制点。`--diameter` 为世界单位，`--fill` 为参考直径占画面短边的比例。真实轮廓会随姿态和透视变化 |
| 明确时长 | `4s` 为 4 秒，`8b --bpm 120` 为 8 拍。按工程帧率计算，不分析歌曲 |
| 审片 | 查看 `warnings` 和 `visibility.events`。网格可检查中心视线，空物体或骨骼需补 `--subject-mesh Body` 才检查遮挡。隐藏的跟踪辅助物应显式配合出镜网格。所有出镜网格都被禁用时报告 `subject_render_disabled`。局部遮挡、透明材质和穿模仍需看画面 |

## 交付与限制

- 工程里已有相机切换时，用 `apply --range` 做局部重拍。只有明确要单独试拍时才加 `--single-take`，该选项在副本中重设播放范围并解除全部相机绑定。外链贴图和库仍须一同保管。
- `preview` 默认渲染该工程的完整帧范围，输出无声 H.264 MP4，跳过合成器和视频序列编辑器。默认 Workbench，Workbench 和 EEVEE 需要可用图形设备。无图形设备且场景已有灯光时用 `--engine cycles`，预览用 CPU 每像素 6 采样。最终渲染在 Blender 中设置。
- `--width` 接受 64 至 4096 之间的偶数。自动保持画面比例。预览不回写工程。工程、视频和 JSON 报告都要使用新文件名。
- 给 Agent 使用时可读取 `.agents/skills/inkbeat/SKILL.md`。每个命令都支持 `--report 新路径.json`，以进程状态和报告为准，Blender 可能向标准输出写日志。

代码许可见包内 LICENSE，采用 MITNC-1.0。《光庭》使用 [KinemIQ 的 CC0 人偶与 Quaternius 步行动作](https://huggingface.co/datasets/Kinemiq/free-game-animations)，布景、服装与摄影由示例制作。

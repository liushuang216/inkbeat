# 审片时能检查什么

| 入口 | 检查内容 | 边界 |
| --- | --- | --- |
| `validate` | 每镜抽样五个时刻，包含两端。检查参考点、参考尺寸和切点误差 | 参考点在画内时，主体仍可能被遮挡 |
| `validate --visibility-group 1` | CPU 逐帧比较组 1 单独出现和加入全场景后的画内像素数 | 不透明三角网格，单采样。要求明确主体组号 |
| `sh inkbeat.sh apply` | 逐帧检查参考中心是否出画、超出裁剪距离、视线先碰到哪个物体 | 基于活动视图层的几何射线。透明材质、仅渲染隐藏、形变边缘和部分遮挡请看实渲帧 |
| `check` | 解码 MP4，核对帧数、帧率、尺寸，报告近乎纯色帧和音轨存在性 | 不判断画面语义、演出或音乐合拍程度 |

## 复现连续 11 帧的遮挡

以下命令在源码目录运行。`--python` 会执行文件，只用于可信脚本。CPU 逐帧检查需要 C++17 编译器，无需编码视频。

~~~sh
inkbeat validate --python examples/occlusion_check.py --visibility-group 1
inkbeat validate --python examples/occlusion_check.py --visibility-group 1 --strict --allow-occlusion 43:53
~~~

[球和挡板](../examples/occlusion_check.py)中球为组 1，挡板为组 2。第一条会报告 `fully_occluded`，从 0 计数的第 43 至 53 帧共 11 帧。第二条把它标记为计划内遮挡，报告保留 `allowed: true`。限用已明确的遮挡时段。重复参数可以指定多个时段。加 `--strict` 后有未处理警告时返回 1，输入错误返回 2。

重复 `--visibility-group` 将多个组作为同一主体计算。分组须为主体专用，预设场景中同色物体可能复用组号。`worst.fraction` 为可见面积除以该组单独出现时的画内面积，完全消失才报告遮挡。缺少组时报告 `group_missing`，单独投影也没有像素时报告 `outside_or_too_small`。这两种情况不能用遮挡豁免。

SDK 可调用 `project.validate(visibility_groups=[1], allow_occlusion=[(43, 53)])`。未指定组号的快速检测不启动光栅器。

## Blender 工程

原生工程使用文件内帧号，两个端点都算在内。比如首帧为 1 时，等价的范围是 `44:54`。报告的 `center_blocked` 表示通向参考中心的射线先碰到其他几何体，`blocker` 记录物体名称。角色拆成多个网格时，可以用 `--subject-mesh` 标记头盔、衣服等。空物体或骨骼在未声明主体网格时仅检查投影，结果中会写明 `center_projection`。

当所有指定出镜网格均无法参与渲染时，会出现 `subject_render_disabled`。工具会检查物体渲染开关、摄影机可见性以及所在集合和视图层。若用隐藏物体定位，请用 `--subject-mesh` 标记实际出镜网格。计划遮挡只豁免中心射线被阻挡的情况。

先看异常段前、中、后三帧。检查构图时保留当前时长和动作，只改一个机位参数，再对比同一组帧。没有警告仍需核对整段画面。

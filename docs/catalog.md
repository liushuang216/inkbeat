# Inkbeat 手法目录

[操作说明](guide.md) · [可离线打开的播放器](gallery.html) · [贡献手法](../CONTRIBUTING.md)

每段 4 秒，120 BPM、24 fps，点击手法名播放。复制任一 ID，运行 `inkbeat init out/study --use ID` 可得到同一编排。

| 手法 | ID | 用途 | 审片时看什么 |
| --- | --- | --- | --- |
| [弧线推进](clips/camera-arc-in.mp4) | `camera/arc-in` | 绕到产品正面，同时缩短拍摄距离。 | 看主体侧面展开是否与推进同向。 |
| [摇臂升镜](clips/camera-crane-up.mp4) | `camera/crane-up` | 沿垂直弧线升高，持续瞄准主体。 | 高机位仍能分辨主体。 |
| [推镜](clips/camera-dolly-in.mp4) | `camera/dolly-in` | 沿视轴接近，把注意力收在主体上。 | 确认推进时前景和远景有视差。 |
| [拉镜](clips/camera-dolly-out.mp4) | `camera/dolly-out` | 从主体退开，揭示环境尺度。 | 最后仍读得清主体。 |
| [希区柯克变焦](clips/camera-dolly-zoom.mp4) | `camera/dolly-zoom` | 主体投影稳定，背景伸缩，表现惊觉或压迫。 | 比较首中尾的焦平面宽度、锚点和远景变化。 |
| [荷兰角](clips/camera-dutch-angle.mp4) | `camera/dutch-angle` | 保持倾斜构图，为静态场面制造不安。 | 画框倾斜后主体仍有重心。 |
| [越顶](clips/camera-flyover.mp4) | `camera/flyover` | 连续越过主体上方，从另一侧看回。 | 经过天顶时画面不能突然翻转。 |
| [手持跟拍](clips/camera-handheld.mp4) | `camera/handheld` | 低幅度复合摆动，跟随每拍更新的目标。 | 乱序取帧不改变振动轨迹。 |
| [环绕](clips/camera-orbit.mp4) | `camera/orbit` | 围绕主体单向旋转，交代不同侧面的关系。 | 观察弧线中点和背面剪影。 |
| [垂直升降](clips/camera-pedestal.mp4) | `camera/pedestal` | 沿画面竖轴升高机位，保持视线水平。 | 水平线方向不变，主体沿垂直方向移动。 |
| [镜头翻滚](clips/camera-roll.mp4) | `camera/roll` | 绕光轴旋转，改变观众的方向感。 | 旋转中心稳定，边缘没有露底。 |
| [固定机位](clips/camera-still.mp4) | `camera/still` | 给表演留下不受镜头运动干扰的时间。 | 固定目标下首尾机位一致。 |
| [横移](clips/camera-truck.mp4) | `camera/truck` | 保持朝向横向移动，用视差揭示空间。 | 前景横穿比远景更快。 |
| [甩镜](clips/camera-whip-pan.mp4) | `camera/whip-pan` | 机位固定，中间快速水平摇摄，留出两端停顿。 | 过中点的方向能接住下一镜。 |
| [定机变焦](clips/camera-zoom.mp4) | `camera/zoom` | 锁住机位，只改变视场角。 | 居中时机位固定，背景和主体等比变化。 |
| [居中](clips/composition-center.mp4) | `composition/center` | 用对称空间强调单个主体。 | 检查中心轴是否与布景对齐。 |
| [特写](clips/composition-close-up.mp4) | `composition/close-up` | 靠近选定细节，允许主体越过画框。 | 检查边缘裁切与前后遮挡。 |
| [指定锚点](clips/composition-custom.mp4) | `composition/custom` | 把交接点精确放在归一化屏幕坐标。 | 核对横竖画幅和投影中心。 |
| [对角线起点](clips/composition-diagonal.mp4) | `composition/diagonal` | 让主体从左下角引导视线走向右上。 | 下一动作朝对角留白展开。 |
| [全景](clips/composition-full.mp4) | `composition/full` | 看清完整轮廓和动作落点。 | 上下沿留出运动余量。 |
| [头顶留空](clips/composition-headroom.mp4) | `composition/headroom` | 主体重心下移，为向上动作留出空间。 | 旋转时头部不碰上沿。 |
| [中景](clips/composition-medium.mp4) | `composition/medium` | 以全身中心为基准，把注意力移向上半部。 | 确认裁切没有落在关节上。 |
| [留白](clips/composition-negative-space.mp4) | `composition/negative-space` | 把主体移向一侧，留出标题或入画空间。 | 确认空侧能容纳下一镜的物体或文字。 |
| [三分法](clips/composition-thirds.mp4) | `composition/thirds` | 把视觉焦点放在三分线交点，可镜像至右下。 | 看移动方向的留白是否足够。 |
| [远景](clips/composition-wide.mp4) | `composition/wide` | 先交代主体和环境的关系。 | 缩小预览仍能找到主体。 |
| [悬浮](clips/motion-hover.mp4) | `motion/hover` | 上下小幅漂浮，叠加延迟的轻微倾斜。 | 周期交界位置和速度连续。 |
| [转台](clips/motion-turntable.mp4) | `motion/turntable` | 让主体绕自身竖轴旋转，循环展示不同侧面。 | 主体轴心与旋转中心重合。 |
| [冲击停顿](clips/rhythm-impact-hold.mp4) | `rhythm/impact-hold` | 按镜头时长比例停住一小段，给动作落点留时间。 | 停顿结束后不倒放，镜头总拍数保持不变。 |
| [动作匹配](clips/transition-match-motion.mp4) | `transition/match-motion` | 匹配运动点的位置和速度，让两根轮辐接成螺旋桨。 | 跟住两端标记，检查转轴、主轮廓和旋转方向是否连续。 |
| [形状匹配](clips/transition-match-shape.mp4) | `transition/match-shape` | 对齐前后两个主体的投影位置和尺度，把落日接成车灯。 | 叠看切点两侧，核对圆心与直径，再看回到原构图的过程。 |
| [遮挡转场](clips/transition-occlusion.mp4) | `transition/occlusion` | 让近处的立柱掠过镜头，在遮挡最满的一刻换景。 | 切换时前景完全盖住画面，两侧移动方向一致。 |
| [甩镜衔接](clips/transition-whip-pan.mp4) | `transition/whip-pan` | 机位绕光心加速扫过画外，换景后同向减速落到目标。 | 左右半程的扫动方向相同，峰值在切点，随后平稳接住下一主体。 |

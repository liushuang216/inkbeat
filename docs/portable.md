# 轻量预演示例

[《光庭》手法库](gallery.html)里的三维预览使用 Blender。这里用独立的轻量场景演示 CPU 预演、剪影和后端对比。安装 Python 包后在仓库根目录运行以下命令。

| 要验证的能力 | 演示 | 入口 |
| --- | --- | --- |
| 双镜头形状交接 | [钟摆接日出](match.mp4) | [match_cut.py](../examples/match_cut.py) |
| 连续相机轨迹 | [星盘三段运镜](reveal.mp4) | [reveal.py](../examples/reveal.py) |
| 运动与自定义声音 | [星轨仪](orrery.mp4) | [orrery.py](../examples/orrery.py) |
| 预演后端 | [剪影和 Workbench 灯光](backends.mp4) | [compare.sh](../tools/compare.sh) |
| 五镜编排 | [逐日](montage.mp4) · [黑白剪影](montage-ink.mp4) | [montage.json](../inkbeat/projects/montage.json) |

```sh
inkbeat init out/pair --use transition/motion
inkbeat validate out/pair
inkbeat render out/pair -o out/pair.mp4
inkbeat init out/journey --template montage
inkbeat render out/journey --preset draft -o out/journey.mp4
inkbeat init out/film --template reveal
inkbeat render out/film --style dawn --preset draft -o out/dawn.mp4
inkbeat render out/film --style silhouette --preset preview -o out/ink.mp4
inkbeat render out/film --backend workbench --light studio -o out/studio.mp4
```

最后一条需要 Blender 和图形设备。CLI 默认静音，`--audio` 可以加音轨。更多参数见[预演指南](guide.md)。

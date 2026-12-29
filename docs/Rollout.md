# 着陆滑跑、反推和扰流板

[返回游戏说明](../README.md) · [机型索引](FLEET.md) · [动力学与局限](Dynamics.md) · [160 次试飞明细](rollout-trials.csv)

## 在游戏里观察

- 主菜单按 **U**，再按 **1** 飞往翔安，或 **2** 飞往金门。按 **I** 在手动与自动间切换。点小地图的倍速可以加速巡航。想看清接地动作，建议着陆前切回 1×。
- 手动进近按 **T**。在游戏里接地、起落架放下并收至慢车后，地面扰流板自动升起，反推装置展开。反推力随后增加，随速度下降减小，最后反推装置收回。**B** 切换扰流板，**Z** 切换接地后的反推，**空格** 控制手动轮刹。起飞滑跑或空中不会自动打开反推。
- 在桌面机库按 **L** 选机，进入预览后拖动「反推装置」。将起落架放下，拖动「扰流板」对比机翼上表面的变化。机库为静态检查，允许单独移动部件。

| 737-800 襟翼 30，扰流板收起 | 同机位，接地扰流板展开 |
|---|---|
| ![翼面收平](design/rollout/B-5487-flaps.png) | ![接地卸升](design/rollout/B-5487-lift-dump.png) |

| 737-800 B-5487 套筒后移 | A320 9M-AFE 反推门翻开 |
|---|---|
| ![737 反推](design/rollout/B-5487-reverse.png) | ![A320 反推](design/rollout/9M-AFE-reverse.png) |

[747-8 反推](design/rollout/B-2486-reverse.png) · [A380 内侧反推](design/rollout/A6-EOQ-reverse.png) · [777 扰流板](design/rollout/A6-ECM-lift-dump.png) · [C919 扰流板](design/rollout/B-659K-lift-dump.png) · [747 收轮中途](design/rollout/B-2486-gear-50.png) · [787 收轮完成](design/rollout/B-2760-gear-0.png)

## 试飞数据

固定载荷、干跑道、无风。下表为厦门高崎至翔安的游戏自动驾驶测试，未连接视觉模型。接地点从跑道入口算起，滑跑从接地算至停稳，均不含空中进近。模型推理延迟会影响阶段指令的执行时间。

| 系列 | 代表机 | 接地速度 kt | 滑跑 m | 时间 s |
|---|---|---:|---:|---:|
| 737 MAX 8 | [B-1395](fleet/B-1395.png) | 130.8 | 1184.3 | 35.5 |
| 777-300ER | [A6-ECM](fleet/A6-ECM.png) | 142.9 | 1326.0 | 36.2 |
| 747-8 | [B-2486](fleet/B-2486.png) | 146.6 | 1392.6 | 37.0 |
| 787-8 | [B-2723](fleet/B-2723.png) | 133.4 | 1219.4 | 35.7 |
| A350-900 | [B-305X](fleet/B-305X.png) | 139.5 | 1300.9 | 36.2 |
| A321neo | [B-301E](fleet/B-301E.png) | 134.5 | 1234.8 | 36.0 |
| A380-800 | [A6-EOQ](fleet/A6-EOQ.png) | 141.0 | 1319.8 | 36.0 |
| A319 | [B-6431](fleet/B-6431.png) | 121.9 | 1063.0 | 34.4 |
| A330-200 | [B-5979](fleet/B-5979.png) | 133.4 | 1204.2 | 35.3 |
| C919 | [B-659K](fleet/B-659K.png) | 127.9 | 1146.4 | 35.2 |
| A321 | [B-1877](fleet/B-1877.png) | 135.7 | 1255.8 | 36.4 |
| 737-700 | [B-7088](fleet/B-7088.png) | 124.4 | 1091.7 | 34.4 |
| 737-800 | [B-5487](fleet/B-5487.png) | 132.8 | 1213.3 | 35.9 |
| 787-9 | [B-1546](fleet/B-1546.png) | 138.0 | 1286.2 | 36.3 |
| A320 | [9M-AFE](fleet/9M-AFE.png) | 127.2 | 1136.2 | 35.2 |
| A330-300 | [9M-MTA](fleet/9M-MTA.png) | 137.3 | 1255.0 | 35.6 |
| A320neo | [B-309G](fleet/B-309G.png) | 126.4 | 1128.8 | 35.1 |

运行 `node tools/rollout_trials.mjs` 重建全部注册号与两条航线的记录，加 `--check` 可核对已提交文件。网页示范和内嵌航线使用同一模拟器。桌面海岬湾使用 JSBSim 空中模型和独立的轮载计算。按 **T** 进入五边，再按 **I** 启用辅助驾驶，飞机在接地后自动调节制动压力。标准试飞中 22 套构型的滑跑距离为 1,240 至 1,534 米，见[桌面试飞表](flight-trials.csv)。按住空格会切回手动并全力制动。

## 本机模型联飞

B-5487 在内嵌航线中通过两次全程测试。[翔安着陆记录](design/rollout/trial-xiang.png)为 5 分 54 秒，采纳 4/5，起飞加油门由规则补上。[金门着陆记录](design/rollout/trial-kinmen.png)为 7 分 1 秒，采纳 5/5。两次均以约 133 kt 接地，滑跑 1,213 米，扰流板与反推装置都达到全行程。以上为模拟时间，模型响应速度会影响等待时间。

采纳率只统计加油门、收轮、减速、放襟翼、放轮五个阶段指令。模型读取提示条，转向、拉平、扰流板和制动由实时控制器执行。开发环境运行 `python desktop.py --check-routes --size 1280x768` 可以复测。若未安装本机模型，标题栏会标明切换到规则驾驶，结算不会给出模型采纳率。

## 设计依据和精度

旧版自动驾驶接地就给足轮刹，并在气动阻力之外再加一次固定扰流板减速。现在由扰流板卸升、增加轮载和气动阻力，反推按实际行程和速度建立。自动刹车只补偿目标减速度与已实现减速度之差。参考[澳大利亚运输安全局 737-800 调查报告的自动刹车与反推章节](https://www.atsb.gov.au/sites/default/files/investigation-reports/aair200202710_001.pdf#page=12)和[空客 A320 系列地面扰流板逻辑说明](https://safetyfirst.airbus.com/app/themes/mh_newsdesk/documents/archives/a320-family-evolution-of-ground-spoiler-logic.pdf)。

本机队的 A319 和 A320ceo 使用四门翻转动画，参照[赛峰对 CFM56-5A/5B 反推门的说明](https://www.safran-group.com/news/safran-nacelles-joint-venture-china-assembles-its-8000th-thrust-reverser-door-cfm56-jet-engines-2016-11-03)。A380 只有 2、3 号发动机安装游戏反推，见[ATSB A380 报告脚注 13](https://www.atsb.gov.au/sites/default/files/media/2888854/ao-2010-089%20preliminary%20report.pdf#page=17)。其余机型使用滑动套筒的近似外观，未区分全部发动机选型的内部结构，例如 [C919 的 O 形涵道](https://www.safran-group.com/products-services/comac-c919-nacelles)。

[游戏参数](../web/assets/rollout.json)按 17 个系列配置，数组依次为自动刹车总减速度目标（m/s²）、扰流板展开时间（s）、反推行程时间（s）、反推减速度系数（m/s²）、反推开始减弱速度（kt）和轮刹延时（s）。同一系列的涂装和出口变型共享此表。参数为游戏调校值，未模拟污染跑道、逐轮防滑、液压失效或完整传感器联锁，不能用于真机性能计算或操作。

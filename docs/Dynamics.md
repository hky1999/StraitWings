# 桌面版机型、驾驶舱和起降校准

下表和试飞记录针对民航机库。另有 [16 型军机](AIRSHOW.md)使用独立机体、接地点和 JSBSim 配置。两类机体共用接地、撞击和顶点变形逻辑。军机不套用民航训练的短时预测网络。

按 **L** 进机库，按机型和航司筛选或输入注册号，点选飞机后用 **F5** 进入游戏。**2** 切换到驾驶舱。下表点击机型可看游戏实拍。**抬轮**是飞行员开始拉杆的提示速度，**进近**是无风平直进近的初始地速。两列仅适用于本游戏。

| 机型与驾驶舱截图 | 面板与操纵 | JSBSim | 训练质量 t | 翼面积 m² | 发动机 × 单发标称 kN | 抬轮 kt | 进近 kt |
|---|---|---|---:|---:|---:|---:|---:|
| [737-700](design/cockpit/737-700.png) | NG · 驾驶盘 | B737 | 54.7 | 124.6 | 2 × 110 | 136 | 136.1 |
| [737-800](design/cockpit/737-800.png) | NG · 驾驶盘 | B738W | 62 | 124.6 | 2 × 118.4 | 145 | 140.0 |
| [737 MAX 8](design/cockpit/737-MAX-8.png) | MAX · 驾驶盘 | B38M | 63.8 | 124.6 | 2 × 124 | 144 | 140.9 |
| [A319](design/cockpit/A319.png) | EFIS · 侧杆 | A319 | 55.8 | 122.6 | 2 × 104.5 | 137 | 131.2 |
| [A320](design/cockpit/A320.png) | EFIS · 侧杆 | A320 | 60.9 | 122.6 | 2 × 118 | 140 | 138.0 |
| [A320neo](design/cockpit/A320neo.png) | EFIS · 侧杆 | A20N | 62.5 | 122.6 | 2 × 120.6 | 139 | 137.0 |
| [A321](design/cockpit/A321.png) | EFIS · 侧杆 | A321 | 72.2 | 128 | 2 × 142 | 151 | 145.8 |
| [A321neo](design/cockpit/A321neo.png) | EFIS · 侧杆 | A21N | 73.7 | 128 | 2 × 143 | 149 | 144.8 |
| [C919](design/cockpit/C919.png) | COMAC · 侧杆 | C919 | 62.8 | 129.15 | 2 × 129 | 141 | 137.0 |
| [787-8](design/cockpit/787-8.png) | DREAM · 驾驶盘 | B788 | 166 | 377 | 2 × 284 | 146 | 143.8 |
| [787-9](design/cockpit/787-9.png) | DREAM · 驾驶盘 | B789 | 184.5 | 377 | 2 × 320 | 153 | 148.7 |
| [777-300ER](design/cockpit/777-300ER.png) | TRIPLE · 驾驶盘 | B77W | 241 | 436.8 | 2 × 513 | 157 | 151.6 |
| [747-8](design/cockpit/747-8.png) | JUMBO · 驾驶盘 | B748 | 309 | 554 | 4 × 296 | 161 | 153.6 |
| [A330-200](design/cockpit/A330-200.png) | ECAM · 侧杆 | A332 | 175 | 361.6 | 2 × 311 | 147 | 140.9 |
| [A330-300](design/cockpit/A330-300.png) | ECAM · 侧杆 | A333 | 184 | 361.6 | 2 × 316 | 151 | 143.8 |
| [A350-900](design/cockpit/A350-900.png) | XWB · 侧杆 | A359 | 202 | 442 | 2 × 374 | 151 | 145.8 |
| [A380-800](design/cockpit/A380-800.png) | A380 · 侧杆 | A388 | 380 | 845 | 4 × 332 | 153 | 143.8 |

机型决定 [驾驶舱参数](../assets/cockpits.json)，同一系列复用仪表组件。各机型指定视点、面板宽度、风挡立柱和控制器位置。驾驶盘或侧杆、油门、减速板、襟翼手柄、姿态和发动机显示随飞行更新。四发机有四根推力手柄，各发动机共用一个油门输入。面板属于游戏简化模型，旋钮和按钮不能逐个操作，没有完整的飞行管理、导航和系统模拟。外部照与布局参考见[机型索引](design/README.md)、[空客 A320 家族](https://www.airbus.com/en/products-services/commercial-aircraft/passenger-aircraft/a320-family)和[波音 MAX](https://www.boeing.com/commercial/737max/by-design)。

## 从选机到运动

原版只在外观切换时换网格，物理积分器固定加载 B738W，进近初值、推力、飞行提示与训练样本也绑定在 737 上。现在以注册号查物理构型，再由构型查 [17 组基础参数](../assets/fdm/training.json)和[构型差异](../src/performance.py)。同机体换航司保留飞行状态。换构型时重新建立当前科目、配平、仪表与预测状态，防止沿用上一架飞机的积分器。

- 17 个基础系列外另有 A320S、A321S（鲨鳍小翼），A20NP、A21NP（发动机差异），A21NS（单翼上出口）。共 22 份 XML。仅舱门布局不同的 A21NS 与 A21N 使用同一组气动系数。涂装和机号不会人为改变气动性能。
- CPU 在空中每秒运行 120 步 JSBSim。每份 XML 含机体尺寸、质量、估算惯量、迎角和襟翼查表、阻力极曲线与控制力矩。发动机采用 [JSBSim 机体轴外力](https://jsbsim-team.github.io/jsbsim/classJSBSim_1_1FGExternalForce.html)，每台单独施力。满杆推力还要乘以训练降推系数，再按速度、高度和一阶响应调整。
- 地面滑跑使用受跑道约束的独立轮载算法，读取同机型升阻、推力和收轮参数。空中通过带阻尼的辅助控制律响应驾驶输入。747-8 襟翼档位为 0、1、5、10、20、25、30，787 为 0、1、5、15、20、25、30，其余构型沿用游戏通用档位。地面反推和轮刹见[降落滑跑](Rollout.md)。暂未模拟可变载荷、耗油、液压、逐发动机故障和厂家完整飞控逻辑。
- 短时预测在 22 个构型的 JSBSim 样本上联合训练，运行时带入选定飞机的九项物理特征。详见 [NPU 预测验证](DEVELOPMENT.md#预测验证)。网页版仍采用独立的 [JavaScript 模型](Browser.md)。

## 校准依据与实测偏差

以[三视图与外形资料](MODELING.md)、[OpenAP 2.6.2](https://pypi.org/project/openap/2.6.2/) 的对应机型和[阻力极曲线](https://openap.dev/drag_thrust.html)为基线。根据展弦比、后掠角估算升力斜率，用质量与几何尺度估算惯量。按抬轮后机头姿态和 3° 下滑时的升力、推力平衡分别设定起飞和进近增升量。训练重量、阻尼、发动机滞后、失速段、襟翼曲线和刹车均含估算。固定海平面场景中的初步校准无法验证高空性能或真实操纵品质。

## 机体接地

| [B-5487 提前拉杆](previews/tail-strike.png) | [B-5487 大坡度接地](previews/wing-contact.png) |
|---|---|
| ![起飞擦尾](previews/tail-strike.png) | ![右翼触地](previews/wing-contact.png) |

游戏从 22 套民航和 16 套军机网格分别提取轮轴、轮胎半径和各方向上的最低点。地面抬头时以主轮为支点，离地后逐渐过渡到空中坐标。每步近地模拟根据俯仰、坡度和起落架位置判断触地。按提示速度抬轮时有俯仰阻尼，过早拉杆仍可能擦尾。桌面版触地失败后停止刚体飞行，继续计算机体压缩与回弹。镜头追踪受损位置，可拖动、滚轮缩放。每一帧按当前所有可动件的最低顶点贴齐跑道。**R** 重飞，**M** 返回。

接触点取自游戏外形，按左右对称近似。跑道为平面。触地角只适用于当前游戏网格。调整机身、发动机、翼尖或起落架后运行 `python -m tools.contact_bake`，更新桌面和网页共用的 `web/assets/contacts.json`。

### 弹性与永久变形

在跑道滑跑和飞行中，载荷驱动一个有阻尼的翼弯曲模态。桌面版空中载荷取自 JSBSim 机体系气动力，网页取自本地升力公式。舵面、发动机与机翼使用同一挠度曲线，近地检测同步考虑翼尖高度。

撞击后按机翼、机鼻、尾部、发动机、起落架、机腹选取受力区域。利用接触点、姿态变化率、垂速、地速、训练质量与惯量估算冲量，以 240 Hz 积分带硬化的弹塑性响应。每个活动件先按撞击时的姿态转到同一坐标系，再将受力位移写回网格。超过屈服量后回弹仍会留下塑性变形。按 R 或切回机库恢复原始顶点及法线。数值为游戏调校，单次撞击只求首个受力区，没有真实材料试验、完整有限元或多次碰撞求解。

![B-5487 机鼻压溃](previews/nose-crush.png)

### 737 翼根与涂装

[国航 B-1395 的照片](https://www.jetphotos.com/photo/12037412)用于核对机头双线、门号与标题。机身蒙皮在主轮舱上方保持连续。固定翼身整流罩覆盖轮舱边缘，襟翼沿滑轨后移，保留活动翼面之间的缝隙。用 `python -m tools.root_review roots B-1395 B-5487` 重建检查视图。

| 修复前 | 修复后，襟翼 40° |
| --- | --- |
| ![原翼根开口](previews/root-before.png) | ![新翼根](previews/root-after.png) |

## 起降试飞

**[22 次起飞和 22 次着陆记录](flight-trials.csv)** 使用无风、同机型固定重量，跑道长 3,200 米。起飞从距入口 125 米静止开始加油门，按提示抬轮，离地超过 3 米收轮，记录到 500 英尺的总用时。着陆单独从入口前 2,250 米、高 135 米开始，第 15 秒采样，按机型拉平收油。接地后根据目标减速度、轮载和反推自动调节轮刹。结果列中 `threshold_m` 为接地点距入口，`braking_m` 为接地点至速度低于 0.5 m/s 的距离。所有构型完成两项任务。

**[公开航迹对照表](flight-comparison.csv)** 直接匹配 [WRAP](https://github.com/junzis/wrap) 中有记录的 11 个基础机型。五个量共 55 项均落在相应统计区间内。该区间较宽，部分数据参与了调参，不能据此把游戏性能视为实机验证。表中百分比为游戏值相对 WRAP 的 opt 值的有符号偏差。

| 指标 | 游戏相对参考的偏差范围 |
|---|---:|
| 离地速度 | −10.19% 至 −2.81% |
| 起飞滑跑距离 | −30.07% 至 +2.28% |
| 第 15 秒进近速度 | −6.44% 至 +1.42% |
| 接地速度 | −7.64% 至 +1.71% |
| 刹停距离 | −41.69% 至 +25.70% |

起飞速度整体偏低，刹停距离的偏差随机型变化。游戏采用固定的训练重量和自动制动，公开航迹覆盖不同载重、风和减速操作。WRAP 的平均进近空速与本试验单点地速也有定义差异。未证明上述因素能解释全部偏差。玩家按住空格会施加全轮刹，滑跑距离通常更短。

**其他六型没有直接匹配的 WRAP 统计。** 其中五型可从机场规划资料交叉查看最大着陆重量、规定构型的参考速度。它们的口径与本游戏固定载荷的 3° 进近不同。

- [A320neo](https://www.aircraft.airbus.com/sites/g/files/jlcbta126/files/2025-01/AC_A320_0624.pdf#page=180) 在 67.4 吨时列出 131.5 kt，[A321neo](https://www.aircraft.airbus.com/sites/g/files/jlcbta126/files/2024-06/AC_A321_0624.pdf#page=197) 在 79.2 吨时列出 136 kt。neo 机型的增升、阻力和响应仍需更多同型样本。
- [C919](https://www.comac.cc/fujian/c919acap_en.pdf#page=131) 的参考值为 141.7 kt，阻力取同级机和机翼外形估算。[A350-900](https://www.airbus.com/sites/g/files/jlcbta136/files/2021-11/Airbus-Commercial-Aircraft-AC-A350-900-1000.pdf#page=166) 在 205 吨时为 140 kt。
- [波音参考表](https://www.boeing.com/content/dam/boeing/boeingdotcom/commercial/airports/faqs/arcandapproachspeeds.pdf#page=2)中 747-8 客机为 153 kt。737 MAX 8 使用独立机体尺寸、推力和阻力参数，进近目标仍属估计，未借用 737-800 的实测记录作为验证。

## 复现

使用仓库的 Python 3.12 环境。对照工具从本地 wheel 读取数值，不需要安装 OpenAP。此仓库只记录本游戏的结果与偏差。

```powershell
python -m tools.build_fdm
python -m tools.check_fdm --csv docs/flight-trials.csv
python -m pip download --no-deps openap==2.6.2 -d .local/fdm-reference
python -m tools.compare_wrap .local/fdm-reference/openap-2.6.2-py3-none-any.whl
python -m tools.deck_preview
python -m unittest discover -s tests
```

更改动力学后运行 `python -m tools.train` 重新生成训练样本及权重，再用 `python -m tools.benchmark` 对照 CPU 与 NPU。

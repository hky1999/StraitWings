# 海峡之翼 · Strait Wings

**[我坐过的飞机](https://hky1999.github.io/StraitWings/)**　·　**[直接玩网页版](https://hky1999.github.io/StraitWings/flight.html)**　·　**[军机机库](https://hky1999.github.io/StraitWings/hangar.html?section=airshow)**　·　[网页部署说明](docs/Pages.md)

在乘机册里按注册号查找 80 架民航飞机，旋转模型、收放起落架，再驾驶同一架飞机从厦门高崎起飞。乘机册和游戏首页顶部都有 **军机机库**。搜索 `歼20`、`歼35` 或机号即可选机，16 型军机单独展示，不计入个人乘机记录。

[驾驶歼-20 61223](https://hky1999.github.io/StraitWings/flight.html?aircraft=61223&start=departure)　·　[查看舰载歼-35](https://hky1999.github.io/StraitWings/flight.html?aircraft=J35-N)　·　[查看歼-35A 64061](https://hky1999.github.io/StraitWings/flight.html?aircraft=64061)　·　[座舱、进气口和喷口对照](docs/previews/airshow-detail.jpg)

**双击 `StraitWings.exe`** 直接进入游戏主菜单。按 **Enter** 开飞、**T** 进近、**L** 选民航、**F4** 选军机、**X** 进入厦门航线、**U** 进入「AI 全程飞行」。各模式在同一个游戏窗口内切换。首次运行需要几秒钟解包，主菜单会直接出现。

| 想做什么 | 用鼠标 | 快捷键 |
|---|---|---|
| 选一架飞机起飞 | 首页右上角 **选择飞机** → 筛机型、航司或输入机号 → 点击机号 → **驾驶该机起飞** | **L** 打开列表，**F5** 起飞 |
| 选择军机 | 首页右上角 **军机机库** → 下拉选机型或队伍 → 选机 → **驾驶该机起飞** | **F4** 进军机机库，**F5** 起飞 |
| 换机后练习进近或飞航线 | 在机库点 **选用并回主菜单**，再点 **五边进近** 或 **AI 全程飞行** | **T** 进近，**U** 选目的地 |
| 在飞行中切换驾驶者 | 桌面训练点左上角 **AI 接管** 或 **手动接管**，厦门场景点左侧同名按钮 | **I** 切换，操作飞行按键直接接管 |
| 返回主菜单 | 点击 **主菜单**，或暂停后点 **返回主菜单** | **M** 直接返回，**Esc** 暂停或继续 |

**[民航机库 · 80 个注册号](docs/FLEET.md)**　**[军机机库 · 16 型](docs/AIRSHOW.md)**　两个机库分别筛选。军机可选珠海航展苏-57 蓝色 054、勇士队苏-30SM 蓝色 35 和苏-35S 蓝色 52、新加坡空军 F-15SG 和 F-16D、马来西亚空军 F/A-18D，以及 10 型中国军机。点军机索引可以对照游戏渲染和实拍资料。

[查看苏-57 蓝色 054](https://hky1999.github.io/StraitWings/flight.html?aircraft=054)　·　[查看 F-15SG 8325](https://hky1999.github.io/StraitWings/flight.html?aircraft=8325)　·　[座舱盖和进气口修改前后对照](docs/previews/airshow-compare.jpg)

[选机预览](docs/previews/hangar-action.png) · [飞行按钮](docs/previews/flight-controls.png) · [暂停菜单](docs/previews/pause-controls.png) · [擦尾与机翼触地](docs/Dynamics.md#机体接地) · [结构变形及 737 翼根对比](docs/Dynamics.md#弹性与永久变形)

**让 AI 从一座机场飞到另一座**　主菜单按 **U**，再按 **1** 飞厦门翔安或 **2** 飞金门尚义。也可以直接点击目的地。飞机从厦门高崎 05 起飞，进近、落地并滑跑到停稳。按 **I** 接管或恢复，点左上角 **返回主菜单** 退出航线。先按 **L** 选机，点击 **选用并回主菜单**，即可带上选中的注册号。模型未连接时会标明使用规则驾驶。[查看目的地选择画面](docs/previews/ai-destinations.png) · [两个机场的试飞记录](docs/rollout-trials.csv)

**[网页版 · 厦门高崎机场](docs/Browser.md)**　[厦门场景](docs/previews/embedded.png)在游戏内打开，点左上角 **返回主菜单** 回到海岬湾。首页顶部并排显示 **民航机库** 和 **军机机库**。按 **L** 打开当前类别，按 **F4** 直达军机。**80 架民航** 和 **16 型军机** 都能驾驶。点飞机图片预览机体，或点卡片下的 **起飞训练**、**进近着陆** 直接开飞。按 **X** 巡览机场和跨海桥，按 **I** 开关自动示范。

**[跨海航线](docs/Browser.md#跨海航线)**　在网页版首页选「跨海航线」，从厦门高崎起飞，在厦门翔安或金门尚义降落。按 **I** 可随时接管。在主菜单按 **U** 可直接选择 AI 航线。Game2Player 不可用时会提示并切换到规则驾驶。静态网站使用规则控制器。

**Windows 桌面版**　从海岬湾 05 跑道起飞，沿海岸自由飞行，或直接从五边进近开始，尝试把飞机平稳停在跑道上。游戏内可切换六个视角，内置三维航模查看器，可以近看涂装、机轮和飞行控制面。

**[按机型和构型查找](docs/FLEET.md#按构型查找)** · **[按航司查找 80 个注册号](docs/FLEET.md#分航司索引)** · [17 家航司尾标对照](docs/design/liveries/README.md) · **[设计草图、机型对照和 JetPhotos 索引](docs/design/README.md)** · [快速起飞](#第一次起飞) · [降落和按键](#进近与着陆) · [航模查看与换机](#机库与航模查看) · [开发说明](docs/DEVELOPMENT.md) · [GitHub Pages 发布说明](docs/Pages.md)

网页版按 **17 个机型系列** 设置抬轮和进近速度、推力、操纵响应及收轮时间。滑跑和进近时请跟随所选机型的游戏提示。[国航 B-1395 后舱窗](docs/design/B-1395-aft.png) · [MAX 8 分叉翼尖](docs/design/B-1395-front.png)

## Windows 桌面版

首次启动默认驾驶厦门航空 **B-5487**。机队按 136 张参考照片整理，覆盖 **17 家航司、17 个机型系列、80 个注册号**。桌面版场景为虚构机场，所有操作说明仅适用于游戏。

**直接开始**　双击 `StraitWings.exe` 打开游戏主菜单，按 **Enter** 或点 **开始飞行** 进入跑道，按住 **W** 加油门。按 **T** 可以直接练习进近。

**从源码启动或打包**　开发者可运行 `tools\dev\play.cmd` 进入游戏主菜单。运行 `tools\dev\build-desktop.cmd` 在项目根目录生成单文件 Windows x64 版。桌面游戏和网页素材都在 EXE 内，可离线游玩。Git 管理打包配方，生成的程序不随源码提交。另提供 [Windows 构建任务](.github/workflows/windows.yml)。

**先选飞机**　主菜单按 **L**，点 **全部机型** 下拉框，滚动选 **777-300ER**，再在 **全部航司** 里选 **阿联酋航空**。点击 A6-ECM、A6-ENM 或 A6-EQF，按 **4** 看机鼻。按 **F5** 带着选定飞机进入跑道。可看[新版风挡斜前视图](docs/design/A6-ECM-quarter.png)、[正面](docs/design/A6-ENM-front.png)和[侧面](docs/design/A6-EQF-profile.png)。

![B-5487 游戏首页](docs/previews/main.png)

[机鼻近景](docs/previews/nose.png) · [驾驶舱](docs/design/cockpit/737-800.png) · [放下襟翼](docs/previews/wing.png) · [外部追尾](docs/previews/depart.png) · [海上进近](docs/previews/airborne.png)

## 支持的飞机

| 机型系列 | 可选机号数 | 点击查看游戏渲染 |
|---|---:|---|
| Boeing 737-700 / 737-800 / 737 MAX 8 | 33 | [厦航 B-5487](docs/fleet/B-5487.png) · [南航 B-5699](docs/fleet/B-5699.png) · [国航 B-1395](docs/fleet/B-1395.png) |
| Boeing 747-8 / 777-300ER / 787-8 / 787-9 | 13 | [国航 B-2486](docs/fleet/B-2486.png) · [阿联酋航空 A6-ECM](docs/fleet/A6-ECM.png) · [厦航 B-1566](docs/fleet/B-1566.png) |
| Airbus A319 / A320 / A320neo / A321 / A321neo | 22 | [亚航 9M-AFE](docs/fleet/9M-AFE.png) · [英航 G-TTNW](docs/fleet/G-TTNW.png) · [厦航 B-32CU](docs/fleet/B-32CU.png) |
| Airbus A330-200 / A330-300 / A350-900 / A380-800 | 11 | [马航 9M-MTA](docs/fleet/9M-MTA.png) · [东航 B-305X](docs/fleet/B-305X.png) · [南航 B-6136](docs/fleet/B-6136.png) |
| 中国商飞 C919 | 1 | [国航 B-659K](docs/fleet/B-659K.png) |

所有机号均可选入游戏。31 架 737-800 共用 Blender 机身和关节，其他 49 架按机型参数生成外形，区分机身比例、翼梢、客舱层数、发动机和起落架布局。各机号使用一种代表涂装，部分标志和特殊彩绘仍为简化版本。桌面版按 **17 个机型系列、22 种构型** 加载 JSBSim 模型和机型驾驶舱。按 **2** 进入驾驶舱，查看[侧杆、驾驶盘、双发与四发仪表](docs/Dynamics.md)。采用固定载荷和简化飞控，参数按公开资料初步校准，具体偏差见[起降试飞表](docs/flight-trials.csv)和[公开航迹对照](docs/flight-comparison.csv)。模型精度和来源见[建模说明](docs/MODELING.md)。

### 查看 747-8 与 787 细节

主菜单按 **L**，输入 `B2486`、`B2760` 或 `B1566`，按 Enter 预览。用 **4** 看风挡和舱门前的窗排，用 **7** 看襟翼，拖动襟翼滑块对比内、外翼。切换到 **6** 可以从下方查看翼下机号。参见[机鼻修改前后及襟翼分段图](docs/design/wing-review/README.md)。

### 分辨相似机型

| 在机库输入 | 机号示例 | 观察重点 |
|---|---|---|
| `737-800` | [厦航 B-5487](docs/design/B-5487-tip.png) | 上弯融合式小翼，底部较平的 CFM56-7B 短舱 |
| `737-8` 或 `MAX8` | [国航 B-1395](docs/design/B-1395-tip.png) | 上下分叉翼梢，位置靠前、较高的 LEAP-1B，后缘锯齿 |
| `A320ceo` | [亚航 9M-AFE](docs/design/9M-AFE-tip.png) · [国航 B-304F](docs/design/B-304F-tip.png) | 这组机号都用 CFM56-5B，前者为翼尖端板，后者为鲨鳍小翼 |
| `A320neo` | [国航 B-309G](docs/design/B-309G-pod.png) · [英航 G-TTNW](docs/design/G-TTNW-pod.png) | 都有鲨鳍小翼，分别搭配 PW1127G-JM 和 LEAP-1A |

同一机型的翼梢、发动机、出口、轮组和控制面由机体构型决定。**F3** 可以试换全部 17 家航司的涂装，不会更换机体或重置滑块。若新航司有同构型的机号，优先使用该记录。其他组合标为 **SW 试涂**，可进入游戏，不计入真实机号清单。

## 在 Windows 上运行

已有 `StraitWings.exe` 时无需安装 Python。内嵌厦门航线依赖 [Microsoft Edge WebView2 运行时](https://developer.microsoft.com/microsoft-edge/webview2/)，桌面训练与机库可单独使用。桌面版需要支持 OpenGL 3.3 的显卡驱动，以及系统的微软雅黑、Arial、Times New Roman 和 Consolas 字体。

仅从源码构建时需要安装 Windows 版 Python 3.12（64 位）。以下命令会联网安装开发依赖，然后启动游戏。

```powershell
git clone https://github.com/hky1999/StraitWings.git
cd StraitWings
.\tools\dev\build-desktop.cmd
.\StraitWings.exe
```

默认打开带标题栏的 Windows 窗口，支持拖动缩放、最大化和最小化。F11 在当前窗口与主屏幕无边框全屏之间切换，返回时恢复窗口位置与大小。最小化后飞行自动暂停，恢复窗口后按 Esc 继续。本机已实测 Intel Arc 渲染 2880 × 1800，场景缓冲区启用 4× MSAA。若需减轻显卡负担，可以从 PowerShell 执行 `.\StraitWings.exe --size 1920x1200`。在无 NPU 时预测会切回 CPU，亦可执行 `.\StraitWings.exe --cpu`。

### 机库与航模查看

主菜单点右上角 **选择飞机**，或在飞行中点左上角 **选机**，都能打开机库。进入机库时飞行暂停。只想查看时，点击 **返回飞行** 放弃未保存的预览，按 Esc 继续原航班。点 **驾驶机号起飞** 或按 **F5** 会保存选择并从跑道重新开始。点 **选用并回主菜单** 可改选进近或跨海航线。

- 左键拖动环视，右键拖动平移，滚轮缩放。数字 1–9 对应全机、侧面、正面、机鼻、发动机、机腹、机翼、尾翼、前轮。
- 拖动右侧滑块可连续检查九项运动。将起落架放下，拖动「扰流板」和「反推装置」可以分别观察机翼上表面和发动机短舱。起落架 0% 为收上，100% 为放下。空格播放或停止收放动画，R 复位。查看器中的角度与行程只用于检查模型。
- 在模型页点 **选机** 或按 **F2** 重新打开清单。[机型](docs/previews/series.png)与[航司](docs/previews/carrier.png)可同时筛选，结果实时显示匹配的飞机数。也可键入注册号、机型、发动机或航司英文名，例如 `B659K`、`A380`、`Xiamen`。下拉框展开时，用滚轮、拖动右侧滚动条或 ↑ ↓ 移动，单击或 Enter 选择，Esc 收起。列表状态下退格删除，滚轮或 Page Up / Page Down 翻页，Esc 返回模型。输入时建议使用英文输入法。
- 点击条目预览，或按 Enter 选中本页第一项。按 **F3** 打开[涂装面板](docs/previews/livery.png)。回到航模面板按 **F5** 直接飞行，按 Enter 仅保存。Tab 可直接预览下一架。选择记在 `.local/aircraft.txt`。回到主菜单后，厦门航线也会沿用所选注册号。自定义试涂仅用于桌面训练和机库。

![机库按 777-300ER 与阿联酋航空组合筛选](docs/previews/fleet.png)

| 局部检查 | 放下 | 收起 |
|---|---|---|
| 737 主起落架 | [双轮与刹车组件](docs/previews/main-gear.png) | [机腹轮窝与外侧轮面](docs/previews/wells.png) |
| 737 前起落架 | [前轮与舱门](docs/previews/nose-gear-down.png) | [舱门闭合](docs/previews/nosegear.png) |

[南航机鼻色带近景](docs/previews/southern-nose.png) · [南航 A380 侧面](docs/fleet/B-6136.png)

[航模查看](docs/previews/studio.png) · [风挡](docs/previews/quarter.png) · [发动机](docs/previews/engine.png) · [收起主轮](docs/previews/wells.png) · [前轮舱门](docs/previews/nosegear.png) · [南航涂装](docs/previews/southern.png) · [机场上空](docs/previews/apron.png)

### 第一次起飞

1. 按 Enter，起飞襟翼预置为 5。按住 W 将油门推至 100%，松开后油门保持原位。
2. 等到游戏提示抬轮（B-5487 为 145 节），再按 ↓ 抬头，离地后抬至约 10° 松杆，按 G 收轮。过早拉杆可能触发[擦尾](docs/previews/tail-strike.png)，按 R 可以重新训练。
3. 到达 500 英尺且起落架收起后完成任务，可继续自由飞行。用 V 逐档收襟翼，用 S 和 ↑ 控制爬升。

### 进近与着陆

按 T 从 05 跑道前约 2.25 公里开始，起落架放下、襟翼 30。保持对正，中线偏离时轻点 Q 或 E。按当前机型的高度提示轻拉 ↓ 拉平，同时按 S 收油门。宽体机通常需要更早拉平。接地并收至慢车后，扰流板自动升起，反推装置展开并在低速时收回。手动驾驶时按住空格刹车，**Z** 切换反推。桌面进近辅助、AI 航线和网页着陆示范会按机型自动调节轮刹。查看[各机型滑跑距离、反推和扰流板](docs/Rollout.md)。游戏按接地点、姿态、接地率和是否在跑道上停稳判定结果。上述数值仅适用于本游戏。

| 按键 | 动作 |
|---|---|
| W / S | 加油门 / 收油门 |
| ↓ / ↑ | 拉杆 / 推杆，驱动升降舵 |
| A / D | 左右滚转，联动副翼与扰流板 |
| Q / E | 左右方向舵，地面联动前轮 |
| J / K | 低头 / 抬头配平，改变水平安定面角度 |
| F / V | 襟翼放一档 / 收一档。747-8 用 UP、1、5、10、20、25、30，787 用 UP、1、5、15、20、25、30。其余机型保留游戏通用档位 UP、1、2、5、10、15、25、30、40 |
| B / G / Z / 空格 | 扰流板 / 起落架 / 接地后切换反推 / 机轮刹车 |
| C 或 1 到 6 | 追尾、驾驶舱、右翼、左后方、环绕、机鼻 |
| 左键拖动 / 滚轮 | 环绕 / 缩放，主菜单也支持 |
| H / P / N | 帮助 / 暂停 / 静音 |
| F10 / F11 / F12 | 隐藏飞行界面 / 切换窗口 / 截图至 .local |
| R / T / M | 重开当前任务 / 从进近开始 / 返回主菜单 |
| Esc | 关闭帮助，飞行中暂停或继续，结算后返回主菜单，在首页退出 |
| L | 进入机库选机 |
| F4 | 打开军机机库 |
| I | 切换手动与辅助驾驶，操作飞行按键可立即接管 |

### AI 辅助驾驶

默认手动飞行。已启动配套 Game2Player 服务时，在桌面起飞任务中按 **I** 启用模型辅助。主菜单中的 **U** 用于厦门航线。再次按 I，或操作油门、舵面、刹车、起落架等，即切回手动。按 R 重开桌面训练时也会切回手动。按 T 进入五边进近后，点 **AI 接管** 可让规则控制器执行进近、拉平、反推和刹停。建议从标准进近开始，偏离航道太远时辅助驾驶可能无法挽回。

Game2Player 在本机 Arc GPU 上读取单独绘制的游戏提示条。它只决定开始加油门和离地后收轮。游戏控制器用实时空速和姿态完成抬轮、爬升与收轮保护。开启辅助时，收轮并达到 500 英尺后转为规则辅助平飞。再次按 I 可接管。状态条会显示模型延迟、离线或实时辅助状态。模型未连接时也可用规则辅助。手动和航模查看均不依赖模型服务。

[本地 AI 飞行员选型和测试方案](docs/AI_PILOT_MODELS.zh-CN.md)

公开仓库未附带大模型权重、服务脚本或 `pilot.cmd`。游戏客户端连接本机 `http://127.0.0.1:18157/v1/chat/completions`，使用兼容 OpenAI 接口的 `game2player-4b` 视觉模型。已有服务时可直接运行 `StraitWings.exe`。用 `.local\pilot-lab\pilot.cmd fly` 测试实时集成，`pilot.cmd step` 为早期逐步离屏试验。

### 右上角的预测

状态显示实际执行设备，如 NPU.0 或 CPU。空中在适用速度范围内，4s 表示维持当前输入时四秒内预计变化的高度。杆量正值表示拉杆，负值表示推杆，油门为建议目标。键盘用户可用间歇点按调节。预测不直接操纵飞机。模型只在游戏仿真数据上训练，接近地面时仍按空中轨迹估计。

## 工程入口

| 路径 | 内容 |
|---|---|
| src/hangar.py、window.py、fleet.py | 航模查看、原生窗口和机队选择 |
| src/pilot.py、tools/pilot_check.py | 本地视觉模型与实时起飞测试 |
| src/game.py、hud.py、sound.py | Panda3D 主循环、相机、输入、界面、合成音效 |
| src/flight.py、fdm.py、assets/fdm | 固定 120 Hz、JSBSim 空中积分、地面滑跑、舵面和起降判定 |
| [Blender 源文件](assets/B-5487.blend)、src/model_io.py | [Blender 渲染预览](docs/previews/blender-preview.png)及运行时网格导入 |
| src/airframe.py、design.py、ng.py、transport.py | 机体构型、737-800 与 MAX 8 共用结构、各系列装配 |
| src/loft.py、cabin.py、gear.py、wheels.py | 机身截面、风挡和出口、轮舱开口、舱门与轮组 |
| src/wing.py、power.py、joints.py | 舵面、翼梢、发动机与铰链 |
| [设计档案](docs/design/README.md)、tools/studies.py | 从机体数据绘制草图、渲染局部图 |
| src/paint.py、liveries.py | 机身、垂尾、翼梢与舱门涂装 |
| [军机机库](docs/AIRSHOW.md)、tools/airshow_review.py、tools/browser_airshow.py | 独立机型、队伍与样机编号，接地点、渲染检查和网页导出 |
| [机队清单](docs/FLEET.md)、tools/catalog.py、tools/fleet_preview.py | 机号、照片索引核对与实机渲染图生成 |
| tools/vision.py、survey.py | NPU 识别与分割、标准涂装色彩取样 |
| src/cockpit.py | 机长视角和动态仪表 |
| src/airport.py、light.py、shaders | 跑道、航站楼、塔台、海面、天空和阴影 |
| src/predict.py、assets/preview.npz | 异步航迹预测与自训权重 |
| [建模与来源记录](docs/MODELING.md) | 照片取样、参考图纸、资产判断与精度边界 |
| [开发与性能记录](docs/DEVELOPMENT.md) | 重建环境、测试、NPU 实测和维护规范 |

修改后在仓库根运行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`。执行 `.\.venv\Scripts\python.exe -m tools.export` 可生成带纹理与舵面层级的 Panda3D 模型 `dist/B-5487.bam`。可在命令末尾加注册号导出其他飞机，例如 `python -m tools.export B-659K`。按机号重建 Blender 文件、更新清单及预览的方法见[开发说明](docs/DEVELOPMENT.md)。

# 海峡之翼　设计图册

[游戏首页](../../README.md)　/　[17 家航司尾标](liveries/README.md)　/　[反推与扰流板](../Rollout.md)　/　[全部机号](../FLEET.md)　/　[资料与精度](../MODELING.md)

这里按部件归档机体草图和机库的原生渲染。草图从游戏的控制点绘制，展示本版实际用到的尺寸与分段。橙色代表舱门和逃生口，青色代表驾驶舱玻璃。不同局部图采用独立比例。图纸仅供观察游戏模型。

![C919 的机身站位与风挡草图](B-659K.svg)

[747-8 与 787 机鼻对照、翼尖和襟翼行程](wing-review/README.md) · [22 种构型的检查方法](wing-review/README.md#全机队复查)

## 01　机鼻、玻璃与出口

### 777-300ER 的六片风挡

在主菜单按 **L** 进入机库，选 **777-300ER**，点机号，再按 **4** 拉近机鼻。先看正面的中柱和两侧窗柱，再转到侧面，检查中间侧窗的下沿折角，以及最后一片侧窗的后缘。下面四个机号共用同一套前机身，换航司只改变涂装。

[旧版 A6-ECM](A6-ECM-before.png) 和 [新版 A6-ECM](A6-ECM-after.png) 都从右前方观察。对比前窗下沿的弧度与雷达罩上方的转折，两个画面的取景范围略有不同。

| 阿联酋航空 A6-ECM · 左前 | 阿联酋航空 A6-ENM · 正面偏右 |
|---|---|
| ![左前方可见窗柱与雨刷](A6-ECM-quarter.png) | ![观察中柱与两侧窗下沿](A6-ENM-front.png) |
| 阿联酋航空 A6-EQF · 侧面 | 中国国际航空 B-1429 · 右前 |
| ![风挡和雷达罩的侧面轮廓](A6-EQF-profile.png) | ![同一机体的国航涂装](B-1429-quarter.png) |

旧版把玻璃投到圆弧机鼻上，前窗和侧窗沿同一条曲线弯折。新版在机身留出开口，用每侧四组上下角点连接三片玻璃，分别生成窗框、密封条和雨刷。对照上述四个机号的本地照片调整机鼻和玻璃轮廓。截面和玻璃角点是按照片估算的游戏尺寸，无法从照片精确量出窗框厚度或玻璃曲率。运行 `python -m tools.windshield_study` 可重新生成新版近景，旧版截图作为历史对照单独保留。

这次同时修订 737-700、A319、A321、A321neo、A330-200/300 和 A350-900 的前机身。A319 和 A321 系列共享 A320 驾驶舱截面，机身长度、出口和舷窗按具体构型布置。连同 777-300ER，共更新 25 个注册号的机队预览和网页模型。

### 其他机型对照

旧版链接固定在改动前的提交，现版与机号清单共用同一张图。比较时可先看雷达罩上缘，再顺着风挡下缘、前门和第一排舷窗向后看。

| 机型与机号 | 草图 | 上一版全机 | 当前全机 | 细节 |
|---|---|---|---|---|
| C919 · B-659K | [截面与风挡](B-659K.svg) | [旧版](https://github.com/hky1999/StraitWings/blob/f0bfc5a624b57e3bb9a524aa49f0ab7eed61e780/docs/fleet/B-659K.png) | [现版](../fleet/B-659K.png) | [机鼻近景](B-659K-glass.png) |
| 747-89L · B-2486 | [截面与风挡](B-2486.svg) | [旧版](https://github.com/hky1999/StraitWings/blob/f0bfc5a624b57e3bb9a524aa49f0ab7eed61e780/docs/fleet/B-2486.png) | [现版](../fleet/B-2486.png) | [机鼻近景](B-2486-glass.png) |
| A380-861 · A6-EOQ | [截面与风挡](A6-EOQ.svg) | [旧版](https://github.com/hky1999/StraitWings/blob/f0bfc5a624b57e3bb9a524aa49f0ab7eed61e780/docs/fleet/A6-EOQ.png) | [现版](../fleet/A6-EOQ.png) | [机鼻近景](A6-EOQ-glass.png) |
| 787-8 · B-2760 | [截面与风挡](B-2760.svg) | [旧版](https://github.com/hky1999/StraitWings/blob/f0bfc5a624b57e3bb9a524aa49f0ab7eed61e780/docs/fleet/B-2760.png) | [现版](../fleet/B-2760.png) | [机鼻近景](B-2760-glass.png) |
| 787-9 · B-1566 | [截面与风挡](B-1566.svg) | [旧版](https://github.com/hky1999/StraitWings/blob/f0bfc5a624b57e3bb9a524aa49f0ab7eed61e780/docs/fleet/B-1566.png) | [现版](../fleet/B-1566.png) | [机鼻近景](B-1566-glass.png) |
| A320-214 · B-304F | [截面与风挡](B-304F.svg) | [旧版](https://github.com/hky1999/StraitWings/blob/f0bfc5a624b57e3bb9a524aa49f0ab7eed61e780/docs/fleet/B-304F.png) | [现版](../fleet/B-304F.png) | [机鼻近景](B-304F-glass.png) |
| A320-271N · B-309G | [截面与风挡](B-309G.svg) | [旧版](https://github.com/hky1999/StraitWings/blob/f0bfc5a624b57e3bb9a524aa49f0ab7eed61e780/docs/fleet/B-309G.png) | [现版](../fleet/B-309G.png) | [机鼻近景](B-309G-glass.png) |

- **C919** 的左右风挡各两片。[翼上双出口](exits.png)与前后舱门分别建模。[中国商飞机场规划资料](https://www.comac.cc/fujian/c919acap_en.pdf#page=35)第 35、71、73–74、229 页用于核对三视图、舱门及轮组。图中 5.28 米是机鼻至前轮轴的距离，约 13.47 米为轴距。可放大查看[发动机短舱](B-659K-pod.png)。
- **747-8** 的驾驶舱抬到上层，主层单侧五处大门，上层一处。交叉参考[波音 747-8 规划资料](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/747-8_Rev_D.pdf#page=16)第 16、25、99 页。国航标志采用三条闭合曲线重绘，仍有比例和颜色偏差。
- **A380** 的上下层窗和舱门独立布置。按[空客 A380 规划资料](https://www.aircraft.airbus.com/sites/default/files/2025-12/AC_A380_20251201.pdf#page=34)第 34、56、71、287 页核对。翼下主轮架中心距取 12.456 米，14.34 米为轮胎最外缘间距。
- **787-8 与 787-9** 使用同一套前机身截面和四片风挡。后两扇舱门和末段截面按各自机尾定位。玻璃嵌在开口内，侧窗尾端圆角和雨刷是近似造型。两型使用同系列的宽屏面板和各自的视点参数，见[驾驶舱索引](../Dynamics.md)。

## 02　容易混淆的翼梢和发动机

| 737-800 · 厦航 B-5487 | 737-8 MAX · 国航 B-1395 |
|---|---|
| ![融合式翼梢](B-5487-tip.png) | ![分叉式翼梢](B-1395-tip.png) |
| ![CFM56-7B](B-5487-pod.png) | ![LEAP-1B](B-1395-pod.png) |

[737NG 三视图](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/737NG_REV_C.pdf#page=35)和 [737 MAX 三视图](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/737MAX_RevK.pdf#page=26)的机鼻至进气口尺寸分别为 13.36 米、13.00 米。两侧发动机轴线到机身中心面的横向距离分别为 4.83 米、4.82 米。模型据此把 MAX 进气口前移约 36 厘米，另估算了较高的轴线和吊架。MAX 的上、下翼梢从共同翼尖分出，短舱后缘带锯齿。

### 国航 B-1395 细节复核

| 后舱门与客舱窗 | 分叉翼梢正视 |
|---|---|
| ![后窗与门边的间隙](B-1395-aft.png) | ![上翼片和下翼片的外伸量](B-1395-front.png) |

[全机队舱门和翼上出口核对记录](Cabins.md)覆盖 17 个机型系列，包含三种 A321neo 舱门组合。

对照 B-1395 侧面照片，后门前的末扇窗与门框之间应保留机身蒙皮，蓝色细线从窗框下方通过。737-800 和 MAX 8 的客舱窗框及玻璃已从涂装移到机体。两侧窗列会避开舱门和翼上出口。窗距、缺窗和玻璃深度仍是近似值。

参照上方波音 MAX 三视图调整两个翼片的外伸量、后掠和端面。下翼片比上翼片短，向外下方展开，末端保留宽度。不是实机 CAD。

| 观察目标 | 翼尖 | 短舱 |
|---|---|---|
| 9M-AFE · A320-214 | [端板](9M-AFE-tip.png) | [CFM56-5B](9M-AFE-pod.png) |
| B-304F · A320-214 | [鲨鳍小翼](B-304F-tip.png) | [CFM56-5B](B-304F-pod.png) |
| B-309G · A320-271N | [鲨鳍小翼](../fleet/B-309G.png) | [PW1127G-JM](B-309G-pod.png) |
| G-TTNW · A320-251N | [鲨鳍小翼](../fleet/G-TTNW.png) | [LEAP-1A](G-TTNW-pod.png) |

比较同属国航的 [B-304F](https://www.jetphotos.com/photo/12306763) 与 [B-309G](https://www.jetphotos.com/photo/11936895)，可以固定航司和翼梢样式，单看发动机。机库可直接搜索 `A320ceo`、`A320neo`、`PW1127G` 或 `LEAP1A`。子型号与发动机的对应关系参考 [EASA A.064 型号资料](https://www.easa.europa.eu/en/downloads/16507/en#page=38)。短舱的前后位置、高度和外径采用游戏估值。发动机型号只控制外观。

**另外三种外形**　[A330-200](B-6540-tip.png) 和 [A330-300](../fleet/B-1020.png) 使用外倾、后掠、平截顶的小翼。[C919](B-659K-tip.png) 的外翼连续上弯。[A380](A6-EOQ-tip.png) 的翼尖围板同时向上和向下延伸。747-8 和 787 使用后掠翼尖。

## 03　起落架与机翼运动

| A380　放下 | 收轮中段 | 完全收起 |
|---|---|---|
| ![放下](gear-extended.png) | ![行程一半](gear-travel.png) | ![收上](gear-closed.png) |

机库按 **6** 看机腹，**9** 看前轮。拖动起落架滑块，由 100% 降至 0%。注意内侧盖板、翼下主轮和机身主轮的先后关系。盖板沿机腹切口生成，轮组收进机身后仍保留在场景里。宽体盖板折叠方式、连杆、轮组转向和时序使用游戏近似。端点测试与抽样检查不能排除所有行程和视角的穿模。

![C919 襟翼、副翼和扰流板](surfaces.png)

按 **7** 看机翼。先只调襟翼，观察前缘、后缘和整流罩，再拖动副翼检查左右差动。最后单独展开扰流板。图中 C919 使用 32° 展示值、右滚输入 78% 与 62% 扰流板指令。滑块表示游戏输入，实际舵面角度依铰链与联动而异。

## 04　机体与涂装

[国航 B-659K](../fleet/B-659K.png) 和[厦航试涂 SW-C919](repaint.png)共用机身、玻璃、出口、起落架及翼面。后者是为展示换装功能创建的组合。试涂不代表现实运营或注册情况。机库按 **F3** 可在当前姿态下切换航司。

## 05　按机型核对 JetPhotos

下表覆盖 17 个机型系列。每个系列至少核对一个 JetPhotos 条目的注册号、具体型号与运营人。外形观察以本地照片库为主，网上条目可能对应不同日期或拍摄角度。部分网页只能读取图注，未把这类页面当作原图测量依据。完整机号和原片文件名见[机队清单](../FLEET.md)及[照片索引](../../assets/references.json)。

| 系列 | JetPhotos 核对条目 | 游戏 | 本地照片观察与待核项 |
|---|---|---|---|
| 737-700 | [B-7088 · 737-7ME](https://www.jetphotos.com/photo/11714986) | [模型](../fleet/B-7088.png) | 侧面看短机身、单侧一处翼上出口。主轮窝结构仍简化。 |
| 737-800 | [B-5487 · 737-85C](https://www.jetphotos.com/photo/11174427) | [模型](../fleet/B-5487.png) | 着陆侧视，检查融合式小翼和机腹蓝带。未模拟压胎形变。 |
| 737 MAX 8 | [B-1395 · 737-8 MAX](https://www.jetphotos.com/photo/11846573) | [模型](../fleet/B-1395.png) | 正前下方看上下分叉翼尖和进气口。吊架曲面为估算。 |
| 747-8 | [B-2486 · 747-89L](https://www.jetphotos.com/photo/11613486) | [模型](../fleet/B-2486.png) | 左侧核对上层玻璃、局部双层客舱、腰线和凤凰。上层断面按图插值。 |
| 777-300ER | [B-1429 · 777-39LER](https://www.jetphotos.com/photo/11575390) | [模型](../fleet/B-1429.png) | 抬头姿态检查六轮主轮架和后掠翼尖。轮架倾角示意。 |
| 787-8 | [B-2760 · 787-8](https://www.jetphotos.com/photo/11981610) | [模型](../fleet/B-2760.png) | 左下方看翼尖上弯、锯齿短舱和短机身。部分舷窗遮板未复原。 |
| 787-9 | [B-1566 · 787-9](https://www.jetphotos.com/photo/12066854) | [模型](../fleet/B-1566.png) | 侧面看四片风挡、前门和机鼻下缘。驾驶舱内饰为简化模型。 |
| A319 | [B-6431 · A319-115](https://www.jetphotos.com/photo/11466154) | [模型](../fleet/B-6431.png) | 前侧看短机身和端板。前机身仍用通用截面。 |
| A320ceo | [9M-AFE · A320-214](https://www.jetphotos.com/photo/12071665) | [模型](../fleet/9M-AFE.png) | 侧面核对端板和较小的短舱。另以 9M-RAI 照片检查带鲨鳍小翼的构型。 |
| A320neo | [G-TTNW · A320-251N](https://www.jetphotos.com/photo/12028175) | [模型](../fleet/G-TTNW.png) | 侧前看鲨鳍小翼和大进气口。另核 B-309G 的 PW 发动机构型。 |
| A321 | [B-1877 · A321-232](https://www.jetphotos.com/photo/12143383) | [模型](../fleet/B-1877.png) | 俯视看长机身、翼前后舱门。具体座舱布局未复原。 |
| A321neo | [B-32CU · A321-251NX](https://www.jetphotos.com/photo/11612040) | [模型](../fleet/B-32CU.png) | 侧面核对长机身和翼上出口区域。不同客舱选项仍需逐架补充。 |
| A330-200 | [B-6540 · A330-243](https://www.jetphotos.com/photo/7969589) | [模型](../fleet/B-6540.png) | 前侧看倾斜的短翼梢和国航腰线。翼尖折角为估算。 |
| A330-300 | [B-1020 · A330-343](https://www.jetphotos.com/photo/11949056) | [模型](../fleet/B-1020.png) | 侧面看前后舱门与短翼梢。海南航空图案为简绘。 |
| A350-900 | [B-32CQ · A350-941](https://www.jetphotos.com/photo/11096445) | [模型](../fleet/B-32CQ.png) | 侧面看外翼上弯与翼梢。翼尖弹性形变未模拟。 |
| A380-800 | [A6-EOQ · A380-861](https://www.jetphotos.com/photo/12073075) | [模型](../fleet/A6-EOQ.png) | 对照双层出口、翼尖围板与四组主轮。轮舱机构为近似。 |
| C919 | [B-659K · C919](https://www.jetphotos.com/photo/12076382) | [模型](../fleet/B-659K.png) | 侧下方看机鼻侧窗、翼尖、起落架和下放的襟翼。出口另核厂商图纸。 |
| A380-800 | [B-6136 · A380-841](https://www.jetphotos.com/photo/8537626) | [模型](../fleet/B-6136.png) | 交叉检查另一航司的双层客舱和腰线。尚未分别建立两种 A380 的发动机。 |

## 06　复现

在项目虚拟环境运行 `python -m tools.studies`，从 [structure.json](../../assets/structure.json) 重画 SVG，并通过 Panda3D 生成局部图。运行 `python -m tools.fleet_preview` 重建全机预览。这里存放的是项目绘制的图和渲染结果，第三方照片及厂商原图仅以链接引用。

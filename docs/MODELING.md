# B-5487 建模与参考记录

## 身份与外观基准

- [AirNav Radar 的 B-5487 登记资料](https://www.airnavradar.com/data/registration/B-5487)与 [JetPhotos 的同机记录](https://www.jetphotos.com/photo/11631177)对应波音 737-85C，序列号 35058。机型属于 737-800。
- 以本机 `D:\photos\planes\B-5487.jpg` 中的厦航标准蓝白涂装为基准。摄影署名为 ZSFZ-hr。可在 [JetPhotos 注册号目录](https://www.jetphotos.com/registration/B-5487)对照该机不同涂装时期。浏览时看到[机腹缩略图](https://www.jetphotos.com/photo/12201634)，部分大图加载超时。未据此做相机标定、摄影测量或自动多视角重建。
- 第一版按本地照片中的标准涂装绘制。右侧题字依照用户提供的照片按机头方向排列，左侧题字位置、窗位、反光、机翼表面细节均有手工估算。注册号绘于后机身，前轮舱门标注 5487。白鹭、色带及窗门由程序重绘。没有把原照片或网络原图当作贴图发布。
- [波音官方 737NG 机场规划文档](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/737NG_REV_C.pdf#page=35)第 2.2.6 节是带翼梢小翼的 737-800W 三视图。第 2-14 页给出了机长 39.47 m、翼展 35.79 m、高度 12.55 m、机身宽度 3.76 m 和平尾全展 14.35 m。[波音三视图入口](https://www.boeing.com/commercial/airports/3-view)也列有独立的带翼梢小翼型号。

## 几何和验证

坐标单位为米。+X 向右，+Y 指向机头，+Z 向上。先按机身顶视半宽和侧视上下边界估算截面，再对机鼻加密放样。六块风挡采用分片玻璃和过渡面。风挡转角、雷达罩接缝、进气唇、翼根整流和垂尾轮廓仍需更多实测数据。起落架、舵面是独立的局部坐标节点。

在中立姿态下从导出文件重新读取，包围盒实测长 39.468 m、宽 35.790 m、高 12.550 m。测试仅约束外包尺寸，不能推断每处曲面的误差。BAM 保留静态中立姿态和独立舵面节点，包含六个内嵌纹理。游戏中的驱动逻辑、座舱和自定义着色器保留在 Python 工程内。

[737NG 飞行控制系统摘要](https://static1.1.sqspcdn.com/static/f/1003521/14628641/1318581726933/B737NG%2BFlight%2BControls.pdf#page=21)用于核对襟翼档位、前缘装置分段与伸展逻辑。模型分别驱动内外段后缘双缝襟翼、前缘装置、差动副翼、扰流板、水平安定面配平、升降舵和方向舵。运动速率、铰链坐标、转角限制和升阻系数为游戏近似。尚未实现液压冗余、弹性变形、故障模式或实机配平限制。

## 机队与近景检查

[厦航 B-5487 的机号资料](https://www.jetphotos.com/photo/11174427)和[南航 B-5699 的机号资料](https://www.jetphotos.com/photo/11251197)分别对应 737-85C 和 737-81B。后者序列号 38935，原片为 D 盘照片目录中的 B-5699.jpg。用 OpenVINO 在 NPU.0 运行 YOLOv8n-seg，本次检测置信度 0.9165，分割范围内核验尾翼、深蓝腰线和木棉花三个取样点。UV 为人工绘制，夕阳和曝光会影响采样色。注册号、机身文字、垂尾、方向舵、翼梢和前舱门按选择切换。照片不随项目分发。

- 在 `assets/fleet.json` 中把注册号绑定至相应规格、涂装和兼容的网格包。两架飞机共享同一 737-800W 铰链树。新机系需另建几何、关节和动力学配置。
- 机鼻在距雷达罩尖端 0.90–3.75 m 区域重建蒙皮。风挡边框与机身开口共边，玻璃向内退，过渡面与蒙皮接缝使用平滑法线。用查看器 4 号位从正面、斜前和侧面检查。
- 根据 [CFM56-7B 数据表](https://www.cfmaeroengines.com/wp-content/uploads/2017/08/FICHES_CFM56_170x260H-v8.pdf#page=4)和 [Safran 风扇资料](https://www.safran-group.com/download/media/2829#page=28)，风扇采用约 1.55 m 直径、24 片叶片。进气道向内过渡到圆形，外罩下缘压平。吊架、尾喷口、旋转锥和检修分缝为近似几何。
- [737 主轮收起后的外观说明](https://aviation.stackexchange.com/questions/32713/why-boeing-737-main-landing-gear-wells-have-no-doors/32715)用于核对外侧轮胎和轮毂可见的特征。主轮向内收入轮窝，前轮向前收起，两侧前轮舱门独立转动。轮舱内部及连杆简化，收放曲线仅用于展示。查看器 6 和 9 号位可拖动检查。
- 驾驶舱加入随动驾驶盘、操纵柱、双推力手柄、减速板和襟翼手柄。左右推力仍共用油门输入。驾驶舱布局、仪表及按钮只模拟部分功能。

## 复用方案评估

| 资源 | 本版决定 |
|---|---|
| [PMDG 737 for MSFS](https://pmdg.com/end-user-license-agreements/) | 没有取得可把该机型资产用于独立游戏的授权，未提取或移植模型 |
| [FlightGear 737-800](https://github.com/soitanen/737-800) | 仓库标注 GPL-2.0。后续若采用，需核对具体文件及分发条件，当前没有导入 |
| [AMV Lab 的通用 737](https://github.com/amvlab/aircraft-models) | 仓库提供 CC BY 4.0 模型。检查了无标识版 GLB，只有一个机体节点，无法直接驱动本版所需的独立舵面。未复制其网格 |
| [JSBSim 通用 737 配置](https://github.com/JSBSim-Team/jsbsim/blob/master/aircraft/737/737.xml) | 该配置的 94.70 ft 翼展与目标 NG 型号有差异。本版使用 JSBSim 引擎及独立 B738W XML。尚缺目标机的质量惯量、动力、气动导数和操纵响应实测数据 |

## 如何换用新的参考照片

1. 在 assets 中为机号记录来源、尺寸、原片文件名及 SHA-256。原片留在本机。新照片要重新选取机尾、机腹、浅蓝色带和深蓝文字位置。
2. 先运行 `.\.venv\Scripts\python.exe -m tools.vision`，掩膜存到 `.local/masks`。再执行 `.\.venv\Scripts\python.exe tools\survey.py --dir D:\photos\planes`。工具校验原片并从每个位置读取 9×9 像素中值。可加 `--mask .local/masks/B-5487.npz` 检查各取样点是否落在分割范围内。确认后加 `--write` 更新颜色文件。不同机号可传入另一份 JSON 路径。
3. 在 paint.py 中选定该机号的配置和色值。按机型补充截面、平面形状、机翼和铰链位置。照片取样只自动化颜色读取，几何仍需人工建模和对照。
4. 按[开发说明](DEVELOPMENT.md)重建 Blender 资产。运行尺寸测试及各视角截图。核对前后舱门、驾驶舱玻璃、起落架轴距、吊架、襟翼运动和两侧文字。公开发行前另外检查涂装、商标以及各外部素材的使用条件。

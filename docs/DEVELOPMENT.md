# 开发、验证与性能记录

## 运行架构

| 模块 | 当前实现 | 已验证范围及限制 |
|---|---|---|
| CPU 飞行动力学 | [JSBSim](https://github.com/JSBSim-Team/jsbsim) 1.3.3、assets/fdm/B738W/B738W.xml | 空中按 120 Hz 积分六自由度。地面采用独立的轮载和滑跑近似。机场建筑、山体和船只只渲染，未实现实体碰撞 |
| GPU 三维渲染 | Panda3D 1.10.16、GLSL、Intel Arc | 实测场景缓冲区 2880 × 1800、4× MSAA、六种相机，阴影、仪表和舵面实时更新。机场和天气为原创设定 |
| CPU 建模与 GPU 预览 | [Blender 4.5.12 LTS](https://pypi.org/project/bpy/4.5.12/)、bmesh、EEVEE | 参数化基础网格、Blender 金属零件与舵面铰接细节。保存后重新打开，36 个对象含动作，6 张图像已打包。EEVEE 渲染成功。未做 GPU 建模耗时归因 |
| NPU 推理 | [OpenVINO](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/npu-device.html) 2026.5.1 | Core Ultra 7 155H，Intel AI Boost，驱动 32.0.100.3104。读取 EXECUTION_DEVICES 并检查输出。游戏推理失败会切到 CPU，基准测试要求真 NPU |
| JSBSim 样本与 NPU 航迹预测 | tools/train.py、src/predict.py | CPU 生成轨迹并训练网络，NPU 每次预测 512 组杆量和油门，各含 16 个状态或输入变体。空中最多每秒 10 批，地面仅预热。给出维持当前输入的高度变化以及候选建议 |
| NPU 视觉 | [YOLOv8n-seg ONNX](https://huggingface.co/mobilint/YOLOv8n-seg)、[分割任务说明](https://docs.ultralytics.com/tasks/segment/) | 离线素材准备阶段识别 COCO 飞机类别并输出掩膜。原片只在本机读取。未做机号 OCR、具体机型分类、自动摄影测量或多视角重建 |

## 机型参数的证据边界

[建模记录](MODELING.md)列出了三视图和照片。模拟中以 35.79 m 为翼展，参考面积取 124.6 平方米。载荷恒定，等效总质量为 62,000 kg，三个主惯量暂设为 1.84、3.23、4.73 × 10⁶ kg·m²。推力模型按两发合计约 237 kN 和 2.6 秒的一阶响应设定。升阻系数、舵面行程、阻尼、配平和失速曲线用于游戏调校，无目标机试飞数据支持。

JSBSim 从气动轴上的合力、力矩和惯量计算运动。输入经辅助控制律转换为期望姿态变化率。推力按迎风轴上的等效前向力简化，未接入双发独立发动机、油耗、液压或真实自动飞行系统。驾驶舱中央仪表随状态变化，模式面板为示意，旋钮和按钮暂不能操作。着陆判定使用游戏阈值。

## 预测验证

训练和验证使用 CPU 上的 B738W 模型，固定初始高度 150 m，步长 0.04 s，每条 100 步。独立样本数为 65,536 和 4,096。预测网络使用速度、垂速、姿态、当前动力、襟翼、起落架、扰流板、杆量、油门和配平。每组候选的 15 个额外样本用于估计对小扰动的敏感程度。实际操纵时滚转与方向舵会变化，预测时两者按中立处理。训练未覆盖滑跑、触地、极端姿态、天气和高空稀薄空气。此模型不承担飞行控制。

在 4,096 条验证数据上，NPU 输出相对本项目 JSBSim 四秒推演的平均绝对误差为高度变化 1.126 m、垂速 0.439 m/s、水平速度变化 0.236 m/s。不能据此推断相对真实 737 的误差。

本机一次测试，每项计时 250 批。包含特征准备、设备调用和结果读取，不含游戏渲染、网络训练、模型编译和候选排序。小批次的 CPU 使用单线程 NumPy。OpenVINO CPU 对照使用其默认调度。

| 输入行数 | 实现 | 中位时延 ms | P95 ms |
|---|---|---:|---:|
| 512 | NPU.0 | 0.726 | 1.282 |
| 512 | NumPy CPU | 0.391 | 0.984 |
| 8192 | NPU.0 | 1.221 | 2.073 |
| 8192 | OpenVINO CPU | 4.665 | 7.382 |
| 8192 | NumPy CPU | 18.220 | 23.846 |

旧版曾以 2880 × 1800 和 4× MSAA 离屏渲染 90 帧，约 51.6 帧/秒。这次测试包含 360 个 JSBSim 积分步与 29 批 NPU 预测。该数值只代表短时离屏样本。NPU 负责推理，无法由此推断整机帧率提升幅度。

本地 B-5487.jpg 的 NPU 视觉测试输出类别为 airplane，置信度 0.9185，像素检测框为 [72, 272, 1840, 831]。掩膜分辨率 160 × 160，含缩放和补边参数。四处涂装取样中心均在掩膜内。翼尖和探头等细小轮廓有误差，尺寸以图纸为准。脚本校验 ONNX 权重散列，首次需要下载模型。外部视觉权重不随 Git 分发。

## 窗口、场景与辅助飞行验证

主程序和航模窗口各自持有 Panda3D 实例。窗口按像素大小更新场景缓冲，主菜单和 HUD 单独缩放。实测从 1080 × 702 改为 1344 × 756 后，4× MSAA 缓冲同步更新。F11 进入 2880 × 1800，再次按下回到原尺寸。最小化与恢复时保留暂停状态。飞行中用 Esc 暂停和继续，M 明确返回菜单。

跑道、标线、沿岸草地和海面共用透视相机。主视图改用逐片元对数深度，正交阴影通道保持原有算法。着色器根据屏幕像素覆盖过滤细线，城市和树木使用静态阴影图。执行 `python -m tools.check_ground` 可切换相同场景的深度写法，在 810 m 高、1280 × 720 的俯视画面中水平移动八次，每步 0.02 m。按 RGB 任一通道相邻帧差值超过 35 计数，一次本机测试中标准深度平均 122,685.875 像素，对数深度平均 77 像素。该指标包含正常边缘移动，仅用于复查这一机位的严重闪烁。

AI 辅助起飞用本地 HTTP 服务 game2player-4b。独立线程编码 720 × 96 提示条并请求推理，最多一条在途请求，空闲后才读取最新提示。主线程验证任务代号、飞行阶段、时间和动作，8 秒后拒收，暂停、复位和手动接管使请求失效。未连接或超时回退到实时辅助。模型仅发起加油门和收轮，控制器负责 145 KT 抬轮、姿态和收轮保护。飞行中的 NPU 航迹预测独立运行。

本机 1280 × 720 离屏集成试飞中，W 指令耗时 2.00 秒，G 指令耗时 2.02 秒，模型实际触发两项操作。两次请求共覆盖 175 帧，117 帧有位置变化。飞机在离地约 6.2 英尺时开始收轮，并达到 500 英尺。单次试验不能证明独立视觉驾驶、自动降落或所有机器上的帧率。已有服务时运行 `python -m tools.pilot_check`，测试同时检查目标完成和实际动作来源。

## 开发命令

从仓库根执行以下 PowerShell 命令。游戏环境使用 Python 3.12，启动器可完成初始化。

```powershell
.\play.cmd
.\play.cmd --capture
.\hangar.cmd --capture --size 1920x1200
.\.venv\Scripts\python.exe -m tools.check_ground
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m tools.benchmark
.\.venv\Scripts\python.exe -m tools.vision
.\.venv\Scripts\python.exe tools\survey.py --mask .local\masks\B-5487.npz
.\.venv\Scripts\python.exe -m tools.export
```

截图和掩膜在 .local 下。导出的 BAM 置于 dist。重新训练会替换 assets/preview.npz 并在 .local 生成验证数组，先保存手动调整。

```powershell
$env:OPENBLAS_NUM_THREADS='1'
.\.venv\Scripts\python.exe -m tools.train
.\.venv\Scripts\python.exe -m tools.benchmark
```

## Blender 工作流

本机已单独创建 .local/bpy，使用 Python 3.11 和 bpy 4.5.12。可直接执行下方的导出命令。其他机器可用 Python 3.11 创建同名虚拟环境，安装 `bpy==4.5.12` 和 `numpy==1.26.4`。游戏本身无须安装 Blender。

- 打开 assets/B-5487.blend，帧 1 为中立姿态，54 至 90 为舵面检查姿态，144 回中。此动作仅供检查各轴和联动。运动中会同时演示收轮、方向舵、配平与襟翼，并非实际飞行程序。
- 编辑已有网格时保留父级、节点名与 sw_index。在编辑模式调整顶点，材质沿用 srgb 属性。运行时轴心由 ng.py、gear.py 和 transport.py 等模块定义，涂装由 paint.py 和 liveries.py 生成。编辑了 Blender 内的位置、纹理或关键帧后需同步对应运行时参数。
- 保存手调结果后执行下方第一条命令，仅从现有 .blend 重新烘焙。程序检查节点名与层级顺序。运行时保留舵面驱动，载入 111 个网格、66,310 个三角面。完整重建会覆盖 .blend 和网格包，仅在确认要采用生成脚本时执行最后两条命令。

```powershell
.\.local\bpy\Scripts\python.exe tools\rebake.py
# 从参数化模板完整重建
.\.venv\Scripts\python.exe -m tools.stage
.\.local\bpy\Scripts\python.exe tools\blender_build.py
```

## 机队维护

[支持的注册号](FLEET.md)由数据文件生成。新增机号时先在 `assets/fleet.json` 写明具体型号、系列、涂装键和可核对的来源。机身配置在 `assets/types.json`，涂装及航司名称在 `assets/airlines.json`。同一系列有不同发动机或翼尖时，在 `assets/variants.json` 定义物理构型，在机号条目中引用 `variant`。不要在涂装或机号条目覆盖任何几何尺寸。

- `src/design.py` 读取与航空公司无关的机型和构型。`assets/structure.json` 保存以机鼻为原点向后的截面、玻璃角点、客舱、轮组和发动机站位。负站位从尾端计。机库和游戏通过 `Airframe` 装配同一套关节。
- `src/fleet.py` 解析真实注册号和本地试涂键 `原机号@涂装键`。只有 `Airframe.paint` 切换材质和显示信息。换涂装不会改变翼梢构型、轮组、玻璃、舵面、轮舱和操纵姿态。同一构型下有多条记录时取清单中的第一条。小窗布局在 `src/cabin.py` 或 `src/loft.py` 内按机型定义。
- F5 在独立机库保存选择并启动 `src.game --depart`。从游戏里打开的机库用退出码 42 通知原进程进入或恢复飞行。Enter 仅保存。背景预览可以使用自定义试涂，清单和统计仅包括注册号。

```powershell
# 已激活游戏虚拟环境。扫描只写文件名、摘要和 Markdown，原片留在本地。
python -m tools.catalog --scan D:\photos\planes
# 从已提交索引更新表格，无需原片
python -m tools.catalog
# 单独渲染一架或省略机号批量渲染全部飞机
python -m tools.fleet_preview B-659K
# 重新生成原创截面图和局部图，保留手写设计索引
python -m tools.studies
python -m tools.catalog --check
# 按注册号导出中立姿态和层级
python -m tools.export B-659K
# 导出可编辑的 C919 场景到 dist，不会改动 737-800 源文件
python -m tools.stage B-659K
.\.local\bpy\Scripts\python.exe tools\blender_build.py B-659K
```

扫描会把同一机号的编号后缀和大小写归并。遇到新机号或缺图会中止，供人工核对。用 `--scan` 与 `--check` 组合可以对照原片重新计算散列，不改动索引。主机 B-5487 按上节流程处理，其他机号的 Blender 文件导出到 `dist`，供检查和编辑。运行时不会自动读入这些独立场景。

本次用 Panda3D 逐机执行收轮、半行程和放轮，检查发动机数、机轮接地和模型长宽高，并输出 80 张预览。单元测试另覆盖 6、10、14、18、22 轮布局、737 前轮折叠后与舱壁的间隙、涂装切换、机号检索、输入和飞行任务。尺寸测试只比较游戏网格与配置值，无法证明实机精度。

## 代码与素材规范

- Git 跟踪源码、训练权重、资产参数、Blender 源文件和运行网格。虚拟环境、原片、临时下载和可再生的 BAM 不进入仓库。未经检查的模型或摄影作品不打包。
- 坐标采用米和秒，角度默认度，JSBSim 的英制、弧度转换集中在 fdm.py。物理步长与绘制频率分离。更换气动模型后重训预测网络，记录来源与验证误差。
- 采用 pyproject.toml 中的 Ruff 规则。提交前运行 `ruff format --check src tests tools`、`ruff check src tests tools` 和单元测试。涉及外观的修改另检查六视角截图。对模型细节、参数来源、测试数据和已知限制分开记录。

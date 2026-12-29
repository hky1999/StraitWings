# 海峡之翼 · Strait Wings

在海岬湾的 05 跑道驾驶厦航 B-5487 或南航 B-5699。游戏有起飞和五边进近两个入口，起飞后可自由飞行。沿海机场为虚构场景。供娱乐和开发调试使用，不能用作真实飞行或训练依据。

![B-5487 实机渲染](docs/previews/main.png)

[机鼻近景](docs/previews/nose.png) · [驾驶舱](docs/previews/cockpit.png) · [放下襟翼](docs/previews/wing.png) · [外部追尾](docs/previews/depart.png) · [海上进近](docs/previews/airborne.png)

## 在 Windows 上运行

双击 **play.cmd**。本机的 Python 3.12 虚拟环境已配置好。重新克隆时需有 Python 3.12，脚本会在项目内建虚拟环境并从 requirements.txt 安装依赖。使用系统的微软雅黑、Arial 和 Consolas 字体。游戏无需联网或原始照片即可运行。

默认打开带标题栏的 Windows 窗口，支持拖动缩放、最大化和最小化。F11 在当前窗口与主屏幕无边框全屏之间切换，返回时恢复窗口位置与大小。最小化后飞行自动暂停，恢复窗口后按 Esc 继续。本机已实测 Intel Arc 渲染 2880 × 1800，场景缓冲区启用 4× MSAA。若需减轻显卡负担，可以从 PowerShell 执行 `.\play.cmd --size 1920x1200`。在无 NPU 时预测会切回 CPU，亦可执行 `.\play.cmd --cpu`。

### 独立航模窗口

双击 **hangar.cmd** 或在游戏中按 **L**。飞行时打开会暂停当前任务。回到游戏窗口按 Esc 继续。

- 左键拖动环视，右键拖动平移，滚轮缩放。数字 1–9 对应全机、侧面、正面、机鼻、发动机、机腹、机翼、尾翼、前轮。
- 拖动右侧滑块可连续检查八项运动。起落架 0% 为收上，100% 为放下。空格播放或停止收放动画，R 复位。查看器中的角度与行程只用于检查模型。
- 点“切换机型 / 涂装”或按 Tab 预览另一架，点“用于飞行”或按 Enter 保存。游戏会同步机号和涂装，不改变飞行状态。选择保存在 `.local/aircraft.txt`。
- 厦门航空 B-5487 和中国南方航空 B-5699 是两架 737-800，使用同一个带翼梢小翼的 Blender 机身与飞行模型。尚未加入其他机身长度的机型。

[航模窗口](docs/previews/studio.png) · [风挡](docs/previews/quarter.png) · [发动机](docs/previews/engine.png) · [收起主轮](docs/previews/wells.png) · [前轮舱门](docs/previews/nosegear.png) · [南航涂装](docs/previews/southern.png) · [机场上空](docs/previews/apron.png)

### 第一次起飞

1. 按 Enter，起飞襟翼预置为 5。按住 W 将油门推至 100%，松开后油门保持原位。
2. 游戏中空速达到 145 节后按 ↓ 抬头，到约 10° 时松开。离地后按 G 收轮。
3. 到达 500 英尺且起落架收起后完成任务，可继续自由飞行。用 V 逐档收襟翼，用 S 和 ↑ 控制爬升。

### 进近与着陆

按 T 从 05 跑道前约 2.25 公里开始，起落架放下、襟翼 30。保持对正，中线偏离时轻点 Q 或 E。高度约 30 英尺时点按 ↓ 约半秒拉平并按 S 收油门。接地后按住空格直至停稳。游戏按接地点、姿态、接地率和是否在跑道上停稳判定结果。上述数值仅适用于本游戏。

| 按键 | 动作 |
|---|---|
| W / S | 加油门 / 收油门 |
| ↓ / ↑ | 拉杆 / 推杆，驱动升降舵 |
| A / D | 左右滚转，联动副翼与扰流板 |
| Q / E | 左右方向舵，地面联动前轮 |
| J / K | 低头 / 抬头配平，改变水平安定面角度 |
| F / V | 襟翼放一档 / 收一档，可用 UP、1、2、5、10、15、25、30、40 |
| B / G / 空格 | 扰流板 / 起落架 / 刹车 |
| C 或 1 到 6 | 追尾、驾驶舱、右翼、左后方、环绕、机鼻 |
| 左键拖动 / 滚轮 | 环绕 / 缩放，主菜单也支持 |
| H / P / N | 帮助 / 暂停 / 静音 |
| F10 / F11 / F12 | 隐藏飞行界面 / 切换窗口 / 截图至 .local |
| R / T / M | 重开当前任务 / 从进近开始 / 返回主菜单 |
| Esc | 关闭帮助，飞行中暂停或继续，在菜单退出 |
| L | 打开独立航模窗口 |
| I | AI 辅助起飞或接管，手动操纵也会立即接管 |

### AI 辅助起飞

默认手动飞行。本机可双击 `.local\pilot-lab\pilot.cmd` 启动本地模型服务及游戏，在主菜单或起飞任务中按 **I**。再次按 I，或操作油门、舵面、刹车、起落架等，即切回手动。按 R 重开时也会切回手动。进近任务保持手动。

Game2Player 在本机 Arc GPU 上读取单独绘制的游戏提示条。它只决定开始加油门和离地后收轮。游戏控制器用实时空速和姿态完成抬轮、爬升与收轮保护。达到任务目标后交还操纵。状态条会显示模型延迟、离线或实时辅助状态。模型未连接时也可用规则辅助。手动和航模查看均不依赖模型服务。

模型文件与服务脚本仅保存在本机，没有纳入 Git。已有服务时直接运行 `play.cmd` 即可使用。用 `.local\pilot-lab\pilot.cmd fly` 测试实时集成，`pilot.cmd step` 为早期逐步离屏试验。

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
| src/airframe.py、mesh.py、paint.py | 截面放样、舵面铰链、参数化涂装 |
| tools/vision.py、survey.py | NPU 识别与分割、标准涂装色彩取样 |
| src/cockpit.py | 机长视角和动态仪表 |
| src/airport.py、light.py、shaders | 跑道、航站楼、塔台、海面、天空和阴影 |
| src/predict.py、assets/preview.npz | 异步航迹预测与自训权重 |
| [建模与来源记录](docs/MODELING.md) | 照片取样、参考图纸、资产判断与精度边界 |
| [开发与性能记录](docs/DEVELOPMENT.md) | 重建环境、测试、NPU 实测和维护规范 |

修改后在仓库根运行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`。执行 `.\.venv\Scripts\python.exe -m tools.export` 可生成带纹理与舵面层级的 Panda3D 模型 `dist/B-5487.bam`。运行时由程序建立机体节点与铰链，再加载 Blender 产出的网格。BAM 为可重建的导出物。

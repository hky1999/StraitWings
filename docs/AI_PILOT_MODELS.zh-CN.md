# 海峡之翼 · 本地 AI 飞行员选型与测试方案

**调研日期** 2026 年 12 月 29 日　｜　**目标载具** 厦航 B-5487 · Boeing 737-85C　｜　**平台** Windows 11

目标是让本机上的多模态模型观察游戏画面，选择动作，接收操作后的新画面，独立完成起飞和着陆任务。第一轮优先验证模型能否在游戏持续运行时及时操纵飞机。

## 选型结论

- **首先测试 GameScaling-2B-S3。** 它基于 Qwen3.5-2B，能输出短时间内的一串键鼠动作，适合验证实时操纵。先测从截图到动作生效的完整耗时。
- **用 Game2Player-4B 做对照。** 它根据任务、画面和操作历史选择下一步动作，适合检查模型能否按顺序完成起飞、收轮和爬升。其[论文](https://arxiv.org/abs/2611.24154)提交于 2026 年 11 月 18 日。
- **用原生 Qwen3.5-4B 建立基准。** 在相同画面和控制权限下比较通用模型与游戏专用模型。若延迟过高，再试 Qwen3.5-2B。
- **另测 LFM3-VL-2B 的 NPU 路径。** Intel 提供了面向本机处理器代际的版本。当前驱动低于该版本列出的基线，详见下文。

这份方案记录了选型时的计划。随后已用 Game2Player-4B 完成一次带游戏提示条和实时控制器的起飞验证，详见[开发记录](DEVELOPMENT.md)。公开游戏评测尚不能证明它们能在《海峡之翼》中驾驶 B-5487。下列任务和指标用于验证这一点。

## 本机资源

| 项目 | 本次检查结果 | 对部署的影响 |
|---|---|---|
| CPU | Intel Core Ultra 7 155H，16 核，Core Ultra Series 1 | 优先用 CPU 跑量化模型，给物理计算和游戏主线程留出余量 |
| GPU | Intel Arc 集成显卡，峰值 18 TOPS（INT8） | 优先渲染场景，再比较部分推理交给核显后的游戏帧时间 |
| NPU | Intel AI Boost，峰值 11 TOPS（INT8） | 适合测试 OpenVINO 支持的模型，需逐个核对驱动与平台 |
| 内存 | 安装 32 GB，系统可见 31.37 GiB，检查时可用 12.22 GiB | 核显也会占用系统内存，建议先单独加载一个 2B 或 4B 模型 |
| 系统与屏幕 | Windows 11 家庭中文版，2880 × 1800 | 推理输入单独缩放，保留仪表读数清晰的局部画面 |
| 运行环境 | OpenVINO 2026.5.1，NPU 驱动 32.0.100.3104 | 现有小型网络已跑通，大模型兼容性须另验 |

内存可用量随其他进程变化。[Intel 155H 官方规格](https://www.intel.com/content/www/us/en/products/sku/236847/intel-core-ultra-7-processor-155h-24m-cache-up-to-4-80-ghz/specifications.html)给出的是理论峰值，无法据此推算模型每秒能作出几次有效决策。

## 候选模型与下载入口

| 模型 | 输入与输出 | 建议用途 | 本地文件参考 |
|---|---|---|---|
| [GameScaling-2B-S3](https://huggingface.co/THUSI-Lab/GameScaling-2B-S3) | 当前画面、近期画面和动作 → 接下来 200 ms 的键鼠动作 | 跑道纠偏、连续短动作 | [社区 GGUF](https://huggingface.co/mradermacher/GameScaling-2B-S3-GGUF) 约 2.2 GB |
| [Game2Player-4B](https://huggingface.co/game2player/Game2Player-4B) | 游戏规则、任务、画面和历史动作 → 下一次键鼠操作 | 按任务切换飞行阶段 | [社区 GGUF](https://huggingface.co/mradermacher/Game2Player-4B-GGUF) 约 3.7 GB |
| [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | 画面和文字 → 文字或工具调用 | 判断飞行阶段、生成受约束的操作指令 | [OpenVINO INT4](https://huggingface.co/OpenVINO/Qwen3.5-4B-int4-ov/tree/main) 仓库约 3.58 GB |
| [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) | 画面和文字 → 简短指令 | 降低推理开销，与 4B 对照 | [OpenVINO INT4](https://huggingface.co/OpenVINO/Qwen3.5-2B-int4-ov) |
| [Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) | 局部画面和问题 → 单项读数或状态 | 测试空速、高度、起落架等单项识别 | [Ollama 多模态版本](https://ollama.com/library/qwen3.5:0.8b) |
| [LFM3-VL-2B](https://huggingface.co/LiquidAI/LFM3-VL-2B) | 画面和文字 → 判断或指令 | 单独评估 Intel NPU 路径 | [OpenVINO INT4 分组量化版](https://huggingface.co/OpenVINO/LFM3-VL-2B-int4-gq-ov) |

两款游戏模型的体积按社区模型卡中 `Q4_K_M` 主文件与同仓库 `mmproj-Q8_0` 视觉组件合计估算。运行时还会使用上下文缓存、图像处理缓冲和临时内存。使用 [llama.cpp 多模态接口](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md) 时，要确认视觉组件已加载，并用两张不同的截图检验输出是否随画面改变。

**为什么仍选 Qwen3.5 小模型？** [Qwen 官方发布记录](https://github.com/QwenLM/Qwen3.8)列出了 2026 年 3 月 2 日发布的 0.8B、2B、4B 和 9B 版本。更新的 [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) 每次仅激活部分参数，但仍需存放大规模权重和额外嵌入表。在本机同时运行游戏时，近期基于小型 Qwen 训练的游戏模型更值得优先验证。

## NPU 的适用范围

1. **已有实测。** 项目中的[航迹预测器](../src/predict.py)在 `NPU.0` 上运行过两次。每批 512 组操纵输入，首次约 88.53 ms，第二次约 1.69 ms。它学习的是[游戏简化动力学](../src/flight.py)，预测 4 秒后的高度变化、垂速和速度变化。这两次计时仅适用于该网络。
2. **Qwen 优先从 CPU 起测。** [Qwen3-VL-4B 的 NPU 优化版](https://huggingface.co/OpenVINO/Qwen3-VL-4B-Instruct-int4-gq-ov)列出 Ultra 200V 和 Series 3，[Qwen3.5-0.8B NF4 版](https://huggingface.co/OpenVINO/Qwen3.5-0.8B-nf4-ov)列出 Series 3。两者的平台清单均未列出本机 155H。常规 OpenVINO INT4 文件也需要实测设备兼容性。
3. **优先核验 LFM3-VL-2B。** [Intel 发布的模型卡](https://huggingface.co/OpenVINO/LFM3-VL-2B-int4-gq-ov)明确列出 Core Ultra Series 1，要求 OpenVINO 2026.5.1 和 Windows NPU 驱动 32.0.100.4023 或更高基线。本机驱动为 32.0.100.3104。满足条件后，应分别记录语言模型和视觉组件的执行设备。指定 `NPU` 只说明语言模型选择了 NPU。

## AI 飞行员如何接入游戏

| 模式 | 模型可以观察什么 | 游戏执行什么 |
|---|---|---|
| 纯视觉 | 驾驶舱画面、任务、允许的按键、近期操作 | 把模型的按键和持续时间映射到游戏内部操纵量，隐藏遥测仅用于评分 |
| 视觉加遥测 | 同一画面，附空速、高度、垂速、航向和舵面状态 | 模型选择目标或动作，底层控制器持续调整操纵量 |

两种模式分开计分。第一种衡量模型靠画面独立驾驶的能力，第二种衡量模型和控制器配合完成任务的能力。

**建议的运行流程**

1. 游戏输出带模拟时间戳的画面。首轮试用 640 × 360 全景，并给关键仪表保留清晰的局部图。所有候选模型使用同一组画面。
2. 独立推理线程读取最新观测。队列只保留最新一帧，记录每个动作基于哪一帧生成。
3. 输出只允许映射到游戏内的升降舵、副翼、方向舵、油门、配平、刹车、襟翼、扰流板和起落架。拒绝未定义动作，超时释放持续按键，并允许玩家立即接管。
4. [飞行模块](../src/flight.py)定义的物理步长为 1/120 秒。模型按自身速度异步决策，物理循环独立推进。GameScaling 的 200 ms 指动作覆盖时长。若每轮观察、推理、解析和执行超过 200 ms，下一段动作就可能来不及衔接。
5. 保存画面编号、原始输出、实际动作、模拟时间与结果，支持失败回放。纯视觉模式不把评分数据传回模型。

## 第一轮对比测试

先从相同初始状态回放，再开启实时运行。分别记录暂停等待决策和连续运行的结果，避免把模型理解错误与反应过慢混为一谈。[GameScaling 项目](https://gamescaling.github.io/)也区分这两类评测。

| 阶段 | 测试任务 | 关键指标 |
|---|---|---|
| 识别 | 在不同截图中读取仪表并判断跑道偏移 | 数字误差、左右方向判断准确率、无效输出比例 |
| 起飞 | 从 05 跑道起飞，收起落架，爬升至 500 英尺 | 成功率、最大中线偏差、误操作次数 |
| 着陆 | 从相同进近状态开始，在跑道内接地并停稳 | 成功率、接地垂速、横向偏差、停止位置 |
| 综合任务 | 后续扩展到爬升至 3000 英尺、完成五边航线并返场 | 全程完成率、接管次数、失败阶段 |

每个模型先单独运行，固定游戏版本、场景、分辨率和动作权限。建议每个场景至少重复 10 次，记录从截图到执行的延迟中位数和 P95、动作超时率、游戏帧时间、峰值内存和实际推理设备。优先选择实时任务完成率高、无需频繁接管且对游戏帧率影响小的方案。

本报告保留选型时的硬件和驱动快照。所有测试均针对本地游戏，不适用于真实航空器操作。

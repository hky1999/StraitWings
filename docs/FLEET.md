# 海峡之翼 · 机队清单

这是民航索引。按 **F4** 可进入[军机机库](AIRSHOW.md)，单独查看 16 型军机及其参考照片。

共 **80 个注册号**，覆盖 **17 家航司、17 个机型系列、22 种构型**。按机号整理了 136 张参考照片，同一机号多张照片合并为一项。航司按参考时期记录，每个机号选用一种代表涂装。外部资料用来核对注册号和型号，可能拍摄于不同年份。

首页右上角点 **选择飞机** 或按 **L** 进入机库。下拉筛选机型、航司或输入机号，点击机号后，点[驾驶这架飞机](previews/hangar-action.png)或按 **F5** 从跑道开始。点 **选用并回主菜单** 可以继续选进近或航线。**F3** 更换涂装，**Enter** 保存选择，SW 开头为试涂。点击下表机号看游戏渲染，具体型号链接到外部资料。

所有条目都能查看、操纵可动部件和用于飞行。737-800 共享可编辑的 Blender 机体，其余机型按尺寸生成参数化外形。桌面版按构型加载 JSBSim，按系列选择驾驶舱。换涂装保留构型和动力学。网页版按系列使用独立的简化飞行算法。子型号、个别彩绘、改装及拍摄日期的差异并未逐一复原。

[设计草图和逐型核对](design/README.md) · [游戏与按键](../README.md) · [建模依据与精度](MODELING.md) · [机号数据](../assets/fleet.json) · [照片索引](../assets/references.json)

[按构型查找](#按构型查找) · [分航司索引](#分航司索引) · [起降速度与操纵](Dynamics.md) · [机体复核图册](design/wing-review/README.md) · [各航司尾标](design/liveries/README.md) · [反推与滑跑](Rollout.md)

## 按构型查找

点机型看驾驶舱，点 JSBSim 代号查看桌面版动力学文件。机库按系列合并筛选。[游戏擦尾角](Dynamics.md#机体接地)是当前网格主轮在地、无侧倾时的几何接触角，仅供检查建模，不能用于实际飞行。

| 机型与驾驶舱 | 构型 | 翼尖 | 游戏擦尾角 | JSBSim | 数量 | 注册号及预览 |
|---|---|---|---:|---|---:|---|
| [737-800](design/cockpit/737-800.png) | `737-800` | 融合式翼梢 | 7.5° | [B738W](../assets/fdm/B738W/B738W.xml) | 31 | [B-1213](fleet/B-1213.png)、[B-1372](fleet/B-1372.png)、[B-1478](fleet/B-1478.png)、[B-1547](fleet/B-1547.png)、[B-1728](fleet/B-1728.png)、[B-1731](fleet/B-1731.png)、[B-1958](fleet/B-1958.png)、[B-1990](fleet/B-1990.png)、[B-1996](fleet/B-1996.png)、[B-207Z](fleet/B-207Z.png)、[B-5388](fleet/B-5388.png)、[B-5423](fleet/B-5423.png)、[B-5430](fleet/B-5430.png)、[B-5447](fleet/B-5447.png)、[B-5465](fleet/B-5465.png)、[B-5487](fleet/B-5487.png)、[B-5603](fleet/B-5603.png)、[B-5628](fleet/B-5628.png)、[B-5630](fleet/B-5630.png)、[B-5653](fleet/B-5653.png)、[B-5699](fleet/B-5699.png)、[B-5712](fleet/B-5712.png)、[B-5735](fleet/B-5735.png)、[B-5782](fleet/B-5782.png)、[B-5791](fleet/B-5791.png)、[B-5845](fleet/B-5845.png)、[B-6486](fleet/B-6486.png)、[B-6818](fleet/B-6818.png)、[B-7181](fleet/B-7181.png)、[B-7565](fleet/B-7565.png)、[B-7566](fleet/B-7566.png) |
| [737-700](design/cockpit/737-700.png) | `737-700` | 融合式翼梢 | 8.4° | [B737](../assets/fdm/B737/B737.xml) | 1 | [B-7088](fleet/B-7088.png) |
| [737 MAX 8](design/cockpit/737-MAX-8.png) | `737 MAX 8` | 上下分叉翼梢 | 7.5° | [B38M](../assets/fdm/B38M/B38M.xml) | 1 | [B-1395](fleet/B-1395.png) |
| [A319](design/cockpit/A319.png) | `A319` | 翼尖围板 | 15.8° | [A319](../assets/fdm/A319/A319.xml) | 1 | [B-6431](fleet/B-6431.png) |
| [A320](design/cockpit/A320.png) | `A320` | 翼尖围板 | 10.3° | [A320](../assets/fdm/A320/A320.xml) | 3 | [9M-AFE](fleet/9M-AFE.png)、[B-6286](fleet/B-6286.png)、[B-6358](fleet/B-6358.png) |
| [A320](design/cockpit/A320.png) | `A320-shark` | 鲨鳍小翼 | 10.3° | [A320S](../assets/fdm/A320S/A320S.xml) | 4 | [9M-RAI](fleet/9M-RAI.png)、[B-1685](fleet/B-1685.png)、[B-304F](fleet/B-304F.png)、[B-8393](fleet/B-8393.png) |
| [A320neo](design/cockpit/A320neo.png) | `A320neo` | 鲨鳍小翼 | 10.3° | [A20N](../assets/fdm/A20N/A20N.xml) | 1 | [G-TTNW](fleet/G-TTNW.png) |
| [A320neo](design/cockpit/A320neo.png) | `A320neo-PW` | 鲨鳍小翼 | 10.3° | [A20NP](../assets/fdm/A20NP/A20NP.xml) | 3 | [B-309G](fleet/B-309G.png)、[B-30FL](fleet/B-30FL.png)、[B-322G](fleet/B-322G.png) |
| [A321](design/cockpit/A321.png) | `A321` | 翼尖围板 | 9.2° | [A321](../assets/fdm/A321/A321.xml) | 4 | [B-2284](fleet/B-2284.png)、[B-6553](fleet/B-6553.png)、[B-6628](fleet/B-6628.png)、[B-6741](fleet/B-6741.png) |
| [A321](design/cockpit/A321.png) | `A321-shark` | 鲨鳍小翼 | 9.2° | [A321S](../assets/fdm/A321S/A321S.xml) | 1 | [B-1877](fleet/B-1877.png) |
| [A321neo](design/cockpit/A321neo.png) | `A321neo` | 鲨鳍小翼 | 9.2° | [A21N](../assets/fdm/A21N/A21N.xml) | 2 | [B-32CU](fleet/B-32CU.png)、[B-32E5](fleet/B-32E5.png) |
| [A321neo](design/cockpit/A321neo.png) | `A321neo-classic` | 鲨鳍小翼 | 9.2° | [A21NP](../assets/fdm/A21NP/A21NP.xml) | 1 | [B-301E](fleet/B-301E.png) |
| [A321neo](design/cockpit/A321neo.png) | `A321neo-single` | 鲨鳍小翼 | 9.2° | [A21NS](../assets/fdm/A21NS/A21NS.xml) | 2 | [B-32J5](fleet/B-32J5.png)、[B-32L6](fleet/B-32L6.png) |
| [C919](design/cockpit/C919.png) | `C919` | 上弯翼尖 | 10.6° | [C919](../assets/fdm/C919/C919.xml) | 1 | [B-659K](fleet/B-659K.png) |
| [787-8](design/cockpit/787-8.png) | `787-8` | 后掠翼尖 | 9.0° | [B788](../assets/fdm/B788/B788.xml) | 4 | [B-2723](fleet/B-2723.png)、[B-2760](fleet/B-2760.png)、[B-2761](fleet/B-2761.png)、[B-2768](fleet/B-2768.png) |
| [787-9](design/cockpit/787-9.png) | `787-9` | 后掠翼尖 | 7.4° | [B789](../assets/fdm/B789/B789.xml) | 4 | [B-1546](fleet/B-1546.png)、[B-1566](fleet/B-1566.png)、[B-207U](fleet/B-207U.png)、[B-7838](fleet/B-7838.png) |
| [777-300ER](design/cockpit/777-300ER.png) | `777-300ER` | 后掠翼尖 | 7.4° | [B77W](../assets/fdm/B77W/B77W.xml) | 4 | [A6-ECM](fleet/A6-ECM.png)、[A6-ENM](fleet/A6-ENM.png)、[A6-EQF](fleet/A6-EQF.png)、[B-1429](fleet/B-1429.png) |
| [747-8](design/cockpit/747-8.png) | `747-8` | 后掠翼尖 | 8.1° | [B748](../assets/fdm/B748/B748.xml) | 1 | [B-2486](fleet/B-2486.png) |
| [A330-200](design/cockpit/A330-200.png) | `A330-200` | 外倾小翼 | 8.7° | [A332](../assets/fdm/A332/A332.xml) | 2 | [B-5979](fleet/B-5979.png)、[B-6540](fleet/B-6540.png) |
| [A330-300](design/cockpit/A330-300.png) | `A330-300` | 外倾小翼 | 7.5° | [A333](../assets/fdm/A333/A333.xml) | 4 | [9M-MTA](fleet/9M-MTA.png)、[B-1020](fleet/B-1020.png)、[B-1097](fleet/B-1097.png)、[B-8967](fleet/B-8967.png) |
| [A350-900](design/cockpit/A350-900.png) | `A350-900` | 弯刀形翼尖 | 7.7° | [A359](../assets/fdm/A359/A359.xml) | 3 | [B-305X](fleet/B-305X.png)、[B-32CQ](fleet/B-32CQ.png)、[B-32CR](fleet/B-32CR.png) |
| [A380-800](design/cockpit/A380-800.png) | `A380-800` | 翼尖围板 | 10.1° | [A388](../assets/fdm/A388/A388.xml) | 2 | [A6-EOQ](fleet/A6-EOQ.png)、[B-6136](fleet/B-6136.png) |

## 分航司索引

[亚洲航空](#亚洲航空) · [马来西亚航空](#马来西亚航空) · [阿联酋航空](#阿联酋航空) · [海南航空](#海南航空) · [中国国际航空](#中国国际航空) · [深圳航空](#深圳航空) · [昆明航空](#昆明航空) · [厦门航空](#厦门航空) · [山东航空](#山东航空) · [中国联合航空](#中国联合航空) · [中国南方航空](#中国南方航空) · [中国东方航空](#中国东方航空) · [福州航空](#福州航空) · [河北航空](#河北航空) · [金鹏航空](#金鹏航空) · [瑞丽航空](#瑞丽航空) · [英国航空](#英国航空)

## 亚洲航空

AirAsia · 共 2 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [9M-AFE](fleet/9M-AFE.png) | [A320-214](https://www.jetphotos.com/photo/12071665) | [A320](design/cockpit/A320.png) | [A320](../assets/fdm/A320/A320.xml) | 1 |
| [9M-RAI](fleet/9M-RAI.png) | [A320-216](https://www.jetphotos.com/photo/12052056) | [A320-shark](design/cockpit/A320.png) | [A320S](../assets/fdm/A320S/A320S.xml) | 1 |

## 马来西亚航空

malaysiaairlines · 共 1 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [9M-MTA](fleet/9M-MTA.png) | [A330-323](https://www.jetphotos.com/photo/12037782) | [A330-300](design/cockpit/A330-300.png) | [A333](../assets/fdm/A333/A333.xml) | 2 |

## 阿联酋航空

Emirates · 共 4 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [A6-ECM](fleet/A6-ECM.png) | [777-36NER](https://www.jetphotos.com/photo/12032193) | [777-300ER](design/cockpit/777-300ER.png) | [B77W](../assets/fdm/B77W/B77W.xml) | 2 |
| [A6-ENM](fleet/A6-ENM.png) | [777-31HER](https://www.jetphotos.com/photo/12034811) | [777-300ER](design/cockpit/777-300ER.png) | [B77W](../assets/fdm/B77W/B77W.xml) | 1 |
| [A6-EQF](fleet/A6-EQF.png) | [777-31HER](https://www.jetphotos.com/photo/12010716) | [777-300ER](design/cockpit/777-300ER.png) | [B77W](../assets/fdm/B77W/B77W.xml) | 2 |
| [A6-EOQ](fleet/A6-EOQ.png) | [A380-861](https://www.jetphotos.com/photo/12073075) | [A380-800](design/cockpit/A380-800.png) | [A388](../assets/fdm/A388/A388.xml) | 2 |

## 海南航空

Hainan Airlines · 共 12 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-1213](fleet/B-1213.png) | [737-84P](https://www.jetphotos.com/photo/12088573) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |
| [B-1372](fleet/B-1372.png) | [737-84P](https://www.jetphotos.com/photo/12010339) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-1728](fleet/B-1728.png) | [737-84P](https://www.jetphotos.com/photo/12148282) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-1996](fleet/B-1996.png) | [737-84P](https://www.jetphotos.com/photo/12247282) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-5465](fleet/B-5465.png) | [737-84P](https://www.jetphotos.com/photo/12241425) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-5735](fleet/B-5735.png) | [737-84P](https://www.jetphotos.com/photo/12112788) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |
| [B-2723](fleet/B-2723.png) | [787-8](https://www.jetphotos.com/photo/12261718) | [787-8](design/cockpit/787-8.png) | [B788](../assets/fdm/B788/B788.xml) | 2 |
| [B-1546](fleet/B-1546.png) | [787-9](https://www.jetphotos.com/photo/11002223) | [787-9](design/cockpit/787-9.png) | [B789](../assets/fdm/B789/B789.xml) | 1 |
| [B-207U](fleet/B-207U.png) | [787-9](https://www.jetphotos.com/photo/11626577) | [787-9](design/cockpit/787-9.png) | [B789](../assets/fdm/B789/B789.xml) | 2 |
| [B-5979](fleet/B-5979.png) | [A330-243](https://www.jetphotos.com/photo/12129428) | [A330-200](design/cockpit/A330-200.png) | [A332](../assets/fdm/A332/A332.xml) | 4 |
| [B-1020](fleet/B-1020.png) | [A330-343](https://www.jetphotos.com/photo/11949056) | [A330-300](design/cockpit/A330-300.png) | [A333](../assets/fdm/A333/A333.xml) | 1 |
| [B-1097](fleet/B-1097.png) | [A330-343](https://www.jetphotos.com/photo/12147259) | [A330-300](design/cockpit/A330-300.png) | [A333](../assets/fdm/A333/A333.xml) | 1 |

## 中国国际航空

AIR CHINA · 共 15 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-1395](fleet/B-1395.png) | [737-8 MAX](https://www.jetphotos.com/photo/12037412) | [737 MAX 8](design/cockpit/737-MAX-8.png) | [B38M](../assets/fdm/B38M/B38M.xml) | 1 |
| [B-1958](fleet/B-1958.png) | [737-89L](https://www.jetphotos.com/photo/12127718) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-5423](fleet/B-5423.png) | [737-89L](https://www.jetphotos.com/photo/12229526) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |
| [B-5447](fleet/B-5447.png) | [737-89L](https://www.jetphotos.com/photo/10420042) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-7181](fleet/B-7181.png) | [737-89L](https://www.jetphotos.com/photo/12145347) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |
| [B-2486](fleet/B-2486.png) | [747-89L](https://www.jetphotos.com/photo/11590154) | [747-8](design/cockpit/747-8.png) | [B748](../assets/fdm/B748/B748.xml) | 4 |
| [B-1429](fleet/B-1429.png) | [777-39LER](https://www.jetphotos.com/photo/11575390) | [777-300ER](design/cockpit/777-300ER.png) | [B77W](../assets/fdm/B77W/B77W.xml) | 1 |
| [B-304F](fleet/B-304F.png) | [A320-214](https://www.jetphotos.com/photo/12306763) | [A320-shark](design/cockpit/A320.png) | [A320S](../assets/fdm/A320S/A320S.xml) | 1 |
| [B-309G](fleet/B-309G.png) | [A320-271N](https://www.jetphotos.com/photo/11936895) | [A320neo-PW](design/cockpit/A320neo.png) | [A20NP](../assets/fdm/A20NP/A20NP.xml) | 1 |
| [B-322G](fleet/B-322G.png) | [A320-271N](https://www.jetphotos.com/registration/B-322G) | [A320neo-PW](design/cockpit/A320neo.png) | [A20NP](../assets/fdm/A20NP/A20NP.xml) | 1 |
| [B-1877](fleet/B-1877.png) | [A321-232](https://www.jetphotos.com/photo/12143383) | [A321-shark](design/cockpit/A321.png) | [A321S](../assets/fdm/A321S/A321S.xml) | 1 |
| [B-6741](fleet/B-6741.png) | [A321-232](https://www.jetphotos.com/photo/11986830) | [A321](design/cockpit/A321.png) | [A321](../assets/fdm/A321/A321.xml) | 2 |
| [B-301E](fleet/B-301E.png) | [A321-271N](https://www.jetphotos.com/photo/11007487) | [A321neo-classic](design/cockpit/A321neo.png) | [A21NP](../assets/fdm/A21NP/A21NP.xml) | 1 |
| [B-6540](fleet/B-6540.png) | [A330-243](https://www.jetphotos.com/photo/7969589) | [A330-200](design/cockpit/A330-200.png) | [A332](../assets/fdm/A332/A332.xml) | 3 |
| [B-659K](fleet/B-659K.png) | [C919](https://www.jetphotos.com/photo/12076382) | [C919](design/cockpit/C919.png) | [C919](../assets/fdm/C919/C919.xml) | 1 |

## 深圳航空

Shenzhen Airlines · 共 5 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-1478](fleet/B-1478.png) | [737-87L](https://www.jetphotos.com/photo/12151828) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-1685](fleet/B-1685.png) | [A320-214](https://www.jetphotos.com/photo/11740010) | [A320-shark](design/cockpit/A320.png) | [A320S](../assets/fdm/A320S/A320S.xml) | 1 |
| [B-6286](fleet/B-6286.png) | [A320-214](https://www.jetphotos.com/photo/12220073) | [A320](design/cockpit/A320.png) | [A320](../assets/fdm/A320/A320.xml) | 1 |
| [B-6358](fleet/B-6358.png) | [A320-214](https://www.jetphotos.com/info/A32X-3435) | [A320](design/cockpit/A320.png) | [A320](../assets/fdm/A320/A320.xml) | 1 |
| [B-30FL](fleet/B-30FL.png) | [A320-271N](https://www.jetphotos.com/photo/10908758) | [A320neo-PW](design/cockpit/A320neo.png) | [A20NP](../assets/fdm/A20NP/A20NP.xml) | 1 |

## 昆明航空

Kunming Airlines · 共 1 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-1547](fleet/B-1547.png) | [737-84P](https://www.jetphotos.com/photo/12045266) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |

## 厦门航空

XIAMENAIR · 共 15 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-5388](fleet/B-5388.png) | [737-86N](https://www.jetphotos.com/photo/12214152) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |
| [B-5487](fleet/B-5487.png) | [737-85C](https://www.jetphotos.com/photo/11174427) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-5630](fleet/B-5630.png) | [737-85C](https://www.jetphotos.com/photo/12059406) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-5653](fleet/B-5653.png) | [737-85C](https://www.jetphotos.com/photo/12234816) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 3 |
| [B-5791](fleet/B-5791.png) | [737-85C](https://www.jetphotos.com/photo/11645565) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 4 |
| [B-5845](fleet/B-5845.png) | [737-85C](https://www.jetphotos.com/photo/12233005) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |
| [B-6486](fleet/B-6486.png) | [737-85C](https://www.jetphotos.com/photo/12139574) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |
| [B-6818](fleet/B-6818.png) | [737-85C](https://www.jetphotos.com/info/737-39916) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |
| [B-2760](fleet/B-2760.png) | [787-8](https://www.jetphotos.com/photo/11213829) | [787-8](design/cockpit/787-8.png) | [B788](../assets/fdm/B788/B788.xml) | 2 |
| [B-2761](fleet/B-2761.png) | [787-8](https://www.jetphotos.com/photo/11603325) | [787-8](design/cockpit/787-8.png) | [B788](../assets/fdm/B788/B788.xml) | 3 |
| [B-2768](fleet/B-2768.png) | [787-8](https://www.jetphotos.com/photo/11964604) | [787-8](design/cockpit/787-8.png) | [B788](../assets/fdm/B788/B788.xml) | 2 |
| [B-1566](fleet/B-1566.png) | [787-9](https://www.jetphotos.com/photo/12066854) | [787-9](design/cockpit/787-9.png) | [B789](../assets/fdm/B789/B789.xml) | 3 |
| [B-7838](fleet/B-7838.png) | [787-9](https://www.jetphotos.com/photo/11995449) | [787-9](design/cockpit/787-9.png) | [B789](../assets/fdm/B789/B789.xml) | 2 |
| [B-32CU](fleet/B-32CU.png) | [A321-251NX](https://www.jetphotos.com/photo/12242542) | [A321neo](design/cockpit/A321neo.png) | [A21N](../assets/fdm/A21N/A21N.xml) | 1 |
| [B-32E5](fleet/B-32E5.png) | [A321-251NX](https://www.jetphotos.com/photo/12252832) | [A321neo](design/cockpit/A321neo.png) | [A21N](../assets/fdm/A21N/A21N.xml) | 2 |

## 山东航空

SHANDONG AIRLINES · 共 5 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-1731](fleet/B-1731.png) | [737-85N](https://www.jetphotos.com/photo/12099001) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-5628](fleet/B-5628.png) | [737-85N](https://www.jetphotos.com/photo/12250936) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |
| [B-5782](fleet/B-5782.png) | [737-85N](https://www.jetphotos.com/photo/12242150) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-7565](fleet/B-7565.png) | [737-85N](https://www.jetphotos.com/photo/12263537) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-7566](fleet/B-7566.png) | [737-85N](https://www.jetphotos.com/photo/12149357) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 3 |

## 中国联合航空

CHINA UNITED AIRLINES · 共 2 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-1990](fleet/B-1990.png) | [737-89P](https://www.jetphotos.com/photo/12148413) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-207Z](fleet/B-207Z.png) | [737-89P](https://www.jetphotos.com/info/737-63077) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |

## 中国南方航空

CHINA SOUTHERN · 共 9 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-5699](fleet/B-5699.png) | [737-81B](https://www.jetphotos.com/photo/12287002) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |
| [B-2284](fleet/B-2284.png) | [A321-231](https://www.jetphotos.com/photo/12244460) | [A321](design/cockpit/A321.png) | [A321](../assets/fdm/A321/A321.xml) | 3 |
| [B-6553](fleet/B-6553.png) | [A321-231](https://www.jetphotos.com/photo/12250633) | [A321](design/cockpit/A321.png) | [A321](../assets/fdm/A321/A321.xml) | 2 |
| [B-6628](fleet/B-6628.png) | [A321-231](https://www.jetphotos.com/photo/12139722) | [A321](design/cockpit/A321.png) | [A321](../assets/fdm/A321/A321.xml) | 1 |
| [B-32J5](fleet/B-32J5.png) | [A321-251NX](https://www.jetphotos.com/photo/11657422) | [A321neo-single](design/cockpit/A321neo.png) | [A21NS](../assets/fdm/A21NS/A21NS.xml) | 1 |
| [B-32L6](fleet/B-32L6.png) | [A321-251NX](https://www.jetphotos.com/photo/12230637) | [A321neo-single](design/cockpit/A321neo.png) | [A21NS](../assets/fdm/A21NS/A21NS.xml) | 1 |
| [B-32CQ](fleet/B-32CQ.png) | [A350-941](https://www.jetphotos.com/photo/12041231) | [A350-900](design/cockpit/A350-900.png) | [A359](../assets/fdm/A359/A359.xml) | 1 |
| [B-32CR](fleet/B-32CR.png) | [A350-941](https://www.jetphotos.com/photo/12029792) | [A350-900](design/cockpit/A350-900.png) | [A359](../assets/fdm/A359/A359.xml) | 4 |
| [B-6136](fleet/B-6136.png) | [A380-841](https://www.jetphotos.com/photo/9995911) | [A380-800](design/cockpit/A380-800.png) | [A388](../assets/fdm/A388/A388.xml) | 1 |

## 中国东方航空

CHINA EASTERN · 共 4 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-6431](fleet/B-6431.png) | [A319-115](https://www.jetphotos.com/photo/11466154) | [A319](design/cockpit/A319.png) | [A319](../assets/fdm/A319/A319.xml) | 2 |
| [B-8393](fleet/B-8393.png) | [A320-214](https://www.jetphotos.com/photo/12015864) | [A320-shark](design/cockpit/A320.png) | [A320S](../assets/fdm/A320S/A320S.xml) | 2 |
| [B-8967](fleet/B-8967.png) | [A330-343](https://www.jetphotos.com/photo/12002527) | [A330-300](design/cockpit/A330-300.png) | [A333](../assets/fdm/A333/A333.xml) | 2 |
| [B-305X](fleet/B-305X.png) | [A350-941](https://www.jetphotos.com/info/A350-269) | [A350-900](design/cockpit/A350-900.png) | [A359](../assets/fdm/A359/A359.xml) | 5 |

## 福州航空

FUZHOU AIRLINES · 共 1 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-5430](fleet/B-5430.png) | [737-84P](https://www.jetphotos.com/photo/12122927) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 2 |

## 河北航空

HEBEI AIRLINES · 共 1 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-5603](fleet/B-5603.png) | [737-86N](https://www.jetphotos.com/photo/12005917) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |

## 金鹏航空

Suparna Airlines · 共 1 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-5712](fleet/B-5712.png) | [737-84P](https://www.jetphotos.com/photo/12007296) | [737-800](design/cockpit/737-800.png) | [B738W](../assets/fdm/B738W/B738W.xml) | 1 |

## 瑞丽航空

Ruili Airlines · 共 1 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [B-7088](fleet/B-7088.png) | [737-7ME](https://www.jetphotos.com/photo/11714986) | [737-700](design/cockpit/737-700.png) | [B737](../assets/fdm/B737/B737.xml) | 3 |

## 英国航空

BRITISH AIRWAYS · 共 1 架

| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |
|---|---|---|---|---:|
| [G-TTNW](fleet/G-TTNW.png) | [A320-251N](https://www.jetphotos.com/photo/12028175) | [A320neo](design/cockpit/A320neo.png) | [A20N](../assets/fdm/A20N/A20N.xml) | 1 |

由 `python -m tools.catalog` 生成。修改机队时请同步更新照片索引与游戏截图。

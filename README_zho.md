<!-- =============================================================================
ARMOR-VISION
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/ARMOR_BANNER.svg" alt="ARMOR-VISION banner" width="100%">
</p>

# 👁️ ARMOR-VISION

<p align="center">
  <a href="README.md">🇺🇸 English</a> |
  <a href="README_spa.md">🇪🇸 Español</a> |
  <a href="README_fra.md">🇫🇷 Français</a> |
  <a href="README_ita.md">🇮🇹 Italiano</a> |
  <a href="README_deu.md">🇩🇪 Deutsch</a> |
  🇨🇳 <b>简体中文</b> |
  <a href="README_jpn.md">🇯🇵 日本語</a> |
  <a href="README_por.md">🇵🇹 Português</a>
</p>

### 摄像头的区域、遮罩与检测规则

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Language-Python%203.11%2B-3776ab.svg" alt="Language">
  <img src="https://img.shields.io/badge/Dependencies-none-2ea44f.svg" alt="Dependencies">
  <img src="https://img.shields.io/badge/Tests-433%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.2.4-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-00E5FF.svg" alt="Maturity">
</p>

---

**诚实性检查 - 今天真正能运行的部分：** 区域、运动检查、跟踪、规则和 433 个测试都是真实的。面向 Jetson Orin NX 的检测器（TensorRT）、双码流、片段、速度、遗留物、PTZ 跟随、时间表和第二阶段都已编写，并且只用模拟的引擎和来源测试过：没有在任何摄像头或 Jetson Orin NX 上运行过。

---

## 📋 速览

| | |
|---|---|
| 版本 | `0.2.4` |
| 成熟度 | 可用 |
| 角色 | 摄像头区域、遮罩和检测规则（家族：Core Services，上级：ARMOR-SERVER） |
| 技术栈 | Python 3.11+，仅标准库 |
| 测试 | 433 (`python -m unittest discover -s tests`) |
| 运行位置 | 任何计算机 |
| 真实硬件 | 暂无：没有真实的检测器、摄像头或 Jetson（使用脚本化检测的模拟） |
| 许可证 | GPL-3.0-or-later |

**跳转到：** [概述](#-概述) · [架构](#-架构) · [安全](#-安全与防护) · [接口](#-接口) · [配置](#-配置) · [快速开始](#-快速开始) · [测试](#-测试) · [故障排除](#-故障排除) · [结构](#-仓库结构) · [相关项目](#-相关项目)

## 🚦 项目状态

每一行是本仓库的一个部分，灯号表示它今天做到了哪一步。内容依据仓库能够展示的证据（测试、构建、运行），而不是计划。

🟢 已完成并验证 · 🟡 可用，有已知限制 · 🟠 部分完成或尚未验证 · 🔴 未完成或不可用

| 领域 | 状态 | 在这里的含义 |
|---|---|---|
| 软件 | 🟡 | 防区、移动检查、跟踪器和规则都能工作，但目前还没有真实的检测模型：模拟使用的是脚本化的检测结果。 |
| 测试 | 🟢 | 433 项测试通过（`python -m unittest discover -s tests`）。 |
| 硬件 | 🔴 | 还没有在摄像头或 Jetson Orin NX 上运行过。 |
| 界面 | 🟡 | 提供的路由或消息已有文档，并用客户端测试过；尚未被所有客户端使用 |
| 安全 | 🟠 | 访问控制、输入限制或签名已实现并在计算机上测试；项目之外无人审查过 |
| 集成 | 🟠 | 其消息已对照 ARMOR-COMMON 的共享模式和一致性向量验证；尚未与真实设备一起运行 |
| 文档 | 🟢 | 八种语言和更新日志均为最新。 |

## 🎯 概述

* **区域与遮罩：** 用归一化坐标（0 到 1）绘制的多边形，因此同一张图在任何分辨率下都适用；区域统计检测结果，遮罩忽略运动。每个区域有标签过滤、类型（`alert` 或 `detection`）以及以帧数和秒数表示的惰性。
* **先看运动：** 只有当遮罩之外的画面变化足够多时，开销很大的检测器才会运行。
* **跟踪：** 每个物体在画面之间保持身份，静止的物体（停着的汽车）会被记住，不再产生新事件。
* **布防配置：** `away`、`home` 等决定监视哪些区域；未知模式则监视全部。
* **只报告的事件：** 告警或检测始终带有 `authorizes_action: false`；做什么由服务器决定。

## 🧩 在 A.R.M.O.R. 中的角色

ARMOR-VISION 是独立于任何检测器、决定摄像头画面含义的部分：画在上面的区域和遮罩、先于昂贵检测器运行的移动检查、跟踪器、布防配置，以及把检测变成事件的规则。如今观察摄像头的是 [ARMOR-SERVER-AI](https://github.com/JuanenRac/ARMOR-SERVER-AI) 服务；ARMOR-VISION 则为真正的检测模型准备好了规则，等待它的到来。它只报告：事件从不授权任何动作。

| 名称 | 方式 | 用途 |
|---|---|---|
| ARMOR-SERVER-AI | 有模型后使用同样的规则 | 目前负责监视摄像头 |
| ARMOR-SERVER | `armor.vision.event/v1` | 决定如何处理事件（尚未纳入 ARMOR-COMMON 合约） |

## 🏛️ 架构

<p align="center">
  <img src="images/architecture.svg" alt="ARMOR-VISION 的架构：谁调用它、它包含什么、它依赖什么" width="100%">
</p>

## 🖼️ 屏幕截图

在测试台上使用虚构的示例数据截取，背后没有真实的安装。

<p align="center">
  <img src="images/screenshots/zone-simulation.png" alt="区域与检测规则" width="100%">
</p>

<p align="center"><em>内置场景经过区域规则处理的结果，以及热力图的起始配置。</em></p>

## 🔒 安全与防护

| 威胁 | 防御 |
|---|---|
| 规则引擎自行行动 | 每个事件都带有 `authorizes_action: false`（模式 `armor.vision.event/v1`）；由服务器决定 |
| 错误的摄像头配置 | `check-config` 会列出所有问题，只要有一个问题就不接受任何配置；坐标为 0 到 1，区域为 `alert` 或 `detection`，未知字段视为错误 |
| 耗资源的检测器无故运行 | 先检测运动：只有遮罩之外 16 x 9 网格中足够多的单元发生变化，才会调用检测器 |
| 停放的汽车不断触发事件 | 跟踪器会记住静止物体（3 秒内漂移小于 0.01）300 秒，不再产生新事件 |
| 未知的布防模式 | 监视所有区域；只有没有配置文件的 `disarmed` 会让 `alert` 区域静默，`detection` 区域仍会记录 |
| 活动管线保存或泄露人的图像 | 默认关闭；只保留网格每个格子的计数（位置、标签和数字），绝不保留图像、框或身份；导出内容注明 `contains_images: false`。格式错误、时间倒退或超过 16 MiB 的检测文件会被整体拒绝，热力图有硬性的内存上限 |

这里没有任何安全功能：目前还没有真实的检测模型。

## 🔌 接口

| 名称 | 作用 |
|---|---|
| `python -m armor_vision simulate [--config FILE] [--mode MODE]` | 运行内置场景（有人穿过车道、停放的汽车、被遮罩的树后有动静），每个事件输出一行 JSON，最后输出计数器 |
| `python -m armor_vision check-config FILE` | 校验配置并输出所有问题；退出码 0 正常、1 无效、2 无法读取 |
| `python -m armor_vision simulate --simulate-events --activity-config FILE [--seed N] [--detections-file FILE]` | 活动管线默认关闭，除非文件写明 `"enabled": true`（关闭时退出码为 3）：用固定种子的合成场景或已记录的检测，每个事件输出一行 JSON（`zone_enter`、`zone_exit`、`dwell`、`loiter`、`line_cross`） |
| `python -m armor_vision simulate --heatmap OUT --activity-config FILE` | 写出活动热力图（每个格子的计数，`OUT` 以 `.json`、`.png` 或 `.svg` 结尾）；只含汇总后的位置，绝不含图像 |
| `python -m armor_vision activity-example` / `check-activity-config FILE` | 打印一份可作起点的活动配置 / 校验一份配置（退出码 0 正常，1 无效，2 无法读取） |
| `ActivityEngine`, `heatmap_route` | 作为库：引擎以及 `GET /heatmap?camera=ID&format=json`（也支持 `png` 和 `svg`）的处理器，供挂载它的服务使用；管线关闭时该路由返回 404 |
| `python -m armor_vision heatmap-route --activity-config FILE [--detections-file FILE] [--camera ID] [--format json\|png\|svg] [--scale N]` | 根据记录的检测结果回答一次 `GET /heatmap` 查询，并把答案作为一行 JSON（`status`、`content_type`、`body_base64`）输出；挂载该路由的服务器运行的就是它。路由的每个答案都以 0 退出（管线关闭时的 404 和查询有误时的 400 也是），配置错误退出 1，文件无法读取退出 2 |
| `python -m armor_vision replay FILE [--config FILE] [--mode MODE]` | 让记录的检测（JSON Lines）通过区域规则，并打印每个区域本会触发的事件及各区域计数（文件不可用或摄像头不在配置中时退出码为 2） |
| `OnnxDetector`, `parse_onnx_settings` | 作为库：在 CPU 上运行 ONNX 模型的检测器（需要 `onnxruntime`，它不是依赖项；不构建就保持关闭） |
| `python -m armor_vision serve --activity-config FILE [--config FILE] [--service-config FILE]` | 运行实时服务：活动引擎常驻内存，检测逐次观测传入（`POST /ingest`），`GET /heatmap` 直接从该内存应答。除非设置文件写明 `allow_remote`，否则只监听 127.0.0.1，除可要求的令牌外不保存任何密钥（向其他机器开放时必须在文件中提供令牌），也不向磁盘写入任何内容。配置错误或活动管线关闭时退出码为 1，文件无法读取或端口无法打开时为 2 设置文件中的上限：`request_timeout_s`（沉默的客户端会被断开）、`max_connections`（下一个连接会收到 503，请稍后再来）、`render_cache_entries`（保留多少张已绘制的地图；0 为关闭）。 |

```json
{"schema": "armor.vision.event/v1", "type": "alert", "camera_id": "cam-front", "zone_id": "drive",
 "zone_name": "Driveway", "track_id": 1, "label": "person", "confidence": 0.9,
 "box": [0.41, 0.62, 0.47, 0.82], "timestamp": 1.0, "authorizes_action": false}
```

作为库使用：`parse_config`、`Pipeline.process_detections` 和 `process_frame`。`load_detector("tensorrt")` 需要它的设置和 Jetson 软件包，否则会抛出 `DetectorUnavailable`；使用模拟引擎时可在任何地方运行，并声明其证据为 `simulator`。参见 [docs/USAGE.md](docs/USAGE.md)。

## ⚙️ 配置

| 名称 | 作用 |
|---|---|
| `motion_threshold` | 1 到 255：被视为变化的灰度差 |
| `motion_min_cells` | 调用检测器前必须变化的 16 x 9 网格单元数 |
| `zones[]` | `id`、`name`、`kind`（`alert` 或 `detection`）、`labels`、`min_frames`、`min_seconds`、`points`（多边形，0 到 1）；按框的脚部计数 |
| `masks[]` | 忽略运动的多边形；中心位于其中的检测会被丢弃 |
| `profiles` | 每种布防模式下监视哪些区域（`away`、`home` 等） |
| `活动配置（单独的文件）` | `enabled`（默认 `false`）、`heatmap`（`cols`、`rows`、`window_seconds`、`half_life_seconds`、`slices`、最大 65536 的 `max_cells`、`position`、`labels`）和 `events`（`dwell_seconds`、`loiter_seconds`、`loiter_radius`、`lost_seconds`、`labels`、含 `id`、`a`、`b` 的 `lines[]`、`sensitivity_floor`（`low`、`normal`、`high`））；热力图按权重除以最大值归一化 |
| `delivery`（服务配置） | `retries`（0 到 5，默认 0：大于 0 时，若服务器无法连接或返回服务器错误，事件会重新发送，每次稍晚一些，被拒绝后绝不重发）、`retry_backoff_s`（0 到 30，默认 1）和 `event_id`（默认 false：每次重试都相同的稳定标识）；启用重试时 `/health` 把重发次数计为 `retried` |
| `ffmpeg_protocols`（摄像头的流对）和 `sha256`（ONNX 模型设置） | `ffmpeg_protocols` 是 ffmpeg 可为两条流打开的协议名称列表，以逗号分隔（`-protocol_whitelist`；缺省则不增加任何协议）；`sha256` 为 null 或 64 位十六进制数字，SHA-256 不同的模型文件在打开之前就会被拒绝 |

| 限制 | 值 |
|---|---|
| 检测与轨迹的匹配（重叠／范围） | 0.3 / 1.0 |
| 移动轨迹未被看到则在此时间后丢弃 | 2 s |
| 静止：窗口／漂移／记忆时长 | 3 s / 0.01 / 300 s |
| 运动网格 | 16 x 9 |

这些值目前是 `tracker.py` 和 `motion.py` 中的常量；配置文件包含区域、遮罩、配置文件和运动阈值。

## 🚀 快速开始

**要求:** Python 3.11+（仅标准库）。

```powershell
$env:PYTHONPATH = "src"
python -m armor_vision simulate --mode away
python -m armor_vision check-config my_cameras.json
python -m unittest discover -s tests   # 433 tests
```

```bash
PYTHONPATH=src python -m armor_vision simulate --mode away
PYTHONPATH=src python -m armor_vision check-config my_cameras.json
PYTHONPATH=src python -m unittest discover -s tests   # 433 tests
```

## 🧪 测试

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests
python -I tools/armor_ci_validate.py
```

| 测试文件 | 测试数 | 覆盖内容 |
|---|---|---|
| `test_vision.py` | 42 | 几何、配置、运动、跟踪、规则、配置文件、流程和命令行 |
| `test_vision_edges.py` | 19 | 边界情况：错误配置、静止物体、被遮罩的检测以及不可用的检测器 |
| `test_characterization.py` | 2 | 逐字节固定内置模拟的输出，使活动管线关闭时它不会改变 |
| `test_activity.py` | 27 | 活动配置、合成与记录的来源、事件、热力图（确定性、总和等于检测数、网格之外没有内容、窗口、衰减、内存）、`/heatmap` 处理器和命令行 |
| `test_heatmap_service.py` | 7 | 作为命令的热力图路由：关闭时无论数据如何都返回 404，开启但没有数据时返回空图，三种格式下的计数，错误的查询，以及错误的配置或文件会报错，绝不会变成空图 |
| `test_service.py` | 15 | 实时服务：与回放文件相同的地图，关闭时返回 404 和 503，无法理解的内容被拒绝，设置的限制，内存有上限，以及命令 |
| `test_service_load.py` | 7 | 轻负载和行为不良的客户端下的实时服务：新的上限及其范围、沉默的客户端被断开、同时请求数有上限、多线程下计数器精确、未变化地图的绘制被复用且有上限、正在绘制的地图不会阻塞观测 |
| `test_delivery.py` | 14 | 向服务器投递事件：默认关闭，令牌绝不放在设置里，仅限 https 或本机，有上限的队列，`notify:false` 原样传递 |
| `test_tensorrt_and_streams.py` | 21 | 使用模拟引擎的 TensorRT 检测器、码流对与录制器、带前后捕获的片段以及按类型的保留 |
| `test_analytics_schedule_phase2.py` | 30 | 区域内速度、遗留物、PTZ 跟随器、事件的向量、时间表以及默认关闭的第二阶段 |

## 🏗️ 构建与发布

纯 Python：无需编译。版本在 `pyproject.toml` 和 `armor.project.json` 中。

## 🩺 故障排除

| 现象 | 原因 | 处理 |
|---|---|---|
| `check-config` 退出码为 1 | 配置有问题，会逐条列出 | 全部修正：未知字段也算错误 |
| `check-config` 退出码为 2 | 无法读取文件 | 检查路径以及是否为 JSON |
| `DetectorUnavailable` | `load_detector("tensorrt")`：没有设置、没有引擎文件或没有 Jetson 软件包 | 在 Jetson 上提供 `TensorrtSettings` 和引擎文件，或使用 `ScriptedDetector` |
| 区域从不触发 | 脚部在多边形之外、标签不被接受、被遮罩挡住，或该模式的配置文件不含此区域 | 用同样的文件和模式运行 `simulate` |

## 📂 仓库结构

<p align="center">
  <img src="images/repository-structure.svg" alt="ARMOR-VISION 的仓库结构" width="100%">
</p>

<details>
<summary>目录树的文本版本</summary>

```text
ARMOR-VISION/
├── src/armor_vision/
│   ├── context_*.py                     服务器的线和区域
│   ├── video_source.py replay.py        经 ffmpeg 取帧、回放
│   ├── onnx_detector.py                 ONNX 检测器
│   ├── geometry.py                      归一化坐标的多边形
│   ├── config.py                        区域、遮罩、配置文件及其校验
│   ├── motion.py                        16 x 9 运动检测（忽略遮罩）
│   ├── detector.py                      脚本化、ONNX 和 TensorRT 检测器（非 Jetson 上用模拟引擎）
│   ├── tracker.py                       跨画面的身份；静止物体
│   ├── rules.py                         从区域到事件：armor.vision.event/v1
│   ├── tensorrt_detector.py             Jetson 的 TensorRT 检测器；模拟引擎
│   ├── streams.py recording.py          用于分析的子码流和用于录制的主码流；片段与保留
│   ├── analytics.py schedule.py         区域内速度、遗留物、PTZ 跟随；按时间的遮罩
│   ├── phase2.py                        语义搜索、车牌、人脸：默认全部关闭，附隐私提示
│   ├── activity_config.py               活动管线设置，默认关闭
│   ├── sources.py heatmap.py            合成与记录的来源；热力图
│   ├── activity.py                      事件与 /heatmap 处理器
│   ├── heatmap_service.py               作为命令的 /heatmap 路由
│   ├── service.py                       实时服务：内存中的引擎、POST /ingest 与 GET /heatmap
│   ├── delivery.py                      向服务器投递事件（默认关闭）
│   └── pipeline.py cli.py __main__.py   整个流程与命令行
├── tests/                               测试
├── docs/                                本仓库的指南
├── tools/                               共享的 CI 检查和项目工具
├── .github/                             CI 工作流以及 Issue 和 Pull Request 模板
├── images/                              横幅图、图标、图片和屏幕截图
├── build.sh build.bat                   通过共享的项目工作流构建
├── test.sh test.bat                     通过共享工作流运行测试
├── run.sh run.bat                       通过共享的项目工作流启动
├── armor.project.json                   清单：版本、角色、成熟度、构建命令
├── CHANGELOG.md                         每个版本的变化
├── SECURITY.md SUPPORT.md LICENSE       安全策略、支持和许可证
├── CONTRIBUTING.md CODE_OF_CONDUCT.md   如何贡献与行为准则
├── build-test.sh build-test.bat         通过共享工作流运行测试
├── pyproject.toml                       包元数据
└── .gitattributes .gitignore            Git 设置
```

</details>

## 🗺️ 路线图与已知限制

**目前已知的限制**

* 目前还没有真实的检测模型，也没有在摄像头或 Jetson Orin NX 上运行过：模拟使用脚本化的检测。
* 活动管线的摄像头或 RTSP 来源属于硬件部分，尚未编写：目前使用合成场景或检测文件运行。热力图在这里没有 HTTP 服务器，只有处理器。
* 该事件尚未纳入 ARMOR-COMMON 合约。
* 跟踪与运动的数值是代码中的常量，不在配置文件中。

**下一步**

* 为 Jetson Orin NX 编写检测模型，并用真实摄像头试验。
* 把跟踪与运动常量移到配置文件，并将该事件纳入 ARMOR-COMMON 合约。

## 🌍 语言

README 和文本提供英语、西班牙语、法语、意大利语、德语、汉语、日语和欧洲葡萄牙语版本。

## 🔗 相关项目

**A.R.M.O.R.**（Autonomous Radar & Multimodal Observation Range）是一个由相互独立的仓库组成的周界安全系统。每个仓库都有自己的版本、自己的测试和自己的 README；这是整个系列：

* **[ARMOR-COMMON](https://github.com/JuanenRac/ARMOR-COMMON)** - 消息契约、验证器、一致性向量和生成的类型
* **[ARMOR-NODE-RADAR](https://github.com/JuanenRac/ARMOR-NODE-RADAR)** - 面向 ESP32-S3 的现场节点固件，配三个雷达和自带的网页面板
* **[ARMOR-NODE-SOLAR](https://github.com/JuanenRac/ARMOR-NODE-SOLAR)** - 太阳能逆变器和电池的协议，以及网关节点的消息
* **[ARMOR-NODE-ELECTRICAL](https://github.com/JuanenRac/ARMOR-NODE-ELECTRICAL)** - 电气节点：电表、电网读数的消息和切换规则
* **[ARMOR-NODE-ALARM](https://github.com/JuanenRac/ARMOR-NODE-ALARM)** - 报警节点与面板：防区、布防、延时、警笛和 PIN，可配合服务器也可独立使用
* **[ARMOR-NODE-HMI](https://github.com/JuanenRac/ARMOR-NODE-HMI)** - 触摸面板：壁挂屏幕上的系统状态、布防与确认，以及语音助手的所在
* **[ARMOR-NODE-SOLAR-HMI](https://github.com/JuanenRac/ARMOR-NODE-SOLAR-HMI)** - 太阳能触摸屏：按 ARMOR-SERVER 掌握的情况显示电池和逆变器（可在真实电路板上运行）
* **[ARMOR-NETWORK](https://github.com/JuanenRac/ARMOR-NETWORK)** - 本地网络：其设备、互联网以及变化
* **[ARMOR-SERVER](https://github.com/JuanenRac/ARMOR-SERVER)** - 中央协调器：遥测、报警、设备、太阳能读数和摄像头
* **[ARMOR-STUDIO](https://github.com/JuanenRac/ARMOR-STUDIO)** - 网页控制台：摄像头、雷达、报警、太阳能以及 2D/3D 场地设计器
* **[ARMOR-ANDROID-CONTROL](https://github.com/JuanenRac/ARMOR-ANDROID-CONTROL)** - 带实时 2D/3D 雷达的 Android 操作员客户端
* **[ARMOR-IOS-CONTROL](https://github.com/JuanenRac/ARMOR-IOS-CONTROL)** - iPhone 操作员客户端
* **[ARMOR-WATCH](https://github.com/JuanenRac/ARMOR-WATCH)** - 极简手表客户端：警报通知与警报确认
* **[ARMOR-SERVER-AI](https://github.com/JuanenRac/ARMOR-SERVER-AI)** - 视觉推理策略，会解释其决策且从不驱动设备
* **ARMOR-VISION**（本仓库） - 面向 Jetson Orin NX 的摄像头区域、遮罩和检测规则
* **[ARMOR-VOICE-AI](https://github.com/JuanenRac/ARMOR-VOICE-AI)** - 离线语音意图，附带无法伪造的确认
* **[ARMOR-HARDWARE](https://github.com/JuanenRac/ARMOR-HARDWARE)** - 外壳、电子器件和台架验收矩阵
* **[ARMOR-DEVOPS](https://github.com/JuanenRac/ARMOR-DEVOPS)** - 部署、CM5 测试台、备份和 TLS
* **[ARMOR-SIMULATOR](https://github.com/JuanenRac/ARMOR-SIMULATOR)** - 带可重复故障的离线遥测模拟器
* **[ARMOR-UPDATER](https://github.com/JuanenRac/ARMOR-UPDATER)** - 检测、安装和更新生态系统自身的仓库
* **[ARMOR-DOCS](https://github.com/JuanenRac/ARMOR-DOCS)** - 架构、安全基线和能力矩阵

## 📚 文档

* [用法](docs/USAGE.md)：命令、配置、事件和库
* [能力矩阵：哪些已被证明，哪些没有](https://github.com/JuanenRac/ARMOR-DOCS/blob/main/docs/CAPABILITY_MATRIX.md)
* [项目目录：版本以及各仓库之间如何相互依赖](https://github.com/JuanenRac/ARMOR-DOCS/blob/main/docs/PROJECT_CATALOG.md)
* [本仓库的更新日志](CHANGELOG.md)

## 🤝 参与贡献与社区

* 提交 Pull Request 之前请运行 `python -m unittest discover -s tests` and `python -I tools/armor_ci_validate.py`：必须通过。参见 [CONTRIBUTING.md](CONTRIBUTING.md) 和[行为准则](CODE_OF_CONDUCT.md)。
* README 提供八种语言，由 ARMOR-DOCS 中的源文件生成：文本的修改在那里进行。
* 组件之间消息的变更从 ARMOR-COMMON 开始。
* 不要把仅仅构建过的东西描述为已在板子上运行。
* 请私下报告漏洞：[SECURITY.md](SECURITY.md)。问题、想法和报告：electrohobby3d@gmail.com（[SUPPORT.md](SUPPORT.md)）。

## 👤 作者

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 许可证

GPL-3.0-or-later - 见 [LICENSE](LICENSE)。

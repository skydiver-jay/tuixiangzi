# Sokoban Solver & Visualizer

一个基于 Python 的推箱子（Sokoban）求解器、关卡编辑器与可视化工具。支持 BFS 自动寻路、图形化关卡编辑、以及两种风格的可视化动画（matplotlib / tkinter）。

---

## 目录

- [功能特性](#功能特性)
- [安装依赖](#安装依赖)
- [关卡文件格式](#关卡文件格式)
- [生成关卡场景](#生成关卡场景)
- [求解器使用](#求解器使用)
- [关卡编辑器](#关卡编辑器)
- [可视化风格](#可视化风格)
- [导出 GIF](#导出-gif)
- [项目结构](#项目结构)
- [架构说明](#架构说明)

---

## 功能特性

- **BFS 求解器**：自动寻找最短解，支持简单的 corner deadlock 剪枝。
- **关卡生成器**：按参数 n 生成 1 个玩家、n 个箱子、n 个目标点的开放房间场景，箱子与目标之间无对应关系。
- **图形化关卡编辑器**：通过 GUI 拖拽绘制关卡，无需手写文本文件。
- **双模式可视化**：
  - `matplotlib` 模式：经典彩色矩阵动画，支持保存 GIF。
  - `tkinter` 模式：拟物化图形风格（3D 砖块墙、棕色箱子、蓝色小人），支持播放/暂停/重置。
- **GIF 导出**：支持将求解动画导出为 GIF，帧率可调。
- **关卡互操作**：编辑器可打开现有 `.txt` 关卡并修改，导出格式兼容求解器。

---

## 安装依赖

```bash
pip install matplotlib pillow numpy
```

> 依赖 `pillow` 用于 GIF 导出，`matplotlib` 用于经典可视化，`numpy` 用于矩阵渲染。

---

## 关卡文件格式

纯文本文件，使用经典 Sokoban 字符集：

| 字符 | 含义 |
|------|------|
| `#` | 墙（Wall） |
| `@` | 玩家（Player） |
| `$` | 箱子（Box） |
| `.` | 目标点（Target） |
| `*` | 箱子在目标点上（Box on Target） |
| `+` | 玩家在目标点上（Player on Target） |
| ` ` | 地板（空格） |

每行长度可以不一致，程序会自动 padding 到最大行宽。示例如下：

```text
#####
#@$.#
#####
```

关卡文件存放在 `levels/` 目录下，项目自带 `level1.txt` ~ `level8.txt` 及 `level_irregular.txt` 供测试。

---

## 生成关卡场景

`generate_level.py` 用于生成一个开放房间场景：1 个玩家、n 个箱子、n 个目标点。箱子与目标点之间**没有对应关系**——求解器只比较箱子位置集合与目标位置集合，因此任意箱子都可以移动到任意目标点上。

```bash
# 默认生成 3 箱 3 目标，输出到终端
python generate_level.py

# 生成 4 箱 4 目标并写入文件
python generate_level.py 4 -o my_level.txt
```

n=3 时生成的 `levels/level8.txt`：

```text
########
# ...  #
#      #
#  $$$ #
#   @  #
########
```

> BFS 状态空间随箱子数量增长：n ≤ 4 通常很快，n = 5 约需十几秒，继续增大可能非常慢。

---

## 求解器使用

```bash
python main.py [关卡文件] [选项]
```

### 基本用法

```bash
# 求解默认关卡并展示动画
python main.py

# 求解指定关卡
python main.py levels/level3.txt

# 使用 tkinter 拟物化风格展示动画
python main.py levels/level4.txt --tk
```

### 命令行参数

| 参数 | 说明 |
|------|------|
| `level` | 关卡文件路径（默认：`levels/level1.txt`） |
| `--tk` | 使用 tkinter 可视化（拟物化图形）代替默认的 matplotlib |
| `--save-gif <路径>` | 将动画保存为 GIF 文件，不弹窗 |
| `--interval <毫秒>` | 每帧停留时间（默认：`400`） |

### 常用命令示例

```bash
# tkinter 风格实时播放
python main.py levels/level4.txt --tk

# tkinter 风格导出 GIF（播放速度较慢，方便看清每一步）
python main.py levels/level4.txt --tk --save-gif solution.gif --interval 600

# matplotlib 风格导出 GIF
python main.py levels/level2.txt --save-gif classic.gif

# 快速播放（250ms/帧）
python main.py levels/level1.txt --tk --interval 250
```

### tkinter 可视化窗口操作

弹出窗口后提供以下控制：
- **Pause / Play**：暂停或继续自动播放。
- **Reset**：回到第 0 步。
- 动画默认循环播放，到达最后一步后回到开头。

---

## 关卡编辑器

编辑器提供图形界面绘制关卡，无需手写字符文件。

### 启动编辑器

```bash
python editor.py
```

### 界面说明

- **顶部控制栏**：输入 Rows / Cols，点击 **Create Grid** 生成新网格。
- **左侧工具栏**：
  - **Wall**：3D 砖块墙
  - **Target**：红色目标点
  - **Player**：蓝色小人
  - **Box**：棕色箱子
  - **Eraser**：擦除格子
- **中间 Canvas**：网格绘制区域。
- **底部状态栏**：显示当前画笔、鼠标坐标、以及 Player / Box / Target 数量统计。

### 操作方式

| 操作 | 说明 |
|------|------|
| 左键单击 | 在格子上放置当前选中的元素 |
| 左键拖拽 | 连续绘制 Wall / Target / Eraser |
| 右键单击 | 快速擦除格子（设为 Floor + 空） |

### 组合状态

编辑器采用**分层模型**（`terrain` + `entity`），组合状态自动叠加：
- 在 Target 上放置 Player → 自动显示为 `+`
- 在 Target 上放置 Box → 自动显示为 `*`
- 位于 Target 上的 Box 会在箱子右上角显示一个红色小圆点徽标（箱子会盖住目标点，用徽标提示重叠状态）。
- Player 具有唯一性：放置新 Player 时自动移除旧位置。

### 菜单功能

| 菜单 | 功能 |
|------|------|
| File > New | 新建关卡（与 Create Grid 相同） |
| File > Open | 打开现有的 `.txt` 关卡文件 |
| File > Export | 导出为 `.txt` 文件（导出前自动验证规则） |

### 导出验证规则

导出时会强制检查以下规则，任一不满足将弹窗提示并阻止导出：
1. Player 数量必须恰好为 **1**
2. Box 数量必须 **≥ 1**
3. Target 数量必须 **≥ 1**
4. Box 数量必须 **等于** Target 数量

### 编辑器使用流程示例

1. 启动编辑器：`python editor.py`
2. 输入 Rows=10, Cols=10，点击 **Create Grid**。
3. 选择 **Wall** 画笔，绘制一个封闭房间。
4. 选择 **Target** 画笔，放置 2 个目标点。
5. 选择 **Box** 画笔，放置 2 个箱子。
6. 选择 **Player** 画笔，放置 1 个玩家。
7. 点击菜单 **File > Export**，保存为 `my_level.txt`。
8. 运行求解器测试：`python main.py my_level.txt --tk`

---

## 可视化风格

项目提供两种可视化后端，通过 `--tk` 参数切换。

### matplotlib 模式（默认）

- 使用 `imshow` + `ListedColormap` 渲染。
- 每种元素对应一种纯色块：地板白色、墙灰色、目标浅绿、箱子橙色、玩家蓝色等。
- 适合快速查看，占用资源少。
- 不支持交互式播放控制。

### tkinter 模式（`--tk`）

- 使用 tkinter Canvas 矢量绘制拟物化图形。
- **Wall**：深灰色 3D 砖块，带高光与阴影。
- **Target**：红色圆点，外圈浅红发光环。
- **Box**：棕色圆角矩形，带十字捆扎带与左上角高光。
- **Box on Target**：箱子右上角叠加红色小圆点徽标。
- **Player**：蓝色简笔画小人（圆形头部 + 梯形身体）。
- 支持播放/暂停/重置按钮，交互体验更好。
- 支持导出为 GIF（与编辑器视觉风格统一）。

---

## 导出 GIF

### 使用 tkinter 风格导出

```bash
python main.py levels/level4.txt --tk --save-gif out.gif --interval 500
```

- `--save-gif` 指定输出路径。
- `--interval` 控制每帧停留时间（毫秒），值越大播放越慢，越容易看清每一步。
- 推荐区间：`400` ~ `800`。

### 使用 matplotlib 风格导出

```bash
python main.py levels/level2.txt --save-gif out.gif
```

### 在代码中直接导出

```python
from utils import parse_level
from solver import SokobanSolver
from visualizer import TkSokobanVisualizer

level = parse_level("levels/level1.txt")
solution = SokobanSolver(level).solve()

vis = TkSokobanVisualizer(level, solution, interval=500)
vis.save_gif("solution.gif")
```

---

## 项目结构

```
.
├── main.py           # 求解器入口，支持命令行参数
├── solver.py         # BFS 求解器 + corner deadlock 剪枝
├── visualizer.py     # matplotlib + tkinter 双模式可视化
├── utils.py          # 关卡解析、状态渲染工具函数
├── editor.py         # tkinter GUI 关卡编辑器
├── generate_level.py # 开放房间关卡生成器（n 箱 n 目标）
├── levels/           # 示例关卡文件
│   ├── level1.txt
│   ├── level2.txt
│   ├── level3.txt
│   ├── level4.txt
│   ├── level5.txt
│   ├── level6.txt
│   ├── level7.txt
│   ├── level8.txt
│   └── level_irregular.txt
└── README.md         # 本文件
```

---

## 架构说明

### 状态表示

Solver 使用 `(player_pos, frozenset(box_positions))` 作为状态。Player 的到达路径不影响状态等价性，只关心箱子位置和玩家当前位置。

### 搜索策略

`solver.py` 使用 BFS：
- 每个状态保存从起点到当前状态的完整方向路径（`U`/`D`/`L`/`R` 字符串序列）。
- 通过 `visited` set 进行状态去重。
- `_is_deadlock()` 识别 corner deadlock：箱子被推到两面正交墙形成的角落且非目标点时直接剪枝。

### 可视化状态重建

`visualizer.py` 根据 solution path 重建每一步的中间状态：
- 遍历 direction，更新 player 位置。
- 若 player 移动方向前方有 box，则 box 被推动到下一格。
- 最终得到 `states: List[(player, boxes)]`，逐帧渲染。

### 编辑器数据模型

`editor.py` 中每个格子采用分层模型：
- `terrain`: `floor` / `wall` / `target`
- `entity`: `none` / `player` / `box`
- 导出时根据组合映射为经典字符：`#` `@` `$` `.` `*` `+` ` `

### 关卡生成器

`generate_level.py` 的 `build_level(n)` 生成一个 6 行开放房间：第 1 行是 n 个目标点，第 3 行是 n 个箱子（整体右移一格），第 4 行中央是玩家。由于求解器的胜利条件是 `boxes == targets` 的集合比较，箱子与目标之间不存在绑定关系，生成器也无需指定箱子到目标的映射。

---

## 已知限制

- BFS 复杂度随箱子数量指数增长，大于 ~15x15 或大量箱子的关卡可能求解缓慢甚至耗尽内存。
- `generate_level.py` 生成的场景在 n = 5 时求解约需十几秒，n 继续增大时可能非常慢。
- Deadlock 检测仅识别 corner deadlocks，更复杂的 frozen-state deadlock 不会被检测。
- 项目中没有 test suite、build system 或 linting configuration。

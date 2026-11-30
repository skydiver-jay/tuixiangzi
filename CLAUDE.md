# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述 (Project Overview)

一个基于 Python 的 Sokoban solver、visualizer、level editor 和 level generator。程序读取 text-based grid 的 level file，使用 BFS 寻找最短 solution，提供 Matplotlib 和 tkinter 两种可视化风格，并附带一个图形化关卡编辑器。

## 依赖 (Dependencies)

一次性安装所需 package：

```bash
pip install matplotlib pillow numpy
```

## 运行 Solver

```bash
python main.py                          # 默认使用 levels/level1.txt，matplotlib 动画
python main.py levels/level3.txt        # 指定关卡
python main.py levels/level4.txt --tk   # tkinter 拟物化风格动画
python main.py levels/level4.txt --tk --save-gif out.gif --interval 600   # 导出 GIF
```

支持的命令行参数：
- `level`（位置参数）：关卡文件路径（默认 `levels/level1.txt`）
- `--tk`：使用 tkinter 可视化代替 matplotlib
- `--save-gif <path>`：保存为 GIF，不弹窗
- `--interval <ms>`：每帧停留毫秒数（默认 400）

### 直接保存为 GIF（代码内调用）

Matplotlib 风格：
```python
from utils import parse_level
from solver import SokobanSolver
from visualizer import SokobanVisualizer

level = parse_level("levels/level1.txt")
solution = SokobanSolver(level).solve()
SokobanVisualizer(level, solution, interval=400).save_gif("solution.gif")
```

tkinter 风格（Pillow 离屏渲染）：
```python
from utils import parse_level
from solver import SokobanSolver
from visualizer import TkSokobanVisualizer

level = parse_level("levels/level1.txt")
solution = SokobanSolver(level).solve()
TkSokobanVisualizer(level, solution, interval=500).save_gif("solution.gif")
```

## 运行关卡编辑器

```bash
python editor.py
```

编辑器功能：选择题图大小、拖拽绘制 Wall/Player/Box/Target、右键擦除、导出验证、打开现有关卡。

## 运行关卡生成器

```bash
python generate_level.py                  # 默认 n=3，输出到 stdout
python generate_level.py 4 -o my_level.txt
```

`generate_level.py` 生成 1 个玩家、n 个箱子、n 个目标点的开放房间关卡，输出可直接被 `main.py` / `parse_level()` 读取。

## 关卡文件格式 (Level File Format)

纯文本文件，使用经典 Sokoban character set：

| Char | 含义 (Meaning) |
|------|----------------|
| `#`  | Wall |
| `@`  | Player |
| `$`  | Box |
| `.`  | Target |
| `*`  | Box on target |
| `+`  | Player on target |
| ` `  | Floor (空格) |

Wall 可以是任意不规则形状，只有标记为 `#` 的位置才会被识别为 wall。每行长度可以不一致（parser 会自动 padding 到 `max(len(line))`）。

## 架构 (Architecture)

### Solver

**State representation**：`(player_pos, frozenset(box_positions))`。Solver 不关心 player 是通过什么路径到达当前位置的，只关心 boxes 占据哪些格子以及 player 当前站在哪里。

**Search strategy**：`solver.py` 使用 BFS（breadth-first search）。每个 state 会保存从起点到当前 state 的完整 direction path（`U`/`D`/`L`/`R` 字符串序列）。通过 visited set 进行 state deduplication。

**Deadlock detection**：`SokobanSolver._is_deadlock()` 实现了简单的 corner pruning。如果某个 box 被推到由两面正交 wall 形成的角落里，且该 corner 不是 target，则该 state 会被直接剪枝丢弃。这是唯一的优化手段；solver 并未使用 A* 或更复杂的 deadlock 检测（如 frozen boxes、bipartite matching 等）。

### 可视化 (Visualization)

`visualizer.py` 提供两套实现：

1. **SokobanVisualizer**（matplotlib）：使用 `matplotlib.animation.FuncAnimation` 逐帧渲染。Color encoding 定义在 `utils.render_state()` 中：0 floor, 1 wall, 2 target, 3 box, 4 player, 5 box-on-target, 6 player-on-target。
2. **TkSokobanVisualizer**（tkinter）：使用 tkinter Canvas 矢量绘制拟物化图形（3D 砖块墙、棕色箱子带捆扎带、蓝色简笔小人、红色目标点），支持 Play/Pause/Reset 交互。`_draw_frame` 遍历网格根据 `(r, c)` 是否在 walls/targets/boxes/player 中决定绘制内容。

两个类共享同一套 `_reconstruct_states()` 逻辑，从 solution path 重建每一步的 intermediate state。

**GIF 导出**：
- `SokobanVisualizer.save_gif()` 使用 matplotlib 的 `anim.save(filepath, writer='pillow')`。
- `TkSokobanVisualizer.save_gif()` 使用 Pillow `ImageDraw` 离屏逐帧渲染，不依赖 tkinter 窗口。

### 关卡编辑器 (Level Editor)

`editor.py` 使用 tkinter 构建 GUI。

**分层数据模型**：每个 `Cell` 存储 `terrain`（`floor` / `wall` / `target`）和 `entity`（`none` / `player` / `box`）。组合状态自动叠加显示：
- `terrain=target` + `entity=player` → `+`
- `terrain=target` + `entity=box` → `*`
- Player 具有唯一性，放置新 Player 时自动清除旧位置。

**绘制**：`_draw_cell()` 按四层绘制：Floor/Wall → Target → Entity（Box/Player）→ Box-on-target 徽标（箱子位于目标点上时在右上角叠加红色小圆点），确保组合状态正确叠加且可辨识。

**导出验证**：Player=1、Box≥1、Target≥1、Box==Target，任一失败弹窗阻止导出。

**打开现有关卡**：通过 `parse_level()` 反向解析，将 walls/targets/player/boxes 回填到 `Cell` 模型中。

### 关卡生成器 (Level Generator)

`generate_level.py` 提供 `build_level(n)`，生成 6 行开放房间：第 1 行是 n 个 target，第 3 行是 n 个 box（整体右移一格），第 4 行中央是 player。Solver 的胜利条件是 `boxes == targets` 的集合比较，因此 box 与 target 之间没有绑定关系，任意 box 都可以对应任意 target。

## 已知限制 (Known Limitations)

- BFS 的复杂度随 box 数量呈指数级增长。对于大于 ~15x15 或包含大量 boxes 的关卡，求解时间可能非常长，甚至耗尽内存。
- `generate_level.py` 生成的场景在 n=5 时求解约需十几秒，n 更大时可能非常慢。
- Deadlock detector 只能识别 corner deadlocks。更复杂的 frozen-state deadlocks 不会被检测。
- 项目中没有 test suite、build system 或 linting configuration。

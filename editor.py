import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog
from enum import Enum
from typing import List, Tuple, Optional
from utils import parse_level


class Tool(Enum):
    WALL = "Wall"
    TARGET = "Target"
    PLAYER = "Player"
    BOX = "Box"
    ERASER = "Eraser"


class Cell:
    """单个格子的数据模型，采用分层设计：terrain + entity"""

    def __init__(self):
        self.terrain = "floor"   # 'floor', 'wall', 'target'
        self.entity = "none"     # 'none', 'player', 'box'

    def to_char(self) -> str:
        if self.terrain == "wall":
            return "#"
        if self.terrain == "target":
            if self.entity == "player":
                return "+"
            if self.entity == "box":
                return "*"
            return "."
        # floor
        if self.entity == "player":
            return "@"
        if self.entity == "box":
            return "$"
        return " "

    @classmethod
    def from_char(cls, ch: str) -> "Cell":
        cell = cls()
        if ch == "#":
            cell.terrain = "wall"
        elif ch == ".":
            cell.terrain = "target"
        elif ch == "@":
            cell.entity = "player"
        elif ch == "$":
            cell.entity = "box"
        elif ch == "*":
            cell.terrain = "target"
            cell.entity = "box"
        elif ch == "+":
            cell.terrain = "target"
            cell.entity = "player"
        # space or unknown -> default floor + none
        return cell


class SokobanEditor:
    def __init__(self, root: tk.Tk, rows: int = 10, cols: int = 10, cell_size: int = 40):
        self.root = root
        self.rows = rows
        self.cols = cols
        self.cell_size = cell_size
        self.grid: List[List[Cell]] = []
        self.current_tool = Tool.WALL
        self.player_pos: Optional[Tuple[int, int]] = None
        self._dragging = False

        self._build_ui()
        self._create_grid(rows, cols)

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _build_ui(self):
        self.root.title("Sokoban Level Editor")
        self.root.configure(bg="#f0f0f0")

        # ---------- 菜单栏 ----------
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New", command=self._menu_new)
        file_menu.add_command(label="Open", command=self._menu_open)
        file_menu.add_separator()
        file_menu.add_command(label="Export", command=self._menu_export)
        menubar.add_cascade(label="File", menu=file_menu)
        self.root.config(menu=menubar)

        # ---------- 顶部控制栏 ----------
        top_frame = tk.Frame(self.root, bg="#f0f0f0")
        top_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)

        tk.Label(top_frame, text="Rows:", bg="#f0f0f0").pack(side=tk.LEFT, padx=(5, 0))
        self.entry_rows = tk.Entry(top_frame, width=5)
        self.entry_rows.insert(0, str(self.rows))
        self.entry_rows.pack(side=tk.LEFT, padx=(0, 5))

        tk.Label(top_frame, text="Cols:", bg="#f0f0f0").pack(side=tk.LEFT, padx=(10, 0))
        self.entry_cols = tk.Entry(top_frame, width=5)
        self.entry_cols.insert(0, str(self.cols))
        self.entry_cols.pack(side=tk.LEFT, padx=(0, 5))

        tk.Button(top_frame, text="Create Grid", command=self._on_create_grid).pack(side=tk.LEFT, padx=(10, 0))

        # ---------- 主区域（工具栏 + Canvas） ----------
        main_frame = tk.Frame(self.root, bg="#f0f0f0")
        main_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 工具栏
        self.tool_frame = tk.Frame(main_frame, bg="#e0e0e0", bd=2, relief=tk.RIDGE)
        self.tool_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))

        self._build_tool_buttons()

        # Canvas 区域（带滚动条）
        canvas_container = tk.Frame(main_frame, bg="#f0f0f0")
        canvas_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        hbar = tk.Scrollbar(canvas_container, orient=tk.HORIZONTAL)
        hbar.pack(side=tk.BOTTOM, fill=tk.X)
        vbar = tk.Scrollbar(canvas_container, orient=tk.VERTICAL)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.canvas = tk.Canvas(
            canvas_container,
            bg="#d0d0d0",
            xscrollcommand=hbar.set,
            yscrollcommand=vbar.set,
            highlightthickness=0,
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        hbar.config(command=self.canvas.xview)
        vbar.config(command=self.canvas.yview)

        # 鼠标事件
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)
        self.canvas.bind("<Button-3>", self._on_canvas_right_click)
        self.canvas.bind("<Motion>", self._on_canvas_motion)

        # ---------- 底部状态栏 ----------
        self.status_var = tk.StringVar(value="Ready")
        status_bar = tk.Label(self.root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def _build_tool_buttons(self):
        """构建左侧工具栏按钮，每个按钮带一个小图标"""
        tk.Label(self.tool_frame, text="Tools", bg="#e0e0e0", font=("Arial", 10, "bold")).pack(pady=5)

        tools = [
            (Tool.WALL, "#808080", "Wall"),
            (Tool.TARGET, "#DC143C", "Target"),
            (Tool.PLAYER, "#4169E1", "Player"),
            (Tool.BOX, "#CD853F", "Box"),
            (Tool.ERASER, "#F5F5DC", "Eraser"),
        ]

        self.tool_buttons: dict[Tool, tk.Button] = {}
        for tool, color, label in tools:
            # 每个按钮上方画一个小图标
            icon = tk.Canvas(self.tool_frame, width=24, height=24, bg="#e0e0e0", highlightthickness=0)
            if tool == Tool.WALL:
                icon.create_rectangle(2, 2, 22, 22, fill="#696969", outline="#555555", width=2)
            elif tool == Tool.TARGET:
                icon.create_oval(4, 4, 20, 20, fill="#DC143C", outline="#8B0000")
            elif tool == Tool.PLAYER:
                icon.create_oval(6, 2, 18, 14, fill="#4169E1", outline="#000080")
                icon.create_polygon(4, 14, 20, 14, 16, 22, 8, 22, fill="#1E90FF", outline="#000080")
            elif tool == Tool.BOX:
                icon.create_rectangle(2, 2, 22, 22, fill="#CD853F", outline="#8B4513", width=2)
                icon.create_line(2, 12, 22, 12, fill="#8B4513", width=2)
                icon.create_line(12, 2, 12, 22, fill="#8B4513", width=2)
            elif tool == Tool.ERASER:
                icon.create_rectangle(2, 2, 22, 22, fill="#F5F5DC", outline="#C0C0C0", width=1)
                icon.create_text(12, 12, text="✕", fill="#888888", font=("Arial", 10, "bold"))
            icon.pack(pady=(5, 0))

            btn = tk.Button(
                self.tool_frame,
                text=label,
                width=10,
                relief=tk.RAISED,
                command=lambda t=tool: self._select_tool(t),
            )
            btn.pack(pady=(0, 5), padx=5)
            self.tool_buttons[tool] = btn

        # 默认选中 Wall
        self._select_tool(Tool.WALL)

    # ------------------------------------------------------------------
    # 网格管理
    # ------------------------------------------------------------------
    def _create_grid(self, rows: int, cols: int):
        """创建新的空白网格"""
        self.rows = rows
        self.cols = cols
        self.grid = [[Cell() for _ in range(cols)] for _ in range(rows)]
        self.player_pos = None
        self._resize_canvas()
        self._draw_all_cells()
        self._update_status()

    def _resize_canvas(self):
        """调整 Canvas 的滚动区域"""
        cw = self.cols * self.cell_size + 1
        ch = self.rows * self.cell_size + 1
        self.canvas.config(width=min(cw, 800), height=min(ch, 600))
        self.canvas.config(scrollregion=(0, 0, cw, ch))

    # ------------------------------------------------------------------
    # 绘制核心
    # ------------------------------------------------------------------
    def _cell_tag(self, r: int, c: int) -> str:
        return f"cell_{r}_{c}"

    def _draw_all_cells(self):
        self.canvas.delete("all")
        for r in range(self.rows):
            for c in range(self.cols):
                self._draw_cell(r, c)

    def _draw_cell(self, r: int, c: int):
        """绘制单个格子，采用分层模型：Floor -> Target -> Entity"""
        tag = self._cell_tag(r, c)
        self.canvas.delete(tag)

        cs = self.cell_size
        x1, y1 = c * cs, r * cs
        x2, y2 = x1 + cs, y1 + cs
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        margin = 2

        cell = self.grid[r][c]

        # ---- Layer 0: Floor / Wall ----
        if cell.terrain == "wall":
            self._draw_wall(x1, y1, x2, y2, tag, margin)
        else:
            self._draw_floor(x1, y1, x2, y2, tag)

        # ---- Layer 1: Target (如果不是 wall) ----
        if cell.terrain == "target":
            self._draw_target(x1, y1, x2, y2, tag, cx, cy)

        # ---- Layer 2: Entity ----
        if cell.entity == "box":
            self._draw_box(x1, y1, x2, y2, tag, margin, cx, cy)
        elif cell.entity == "player":
            self._draw_player(x1, y1, x2, y2, tag, cx, cy)

        # ---- Layer 3: Box-on-target badge ----
        # 箱子会盖住下层目标点，用右上角红点提示它正压在目标上。
        if cell.terrain == "target" and cell.entity == "box":
            self._draw_on_target_badge(x2, y1, tag)

        # ---- 网格线 ----
        self.canvas.create_line(x1, y1, x2, y1, fill="#cccccc", width=1, tags=(tag,))
        self.canvas.create_line(x1, y1, x1, y2, fill="#cccccc", width=1, tags=(tag,))
        if c == self.cols - 1:
            self.canvas.create_line(x2, y1, x2, y2, fill="#cccccc", width=1, tags=(tag,))
        if r == self.rows - 1:
            self.canvas.create_line(x1, y2, x2, y2, fill="#cccccc", width=1, tags=(tag,))

    def _draw_floor(self, x1, y1, x2, y2, tag):
        self.canvas.create_rectangle(x1, y1, x2, y2, fill="#F5F5DC", outline="", tags=(tag,))

    def _draw_wall(self, x1, y1, x2, y2, tag, margin):
        m = margin
        # 主体
        self.canvas.create_rectangle(x1 + m, y1 + m, x2 - m, y2 - m, fill="#808080", outline="#555555", width=2, tags=(tag,))
        # 顶部高光
        self.canvas.create_polygon(
            x1, y1, x2, y1, x2 - m, y1 + m, x1 + m, y1 + m,
            fill="#A9A9A9", outline="", tags=(tag,)
        )
        # 左侧高光
        self.canvas.create_polygon(
            x1, y1, x1, y2, x1 + m, y2 - m, x1 + m, y1 + m,
            fill="#A9A9A9", outline="", tags=(tag,)
        )
        # 底部阴影
        self.canvas.create_polygon(
            x1, y2, x2, y2, x2 - m, y2 - m, x1 + m, y2 - m,
            fill="#404040", outline="", tags=(tag,)
        )
        # 右侧阴影
        self.canvas.create_polygon(
            x2, y1, x2, y2, x2 - m, y2 - m, x2 - m, y1 + m,
            fill="#404040", outline="", tags=(tag,)
        )

    def _draw_target(self, x1, y1, x2, y2, tag, cx, cy):
        # 外圈发光环
        self.canvas.create_oval(cx - 10, cy - 10, cx + 10, cy + 10, fill="", outline="#FFB6C1", width=2, tags=(tag,))
        # 内圈实心红点
        self.canvas.create_oval(cx - 6, cy - 6, cx + 6, cy + 6, fill="#DC143C", outline="#8B0000", tags=(tag,))

    def _draw_box(self, x1, y1, x2, y2, tag, margin, cx, cy):
        m = margin + 2
        # 主体
        self.canvas.create_rectangle(x1 + m, y1 + m, x2 - m, y2 - m, fill="#CD853F", outline="#8B4513", width=2, tags=(tag,))
        # 十字捆扎带
        self.canvas.create_line(x1 + m, cy, x2 - m, cy, fill="#8B4513", width=2, tags=(tag,))
        self.canvas.create_line(cx, y1 + m, cx, y2 - m, fill="#8B4513", width=2, tags=(tag,))
        # 左上角高光
        hl = 6
        self.canvas.create_arc(x1 + m, y1 + m, x1 + m + hl * 2, y1 + m + hl * 2,
                               start=90, extent=90, fill="white", outline="", tags=(tag,))

    def _draw_player(self, x1, y1, x2, y2, tag, cx, cy):
        # 头部
        self.canvas.create_oval(cx - 8, y1 + 6, cx + 8, y1 + 20, fill="#4169E1", outline="#000080", tags=(tag,))
        # 身体（梯形）
        self.canvas.create_polygon(
            cx - 10, y1 + 20,
            cx + 10, y1 + 20,
            cx + 6, y2 - 4,
            cx - 6, y2 - 4,
            fill="#1E90FF", outline="#000080", tags=(tag,)
        )

    def _draw_on_target_badge(self, x2, y1, tag):
        """在位于目标点上的箱子右上角绘制红色小圆点。"""
        r = 5
        cx, cy = x2 - 8, y1 + 8
        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            fill="#DC143C", outline="white", width=1, tags=(tag,),
        )

    # ------------------------------------------------------------------
    # 交互事件
    # ------------------------------------------------------------------
    def _select_tool(self, tool: Tool):
        self.current_tool = tool
        for t, btn in self.tool_buttons.items():
            if t == tool:
                btn.config(relief=tk.SUNKEN, bg="#d0e0f0")
            else:
                btn.config(relief=tk.RAISED, bg="#f0f0f0")
        if hasattr(self, "status_var"):
            self._update_status()

    def _get_cell_from_event(self, event) -> Optional[Tuple[int, int]]:
        """根据鼠标事件坐标返回 (row, col)，越界返回 None"""
        # 考虑 Canvas 滚动偏移
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        c = int(x // self.cell_size)
        r = int(y // self.cell_size)
        if 0 <= r < self.rows and 0 <= c < self.cols:
            return r, c
        return None

    def _on_canvas_click(self, event):
        self._dragging = True
        pos = self._get_cell_from_event(event)
        if pos:
            self._apply_tool(*pos)

    def _on_canvas_drag(self, event):
        if not self._dragging:
            return
        pos = self._get_cell_from_event(event)
        if pos:
            # 拖拽时 Wall/Target/Eraser 可以连续绘制，Player/Box 只在进入新格子时放置一次
            if self.current_tool in (Tool.WALL, Tool.TARGET, Tool.ERASER):
                self._apply_tool(*pos)
            else:
                # Player/Box: 只在进入新格子时触发，避免同一格反复覆盖
                r, c = pos
                cell = self.grid[r][c]
                desired_entity = "player" if self.current_tool == Tool.PLAYER else "box"
                if cell.entity != desired_entity:
                    self._apply_tool(r, c)

    def _on_canvas_release(self, event):
        self._dragging = False

    def _on_canvas_right_click(self, event):
        pos = self._get_cell_from_event(event)
        if pos:
            r, c = pos
            cell = self.grid[r][c]
            if cell.entity == "player":
                self.player_pos = None
            cell.terrain = "floor"
            cell.entity = "none"
            self._draw_cell(r, c)
            self._update_status()

    def _on_canvas_motion(self, event):
        pos = self._get_cell_from_event(event)
        if pos:
            self.status_var.set(f"Tool: {self.current_tool.value} | Pos: ({pos[0]}, {pos[1]}) | " + self._stats_text())
        else:
            self._update_status()

    def _apply_tool(self, r: int, c: int):
        """在当前格子上应用当前画笔"""
        cell = self.grid[r][c]
        tool = self.current_tool

        if tool == Tool.WALL:
            cell.terrain = "wall"
            if cell.entity == "player":
                self.player_pos = None
            cell.entity = "none"

        elif tool == Tool.TARGET:
            if cell.terrain == "wall":
                cell.terrain = "target"
                cell.entity = "none"
            else:
                cell.terrain = "target"

        elif tool == Tool.PLAYER:
            # 移动 Player 到新位置
            if self.player_pos is not None and self.player_pos != (r, c):
                pr, pc = self.player_pos
                self.grid[pr][pc].entity = "none"
                self._draw_cell(pr, pc)
            cell.terrain = "floor" if cell.terrain == "wall" else cell.terrain
            cell.entity = "player"
            self.player_pos = (r, c)

        elif tool == Tool.BOX:
            cell.terrain = "floor" if cell.terrain == "wall" else cell.terrain
            cell.entity = "box"

        elif tool == Tool.ERASER:
            if cell.entity == "player":
                self.player_pos = None
            cell.terrain = "floor"
            cell.entity = "none"

        self._draw_cell(r, c)
        self._update_status()

    # ------------------------------------------------------------------
    # 状态与统计
    # ------------------------------------------------------------------
    def _stats_text(self) -> str:
        players = sum(1 for row in self.grid for cell in row if cell.entity == "player")
        boxes = sum(1 for row in self.grid for cell in row if cell.entity == "box")
        targets = sum(1 for row in self.grid for cell in row if cell.terrain == "target")
        return f"P:{players} B:{boxes} T:{targets}"

    def _update_status(self):
        self.status_var.set(f"Tool: {self.current_tool.value} | {self._stats_text()}")

    # ------------------------------------------------------------------
    # 菜单事件
    # ------------------------------------------------------------------
    def _on_create_grid(self):
        try:
            rows = int(self.entry_rows.get())
            cols = int(self.entry_cols.get())
            if rows <= 0 or cols <= 0 or rows > 100 or cols > 100:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Size", "Rows and Cols must be integers between 1 and 100.")
            return

        if messagebox.askyesno("Confirm", f"Create a new {rows}×{cols} grid?\nUnsaved changes will be lost."):
            self._create_grid(rows, cols)

    def _menu_new(self):
        self._on_create_grid()

    def _menu_open(self):
        path = filedialog.askopenfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            data = parse_level(path)
        except Exception as e:
            messagebox.showerror("Open Error", f"Failed to parse level:\n{e}")
            return

        rows, cols = data["rows"], data["cols"]
        self.entry_rows.delete(0, tk.END)
        self.entry_rows.insert(0, str(rows))
        self.entry_cols.delete(0, tk.END)
        self.entry_cols.insert(0, str(cols))
        self._create_grid(rows, cols)

        # 反向填充
        self.player_pos = data["initial_player"]
        for r in range(rows):
            for c in range(cols):
                cell = self.grid[r][c]
                if (r, c) in data["walls"]:
                    cell.terrain = "wall"
                elif (r, c) in data["targets"]:
                    cell.terrain = "target"
                else:
                    cell.terrain = "floor"

                if (r, c) == data["initial_player"]:
                    cell.entity = "player"
                elif (r, c) in data["initial_boxes"]:
                    cell.entity = "box"
                else:
                    cell.entity = "none"

        self._draw_all_cells()
        self._update_status()

    def _menu_export(self):
        errors = self._validate_level()
        if errors:
            messagebox.showerror("Validation Failed", "\n".join(errors))
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return

        text = self.export_to_text()
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            messagebox.showinfo("Exported", f"Level saved to:\n{path}")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))

    # ------------------------------------------------------------------
    # 验证与导出
    # ------------------------------------------------------------------
    def _validate_level(self) -> List[str]:
        errors = []
        players = sum(1 for row in self.grid for cell in row if cell.entity == "player")
        boxes = sum(1 for row in self.grid for cell in row if cell.entity == "box")
        targets = sum(1 for row in self.grid for cell in row if cell.terrain == "target")

        if players != 1:
            errors.append(f"Player count must be exactly 1, currently {players}.")
        if boxes == 0:
            errors.append("At least 1 box is required.")
        if targets == 0:
            errors.append("At least 1 target is required.")
        if boxes != targets:
            errors.append(f"Box count ({boxes}) must equal target count ({targets}).")

        return errors

    def export_to_text(self) -> str:
        """导出为兼容 parse_level() 的文本格式"""
        lines = []
        for r in range(self.rows):
            line = "".join(self.grid[r][c].to_char() for c in range(self.cols))
            # 保留 trailing spaces，直到最后一个非空格字符
            # 但如果有末尾的 target/wall，要保留
            lines.append(line)
        return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------
# 入口
# ----------------------------------------------------------------------
def main():
    root = tk.Tk()
    # 允许用户在启动时选择大小，默认 10x10
    editor = SokobanEditor(root, rows=10, cols=10, cell_size=40)
    root.mainloop()


if __name__ == "__main__":
    main()

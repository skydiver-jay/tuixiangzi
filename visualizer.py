import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw

import numpy as np
import matplotlib
matplotlib.use('TkAgg')  # Use a robust backend for interactive display
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.colors import ListedColormap, BoundaryNorm
from typing import List, Dict, Tuple
from utils import render_state, DIRS


class SokobanVisualizer:
    def __init__(self, map_data: Dict, solution: List[str], interval: int = 400):
        self.map_data = map_data
        self.solution = solution
        self.interval = interval
        self.states = self._reconstruct_states()

    def _reconstruct_states(self) -> List[Tuple[Tuple[int, int], frozenset]]:
        """Reconstruct all intermediate game states from the solution path."""
        states = []
        player = self.map_data['initial_player']
        boxes = set(self.map_data['initial_boxes'])
        states.append((player, frozenset(boxes)))

        for direction in self.solution:
            dr, dc = DIRS[direction]
            nr, nc = player[0] + dr, player[1] + dc
            player = (nr, nc)

            if player in boxes:
                br, bc = nr + dr, nc + dc
                boxes.remove(player)
                boxes.add((br, bc))

            states.append((player, frozenset(boxes)))

        return states

    def _setup_figure(self):
        """Create the figure, axis, and initial image."""
        fig, ax = plt.subplots(
            figsize=(self.map_data['cols'] * 0.8, self.map_data['rows'] * 0.8)
        )

        # Color mapping for cell values
        colors = [
            '#ffffff',  # 0: floor
            '#808080',  # 1: wall
            '#90EE90',  # 2: target
            '#FFA500',  # 3: box
            '#4169E1',  # 4: player
            '#006400',  # 5: box on target
            '#000080',  # 6: player on target
        ]
        cmap = ListedColormap(colors)
        bounds = [-0.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5]
        norm = BoundaryNorm(bounds, cmap.N)

        mat = ax.imshow(
            render_state(self.map_data, self.states[0][0], self.states[0][1]),
            cmap=cmap,
            norm=norm,
            interpolation='nearest',
        )

        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f"Step 0 / {len(self.states) - 1}")

        return fig, ax, mat, cmap, norm

    def show(self):
        """Display the animated solution in a window."""
        fig, ax, mat, cmap, norm = self._setup_figure()

        def update(frame):
            player, boxes = self.states[frame]
            mat.set_array(render_state(self.map_data, player, boxes))
            ax.set_title(f"Step {frame} / {len(self.states) - 1}")
            return [mat]

        anim = animation.FuncAnimation(
            fig, update, frames=len(self.states),
            interval=self.interval, blit=True, repeat=True
        )
        plt.tight_layout()
        plt.show()

    def save_gif(self, filepath: str):
        """Save the animated solution as a GIF file."""
        fig, ax, mat, cmap, norm = self._setup_figure()

        def update(frame):
            player, boxes = self.states[frame]
            mat.set_array(render_state(self.map_data, player, boxes))
            ax.set_title(f"Step {frame} / {len(self.states) - 1}")
            return [mat]

        anim = animation.FuncAnimation(
            fig, update, frames=len(self.states),
            interval=self.interval, blit=True, repeat=True
        )
        anim.save(filepath, writer='pillow')
        plt.close(fig)


# ---------------------------------------------------------------------------
# Tkinter-based visualizer — same visual style as the level editor
# ---------------------------------------------------------------------------

class TkSokobanVisualizer:
    """Sokoban solution animation using tkinter Canvas (editor-style graphics)."""

    def __init__(self, map_data: Dict, solution: List[str], interval: int = 400):
        self.map_data = map_data
        self.solution = solution
        self.interval = interval
        self.states = self._reconstruct_states()
        self.cell_size = 40
        self.current_frame = 0
        self.animating = False
        self.after_id = None

        self.root = None
        self.canvas = None
        self.label = None

    # ------------------------------------------------------------------
    # State reconstruction (same logic as SokobanVisualizer)
    # ------------------------------------------------------------------
    def _reconstruct_states(self) -> List[Tuple[Tuple[int, int], frozenset]]:
        states = []
        player = self.map_data['initial_player']
        boxes = set(self.map_data['initial_boxes'])
        states.append((player, frozenset(boxes)))

        for direction in self.solution:
            dr, dc = DIRS[direction]
            nr, nc = player[0] + dr, player[1] + dc
            player = (nr, nc)

            if player in boxes:
                br, bc = nr + dr, nc + dc
                boxes.remove(player)
                boxes.add((br, bc))

            states.append((player, frozenset(boxes)))

        return states

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def show(self):
        self.root = tk.Tk()
        self.root.title("Sokoban Solution")

        rows = self.map_data['rows']
        cols = self.map_data['cols']
        cw = cols * self.cell_size + 1
        ch = rows * self.cell_size + 1

        self.canvas = tk.Canvas(
            self.root, width=cw, height=ch,
            bg="#d0d0d0", highlightthickness=0,
        )
        self.canvas.pack(padx=5, pady=5)

        self.label = tk.Label(
            self.root,
            text=f"Step 0 / {len(self.states) - 1}",
            font=("Arial", 12, "bold"),
        )
        self.label.pack(pady=(0, 5))

        # Control buttons
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=(0, 10))

        self.btn_play = tk.Button(btn_frame, text="Pause", command=self._toggle)
        self.btn_play.pack(side=tk.LEFT, padx=5)

        tk.Button(btn_frame, text="Reset", command=self._reset).pack(side=tk.LEFT, padx=5)

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._draw_frame(0)
        self.animating = True
        self._schedule_next()

        self.root.mainloop()

    # ------------------------------------------------------------------
    # Animation loop
    # ------------------------------------------------------------------
    def _schedule_next(self):
        if not self.animating or self.root is None:
            return
        self.after_id = self.root.after(self.interval, self._next_frame)

    def _next_frame(self):
        if not self.animating or self.root is None:
            return
        self.current_frame = (self.current_frame + 1) % len(self.states)
        self._draw_frame(self.current_frame)
        self._schedule_next()

    def _toggle(self):
        self.animating = not self.animating
        self.btn_play.config(text="Play" if not self.animating else "Pause")
        if self.animating:
            self._schedule_next()
        elif self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def _reset(self):
        self.current_frame = 0
        self._draw_frame(0)

    def _on_close(self):
        self.animating = False
        if self.after_id is not None and self.root is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.root.destroy()

    # ------------------------------------------------------------------
    # Drawing — same style as editor.py
    # ------------------------------------------------------------------
    def _draw_frame(self, frame_idx: int):
        self.canvas.delete("all")
        player, boxes = self.states[frame_idx]
        rows = self.map_data['rows']
        cols = self.map_data['cols']

        for r in range(rows):
            for c in range(cols):
                self._draw_cell(r, c, player, boxes)

        self.label.config(text=f"Step {frame_idx} / {len(self.states) - 1}")

    def _draw_cell(self, r: int, c: int, player: Tuple[int, int], boxes: frozenset):
        cs = self.cell_size
        x1, y1 = c * cs, r * cs
        x2, y2 = x1 + cs, y1 + cs
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        margin = 2

        walls = self.map_data['walls']
        targets = self.map_data['targets']

        is_wall = (r, c) in walls
        is_target = (r, c) in targets
        is_player = (r, c) == player
        is_box = (r, c) in boxes

        # Layer 0: floor or wall
        if is_wall:
            self._draw_wall(x1, y1, x2, y2, margin)
        else:
            self._draw_floor(x1, y1, x2, y2)

        # Layer 1: target (if not wall)
        if is_target and not is_wall:
            self._draw_target(x1, y1, x2, y2, cx, cy)

        # Layer 2: entity
        if is_box:
            self._draw_box(x1, y1, x2, y2, margin, cx, cy)
        elif is_player:
            self._draw_player(x1, y1, x2, y2, cx, cy)

        # Layer 3: box-on-target badge (the box covers the target underneath)
        if is_box and is_target:
            self._draw_on_target_badge(x2, y1)

        # Grid lines
        self.canvas.create_line(x1, y1, x2, y1, fill="#cccccc", width=1)
        self.canvas.create_line(x1, y1, x1, y2, fill="#cccccc", width=1)
        if c == self.map_data['cols'] - 1:
            self.canvas.create_line(x2, y1, x2, y2, fill="#cccccc", width=1)
        if r == self.map_data['rows'] - 1:
            self.canvas.create_line(x1, y2, x2, y2, fill="#cccccc", width=1)

    def _draw_floor(self, x1, y1, x2, y2):
        self.canvas.create_rectangle(x1, y1, x2, y2, fill="#F5F5DC", outline="")

    def _draw_wall(self, x1, y1, x2, y2, margin):
        m = margin
        # Body
        self.canvas.create_rectangle(
            x1 + m, y1 + m, x2 - m, y2 - m,
            fill="#808080", outline="#555555", width=2,
        )
        # Top highlight
        self.canvas.create_polygon(
            x1, y1, x2, y1, x2 - m, y1 + m, x1 + m, y1 + m,
            fill="#A9A9A9", outline="",
        )
        # Left highlight
        self.canvas.create_polygon(
            x1, y1, x1, y2, x1 + m, y2 - m, x1 + m, y1 + m,
            fill="#A9A9A9", outline="",
        )
        # Bottom shadow
        self.canvas.create_polygon(
            x1, y2, x2, y2, x2 - m, y2 - m, x1 + m, y2 - m,
            fill="#404040", outline="",
        )
        # Right shadow
        self.canvas.create_polygon(
            x2, y1, x2, y2, x2 - m, y2 - m, x2 - m, y1 + m,
            fill="#404040", outline="",
        )

    def _draw_target(self, x1, y1, x2, y2, cx, cy):
        # Outer glow ring
        self.canvas.create_oval(
            cx - 10, cy - 10, cx + 10, cy + 10,
            fill="", outline="#FFB6C1", width=2,
        )
        # Inner solid red dot
        self.canvas.create_oval(
            cx - 6, cy - 6, cx + 6, cy + 6,
            fill="#DC143C", outline="#8B0000",
        )

    def _draw_box(self, x1, y1, x2, y2, margin, cx, cy):
        m = margin + 2
        # Body
        self.canvas.create_rectangle(
            x1 + m, y1 + m, x2 - m, y2 - m,
            fill="#CD853F", outline="#8B4513", width=2,
        )
        # Cross straps
        self.canvas.create_line(
            x1 + m, cy, x2 - m, cy,
            fill="#8B4513", width=2,
        )
        self.canvas.create_line(
            cx, y1 + m, cx, y2 - m,
            fill="#8B4513", width=2,
        )
        # Top-left highlight arc
        hl = 6
        self.canvas.create_arc(
            x1 + m, y1 + m, x1 + m + hl * 2, y1 + m + hl * 2,
            start=90, extent=90, fill="white", outline="",
        )

    def _draw_player(self, x1, y1, x2, y2, cx, cy):
        # Head
        self.canvas.create_oval(
            cx - 8, y1 + 6, cx + 8, y1 + 20,
            fill="#4169E1", outline="#000080",
        )
        # Body (trapezoid)
        self.canvas.create_polygon(
            cx - 10, y1 + 20,
            cx + 10, y1 + 20,
            cx + 6, y2 - 4,
            cx - 6, y2 - 4,
            fill="#1E90FF", outline="#000080",
        )

    def _draw_on_target_badge(self, x2, y1):
        """Draw a small red dot at the top-right of a box standing on a target."""
        r = 5
        cx, cy = x2 - 8, y1 + 8
        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            fill="#DC143C", outline="white", width=1,
        )

    # ------------------------------------------------------------------
    # GIF export — Pillow off-screen rendering
    # ------------------------------------------------------------------
    def save_gif(self, filepath: str):
        """Render all frames with Pillow and save as animated GIF (no window)."""
        images = []
        for i in range(len(self.states)):
            img = self._render_frame_pil(i)
            images.append(img)
        if not images:
            return
        images[0].save(
            filepath,
            save_all=True,
            append_images=images[1:],
            duration=self.interval,
            loop=0,
            optimize=False,
        )
        print(f"GIF saved to {filepath}")

    def _render_frame_pil(self, frame_idx: int) -> Image.Image:
        rows = self.map_data['rows']
        cols = self.map_data['cols']
        cs = self.cell_size
        img = Image.new("RGB", (cols * cs + 1, rows * cs + 1), "#d0d0d0")
        draw = ImageDraw.Draw(img)
        player, boxes = self.states[frame_idx]

        for r in range(rows):
            for c in range(cols):
                x1, y1 = c * cs, r * cs
                x2, y2 = x1 + cs, y1 + cs
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                margin = 2

                walls = self.map_data['walls']
                targets = self.map_data['targets']

                is_wall = (r, c) in walls
                is_target = (r, c) in targets
                is_player = (r, c) == player
                is_box = (r, c) in boxes

                if is_wall:
                    self._draw_wall_pil(draw, x1, y1, x2, y2, margin)
                else:
                    self._draw_floor_pil(draw, x1, y1, x2, y2)

                if is_target and not is_wall:
                    self._draw_target_pil(draw, x1, y1, x2, y2, cx, cy)

                if is_box:
                    self._draw_box_pil(draw, x1, y1, x2, y2, margin, cx, cy)
                elif is_player:
                    self._draw_player_pil(draw, x1, y1, x2, y2, cx, cy)

                if is_box and is_target:
                    self._draw_on_target_badge_pil(draw, x2, y1)

                # Grid lines
                draw.line([(x1, y1), (x2, y1)], fill="#cccccc", width=1)
                draw.line([(x1, y1), (x1, y2)], fill="#cccccc", width=1)
                if c == cols - 1:
                    draw.line([(x2, y1), (x2, y2)], fill="#cccccc", width=1)
                if r == rows - 1:
                    draw.line([(x1, y2), (x2, y2)], fill="#cccccc", width=1)

        return img

    # --- PIL drawing helpers (mirror the tkinter style) ---

    def _draw_floor_pil(self, draw: ImageDraw.ImageDraw, x1, y1, x2, y2):
        draw.rectangle([x1, y1, x2, y2], fill="#F5F5DC")

    def _draw_wall_pil(self, draw: ImageDraw.ImageDraw, x1, y1, x2, y2, margin):
        m = margin
        draw.rectangle(
            [x1 + m, y1 + m, x2 - m, y2 - m],
            fill="#808080", outline="#555555", width=2,
        )
        draw.polygon(
            [(x1, y1), (x2, y1), (x2 - m, y1 + m), (x1 + m, y1 + m)],
            fill="#A9A9A9",
        )
        draw.polygon(
            [(x1, y1), (x1, y2), (x1 + m, y2 - m), (x1 + m, y1 + m)],
            fill="#A9A9A9",
        )
        draw.polygon(
            [(x1, y2), (x2, y2), (x2 - m, y2 - m), (x1 + m, y2 - m)],
            fill="#404040",
        )
        draw.polygon(
            [(x2, y1), (x2, y2), (x2 - m, y2 - m), (x2 - m, y1 + m)],
            fill="#404040",
        )

    def _draw_target_pil(self, draw: ImageDraw.ImageDraw, x1, y1, x2, y2, cx, cy):
        draw.ellipse(
            [cx - 10, cy - 10, cx + 10, cy + 10],
            outline="#FFB6C1", width=2,
        )
        draw.ellipse(
            [cx - 6, cy - 6, cx + 6, cy + 6],
            fill="#DC143C", outline="#8B0000",
        )

    def _draw_box_pil(self, draw: ImageDraw.ImageDraw, x1, y1, x2, y2, margin, cx, cy):
        m = margin + 2
        draw.rectangle(
            [x1 + m, y1 + m, x2 - m, y2 - m],
            fill="#CD853F", outline="#8B4513", width=2,
        )
        draw.line([(x1 + m, cy), (x2 - m, cy)], fill="#8B4513", width=2)
        draw.line([(cx, y1 + m), (cx, y2 - m)], fill="#8B4513", width=2)
        hl = 6
        draw.pieslice(
            [x1 + m, y1 + m, x1 + m + hl * 2, y1 + m + hl * 2],
            start=90, end=180, fill="white",
        )

    def _draw_on_target_badge_pil(self, draw: ImageDraw.ImageDraw, x2, y1):
        r = 5
        cx, cy = x2 - 8, y1 + 8
        draw.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            fill="#DC143C", outline="white", width=1,
        )

    def _draw_player_pil(self, draw: ImageDraw.ImageDraw, x1, y1, x2, y2, cx, cy):
        draw.ellipse(
            [cx - 8, y1 + 6, cx + 8, y1 + 20],
            fill="#4169E1", outline="#000080",
        )
        draw.polygon(
            [(cx - 10, y1 + 20), (cx + 10, y1 + 20), (cx + 6, y2 - 4), (cx - 6, y2 - 4)],
            fill="#1E90FF", outline="#000080",
        )

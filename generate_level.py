"""Generate an open-room Sokoban level with 1 player, n boxes and n targets.

The solver treats boxes and targets as unordered sets, so any box may finish on
any target; this generator lays out an open room where that property is easy to
see. Boxes start one column to the right of the target slots.

Usage:
    python generate_level.py                    # 3 boxes/targets, print to stdout
    python generate_level.py 4 -o levels/level8.txt
"""

import argparse
from pathlib import Path
from typing import List


def build_level(n: int) -> List[str]:
    """Return an open-room level as lines of Sokoban characters."""
    if n < 1:
        raise ValueError("n must be at least 1")

    inner_cols = max(n + 3, 6)   # leave room to walk around the boxes
    rows = 6
    cols = inner_cols + 2

    grid = [["#"] * cols for _ in range(rows)]
    for r in range(1, rows - 1):
        for c in range(1, cols - 1):
            grid[r][c] = " "

    # Centered targets; boxes start one column to the right so the assignment
    # between boxes and targets is visibly not one-to-one.
    target_start = (inner_cols - n) // 2
    box_start = target_start + 1
    player_col = inner_cols // 2

    for i in range(n):
        grid[1][1 + target_start + i] = "."
        grid[3][1 + box_start + i] = "$"
    grid[4][1 + player_col] = "@"

    return ["".join(row) for row in grid]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an open-room level with n boxes and n targets"
    )
    parser.add_argument(
        "n", nargs="?", type=int, default=3,
        help="number of boxes and targets (default: 3)",
    )
    parser.add_argument(
        "-o", "--output", type=str, default=None,
        help="output level file; default: print to stdout",
    )
    args = parser.parse_args()

    try:
        lines = build_level(args.n)
    except ValueError as exc:
        parser.error(str(exc))

    if args.output:
        Path(args.output).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Wrote {args.n}-box level to {args.output}")
    else:
        print("\n".join(lines))


if __name__ == "__main__":
    main()

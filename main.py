import argparse
from utils import parse_level
from solver import SokobanSolver
from visualizer import SokobanVisualizer, TkSokobanVisualizer


def main():
    parser = argparse.ArgumentParser(description="Sokoban solver")
    parser.add_argument("level", nargs="?", default="levels/level1.txt", help="Level file path")
    parser.add_argument("--tk", action="store_true", help="Use tkinter visualizer with editor-style graphics")
    parser.add_argument("--save-gif", type=str, default=None, help="Save animation as GIF instead of showing window")
    parser.add_argument("--interval", type=int, default=400, help="Frame interval in milliseconds (default: 400)")
    args = parser.parse_args()

    print(f"Loading level: {args.level}")
    level = parse_level(args.level)

    print("Solving...")
    solver = SokobanSolver(level)
    solution = solver.solve()

    if solution is None:
        print("No solution found!")
        return

    print(f"Solution found in {len(solution)} steps: {''.join(solution)}")

    if args.tk:
        vis = TkSokobanVisualizer(level, solution, interval=args.interval)
    else:
        vis = SokobanVisualizer(level, solution, interval=args.interval)

    if args.save_gif:
        vis.save_gif(args.save_gif)
    else:
        print("Showing animation...")
        vis.show()


if __name__ == "__main__":
    main()

from typing import Dict, Tuple, Set, List
import numpy as np

DIRS = {
    'U': (-1, 0),
    'D': (1, 0),
    'L': (0, -1),
    'R': (0, 1),
}


def parse_level(filepath: str) -> Dict:
    """Parse a Sokoban level file into structured data."""
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.read().splitlines()

    rows = len(lines)
    cols = max(len(line) for line in lines) if lines else 0

    walls = set()
    boxes = set()
    targets = set()
    player = None

    for r in range(rows):
        line = lines[r]
        for c in range(len(line)):
            ch = line[c]
            if ch == '#':
                walls.add((r, c))
            elif ch == '$':
                boxes.add((r, c))
            elif ch == '.':
                targets.add((r, c))
            elif ch == '@':
                player = (r, c)
            elif ch == '*':
                boxes.add((r, c))
                targets.add((r, c))
            elif ch == '+':
                player = (r, c)
                targets.add((r, c))
            # space or other characters = floor

    if player is None:
        raise ValueError("No player position (@) found in level file.")

    return {
        'rows': rows,
        'cols': cols,
        'walls': walls,
        'targets': frozenset(targets),
        'initial_player': player,
        'initial_boxes': frozenset(boxes),
    }


def render_state(map_data: Dict, player: Tuple[int, int], boxes: frozenset) -> np.ndarray:
    """Render a game state to a numeric matrix for visualization.

    Encoding:
        0: floor
        1: wall
        2: target (empty)
        3: box (not on target)
        4: player (not on target)
        5: box on target
        6: player on target
    """
    rows = map_data['rows']
    cols = map_data['cols']
    arr = np.zeros((rows, cols), dtype=int)

    for r in range(rows):
        for c in range(cols):
            if (r, c) in map_data['walls']:
                arr[r, c] = 1
            elif (r, c) in map_data['targets']:
                arr[r, c] = 2

    for (r, c) in boxes:
        arr[r, c] = 5 if (r, c) in map_data['targets'] else 3

    arr[player[0], player[1]] = 6 if player in map_data['targets'] else 4

    return arr

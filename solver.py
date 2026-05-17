from collections import deque
from typing import List, Dict, Tuple, Set, Optional
from utils import DIRS


class SokobanSolver:
    def __init__(self, map_data: Dict):
        self.walls = map_data['walls']
        self.targets = map_data['targets']
        self.initial_player = map_data['initial_player']
        self.initial_boxes = map_data['initial_boxes']

    def solve(self) -> Optional[List[str]]:
        """Solve the level using BFS. Returns a list of direction strings, or None if unsolvable."""
        initial_state = (self.initial_player, self.initial_boxes)
        queue = deque([(initial_state, [])])
        visited = {initial_state}

        while queue:
            (player, boxes), path = queue.popleft()

            # Win condition
            if boxes == self.targets:
                return path

            for direction, (dr, dc) in DIRS.items():
                nr, nc = player[0] + dr, player[1] + dc
                new_player = (nr, nc)

                # Hit a wall
                if new_player in self.walls:
                    continue

                new_boxes = set(boxes)

                if new_player in boxes:
                    # Pushing a box
                    br, bc = nr + dr, nc + dc
                    new_box_pos = (br, bc)

                    # Box would hit a wall or another box
                    if new_box_pos in self.walls or new_box_pos in boxes:
                        continue

                    new_boxes.remove(new_player)
                    new_boxes.add(new_box_pos)

                    # Deadlock detection
                    if self._is_deadlock(new_boxes):
                        continue

                new_boxes = frozenset(new_boxes)
                new_state = (new_player, new_boxes)

                if new_state not in visited:
                    visited.add(new_state)
                    queue.append((new_state, path + [direction]))

        return None

    def _is_deadlock(self, boxes: Set[Tuple[int, int]]) -> bool:
        """Simple deadlock detection: a box is pushed into a corner that is not a target."""
        for (r, c) in boxes:
            if (r, c) in self.targets:
                continue

            up = (r - 1, c) in self.walls
            down = (r + 1, c) in self.walls
            left = (r, c - 1) in self.walls
            right = (r, c + 1) in self.walls

            # Box is in a corner (two orthogonal walls)
            if (up or down) and (left or right):
                return True

        return False

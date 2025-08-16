"""
A* Pathfinding system for creatures to navigate around obstacles and terrain.
"""

import heapq
from typing import List, Tuple, Optional, Set, Dict
from .world import World, Cell


class Node:
    """Represents a node in the pathfinding search."""
    
    def __init__(self, x: int, y: int, g_cost: float = 0, h_cost: float = 0, parent=None):
        self.x = x
        self.y = y
        self.g_cost = g_cost  # Cost from start to this node
        self.h_cost = h_cost  # Heuristic cost to goal
        self.f_cost = g_cost + h_cost  # Total cost
        self.parent = parent
    
    def __lt__(self, other):
        """For heapq comparison."""
        return self.f_cost < other.f_cost
    
    def __eq__(self, other):
        """For equality comparison."""
        return self.x == other.x and self.y == other.y
    
    def __hash__(self):
        """For set operations."""
        return hash((self.x, self.y))


class PathfindingSystem:
    """A* pathfinding system that considers terrain costs and obstacles."""
    
    def __init__(self, world: World):
        self.world = world
        self.directions = [
            (-1, -1), (-1, 0), (-1, 1),  # Left
            (0, -1),           (0, 1),    # Up/Down
            (1, -1),  (1, 0),  (1, 1)    # Right
        ]
    
    def find_path(self, start: Tuple[int, int], goal: Tuple[int, int], 
                  entity_size: float = 1.0, max_distance: int = 20) -> Optional[List[Tuple[int, int]]]:
        """
        Find a path from start to goal using A* algorithm.
        
        Args:
            start: Starting position (x, y)
            goal: Goal position (x, y)
            entity_size: Size of the entity (affects obstacle detection)
            max_distance: Maximum path length to search for
        
        Returns:
            List of (x, y) coordinates representing the path, or None if no path found
        """
        if start == goal:
            return [start]
        
        # Check if goal is reachable
        goal_cell = self.world.get_cell(goal[0], goal[1])
        if not goal_cell or goal_cell.water:
            return None
        
        # Initialize open and closed sets
        open_set = []
        closed_set = set()
        
        # Start node
        start_node = Node(start[0], start[1])
        start_node.h_cost = self._heuristic(start, goal)
        start_node.f_cost = start_node.g_cost + start_node.h_cost
        
        heapq.heappush(open_set, start_node)
        
        # Keep track of nodes for path reconstruction
        all_nodes = {start: start_node}
        
        while open_set and len(closed_set) < max_distance * 4:  # Prevent infinite loops
            current = heapq.heappop(open_set)
            
            if (current.x, current.y) == goal:
                return self._reconstruct_path(current)
            
            closed_set.add((current.x, current.y))
            
            # Check all adjacent cells
            for dx, dy in self.directions:
                neighbor_x = current.x + dx
                neighbor_y = current.y + dy
                
                # Skip if out of bounds
                if not (0 <= neighbor_x < self.world.width and 0 <= neighbor_y < self.world.height):
                    continue
                
                neighbor_pos = (neighbor_x, neighbor_y)
                
                # Skip if already processed
                if neighbor_pos in closed_set:
                    continue
                
                # Check if neighbor is passable (allow stepping into exact goal even if occupied)
                if neighbor_pos != goal and not self._is_passable(neighbor_x, neighbor_y, entity_size):
                    continue
                
                # Calculate movement cost
                movement_cost = self._calculate_movement_cost(
                    current.x, current.y, neighbor_x, neighbor_y
                )
                
                new_g_cost = current.g_cost + movement_cost
                
                # Check if this is a better path to the neighbor
                if neighbor_pos in all_nodes:
                    neighbor = all_nodes[neighbor_pos]
                    if new_g_cost >= neighbor.g_cost:
                        continue
                else:
                    neighbor = Node(neighbor_x, neighbor_y)
                    neighbor.h_cost = self._heuristic(neighbor_pos, goal)
                    all_nodes[neighbor_pos] = neighbor
                
                # Update neighbor
                neighbor.g_cost = new_g_cost
                neighbor.f_cost = new_g_cost + neighbor.h_cost
                neighbor.parent = current
                
                # Add to open set (duplicates are acceptable; the lowest f_cost will be popped first)
                heapq.heappush(open_set, neighbor)
        
        return None  # No path found
    
    def _heuristic(self, pos1: Tuple[int, int], pos2: Tuple[int, int]) -> float:
        """Calculate heuristic cost between two positions (Octile distance for 8-dir movement)."""
        dx = abs(pos1[0] - pos2[0])
        dy = abs(pos1[1] - pos2[1])
        D = 1.0
        D2 = 1.414
        return D * (dx + dy) + (D2 - 2 * D) * min(dx, dy)
    
    def _is_passable(self, x: int, y: int, entity_size: float) -> bool:
        """Check if a cell is passable for an entity of given size."""
        cell = self.world.get_cell(x, y)
        if not cell:
            return False
        
        # Water is not passable
        if cell.water:
            return False
        
        # Check if there are obstacles (entities) that block movement
        for entity in cell.entities:
            if hasattr(entity, 'blocks_movement') and entity.blocks_movement:
                return False
            # Large entities might block movement
            if hasattr(entity, 'size') and entity.size > entity_size:
                return False
        
        return True
    
    def _calculate_movement_cost(self, from_x: int, from_y: int, to_x: int, to_y: int) -> float:
        """Calculate movement cost between two adjacent cells."""
        # Base movement cost
        base_cost = 1.0
        
        # Diagonal movement costs more
        if from_x != to_x and from_y != to_y:
            base_cost *= 1.414  # sqrt(2)
        
        # Get terrain cost for destination
        to_cell = self.world.get_cell(to_x, to_y)
        if to_cell:
            terrain_cost = to_cell.get_movement_cost()
            base_cost *= terrain_cost
        
        return base_cost
    
    def _reconstruct_path(self, goal_node: Node) -> List[Tuple[int, int]]:
        """Reconstruct the path from the goal node back to start."""
        path = []
        current = goal_node
        
        while current:
            path.append((current.x, current.y))
            current = current.parent
        
        # Reverse to get start->goal order
        path.reverse()
        return path
    
    def find_nearest_passable(self, start: Tuple[int, int], goal: Tuple[int, int], 
                             entity_size: float = 1.0, max_radius: int = 5) -> Optional[Tuple[int, int]]:
        """
        Find the nearest passable position to the goal.
        Useful when the exact goal is blocked.
        """
        if self._is_passable(goal[0], goal[1], entity_size):
            return goal
        
        # Search in expanding radius
        for radius in range(1, max_radius + 1):
            for dx in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):
                    if abs(dx) + abs(dy) == radius:  # Only check perimeter
                        test_x = goal[0] + dx
                        test_y = goal[1] + dy
                        
                        if (0 <= test_x < self.world.width and 
                            0 <= test_y < self.world.height and
                            self._is_passable(test_x, test_y, entity_size)):
                            return (test_x, test_y)
        
        return None
    
    def get_movement_direction(self, current: Tuple[int, int], target: Tuple[int, int]) -> Tuple[int, int]:
        """Get the direction vector from current to target position."""
        dx = max(-1, min(1, target[0] - current[0]))
        dy = max(-1, min(1, target[1] - current[1]))
        return (dx, dy)
    
    def is_path_clear(self, start: Tuple[int, int], end: Tuple[int, int], 
                      entity_size: float = 1.0) -> bool:
        """Check if there's a clear line of sight between two points."""
        x0, y0 = start
        x1, y1 = end
        
        # Use Bresenham's line algorithm to check all cells along the path
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        x, y = x0, y0
        n = 1 + dx + dy
        x_inc = 1 if x1 > x0 else -1
        y_inc = 1 if y1 > y0 else -1
        error = dx - dy
        
        dx *= 2
        dy *= 2
        
        for _ in range(n):
            # Check if current cell is passable
            if not self._is_passable(x, y, entity_size):
                return False
            
            if x == x1 and y == y1:
                break
            
            if error > 0:
                x += x_inc
                error -= dy
            else:
                y += y_inc
                error += dx
        
        return True

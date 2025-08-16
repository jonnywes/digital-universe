"""
Agent module managing the AI agent's perception, decision making, and actions.
        # Action weights - Baseline priorities for different actions
        self.action_weights = {
            "forage": 1.0,    # Base priority for finding food
            "drink": 1.2,     # Higher priority for water (survival critical)
            "explore": 0.5,   # Lower priority for exploration (supplementary)
            "rest": 0.2       # Lowest priority (only when fatigued)
        }
        
        # Action tracking - Used to maintain behavior continuity
        self.last_action = "rest"         # What the agent did last tick
        self.last_action_tick = 0         # When the last action was performedle implements the core AI agent behavior in the digital universe simulation.
The agent operates on a utility-based decision-making system where it balances
multiple needs (hunger, thirst, fatigue) and chooses actions based on their
calculated utility values.

Core Features:
- Perception: Agent can observe its environment within a configurable radius
- Decision Making: Uses a utility function to choose between possible actions
- Memory: Maintains a record of past observations and actions
- Journaling: Records narrative descriptions of its experiences
- Needs System: Manages vital needs that influence behavior
- Action System: Implements basic survival actions (forage, drink, explore, rest)

The agent's behavior emerges from the interaction between its needs, the
environment state, and the utility calculations for each possible action.
"""

import random
from typing import Dict, List, Any, Tuple, Optional
from .world import World

class Agent:
    """The AI agent with needs, perception, memory, and decision making.
    
    This class represents an intelligent agent that can:
    1. Perceive its environment within a configured radius
    2. Make decisions based on current needs and environmental state
    3. Execute actions to satisfy its needs
    4. Maintain memory of past experiences
    5. Generate narrative descriptions of its experiences
    
    The agent's decision-making process follows these steps:
    1. Perceive the environment (get visible resources, distances)
    2. Calculate utility values for each possible action
    3. Choose the action with highest utility (with some randomness)
    4. Execute the chosen action
    5. Update needs and internal state
    6. Record the experience in memory and journal
    """
    
    def __init__(self, config: Dict[str, Any], world: World):
        """Initialize a new agent with the given configuration.
        
        Args:
            config (Dict[str, Any]): Configuration dictionary containing:
                - id (str): Unique identifier for the agent (default: "agent_01")
                - start_pos (List[int]): Starting position [x, y] (default: [10, 10])
                - perception_radius (int): How far the agent can see (default: 5)
            world (World): Reference to the world object the agent exists in
                         Used for perceiving environment and executing actions
        
        The agent is initialized with moderate levels of needs:
        - hunger: 0.3 (30% hungry)
        - thirst: 0.2 (20% thirsty)
        - fatigue: 0.1 (10% tired)
        
        Memory and Journal systems:
        - memory: Stores structured data about past experiences
        - journal: Stores narrative descriptions of experiences
        Both systems have size limits to prevent unbounded growth
        """
        self.config = config
        self.world = world
        
        # Agent state - Core properties that define the agent's physical presence
        self.id = config.get("id", "agent_01")
        self.position = tuple(config.get("start_pos", [10, 10]))
        self.perception_radius = config.get("perception_radius", 5)
        
        # Needs system - Values range from 0.0 (satisfied) to 1.0 (critical)
        self.hunger = 0.3       # Represents need for food
        self.thirst = 0.2      # Represents need for water
        self.fatigue = 0.1     # Represents need for rest
        self.dehydration = 1.0  # Critical threshold for thirst
        self.is_alive = True    # Status flag
        
        # Memory and journal - Systems for recording experiences
        self.memory: List[Dict] = []      # Structured record of past states/actions
        self.journal: List[str] = []      # Narrative description of experiences
        self.max_memory = 20              # Prevent memory from growing too large
        self.max_journal = 100            # Prevent journal from growing too large
        
        # Action weights - Used in utility calculations to bias certain actions
        self.action_weights = {
            "forage": 1.0,
            "drink": 1.2,  # Slightly prioritize drinking when thirsty
            "explore": 0.5,  # Increase exploration to find resources
            "rest": 0.2
        }
        
        # Track last action
        self.last_action = "rest"
        self.last_action_tick = 0
    
    def on_tick(self, world: World, rng: random.Random, tick: int) -> None:
        """Process the agent's behavior cycle for one simulation tick.
        
        This method implements the core agent behavior loop:
        1. Gather information about the environment
        2. Make a decision based on current state
        3. Execute the chosen action
        4. Update internal state
        5. Record the experience
        
        Args:
            world (World): Current world state
            rng (random.Random): Random number generator for decision making
            tick (int): Current simulation tick number
        
        The agent's behavior emerges from this cycle of:
        - Perception → Decision → Action → Update → Record
        
        This cycle models a simple form of intelligence where the agent
        continuously observes, decides, acts, and learns from experience.
        """
        # Step 1: Perceive the environment - Gather information
        perception = self._perceive_environment()
        
        # Step 2: Decide on action - Choose what to do
        action = self._decide_action(perception, rng)
        
        # Step 3: Execute action - Actually do it
        self._execute_action(action, perception, rng)
        
        # Step 4: Update needs - Internal state changes
        self._update_needs()
        
        # Step 5: Record experience - For memory and narrative
        self._record_observation(tick, perception, action)
        self._write_journal_entry(tick, perception, action)
        
        # Track what we just did for future reference
        self.last_action = action
        self.last_action_tick = tick
    
    def _perceive_environment(self) -> Dict[str, Any]:
        """Gather information about the environment within the agent's perception radius.
        
        This method simulates the agent's sensory capabilities by:
        1. Identifying visible cells within perception radius
        2. Counting available resources (food and water)
        3. Calculating distances to nearest resources
        4. Including internal state (needs) in perception
        
        Returns:
            Dict[str, Any]: Perception data including:
                - visible_biomass (float): Total amount of food visible
                - water_cells (int): Number of water sources visible
                - nearest_water_distance (Optional[float]): Distance to closest water
                - nearest_plant_distance (Optional[float]): Distance to closest food
                - position (Tuple[int, int]): Agent's current position
                - hunger (float): Current hunger level
                - thirst (float): Current thirst level
                - fatigue (float): Current fatigue level
        
        This perception data is used by the decision-making system to
        determine the most appropriate action for the current situation.
        """
        x, y = self.position
        
        # Step 1: Get all cells the agent can see
        cells_in_radius = self.world.get_cells_in_radius(x, y, self.perception_radius)
        
        # Step 2: Initialize resource tracking
        visible_biomass = 0          # Total food available
        water_cells = 0              # Count of water sources
        nearest_water_distance = float('inf')  # Distance to nearest water
        nearest_plant_distance = float('inf')  # Distance to nearest food
        
        # Step 3: Analyze each visible cell
        for cell in cells_in_radius:
            cx, cy = cell.x, cell.y
            distance = max(abs(cx - x), abs(cy - y))  # Chebyshev distance
            
            # Track food sources
            if cell.biomass > 0:
                visible_biomass += cell.biomass
                nearest_plant_distance = min(nearest_plant_distance, distance)
            
            # Track water sources
            if cell.water:
                water_cells += 1
                nearest_water_distance = min(nearest_water_distance, distance)
        
        # Step 4: Compile perception data
        return {
            # Environmental state
            "visible_biomass": visible_biomass,
            "water_cells": water_cells,
            "nearest_water_distance": nearest_water_distance if nearest_water_distance != float('inf') else None,
            "nearest_plant_distance": nearest_plant_distance if nearest_plant_distance != float('inf') else None,
            "position": self.position,
            
            # Internal state
            "hunger": self.hunger,
            "thirst": self.thirst,
            "fatigue": self.fatigue
        }
    
    def _decide_action(self, perception: Dict[str, Any], rng: random.Random) -> str:
        """Choose the next action using a utility-based decision system.
        
        This method implements a sophisticated decision-making process that:
        1. Calculates utility values for each possible action
        2. Considers current needs and environmental state
        3. Includes randomness to prevent behavioral loops
        4. Handles ties between equally good actions
        
        The utility calculations combine:
        - Current needs (hunger, thirst, fatigue)
        - Available resources (food, water)
        - Base action weights (preferences)
        
        Args:
            perception (Dict[str, Any]): Current perception data from environment
            rng (random.Random): Random number generator for decision making
        
        Returns:
            str: The chosen action ('forage', 'drink', 'explore', or 'rest')
        
        Utility Calculations:
        - forage: hunger * visible_biomass * weight
        - drink: thirst * water_availability * weight
        - explore: energy_level * weight
        - rest: fatigue * weight
        """
        utilities = {}
        
        # Calculate utility for each possible action
        utilities["forage"] = (
            self.hunger *                     # Need component
            perception["visible_biomass"] *    # Resource availability
            self.action_weights["forage"]      # Base preference
        )
        
        utilities["drink"] = (
            self.thirst *                     # Need component
            (1.0 if perception["water_cells"] > 0 else 0.1) *  # Resource availability
            self.action_weights["drink"]       # Base preference
        )
        
        utilities["explore"] = (
            (1.0 - self.fatigue) *           # Energy level
            self.action_weights["explore"]     # Base preference
        )
        
        utilities["rest"] = (
            self.fatigue *                    # Need component
            self.action_weights["rest"]        # Base preference
        )
        
        # Find the action with highest utility
        best_action = max(utilities, key=utilities.get)
        best_utility = utilities[best_action]
        
        # Introduce random exploration (10% chance)
        # This prevents the agent from getting stuck in behavior loops
        if rng.random() < 0.1:
            best_action = rng.choice(list(utilities.keys()))
        else:
            # Handle ties between actions with equal utility
            tied_actions = [action for action, util in utilities.items() 
                          if util == best_utility]
            
            if len(tied_actions) > 1:
                best_action = rng.choice(tied_actions)
        
        return best_action
    
    def _execute_action(self, action: str, perception: Dict[str, Any], rng: random.Random):
        """Execute the chosen action in the environment.
        
        This method serves as a dispatcher that:
        1. Maps the chosen action to its implementation
        2. Handles any errors in action execution
        3. Ensures proper action execution order
        
        Args:
            action (str): The action to execute ('forage', 'drink', 'explore', 'rest')
            perception (Dict[str, Any]): Current perception data
            rng (random.Random): Random number generator for action randomness
        """
        action_map = {
            "forage": self._action_forage,
            "drink": self._action_drink,
            "explore": self._action_explore,
            "rest": self._action_rest
        }
        
        # Execute the action with appropriate parameters
        if action in action_map:
            if action in ["forage", "drink"]:
                action_map[action](perception, rng)
            elif action == "explore":
                action_map[action](rng)
            else:  # rest
                action_map[action]()
    
    def _action_forage(self, perception: Dict[str, Any], rng: random.Random):
        """Forage for food."""
        if perception["visible_biomass"] > 0:
            # First, try to consume biomass if we're already at a plant
            x, y = self.position
            if self.world.get_biomass_at(x, y) > 0:
                # Consume biomass and reduce hunger
                current_biomass = self.world.get_biomass_at(x, y)
                consumed_amount = min(current_biomass, 2.0)  # Consume up to 2.0 biomass
                remaining = current_biomass - consumed_amount
                self.world.set_biomass_at(x, y, remaining)
                self.hunger = max(0.0, self.hunger - 0.3)
                return  # We found food, no need to move
            
            # If not at a plant, move towards the nearest one
            nearest_distance = perception["nearest_plant_distance"]
            if nearest_distance is not None and nearest_distance > 0:
                # Move towards nearest plant
                self._move_towards_resource("plant", perception, rng)
        else:
            # No visible biomass, explore to find some
            self._action_explore(rng)
    
    def _action_drink(self, perception: Dict[str, Any], rng: random.Random):
        """Drink water."""
        if perception["water_cells"] > 0:
            # First, try to drink if we're already at water
            x, y = self.position
            if self.world.has_water_at(x, y):
                self.thirst = max(0.0, self.thirst - 0.4)
                return  # We found water, no need to move
            
            # If not at water, move towards the nearest water
            self._move_towards_resource("water", perception, rng)
        else:
            # No visible water, explore to find some
            self._action_explore(rng)
    
    def _action_explore(self, rng: random.Random):
        """Move randomly to discover new areas in the environment.
        
        This action allows the agent to:
        1. Move in a random direction to discover resources
        2. Cover new territory when current area is depleted
        3. Find better opportunities when current position is poor
        
        Movement rules:
        - Can move one step in any direction (including diagonals)
        - Cannot move outside world boundaries
        - Increases fatigue slightly due to movement
        
        Args:
            rng (random.Random): Random number generator for movement choices
        
        Side Effects:
            - Updates agent position
            - Increases fatigue by 0.05
        """
        x, y = self.position
        
        # Choose a random direction (including diagonals)
        dx = rng.randint(-1, 1)  # -1: left, 0: stay, 1: right
        dy = rng.randint(-1, 1)  # -1: up, 0: stay, 1: down
        
        # Ensure new position is within world boundaries
        new_x = max(0, min(self.world.width - 1, x + dx))
        new_y = max(0, min(self.world.height - 1, y + dy))
        
        # Update position
        self.position = (new_x, new_y)
        
        # Movement causes fatigue
        self.fatigue = min(1.0, self.fatigue + 0.05)
    
    def _action_rest(self):
        """Take a break to recover from fatigue.
        
        This action allows the agent to:
        1. Reduce fatigue level
        2. Prepare for future activities
        3. Avoid exhaustion
        
        Rest mechanics:
        - Reduces fatigue by 0.1 per tick
        - Cannot reduce fatigue below 0.0
        - Does not move or consume resources
        
        Side Effects:
            - Decreases fatigue by 0.1
        """
        # Reduce fatigue while ensuring it doesn't go negative
        self.fatigue = max(0.0, self.fatigue - 0.1)
    
    def _move_towards_resource(self, resource_type: str, perception: Dict[str, Any], rng: random.Random):
        """Move towards the nearest resource of the specified type."""
        x, y = self.position
        best_direction = None
        best_distance = float('inf')
        
        # Check all adjacent cells
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                
                new_x, new_y = x + dx, y + dy
                if (0 <= new_x < self.world.width and 
                    0 <= new_y < self.world.height):
                    
                    cell = self.world.get_cell(new_x, new_y)
                    if cell:
                        if resource_type == "water" and cell.water:
                            # Found water, move here
                            self.position = (new_x, new_y)
                            return
                        elif resource_type == "plant" and cell.biomass > 0:
                            # Found plant, move here
                            self.position = (new_x, new_y)
                            return
        
        # If no adjacent resource, move randomly towards the general direction
        # This is a simplified movement - in a real implementation you'd want pathfinding
        if resource_type == "water" and perception.get("nearest_water_distance"):
            # Move towards water - choose a direction that might lead to water
            directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # cardinal directions
            rng.shuffle(directions)
            for dx, dy in directions:
                new_x, new_y = x + dx, y + dy
                if (0 <= new_x < self.world.width and 0 <= new_y < self.world.height):
                    self.position = (new_x, new_y)
                    return
        elif resource_type == "plant" and perception.get("nearest_plant_distance"):
            # Move towards plant - choose a direction that might lead to plants
            directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # cardinal directions
            rng.shuffle(directions)
            for dx, dy in directions:
                new_x, new_y = x + dx, y + dy
                if (0 <= new_x < self.world.width and 0 <= new_y < self.world.height):
                    self.position = (new_x, new_y)
                    return
        
        # If still no movement, move randomly
        dx = rng.randint(-1, 1)
        dy = rng.randint(-1, 1)
        new_x = max(0, min(self.world.width - 1, x + dx))
        new_y = max(0, min(self.world.height - 1, y + dy))
        self.position = (new_x, new_y)
    
    def _update_needs(self):
        """Update agent needs over time."""
        # Needs increase over time
        self.hunger = min(1.0, self.hunger + 0.02)
        self.thirst = min(1.0, self.thirst + 0.03)
        
        # Fatigue increases with activity
        if self.last_action in ["forage", "explore"]:
            self.fatigue = min(1.0, self.fatigue + 0.05)
    
    def _record_observation(self, tick: int, perception: Dict[str, Any], action: str):
        """Record observation in memory."""
        observation = {
            "tick": tick,
            "obs": f"At {perception['position']}, saw {perception['visible_biomass']:.1f} biomass, "
                   f"{perception['water_cells']} water sources, chose to {action}"
        }
        
        self.memory.append(observation)
        
        # Keep memory size limited
        if len(self.memory) > self.max_memory:
            self.memory.pop(0)
    
    def _write_journal_entry(self, tick: int, perception: Dict[str, Any], action: str):
        """Write a journal entry for this tick."""
        day = (tick // 24) + 1
        
        # Template-based journal entry
        if action == "forage":
            if perception["visible_biomass"] > 0:
                entry = f"Day {day}: I searched and found {perception['visible_biomass']:.1f} biomass nearby. I chose to forage for food."
            else:
                entry = f"Day {day}: I searched but found no edible plants nearby. I chose to forage anyway."
        elif action == "drink":
            if perception["water_cells"] > 0:
                entry = f"Day {day}: I found {perception['water_cells']} water sources nearby. I chose to drink."
            else:
                entry = f"Day {day}: I'm thirsty but see no water nearby. I hope I don't die of thirst."
        elif action == "explore":
            entry = f"Day {day}: I explored the area and found {perception['visible_biomass']:.1f} biomass and {perception['water_cells']} water sources nearby."
        else:  # rest
            entry = f"Day {day}: I rested to recover my strength. I can see {perception['visible_biomass']:.1f} biomass and {perception['water_cells']} water sources nearby."
        
        self.journal.append(entry)
        
        # Keep journal size limited
        if len(self.journal) > self.max_journal:
            self.journal.pop(0)
    
    def get_state(self) -> Dict[str, Any]:
        """Get current agent state."""
        return {
            "id": self.id,
            "hunger": self.hunger,
            "thirst": self.thirst,
            "position": self.position,
            "memory": self.memory[-5:],  # Last 5 memories
            "journal": self.journal[-10:]  # Last 10 journal entries
        }
    
    def serialize(self) -> Dict[str, Any]:
        """Return minimal state for persistence."""
        return {
            "id": self.id,
            "position": self.position,
            "hunger": self.hunger,
            "thirst": self.thirst,
            "fatigue": self.fatigue,
            "memory_count": len(self.memory),
            "journal_count": len(self.journal)
        }

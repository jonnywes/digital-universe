import random
from typing import List, Optional, Dict, Any
import math
from .objects import WorldObject


class Cell:
    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y
        self.entities: List[Any] = []
        self.objects: List[WorldObject] = []
        self.water: bool = False
        self.terrain_type: str = "grass"  # grass, dirt, mud
        self.soil_moisture: float = 0.5  # 0.0 = dry, 1.0 = saturated
        self.fertility: float = 0.5      # 0.0 = barren, 1.0 = rich
        self.biomass: float = 0.0        # Current biomass
        self.temperature: float = 20.0   # Celsius
        self.weather_effects: Dict[str, float] = {}  # Temporary weather effects
        
    def update_terrain_type(self):
        """Update terrain type based on soil moisture and temperature."""
        if self.soil_moisture > 0.8:
            self.terrain_type = "mud"
        elif self.soil_moisture > 0.3:
            self.terrain_type = "grass"
        else:
            self.terrain_type = "dirt"
    
    def get_movement_cost(self) -> float:
        """Get movement cost for this terrain type."""
        costs = {
            "grass": 1.0,
            "dirt": 1.2,
            "mud": 2.0
        }
        return costs.get(self.terrain_type, 1.0)
    
    def __repr__(self):
        return f"Cell({self.x},{self.y},{self.terrain_type},entities={len(self.entities)})"


class WeatherSystem:
    """Manages weather patterns and their effects on the environment."""
    
    def __init__(self, world_width: int, world_height: int):
        self.width = world_width
        self.height = world_height
        self.rain_intensity = 0.0  # 0.0 = no rain, 1.0 = heavy rain
        self.temperature_base = 20.0  # Base temperature in Celsius
        self.wind_direction = 0.0  # Wind direction in radians
        self.wind_strength = 0.0  # Wind strength 0.0-1.0
        self.humidity = 0.5  # 0.0 = dry, 1.0 = humid
        
    def update(self, tick: int, rng: random.Random):
        """Update weather conditions for this tick."""
        # Seasonal temperature variation
        seasonal_factor = math.sin(tick * 0.01) * 0.3
        self.temperature_base = 20.0 + seasonal_factor * 15.0
        
        # Rain patterns (more likely in certain conditions)
        if rng.random() < 0.02:  # 2% chance of rain starting
            self.rain_intensity = rng.uniform(0.3, 1.0)
        elif self.rain_intensity > 0:
            # Rain gradually decreases
            self.rain_intensity = max(0.0, self.rain_intensity - 0.05)
        
        # Wind patterns
        if rng.random() < 0.1:  # 10% chance of wind change
            self.wind_direction = rng.uniform(0, 2 * math.pi)
            self.wind_strength = rng.uniform(0.1, 0.8)
        elif self.wind_strength > 0:
            # Wind gradually decreases
            self.wind_strength = max(0.0, self.wind_strength - 0.02)
        
        # Humidity affected by rain and temperature
        if self.rain_intensity > 0:
            self.humidity = min(1.0, self.humidity + 0.1)
        else:
            self.humidity = max(0.1, self.humidity - 0.02)
    
    def apply_to_cell(self, cell: Cell, x: int, y: int):
        """Apply weather effects to a specific cell."""
        # Temperature variation across the world
        distance_from_center = math.sqrt((x - self.width/2)**2 + (y - self.height/2)**2)
        temperature_variation = distance_from_center * 0.1
        cell.temperature = self.temperature_base + temperature_variation
        
        # Rain affects soil moisture
        if self.rain_intensity > 0:
            # Rain intensity decreases with distance from center (simulating storm patterns)
            rain_factor = max(0.0, self.rain_intensity - (distance_from_center * 0.01))
            if rain_factor > 0:
                cell.soil_moisture = min(1.0, cell.soil_moisture + rain_factor * 0.1)
        
        # Temperature affects soil moisture (evaporation)
        if cell.temperature > 25.0:
            evaporation_rate = (cell.temperature - 25.0) * 0.01
            cell.soil_moisture = max(0.0, cell.soil_moisture - evaporation_rate)
        
        # Update terrain type based on new moisture
        cell.update_terrain_type()
        
        # Store weather effects for this cell
        cell.weather_effects = {
            "rain_intensity": self.rain_intensity,
            "temperature": cell.temperature,
            "humidity": self.humidity,
            "wind_strength": self.wind_strength
        }


class World:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.grid = [[Cell(x, y) for y in range(height)] for x in range(width)]
        self.tick_count = 0
        self.weather = WeatherSystem(width, height)
        # Environment snapshot populated by EnvironmentEngine each tick
        self.env_state: Dict[str, Any] = {
            "wind_strength": 0.0,
            "is_heavy_wind": False,
        }
        
        # Add water to ~10% of cells randomly
        num_water = int(self.width * self.height * 0.1)
        water_cells = set()
        while len(water_cells) < num_water:
            x = random.randint(0, self.width - 1)
            y = random.randint(0, self.height - 1)
            if (x, y) not in water_cells:
                self.grid[x][y].water = True
                water_cells.add((x, y))
        
        # Initialize terrain types
        self._initialize_terrain()
    
    def _initialize_terrain(self):
        """Initialize terrain types based on initial conditions."""
        for x in range(self.width):
            for y in range(self.height):
                cell = self.grid[x][y]
                if not cell.water:
                    # Random initial soil conditions
                    cell.soil_moisture = random.uniform(0.2, 0.8)
                    cell.fertility = random.uniform(0.3, 0.9)
                    cell.update_terrain_type()
    
    def has_water_at(self, x: int, y: int) -> bool:
        cell = self.get_cell(x, y)
        return bool(cell and getattr(cell, 'water', False))
    
    def get_ascii_map(self, agent_pos=None) -> str:
        """Return an ASCII map of the world, showing agent, berry bushes, birds, wolves, and water."""
        # Map species to symbols
        species_symbols = {
            "berry_bush": "B",
            "bluebird": "b",
            "bluecrest_bird": "b",
            "bird": "b",
            "wolf": "W",
            "rabbit": "r",
            "worm": "w",
        }
        species_priority = {
            # Higher means shown over others in same cell
            "wolf": 3,
            "rabbit": 2,
            "bluebird": 2,
            "bluecrest_bird": 2,
            "bird": 2,
            "worm": 1,
            "berry_bush": 1,
        }
        
        # Map terrain types to symbols
        terrain_symbols = {
            "grass": ".",
            "dirt": ",",
            "mud": "~"
        }
        
        rows = []
        for y in range(self.height):
            row = ""
            for x in range(self.width):
                cell = self.get_cell(x, y)
                symbol = terrain_symbols.get(cell.terrain_type, ".")
                
                if cell.water:
                    symbol = "~"
                else:
                    # Choose highest-priority entity symbol in the cell
                    best_symbol = symbol
                    best_priority = 0
                    for entity in cell.entities:
                        if isinstance(entity, dict):
                            sid = entity.get("species") or entity.get("species_id")
                        else:
                            sid = getattr(entity, "species", None) or getattr(entity, "species_id", None)
                        if sid:
                            pr = species_priority.get(sid, 0)
                            sym = species_symbols.get(sid)
                            if sym and pr >= best_priority:
                                best_priority = pr
                                best_symbol = sym
                    # If objects present and no entity overrides, show '*'
                    symbol = best_symbol
                    if symbol == terrain_symbols.get(cell.terrain_type, ".") and cell.objects:
                        symbol = "*"
                    # Agent overrides all
                    if agent_pos and (x, y) == tuple(agent_pos):
                        symbol = "A"
                row += symbol
            rows.append(row)
        return "\n".join(rows)

    def set_biomass_at(self, x: int, y: int, biomass: float):
        cell = self.get_cell(x, y)
        if cell:
            cell.biomass = biomass

    def get_biomass_at(self, x: int, y: int) -> float:
        cell = self.get_cell(x, y)
        return cell.biomass if cell else 0.0

    # -------------------------
    # Core cell access
    # -------------------------
    def get_cell(self, x: int, y: int) -> Optional[Cell]:
        """Get a cell at coordinates."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.grid[x][y]
        return None

    def get_cells_in_radius(self, x: int, y: int, radius: int) -> List[Cell]:
        """Get all cells within a square radius of (x, y)."""
        cells = []
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                cx, cy = x + dx, y + dy
                if 0 <= cx < self.width and 0 <= cy < self.height:
                    cells.append(self.grid[cx][cy])
        return cells

    # -------------------------
    # Entity management
    # -------------------------
    def add_entity(self, entity: "Entity", x: int, y: int) -> bool:
        """Add an entity to a cell. Returns success status."""
        cell = self.get_cell(x, y)
        if cell:
            cell.entities.append(entity)
            return True
        return False

    def remove_entity(self, entity_id: str, x: int, y: int) -> bool:
        """Remove an entity from a cell. Returns success status."""
        cell = self.get_cell(x, y)
        if cell:
            for i, entity in enumerate(cell.entities):
                if getattr(entity, "id", None) == entity_id:
                    cell.entities.pop(i)
                    return True
        return False

    def get_entities_at(self, x: int, y: int) -> List["Entity"]:
        """Get all entities at a position."""
        cell = self.get_cell(x, y)
        return cell.entities if cell else []

    def get_objects_at(self, x: int, y: int) -> List[WorldObject]:
        cell = self.get_cell(x, y)
        return cell.objects if cell else []

    # -------------------------
    # World interactions
    # -------------------------
    def dig_at(self, x: int, y: int) -> int:
        """Dig at the specified tile. Returns number of creatures surfaced.

        Any modular Creature in 'underground' mobility_state at this tile
        will be forced to 'grounded'. Plants and legacy dict entities ignored.
        """
        cell = self.get_cell(x, y)
        if not cell:
            return 0
        surfaced = 0
        for entity in list(cell.entities):
            mobility_state = getattr(entity, "mobility_state", None)
            if mobility_state == "underground":
                try:
                    setattr(entity, "mobility_state", "grounded")
                    setattr(entity, "is_digging", False)
                    surfaced += 1
                except Exception:
                    continue
        return surfaced

    # -------------------------
    # World queries for AI
    # -------------------------
    def find_nearest_food(self, x: int, y: int, predator_species_id: str, search_radius: int = 5):
        """Find nearest edible entity for the predator."""
        for radius in range(1, search_radius + 1):
            for cell in self.get_cells_in_radius(x, y, radius):
                for entity in cell.entities:
                    if getattr(entity, "species_id", None) != predator_species_id:
                        return entity
        return None

    def find_nearest_water(self, x: int, y: int, search_radius: int = 5):
        """Find nearest water source."""
        for radius in range(1, search_radius + 1):
            for cell in self.get_cells_in_radius(x, y, radius):
                if cell.water:
                    return (cell.x, cell.y)
        return None

    # -------------------------
    # Simulation control
    # -------------------------
    def tick(self):
        """Advance the world by one tick."""
        self.tick_count += 1
        
        # Update weather
        self.weather.update(self.tick_count, random.Random())
        
        # Apply weather effects to all cells
        for x in range(self.width):
            for y in range(self.height):
                cell = self.grid[x][y]
                if not cell.water:
                    self.weather.apply_to_cell(cell, x, y)
        
        # Update resource decay
        self._update_resource_decay()
        
        # Let each entity update itself
        all_entities = []
        for row in self.grid:
            for cell in row:
                all_entities.extend(cell.entities)

        for entity in all_entities:
            entity.update(self)  # The entity decides what to do each tick

    # -------------------------
    # Object management
    # -------------------------
    def add_object(self, obj: WorldObject, x: int, y: int) -> bool:
        cell = self.get_cell(x, y)
        if not cell:
            return False
        cell.objects.append(obj)
        return True

    def remove_object(self, obj_id: str, x: int, y: int) -> bool:
        cell = self.get_cell(x, y)
        if not cell:
            return False
        for i, o in enumerate(cell.objects):
            if o.id == obj_id:
                cell.objects.pop(i)
                return True
        return False
    
    def _update_resource_decay(self):
        """Update resource decay based on environmental factors."""
        for x in range(self.width):
            for y in range(self.height):
                cell = self.grid[x][y]
                if cell.biomass > 0:
                    # Decay rate depends on temperature and humidity
                    decay_rate = 0.001  # Base decay rate
                    
                    # Higher temperature increases decay
                    if cell.temperature > 30.0:
                        decay_rate *= (1.0 + (cell.temperature - 30.0) * 0.1)
                    
                    # High humidity can slow decay for some resources
                    if cell.terrain_type == "mud":
                        decay_rate *= 0.8  # Mud preserves some resources
                    
                    # Apply decay
                    cell.biomass = max(0.0, cell.biomass - decay_rate)

    def serialize(self) -> Dict[str, Any]:
        """Return a minimal representation of the world state."""
        return {
            "width": self.width,
            "height": self.height,
            "tick_count": self.tick_count,
            "weather": {
                "rain_intensity": self.weather.rain_intensity,
                "temperature_base": self.weather.temperature_base,
                "humidity": self.weather.humidity
            },
            "entities": [
                {
                    "id": e.id,
                    "species_id": e.species_id,
                    "x": e.x,
                    "y": e.y
                }
                for row in self.grid for cell in row for e in cell.entities
            ]
        }

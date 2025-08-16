import math
import random
import uuid
from collections import deque
from typing import Any, Deque, Dict, List, Optional, Tuple

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None  # Will raise at runtime if YAML load is attempted without dependency


Position = Tuple[int, int]


class MemoryEvent:
    """Simple struct-like object for memory events."""

    __slots__ = ("event_type", "position", "tick", "metadata")

    def __init__(self, event_type: str, position: Optional[Position], tick: int, metadata: Optional[Dict[str, Any]] = None):
        self.event_type = event_type
        self.position = position
        self.tick = tick
        self.metadata = metadata or {}


class Creature:
    """
    Modular creature driven by YAML config.

    Required stats from YAML (under `stats`):
    - health_max
    - hunger_max
    - thirst_max
    - stamina_max
    - reproduction_rate
    - speed
    - sense_range
    - size
    - diet: one of {carnivore, herbivore, omnivore}

    Optional aggression config (under `aggression`):
    - base_mean (0..1)
    - base_std (0..1)

    Optional lifecycle config (under `lifecycle`):
    - maturity_age
    - old_age
    - max_age
    """

    def __init__(
        self,
        species_id: str,
        x: int,
        y: int,
        config: Dict[str, Any],
        *,
        rng: Optional[random.Random] = None,
        id: Optional[str] = None,
        inherited_aggression: Optional[float] = None,
    ) -> None:
        self.id: str = id or str(uuid.uuid4())
        self.species_id: str = species_id
        self.x: int = x
        self.y: int = y
        self._config: Dict[str, Any] = config
        self._rng: random.Random = rng or random.Random()

        stats = config.get("stats", {})
        self.health_max: float = float(stats.get("health_max", 100.0))
        self.hunger_max: float = float(stats.get("hunger_max", 100.0))
        self.thirst_max: float = float(stats.get("thirst_max", 100.0))
        self.stamina_max: float = float(stats.get("stamina_max", 100.0))
        self.reproduction_rate: float = float(stats.get("reproduction_rate", 0.005))
        self.speed: float = float(stats.get("speed", 1.0))
        self.sense_range: int = int(stats.get("sense_range", 5))
        self.size: float = float(stats.get("size", 1.0))
        self.diet: str = str(stats.get("diet", "omnivore"))

        # Current dynamic stats
        self.health: float = self.health_max
        self.hunger: float = self.hunger_max  # decreases over time
        self.thirst: float = self.thirst_max  # decreases over time
        self.stamina: float = self.stamina_max

        # Lifecycle
        lifecycle = config.get("lifecycle", {})
        self.age: int = 0
        self.maturity_age: int = int(lifecycle.get("maturity_age", 200))
        self.old_age: int = int(lifecycle.get("old_age", 1500))
        self.max_age: int = int(lifecycle.get("max_age", 2000))

        # Aggression (0..1). If provided by parents, prefer inherited value
        if inherited_aggression is None:
            aggr_cfg = config.get("aggression", {})
            base_mean = float(aggr_cfg.get("base_mean", 0.5))
            base_std = float(aggr_cfg.get("base_std", 0.2))
            self.aggression: float = min(1.0, max(0.0, self._rng.gauss(base_mean, base_std)))
        else:
            # Constrain and add small natural variation
            self.aggression = min(1.0, max(0.0, inherited_aggression + self._rng.uniform(-0.05, 0.05)))

        # Behavior/state
        self._state: str = "idle"
        self._target: Optional[Position] = None
        self._path: List[Position] = []
        self._last_computed_path_for: Optional[Position] = None

        # Memory: short-term events
        self.memory: Deque[MemoryEvent] = deque(maxlen=64)

        # Movement blocking for pathfinding
        self.blocks_movement: bool = True

        # Carrying and basic stats for object interaction (Step 5)
        self.num_free_hands: int = 2
        self.carry_skill: int = 1
        self.strength: float = max(0.1, self.size)
        self.carrying_object_id: Optional[str] = None
        self._carried_obj: Optional[Any] = None

        # Social/home system (Step 7)
        social_cfg = config.get("social", {})
        self.social_score: int = int(social_cfg.get("base_score", 0))
        self.pack_id: Optional[str] = None
        self.home_pos: Optional[Position] = None

        # Mobility/state system (Step 2)
        capabilities = config.get("capabilities", {})
        self.can_fly: bool = bool(capabilities.get("can_fly", False))
        self.can_burrow: bool = bool(capabilities.get("can_burrow", False))
        # One of: "grounded", "flying", "underground"
        self.mobility_state: str = "grounded"
        self.is_digging: bool = False
        # Simple initial posture for species with special capabilities
        if self.can_burrow and self._rng.random() < 0.4:
            self.mobility_state = "underground"
        elif self.can_fly and self._rng.random() < 0.2:
            self.mobility_state = "flying"

    # ---------------------
    # YAML Factory helpers
    # ---------------------
    @staticmethod
    def load_config_from_yaml(path: str) -> Dict[str, Any]:
        if yaml is None:
            raise RuntimeError("PyYAML is required to load creature configs. Install PyYAML.")
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    @classmethod
    def from_yaml(
        cls,
        yaml_path: str,
        x: int,
        y: int,
        *,
        rng: Optional[random.Random] = None,
        id: Optional[str] = None,
        inherited_aggression: Optional[float] = None,
    ) -> "Creature":
        config = cls.load_config_from_yaml(yaml_path)
        species_id = str(config.get("species_id") or config.get("species") or config.get("name") or "creature")
        return cls(
            species_id=species_id,
            x=x,
            y=y,
            config=config,
            rng=rng,
            id=id,
            inherited_aggression=inherited_aggression,
        )

    # ---------------------
    # Core simulation API
    # ---------------------
    def update(self, world: Any) -> None:
        """Called each world tick. Chooses an action and performs it."""
        # Natural drains
        self._apply_natural_drains()
        self.age += 1

        # Death conditions
        if self.health <= 0 or self.age >= self.max_age:
            self._die(world)
            return

        # Old age debuffs
        if self.age >= self.old_age:
            self.stamina = max(0.0, self.stamina - 0.2)
            if self._rng.random() < 0.002:
                self.health = max(0.0, self.health - 1.0)

        # Environmental effects (e.g., heavy wind knocks down flyers)
        self._apply_environmental_effects(world)

        # State decision (behavioral)
        self._decide_next_state(world)

        # Act
        if self._state == "fleeing":
            self._act_flee(world)
        elif self._state == "seeking_water":
            self._act_seek_water(world)
        elif self._state == "seeking_food":
            self._act_seek_food(world)
        elif self._state == "mating":
            self._act_mate(world)
        elif self._state == "resting":
            self._act_rest(world)
        else:
            self._act_wander(world)

        # Lightweight mobility transitions after acting
        self._maybe_toggle_mobility(world)
        # Social/home updates
        self._update_social_and_home(world)

    # ---------------------
    # Decisions
    # ---------------------
    def _decide_next_state(self, world: Any) -> None:
        # Immediate danger: flee if predator nearby and you are timid or low health
        threat = self._scan_for_threat(world)
        if threat is not None:
            predator, pos = threat
            # Probability to fight increases with aggression and health; otherwise flee
            fight_score = self.aggression * (self.health / max(1.0, self.health_max))
            if fight_score < 0.6:
                self._state = "fleeing"
                self._target = self._choose_flee_target(world, pos)
                self.memory.append(MemoryEvent("predator_seen", pos, world.tick_count))
                return

        # Critical needs
        if self.thirst < self.thirst_max * 0.35:
            self._state = "seeking_water"
            return
        if self.hunger < self.hunger_max * 0.45:
            self._state = "seeking_food"
            return

        # Reproduction desire when adult, rested and well-fed
        if (
            self.age >= self.maturity_age
            and self.stamina > self.stamina_max * 0.7
            and self.hunger > self.hunger_max * 0.6
            and self.thirst > self.thirst_max * 0.6
            and self._rng.random() < self.reproduction_rate
        ):
            self._state = "mating"
            return

        # Low stamina → rest
        if self.stamina < self.stamina_max * 0.25:
            self._state = "resting"
            return

        self._state = "idle"

    # ---------------------
    # Mobility / Interaction rules (Step 2)
    # ---------------------
    def _apply_environmental_effects(self, world: Any) -> None:
        """Apply passive environment-driven effects to mobility state."""
        try:
            env = getattr(world, "env_state", {})
            wind_strength = float(env.get("wind_strength", 0.0))
            is_heavy = bool(env.get("is_heavy_wind", False))
            if self.mobility_state == "flying" and (is_heavy or wind_strength > 0.75):
                # Knock down
                self.mobility_state = "grounded"
                # Small stamina hit due to buffeting
                self.stamina = max(0.0, self.stamina - 1.0)
        except Exception:
            pass

    def _maybe_toggle_mobility(self, world: Any) -> None:
        """Very simple mobility transitions governed by stamina and randomness."""
        # Burrowers occasionally go underground when resting or idle
        if self.can_burrow:
            if self.mobility_state == "grounded" and self._state in ("resting", "idle") and self._rng.random() < 0.05:
                self.mobility_state = "underground"
                self.is_digging = False
            elif self.mobility_state == "underground" and self._rng.random() < 0.04:
                self.mobility_state = "grounded"
                self.is_digging = False

        # Fliers occasionally take off when energetic; otherwise land
        if self.can_fly:
            if self.mobility_state == "grounded" and self.stamina > self.stamina_max * 0.5 and self._rng.random() < 0.06:
                self.mobility_state = "flying"
            elif self.mobility_state == "flying" and (self.stamina < self.stamina_max * 0.2 or self._rng.random() < 0.03):
                self.mobility_state = "grounded"

    def _can_interact_with(self, other: Any) -> bool:
        """Interaction gate: entities in flying/underground cannot be interacted with by others not sharing those states."""
        other_state = getattr(other, "mobility_state", "grounded")
        # Plants/legacy dicts have no mobility_state; treat as grounded
        if self.mobility_state in ("flying", "underground"):
            return self.mobility_state == other_state
        # Grounded can interact with grounded or plants
        return other_state in ("grounded", None)

    # ---------------------
    # Actions
    # ---------------------
    def _act_flee(self, world: Any) -> None:
        if not self._target:
            self._state = "idle"
            return
        self._move_towards(world, self._target)

    def _act_seek_water(self, world: Any) -> None:
        water_pos = world.find_nearest_water(self.x, self.y, search_radius=self.sense_range)
        if water_pos is None:
            self._act_wander(world)
            return

        # Allow drinking when adjacent to water
        wx, wy = water_pos
        if max(abs(self.x - wx), abs(self.y - wy)) <= 1:
            self.thirst = min(self.thirst_max, self.thirst + 20.0)
            self.stamina = min(self.stamina_max, self.stamina + 1.0)
            cell = world.get_cell(self.x, self.y)
            if cell and cell.terrain_type == "mud" and self._rng.random() < 0.05:
                cell.biomass = min(1e6, cell.biomass + 0.02)
            return

        # Target a shore tile (non-water adjacent to water)
        shore_target: Optional[Position] = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                sx, sy = wx + dx, wy + dy
                if 0 <= sx < world.width and 0 <= sy < world.height:
                    sc = world.get_cell(sx, sy)
                    if sc and not sc.water:
                        shore_target = (sx, sy)
                        break
            if shore_target:
                break

        self._move_towards(world, shore_target or water_pos)

    def _act_seek_food(self, world: Any) -> None:
        # Diet-based search
        target_entity = None
        target_pos: Optional[Position] = None

        if self.diet in ("carnivore", "omnivore"):
            target_entity = self._find_nearest_prey(world)
            if target_entity is not None:
                target_pos = (getattr(target_entity, "x", self.x), getattr(target_entity, "y", self.y))

        if target_pos is None and self.diet in ("herbivore", "omnivore"):
            # Look for biomass-rich cells
            best: Tuple[float, Optional[Position]] = (0.0, None)
            for dx in range(-self.sense_range, self.sense_range + 1):
                for dy in range(-self.sense_range, self.sense_range + 1):
                    cx, cy = self.x + dx, self.y + dy
                    cell = world.get_cell(cx, cy)
                    if cell and not cell.water and cell.biomass > 0.05:
                        score = cell.biomass / (1 + abs(dx) + abs(dy))
                        if score > best[0]:
                            best = (score, (cx, cy))
            target_pos = best[1]

        if target_entity is not None and (self.x, self.y) == (target_entity.x, target_entity.y):
            # Attack/eat
            self._attack_or_eat_entity(world, target_entity)
            return

        if target_pos is None:
            # Try edible objects in current cell
            if self._consume_edible_object(world):
                return
            self._act_wander(world)
            return

        if (self.x, self.y) == target_pos:
            # Eat available biomass or edible object
            if not self._consume_edible_object(world):
                self._consume_biomass(world)
            return

        self._move_towards(world, target_pos)

    def _act_mate(self, world: Any) -> None:
        # Find a mate of same species nearby
        mate = None
        for cell in world.get_cells_in_radius(self.x, self.y, radius=1):
            for entity in cell.entities:
                if getattr(entity, "species_id", None) == self.species_id and entity is not self:
                    # Basic readiness check
                    if (
                        getattr(entity, "age", 0) >= getattr(entity, "maturity_age", 0)
                        and getattr(entity, "stamina", 0.0) > getattr(entity, "stamina_max", 1.0) * 0.5
                        and getattr(entity, "hunger", 0.0) > getattr(entity, "hunger_max", 1.0) * 0.5
                        and getattr(entity, "thirst", 0.0) > getattr(entity, "thirst_max", 1.0) * 0.5
                    ):
                        mate = entity
                        break
            if mate:
                break

        if mate is None:
            # Move randomly to find mates later
            self._act_wander(world)
            return

        # Create offspring with mixed aggression
        child_aggr = (self.aggression + getattr(mate, "aggression", 0.5)) / 2.0

        # Place child in adjacent free/passable cell
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1), (0, 0)]:
            nx, ny = self.x + dx, self.y + dy
            if 0 <= nx < world.width and 0 <= ny < world.height:
                cell = world.get_cell(nx, ny)
                if cell and not cell.water:
                    try:
                        child = Creature(
                            species_id=self.species_id,
                            x=nx,
                            y=ny,
                            config=self._config,
                            rng=self._rng,
                            inherited_aggression=child_aggr,
                        )
                        if world.add_entity(child, nx, ny):
                            # Parents spend stamina and hunger
                            self.stamina = max(0.0, self.stamina - 10.0)
                            self.hunger = max(0.0, self.hunger - 10.0)
                            setattr(mate, "stamina", max(0.0, getattr(mate, "stamina") - 10.0))
                            setattr(mate, "hunger", max(0.0, getattr(mate, "hunger") - 10.0))
                            return
                    except Exception:
                        continue

        # If no space to place child, do nothing this tick
        return

    def _act_rest(self, world: Any) -> None:
        # Recover faster when not in mud
        cell = world.get_cell(self.x, self.y)
        rest_factor = 1.0 if (cell and cell.terrain_type != "mud") else 0.6
        self.stamina = min(self.stamina_max, self.stamina + 2.5 * rest_factor)
        self.hunger = max(0.0, self.hunger - 0.5)
        self.thirst = max(0.0, self.thirst - 0.7)

    def _act_wander(self, world: Any) -> None:
        # If carrying food and have a home, head home to drop it
        if self._carried_obj is not None and self.home_pos is not None:
            if (self.x, self.y) == self.home_pos:
                # Drop at home
                try:
                    world.add_object(self._carried_obj, self.x, self.y)
                except Exception:
                    pass
                self._carried_obj = None
                self.carrying_object_id = None
                # Small social benefit
                self.social_score = min(100, self.social_score + 1)
                return
            self._move_towards(world, self.home_pos)
            return

        # Opportunistically pick up edible object to bring home (wolves/birds)
        self._try_pickup_food_to_home(world)

        # Random small move to explore
        if self._rng.random() < 0.95:
            dx = self._rng.choice([-1, 0, 1])
            dy = self._rng.choice([-1, 0, 1])
            tx, ty = self.x + dx, self.y + dy
            if 0 <= tx < world.width and 0 <= ty < world.height:
                self._move_direct_if_passable(world, (tx, ty))

    # ---------------------
    # Helpers
    # ---------------------
    def _apply_natural_drains(self) -> None:
        # Baseline drains
        self.hunger = max(0.0, self.hunger - 0.8)
        self.thirst = max(0.0, self.thirst - 1.2)
        # Starvation or dehydration damage
        if self.hunger <= 0:
            self.health = max(0.0, self.health - 0.8)
        if self.thirst <= 0:
            self.health = max(0.0, self.health - 2.0)

    def _scan_for_threat(self, world: Any) -> Optional[Tuple[Any, Position]]:
        # Simplistic: larger creatures of different species in sense range are threats
        best: Optional[Tuple[Any, Position, float]] = None
        for dx in range(-self.sense_range, self.sense_range + 1):
            for dy in range(-self.sense_range, self.sense_range + 1):
                cx, cy = self.x + dx, self.y + dy
                cell = world.get_cell(cx, cy)
                if not cell:
                    continue
                for entity in cell.entities:
                    if entity is self:
                        continue
                    if getattr(entity, "species_id", None) != self.species_id:
                        entity_size = float(getattr(entity, "size", 1.0))
                        if entity_size > self.size * 1.1:
                            distance = abs(dx) + abs(dy)
                            score = entity_size / max(1, distance)
                            if best is None or score > best[2]:
                                best = (entity, (cx, cy), score)
        if best is None:
            return None
        return best[0], best[1]

    def _choose_flee_target(self, world: Any, threat_pos: Position) -> Position:
        tx, ty = threat_pos
        dx = self.x - tx
        dy = self.y - ty
        mag = math.hypot(dx, dy) or 1.0
        dirx = int(round(dx / mag))
        diry = int(round(dy / mag))
        candidate = (self.x + dirx * 2, self.y + diry * 2)
        cx = min(max(candidate[0], 0), world.width - 1)
        cy = min(max(candidate[1], 0), world.height - 1)
        return (cx, cy)

    def _consume_biomass(self, world: Any) -> None:
        cell = world.get_cell(self.x, self.y)
        if not cell:
            return
        if cell.biomass <= 0:
            return
        eat_amount = min(cell.biomass, 5.0)
        cell.biomass -= eat_amount
        self.hunger = min(self.hunger_max, self.hunger + eat_amount * 3.0)
        # Crumbs fall
        cell.biomass = min(1e6, cell.biomass + eat_amount * 0.05)

    def _consume_edible_object(self, world: Any) -> bool:
        """Consume part of an edible object on the current tile."""
        try:
            objects = world.get_objects_at(self.x, self.y)
        except Exception:
            return False
        for obj in objects:
            if float(getattr(obj, "edible_biomass", 0.0)) > 0.0:
                eat = min(2.0, float(getattr(obj, "edible_biomass", 0.0)))
                # Update object biomass
                setattr(obj, "edible_biomass", max(0.0, float(getattr(obj, "edible_biomass", 0.0)) - eat))
                # Nourish creature
                self.hunger = min(self.hunger_max, self.hunger + eat * 3.0)
                # Remove when depleted
                if float(getattr(obj, "edible_biomass", 0.0)) <= 0.0:
                    try:
                        world.remove_object(getattr(obj, "id", ""), self.x, self.y)
                    except Exception:
                        pass
                return True
        return False

    def _attack_or_eat_entity(self, world: Any, target: Any) -> None:
        # Attempt attack if carnivore or omnivore
        if self.diet not in ("carnivore", "omnivore"):
            return
        # Interaction gating by mobility state
        if not self._can_interact_with(target):
            return
        # Attack if target smaller or aggression high
        target_size = float(getattr(target, "size", 1.0))
        size_ratio = self.size / max(0.1, target_size)
        willingness = self.aggression * size_ratio
        if willingness < 0.6:
            return
        # Damage
        damage = 8.0 * size_ratio
        target_health = float(getattr(target, "health", 1.0))
        new_health = max(0.0, target_health - damage)
        setattr(target, "health", new_health)
        self.stamina = max(0.0, self.stamina - 4.0)
        if new_health <= 0.0:
            # Target dies; remove and create biomass
            world.remove_entity(getattr(target, "id", ""), getattr(target, "x", self.x), getattr(target, "y", self.y))
            cell = world.get_cell(self.x, self.y)
            if cell:
                cell.biomass = min(1e6, cell.biomass + target_size * 20.0)
            # Eat some immediately
            self.hunger = min(self.hunger_max, self.hunger + target_size * 15.0)

    def _find_nearest_prey(self, world: Any) -> Optional[Any]:
        """Find a nearby entity that can be interacted with and potentially eaten."""
        for radius in range(1, self.sense_range + 1):
            for cell in world.get_cells_in_radius(self.x, self.y, radius=radius):
                for entity in cell.entities:
                    if entity is self:
                        continue
                    # Skip plants/biomass entities with no species_id if we are strictly carnivore
                    if getattr(entity, "species_id", None) is None and self.diet == "carnivore":
                        continue
                    if self._can_interact_with(entity):
                        return entity
        return None

    # ---------------------
    # Objects and social/home helpers
    # ---------------------
    def _try_pickup_food_to_home(self, world: Any) -> None:
        """Pick up edible object if we have a home to bring it to and carrying capacity allows."""
        if self.home_pos is None or self._carried_obj is not None:
            return
        # Only species likely to cache food for now
        if self.species_id not in ("wolf", "bird"):
            return
        # Be somewhat satiated before caching
        if self.hunger < self.hunger_max * 0.5:
            return
        try:
            objects = world.get_objects_at(self.x, self.y)
        except Exception:
            return
        for obj in list(objects):
            edible = float(getattr(obj, "edible_biomass", 0.0))
            if edible <= 0.0:
                continue
            weight = float(getattr(obj, "weight", 0.0))
            carry_req = int(getattr(obj, "carry_requirement", 0))
            if carry_req <= self.carry_skill and weight <= max(0.1, self.size):
                # Pick up
                try:
                    world.remove_object(getattr(obj, "id", ""), self.x, self.y)
                except Exception:
                    pass
                self._carried_obj = obj
                self.carrying_object_id = getattr(obj, "id", None)
                return

    def _update_social_and_home(self, world: Any) -> None:
        """Very simple pack and home building logic for wolves and birds."""
        try:
            nearby_cells = world.get_cells_in_radius(self.x, self.y, radius=1)
        except Exception:
            return
        same_species: List[Any] = []
        for cell in nearby_cells:
            for ent in cell.entities:
                if getattr(ent, "species_id", None) == self.species_id:
                    same_species.append(ent)

        # Pack formation for wolves
        if self.species_id == "wolf":
            if self.social_score < 10:
                # Gradually improve via proximity
                if same_species:
                    self.social_score = min(10, self.social_score + 1)
            if self.social_score >= 10 and same_species:
                # Choose a leader by min uuid
                ids = [getattr(ent, "id", "") for ent in same_species]
                ids.append(self.id)
                leader = min(ids)
                # Count members nearby; enforce soft cap 10
                members = [ent for ent in same_species if getattr(ent, "pack_id", None) in (None, leader)]
                if len(members) < 10:
                    self.pack_id = leader

            # Den building: needs at least 2 wolves nearby and no den object on tile
            if self.pack_id and self.home_pos is None:
                if len([ent for ent in same_species if getattr(ent, "pack_id", None) == self.pack_id]) >= 2:
                    cell = world.get_cell(self.x, self.y)
                    if cell and not any(getattr(o, "name", "") == "den" for o in getattr(cell, "objects", [])):
                        try:
                            from .objects import WorldObject
                            world.add_object(WorldObject.create("den", weight=50, movable=False), self.x, self.y)
                        except Exception:
                            pass
                        self.home_pos = (self.x, self.y)

        # Nest building for birds
        if self.species_id == "bird":
            if self.home_pos is None and len(same_species) >= 1:
                cell = world.get_cell(self.x, self.y)
                if cell and not any(getattr(o, "name", "") == "nest" for o in getattr(cell, "objects", [])):
                    try:
                        from .objects import WorldObject
                        world.add_object(WorldObject.create("nest", weight=10, movable=False), self.x, self.y)
                    except Exception:
                        pass
                    self.home_pos = (self.x, self.y)

    def _move_direct_if_passable(self, world: Any, pos: Position) -> None:
        nx, ny = pos
        cell = world.get_cell(nx, ny)
        if not cell or cell.water:
            return
        # Check simple collision: allow multiple entities but prevent moving into larger blocker
        for entity in cell.entities:
            if getattr(entity, "blocks_movement", False) and float(getattr(entity, "size", 1.0)) > self.size:
                return
        # Perform move in world grid lists
        old_cell = world.get_cell(self.x, self.y)
        if old_cell:
            try:
                old_cell.entities.remove(self)
            except ValueError:
                pass
        cell.entities.append(self)
        self.x, self.y = nx, ny
        self.stamina = max(0.0, self.stamina - 0.5)

    def _move_towards(self, world: Any, target: Position) -> None:
        # Recompute path if target changed or path empty
        if self._last_computed_path_for != target or not self._path:
            try:
                from .pathfinding import PathfindingSystem

                pathfinder = PathfindingSystem(world)
                path = pathfinder.find_path((self.x, self.y), target, entity_size=self.size, max_distance=50)
                self._path = path or []
                self._last_computed_path_for = target
            except Exception:
                # Fallback: direct step
                self._path = []

        if not self._path:
            # Try simple step towards target
            step = self._simple_step_towards(world, target)
            if step:
                self._move_direct_if_passable(world, step)
            return

        # Move along path according to speed (cells per tick)
        steps_to_take = max(1, int(self.speed))
        for _ in range(steps_to_take):
            if len(self._path) <= 1:
                break
            # First element is current position; pop it
            if self._path and self._path[0] == (self.x, self.y):
                self._path.pop(0)
            if not self._path:
                break
            next_pos = self._path[0]
            self._move_direct_if_passable(world, next_pos)
            # If we failed to move (blocked), break to recompute next tick
            if (self.x, self.y) != next_pos:
                break

    def _simple_step_towards(self, world: Any, target: Position) -> Optional[Position]:
        dx = max(-1, min(1, target[0] - self.x))
        dy = max(-1, min(1, target[1] - self.y))
        nx, ny = self.x + dx, self.y + dy
        if 0 <= nx < world.width and 0 <= ny < world.height:
            cell = world.get_cell(nx, ny)
            if cell and not cell.water:
                return (nx, ny)
        return None

    def _die(self, world: Any) -> None:
        # Add some biomass to the cell
        cell = world.get_cell(self.x, self.y)
        if cell:
            cell.biomass = min(1e6, cell.biomass + self.size * 10.0)
        world.remove_entity(self.id, self.x, self.y)


__all__ = ["Creature", "MemoryEvent"]

"""
Entities module managing species definitions and entity instances.
"""

import random
import os
from typing import Dict, List, Any, Tuple, Optional
from .creature import Creature
from .world import World
from modules.species_loader import load_species_modules, SPECIES_REGISTRY

class EntityManager:
    """Manages species definitions and entity instances."""
    
    def __init__(self, world: World, config: Dict[str, Any] = None):
        self.world = world
        self.config = config or {}
        self.species_registry: Dict[str, Dict] = {}
        self.entities: List[Dict] = []
        self.entity_counter = 0
        
        # Load species definitions
        self._load_species_definitions()
        
        # Initialize some entities
        self._initialize_entities()
    
    def _load_species_definitions(self):
        """Load all species definitions using the species_loader module."""
        species_path = self.config.get("species_path", "modules/species")
        load_species_modules(species_path)
        self.species_registry = dict(SPECIES_REGISTRY)
    
    def _initialize_entities(self):
        """Initialize plants and animals in the world, proportional to world size."""
        area = self.world.width * self.world.height
        # Plants (e.g., berry bushes)
        berry_bush_def = self.species_registry.get("berry_bush")
        if berry_bush_def:
            bush_weight = berry_bush_def.get("population_weight", 1.0)
            num_bushes = max(1, int(area * bush_weight // 50))
            for _ in range(num_bushes):
                attempts = 0
                while attempts < 10:
                    x = random.randint(0, self.world.width - 1)
                    y = random.randint(0, self.world.height - 1)
                    cell = self.world.get_cell(x, y)
                    if cell and not cell.water and cell.soil_moisture > 0.3:
                        entity = self._create_entity("berry_bush", x, y)
                        self.entities.append(entity)
                        self.world.add_entity(entity, x, y)
                        initial_biomass = berry_bush_def.get("initial_biomass", 2.0)
                        self.world.set_biomass_at(x, y, initial_biomass)
                        break
                    attempts += 1

        # Animals (all species with type 'animal') as simple dicts for plants and legacy animals
        for species_id, species_def in self.species_registry.items():
            if species_def.get("type") == "animal":
                # Use modular Creature system if we have a matching YAML in configs/creatures
                creature_yaml_path = None
                for base in ("configs/creatures", "config/creatures", "./configs/creatures"):
                    candidate = f"{base}/{species_id}.yaml"
                    try:
                        with open(candidate, "r", encoding="utf-8"):
                            creature_yaml_path = candidate
                            break
                    except Exception:
                        continue

                animal_weight = species_def.get("population_weight", 1.0)
                num_animals = max(1, int(area * animal_weight // 100))

                for _ in range(num_animals):
                    attempts = 0
                    while attempts < 12:
                        x = random.randint(0, self.world.width - 1)
                        y = random.randint(0, self.world.height - 1)
                        cell = self.world.get_cell(x, y)
                        occupied = any(getattr(e, "species_id", getattr(e, "species", None)) == species_id for e in self.world.get_entities_at(x, y))
                        if cell and not cell.water and not occupied:
                            if creature_yaml_path:
                                try:
                                    creature = Creature.from_yaml(creature_yaml_path, x, y)
                                    # Ensure species id matches registry key
                                    creature.species_id = species_id
                                    if self.world.add_entity(creature, x, y):
                                        # Track in entities list for compatibility
                                        self.entities.append({
                                            "id": creature.id,
                                            "species": species_id,
                                            "position": (x, y),
                                            "_creature_obj": creature,
                                        })
                                        break
                                except Exception:
                                    pass
                            # Fallback to legacy dict entity
                            entity = self._create_entity(species_id, x, y)
                            self.entities.append(entity)
                            self.world.add_entity(entity, x, y)
                            break
                        attempts += 1
    
    def _create_entity(self, species_id: str, x: int, y: int) -> Dict:
        """Create a new entity instance."""
        self.entity_counter += 1
        species_def = self.species_registry[species_id]
        
        entity = {
            "id": f"{species_id}_{self.entity_counter:04d}",
            "species": species_id,
            "position": (x, y),
            "age": 0,
            "biomass": species_def.get("initial_biomass", 1.0),
            "health": 1.0
        }
        
        return entity
    
    def on_tick(self, world: World, rng: random.Random, tick: int) -> None:
        """Process entity updates for this tick."""
        # Update plant growth
        self._update_plant_growth(rng)
        
        # Update plant seeding
        self._update_plant_seeding(rng)
        
        # Update entity ages and update modular creatures
        self._update_entity_ages()
        self._update_creatures(world)
        
        # Remove dead entities
        self._remove_dead_entities()
    
    def _update_plant_growth(self, rng: random.Random):
        """Update plant growth based on environmental conditions."""
        for entity in self.entities:
            if entity["species"] == "berry_bush":
                species_def = self.species_registry[entity["species"]]
                x, y = entity["position"]
                cell = self.world.get_cell(x, y)
                
                if cell:
                    # Growth depends on moisture and fertility
                    growth_factor = (cell.soil_moisture * 0.5) + (cell.fertility * 0.5)
                    growth_rate = species_def.get("grow_rate", 0.02) * growth_factor
                    
                    # Add some randomness
                    growth_rate *= rng.uniform(0.8, 1.2)
                    
                    # Update biomass
                    new_biomass = min(
                        species_def.get("max_biomass", 12.0),
                        entity["biomass"] + growth_rate
                    )
                    
                    entity["biomass"] = new_biomass
                    
                    # Update cell biomass
                    self.world.set_biomass_at(x, y, new_biomass)
    
    def _update_plant_seeding(self, rng: random.Random):
        """Update plant seeding (spread to nearby cells)."""
        for entity in self.entities:
            if entity["species"] == "berry_bush":
                species_def = self.species_registry[entity["species"]]
                seed_spread = species_def.get("seed_spread", 0.01)
                
                if rng.random() < seed_spread and entity["biomass"] > 5.0:
                    x, y = entity["position"]
                    
                    # Try to spread to a nearby cell
                    for dx in range(-2, 3):
                        for dy in range(-2, 3):
                            if dx == 0 and dy == 0:
                                continue
                            
                            new_x, new_y = x + dx, y + dy
                            if (0 <= new_x < self.world.width and 
                                0 <= new_y < self.world.height):
                                
                                target_cell = self.world.get_cell(new_x, new_y)
                                if (target_cell and not target_cell.water and 
                                    target_cell.soil_moisture > 0.3 and
                                    target_cell.biomass == 0):
                                    
                                    # Create new plant
                                    new_entity = self._create_entity("berry_bush", new_x, new_y)
                                    self.entities.append(new_entity)
                                    self.world.add_entity(new_entity, new_x, new_y)
                                    
                                    # Add some biomass
                                    initial_biomass = species_def.get("initial_biomass", 2.0) * 0.5
                                    self.world.set_biomass_at(new_x, new_y, initial_biomass)
                                    break
    
    def _update_entity_ages(self):
        """Update entity ages."""
        for entity in self.entities:
            if isinstance(entity, dict) and "age" in entity:
                entity["age"] += 1
    
    def _remove_dead_entities(self):
        """Remove entities that have died."""
        dead_entities = []
        
        for entity in self.entities:
            if entity["species"] == "berry_bush":
                # Plants die if they have no biomass
                if entity["biomass"] <= 0:
                    dead_entities.append(entity)
                    # Remove biomass from cell
                    x, y = entity["position"]
                    self.world.set_biomass_at(x, y, 0.0)
        
        # Remove dead entities
        for dead_entity in dead_entities:
            self.entities.remove(dead_entity)

    def _update_creatures(self, world: World) -> None:
        """Advance behavior of modular Creature instances and sync minimal dict state for legacy code."""
        # Snapshot list to avoid modification during iteration
        creature_records = [e for e in self.entities if isinstance(e, dict) and e.get("_creature_obj")]
        for rec in creature_records:
            creature: Creature = rec["_creature_obj"]
            # Let creature act
            creature.update(world)
            # Sync minimal view for others
            rec["position"] = (creature.x, creature.y)
            # Remove record if creature died (world.remove_entity already handled world grid)
            cell_entities = world.get_entities_at(creature.x, creature.y)
            # If creature no longer in any cell, drop record
            still_in_world = any(getattr(e, "id", None) == creature.id for e in cell_entities)
            if not still_in_world and creature.health <= 0:
                try:
                    self.entities.remove(rec)
                except ValueError:
                    pass
    
    def get_entities_at(self, x: int, y: int) -> List[Dict]:
        """Get all entities at a specific position."""
        return [entity for entity in self.entities if entity["position"] == (x, y)]
    
    def get_entities_in_radius(self, x: int, y: int, radius: int) -> List[Dict]:
        """Get all entities within a radius of a position."""
        entities_in_radius = []
        
        for entity in self.entities:
            ex, ey = entity["position"]
            distance = max(abs(ex - x), abs(ey - y))  # Chebyshev distance
            
            if distance <= radius:
                entities_in_radius.append(entity)
        
        return entities_in_radius
    
    def consume_biomass_at(self, x: int, y: int, amount: float) -> float:
        """Consume biomass at a position. Returns actual amount consumed."""
        cell = self.world.get_cell(x, y)
        if not cell:
            return 0.0
        
        available_biomass = cell.biomass
        consumed = min(amount, available_biomass)
        
        # Update cell biomass
        self.world.set_biomass_at(x, y, available_biomass - consumed)
        
        # Update entity biomass if there's an entity there
        entities_here = self.get_entities_at(x, y)
        for entity in entities_here:
            if entity["species"] == "berry_bush":
                entity["biomass"] = max(0.0, entity["biomass"] - consumed)
                break
        
        return consumed
    
    def serialize(self) -> Dict[str, Any]:
        """Return minimal state for persistence."""
        return {
            "entity_count": len(self.entities),
            "species_count": len(self.species_registry),
            "entities": [entity.copy() for entity in self.entities]
        }

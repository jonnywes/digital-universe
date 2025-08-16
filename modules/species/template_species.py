"""
Template species module demonstrating the required module API.
Now supports:
- Visual + sound descriptions for creatures
- Action descriptions that change per tick
- Extensible attributes for both plants and animals
"""

import random
from typing import Dict, Any, List

# Global registry for species definitions
SPECIES_REGISTRY: Dict[str, Dict[str, Any]] = {}

def load(config: dict) -> None:
    """Register species into the simulation registry."""
    global SPECIES_REGISTRY
    
    # Example: Berry Bush (plant)
    berry_bush = {
        "id": "berry_bush",
        "type": "plant",
        "category": "flora",
        "grow_rate": 0.02,
        "max_biomass": 12.0,
        "preferred_moisture": [0.3, 0.8],
        "seed_spread": 0.01,
        "initial_biomass": 2.0,
        
        # Description fields
        "appearance": "A low, leafy bush with clusters of red berries",
        "sounds": [],  # plants are silent
        "possible_actions": [
            "sways gently in the breeze",
            "is heavy with ripe berries",
            "is spreading its seeds"
        ]
    }
    
    # Example: Bluecrest Bird (animal)
    bluecrest_bird = {
        "id": "bluecrest_bird",
        "type": "animal",
        "category": "fauna",
        "move_speed": 3,
        "diet": ["berry_bush"],
        "hunger_threshold": 5.0,
        
        # Description fields
        "appearance": "A small bird with blue feathers and a bright yellow crest",
        "sounds": ["chirps cheerfully", "sings a short melody", "lets out a sharp warning call"],
        "possible_actions": [
            "is carrying a twig in its beak",
            "is pecking at the ground",
            "is perched on a branch, looking around"
        ]
    }
    
    SPECIES_REGISTRY["berry_bush"] = berry_bush
    SPECIES_REGISTRY["bluecrest_bird"] = bluecrest_bird
    
    print(f"Loaded species: {list(SPECIES_REGISTRY.keys())}")

def on_tick(world, rng: random.Random, tick: int) -> None:
    """
    Update species states each tick (growth, movement, reproduction, etc.).
    Also generates a current descriptive state for each visible entity.
    """
    for entity in world.entities:
        species = SPECIES_REGISTRY.get(entity.species_id)
        if not species:
            continue
        
        # Update plants
        if species["type"] == "plant":
            entity.biomass = min(
                species["max_biomass"],
                entity.biomass + species["grow_rate"]
            )
        
        # Update animals (basic hunger + movement placeholder)
        if species["type"] == "animal":
            entity.hunger += 0.1
            if entity.hunger > species["hunger_threshold"]:
                entity.action_state = rng.choice(species["possible_actions"])
        
        # Always update description for logging
        entity.current_description = describe_entity(entity, rng)



def describe_entity(entity, rng: random.Random) -> str:
    """Generate a full descriptive string for an entity."""
    species = SPECIES_REGISTRY.get(entity.species_id)
    if not species:
        return "Unknown entity"
    
    appearance = species["appearance"]
    action = rng.choice(species["possible_actions"])
    sound = rng.choice(species["sounds"]) if species["sounds"] else ""
    
    desc = f"{appearance} {action}."
    if sound:
        desc += f" It {sound}."
    return desc

def serialize() -> dict:
    """Return minimal state for persistence."""
    return {
        "species_count": len(SPECIES_REGISTRY),
        "species_ids": list(SPECIES_REGISTRY.keys())
    }

def get_species_def(species_id: str) -> Dict[str, Any]:
    """Get a species definition by ID."""
    return SPECIES_REGISTRY.get(species_id, {})

def list_species() -> List[str]:
    """List all available species IDs."""
    return list(SPECIES_REGISTRY.keys())

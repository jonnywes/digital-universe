# modules/species/wolf.py
#OUTDATED> NEEDS TO BE REMOVED FROM CODEBASE AND REPLACED WITH YAML FILE
SPECIES_REGISTRY = {}

def load(config):
    wolf = {
        "population_weight": 0.2,
        "id": "wolf",
        "type": "animal",
        "category": "fauna",
        "move_speed": 4,
        "diet": ["bluebird", "rabbit"],
        "hunger_threshold": 6.0,
        "appearance": "A lean grey wolf with piercing yellow eyes",
        "sounds": ["howls at the moon", "growls softly"],
        "possible_actions": [
            "is stalking prey",
            "is sniffing the ground",
            "is resting under a tree"
        ]
    }
    SPECIES_REGISTRY["wolf"] = wolf

def on_tick(world, rng, tick):
    # Example custom wolf behavior (optional)
    pass



Digital Universe Simulation

## Project Overview
This project simulates a digital ecosystem with autonomous agents, creatures, and environmental interactions. The simulation is highly modular, allowing for easy extension and modification of species, world rules, and agent behaviors.

## Folder Structure & Purpose

- `config/`
  - `default.yaml`: Main simulation configuration (global settings, grid size, seed, etc).

- `modules/`
  - `species_loader.py`: Loads and manages species definitions from YAML files.
  - `species/`: Contains all species and plant YAMLs and code templates. **This is the single source of truth for all species/creature definitions.**
    - `*.yaml`: Species/creature/plant parameters (e.g., hunger rate, vision, etc).
    - `template_species.py`: Python template for new species logic.
    - `*.py`: Custom logic for specific species (if needed).

- `sim/`
  - Core simulation engine and logic.
  - `agent.py`, `body.py`, `creature.py`, etc.: Classes for agents, creatures, world, and simulation mechanics.
  - `orchestrator.py`: Main simulation loop and tick management.
  - `logger.py`: Logging utilities.

- `data/`
  - `journals/`: Agent journals (per-agent logs).
  - `logs/`: Simulation event logs and main log file.
  - `snapshots/`: World state snapshots at intervals.

- `entity.py`: Entity update logic (hunger, thirst, actions, etc).
- `run.py`: Main entry point for running the simulation.
- `run_debug.py`: Debug mode with ASCII visualization and step-by-step output.
- `requirements.txt`: Python dependencies.

## How to Add a New Creature/Species
1. Add a new YAML file in `modules/species/` (copy `template_species.py` if custom logic is needed).
2. Define all parameters (hunger_rate, vision_range, etc).
3. Register the species in the loader if required.

## How to Run
1. Install dependencies: `pip install -r requirements.txt`
2. Run the simulation: `python run.py`
3. For debug mode: `python run_debug.py`

## Notes for Developers
- **All species/creature YAMLs should be in `modules/species/` only.**
- Remove or ignore all `__pycache__/` folders (auto-generated).
- Use docstrings and comments in all code for clarity.
- See each folder for more detailed comments.

## Cleanup Plan
- [x] Consolidate all creature YAMLs into `modules/species/`.
- [x] Remove `configs/creatures/` and all `__pycache__/` folders.
- [x] Add comments and docstrings throughout the codebase.

---
For more details, see comments in each file and folder.
- The rule system is pluggable and configurable
- Output formats are customizable and extensible

## Key Features

- **Deterministic Simulation**: 
  - Seedable random number generation
  - Reproducible runs for testing and analysis
  - Controlled chaos for emergent behavior study

- **Intelligent Agent Design**:
  - Utility-based decision making system
  - Local perception with configurable radius
  - Memory system for past experiences
  - Narrative generation through journaling

- **Environmental Systems**:
  - Grid-based world representation
  - Resource growth and distribution
  - Species interactions and competition
  - Dynamic environmental conditions

## Implementation Details

### Agent Architecture

The agent operates on a sophisticated decision-making loop:

1. **Perception Phase**
   - Scans environment within perception radius
   - Identifies resources (food, water)
   - Tracks distances to resources
   - Updates internal state awareness

2. **Decision Phase**
   - Calculates utility values for each possible action
   - Considers current needs (hunger, thirst, fatigue)
   - Weighs resource availability
   - Includes randomness to prevent behavioral loops

3. **Action Phase**
   - Executes chosen action (forage, drink, explore, rest)
   - Updates world state
   - Modifies internal needs
   - Records outcome

4. **Memory & Journaling**
   - Maintains rolling history of experiences
   - Generates narrative descriptions
   - Tracks performance metrics
   - Enables behavior analysis

### Action System

The agent can perform these basic actions:

- **Forage**: Search for and consume food
  - Moves toward nearest food source
  - Consumes biomass when at food location
  - Reduces hunger based on amount consumed

- **Drink**: Find and consume water
  - Moves toward nearest water source
  - Drinks when at water location
  - Reduces thirst significantly

- **Explore**: Discover new areas
  - Moves randomly to adjacent cells
  - Covers new territory
  - Increases fatigue slightly

- **Rest**: Recover energy
  - Stays in place
  - Reduces fatigue level
  - Prepares for future activities

## Quick Start

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the default scenario:
   ```bash
   python run.py --config config/default.yaml
   ```

3. For debugging (10 ticks with ASCII map):
   ```bash
   python run_debug.py
   ```

## Project Structure

```
digital-universe/
├── config/           # Configuration files
│   └── default.yaml  # Main simulation parameters
├── modules/          # Species and rule definitions
│   └── species/     # Species configuration and behavior
├── sim/             # Core simulation modules
│   ├── agent.py     # AI agent implementation
│   ├── world.py     # World state and mechanics
│   ├── entities.py  # Entity management
│   └── logger.py    # Logging and journaling
├── data/            # Output data
│   ├── journals/    # Agent narratives
│   ├── logs/        # Event logs
│   └── snapshots/   # World state snapshots
├── run.py           # Main entry point
└── run_debug.py     # Debug visualization
```

## System Components

### Output System

The simulation generates three types of output:

1. **Agent Journals** (`data/journals/agent_01.txt`)
   - Human-readable narrative of agent experiences
   - Includes decision reasoning and outcomes
   - Chronicles significant events and discoveries
   - Useful for behavior analysis

2. **Event Logs** (`data/logs/events.jsonl`)
   - Structured record of all simulation events
   - JSON lines format for easy processing
   - Includes timestamps and event details
   - Enables detailed analysis and replay

3. **World Snapshots** (`data/snapshots/`)
   - Periodic captures of complete world state
   - Resource distribution maps
   - Entity positions and states
   - Enables simulation replay and visualization

### Configuration System

The simulation is highly configurable through `config/default.yaml`:

```yaml
world:
  width: 20          # World grid width
  height: 20         # World grid height
  seed: 42          # RNG seed for reproducibility

agent:
  start_pos: [10, 10]  # Starting position
  perception_radius: 5  # How far agent can see
  
  # Action weights for decision making
  weights:
    forage: 1.0
    drink: 1.2
    explore: 0.5
    rest: 0.2

resources:
  food_regrowth_rate: 0.01
  water_distribution: 0.2

logging:
  snapshot_interval: 50
  journal_enabled: true
```

### Adding New Species

1. Create a YAML definition (`modules/species/new_species.yaml`):
```yaml
id: "new_species"
type: "animal"  # or "plant"
traits:
  mobility: 1
  perception: 3
  consumption: 0.5
behavior:
  patterns: ["graze", "flee"]
  triggers:
    hunger_threshold: 0.7
```

2. Implement behavior (optional) in Python:
```python
# modules/species/new_species.py
class NewSpecies(BaseSpecies):
    def on_tick(self, world, rng):
        # Custom behavior logic
        pass
```

3. Register in configuration:
```yaml
species:
  enabled:
    - "new_species"
```

## Technical Details

### Determinism

The simulation maintains perfect reproducibility:
- Single seeded RNG source
- Deterministic update order
- Controlled random elements
- Snapshot-based verification

To reproduce a specific run:
1. Use the same configuration file
2. Set the same RNG seed
3. Run the simulation
4. Compare outputs

### Performance

Base Configuration:
- 20x20 grid: ~10,000 ticks/second
- 50x50 grid: ~2,000 ticks/second
- 100x100 grid: ~500 ticks/second

Optimization options:
- Reduce perception radius
- Increase snapshot interval
- Disable detailed logging
- Batch update certain systems

## Development

### Dev Notes: Object Interaction Mechanics (Step 5)

We added a minimal object system to enable carrying and consumption mechanics.

- Objects (`sim/objects.py`):
  - `WorldObject` fields: `weight`, `carry_requirement`, `strength_required`, `movable`, `edible_biomass`.
  - Use `WorldObject.create(...)` to build common objects (sticks, rocks, carcasses).

- World (`sim/world.py`):
  - Each `Cell` now has `objects: List[WorldObject]`.
  - Methods: `add_object(obj, x, y)`, `remove_object(obj_id, x, y)`, `get_objects_at(x, y)`.
  - ASCII map shows `*` when objects are present and no higher-priority entity occupies the cell.

- Creatures (`sim/creature.py`):
  - Basic stats added: `carry_skill`, `num_free_hands`, `strength`.
  - Eating: `_consume_edible_object` attempts to consume `edible_biomass` on objects before plant biomass.

Junior dev guide:
- To place objects at world start, add setup code (e.g., in `EntityManager` or orchestrator) calling `world.add_object(...)`.
- To define edible items, set `edible_biomass` to a positive value.
- Carry/push checks are scaffolded via fields but not fully enforced yet; extend creatures with explicit pick-up actions if needed.

### Dev Notes: Weather, Environment, and Calendar (Steps 3 & 4)

### Dev Notes: Social Systems & Home Building (Step 7)

We added minimal, emergent social/home logic for `wolf` and `bird` to validate the loop.

- Creatures (`sim/creature.py`):
  - Social fields: `social_score`, `pack_id`, `home_pos`.
  - Wolves: social score increases near other wolves; when score >= 10, nearby wolves pick a shared `pack_id` (basic cap 10). If at least two pack members are co-located and no den exists, a `den` object is created and `home_pos` set.
  - Birds: when at least two birds co-locate and no nest exists, a `nest` object is created and `home_pos` set.
  - Carry-to-home: wolves and birds may pick up edible objects if satiated enough and carry capacity allows, then path home and drop them there.

Notes:
- This is intentionally simple and local to keep behavior legible for juniors. Expand with explicit social AI states as needed.

We implemented a time-aware environment system that supports weather changes and soil mechanics, integrated with a new calendar.

- Calendar (`sim/calendar.py`):
  - Configurable via `config/default.yaml` under `calendar`.
  - Tracks minute, hour, day, month, year; advances by `minutes_per_tick` each tick.

- Environment engine (`sim/env_engine.py`):
  - Temperature: diurnal cycle based on calendar hour and seasonal bias based on month.
  - Rain: probabilistic moisture gain; modifies soil moisture.
  - Soil moisture: evaporation and drainage; affects terrain type in `sim/world.py`.
  - Wind: stochastic wind strength with heavy wind flag; exposed via `world.env_state`.
  - Exposes a summary including calendar snapshot for logging/UI.

- World (`sim/world.py`):
  - `Cell.update_terrain_type()` already maps moisture to `mud/grass/dirt`, indirectly reflecting soil moisture mechanics.

Junior dev guide:
- To tweak timekeeping, edit `calendar` block in `config/default.yaml`.
- To adjust weather behavior, edit keys in `sim/env_engine.py` constructor and related update methods.

### Dev Notes: State Management & Interaction Rules (Step 2)

We introduced a lightweight mobility/state system for modular creatures to support flying and underground behaviors as specified in TODO Step 2. This preserves determinism and keeps rules simple and discoverable for junior devs.

- Mobility states on `sim.creature.Creature`:
  - `mobility_state`: one of `grounded`, `flying`, `underground`.
  - Derived from `capabilities` in the creature YAML (`can_fly`, `can_burrow`).
  - Minimal automatic transitions handled in `_maybe_toggle_mobility` after actions.

- Environmental effects:
  - `sim.env_engine.EnvironmentEngine` exposes `wind_strength` and `is_heavy_wind` via `world.env_state`.
  - Heavy wind knocks down flying creatures to `grounded` in `_apply_environmental_effects`.

- Interaction gating:
  - Creatures cannot interact with targets whose `mobility_state` differs.
  - Implemented via `_can_interact_with` and used in `_attack_or_eat_entity` and prey selection.

- Digging action (world-level):
  - `sim.world.World.dig_at(x, y)` surfaces any creatures at that tile in `underground` state by setting them to `grounded`.

Junior dev guide (where to look):
- Add capabilities to a creature in `configs/creatures/<id>.yaml` under `capabilities`:
  ```yaml
  capabilities:
    can_fly: true|false
    can_burrow: true|false
  ```
- Mobility logic lives in `sim/creature.py`:
  - `_apply_environmental_effects`: applies heavy wind knockdown.
  - `_maybe_toggle_mobility`: simple takeoff/landing and burrow/surface toggles.
  - `_can_interact_with`: enforces interaction gating.
- World interactions:
  - `sim/world.py:World.dig_at(x, y)` for surfacing underground creatures.

Notes:
- This is intentionally minimal. Future steps can add explicit actions (e.g., `start_flying`, `start_digging`) and tie them to stamina costs and AI goals.

### Dev Notes: Core Creature Types (Step 1)

We added two foundational creature types to validate the modular `Creature` system and prepare for upcoming state mechanics (flying, underground):

- bird
  - Module registry: `modules/species/bird.yaml`
  - Creature config: `configs/creatures/bird.yaml`
  - Render: symbol `b` on the ASCII map.
  - Notes: includes `capabilities.can_fly: true` as a placeholder for Step 2 state rules.

- worm
  - Module registry: `modules/species/worm.yaml`
  - Creature config: `configs/creatures/worm.yaml`
  - Render: symbol `w` on the ASCII map.
  - Notes: includes `capabilities.can_burrow: true` as a placeholder for Step 2 state rules.

How it fits together:

- Species are loaded into the global registry from `modules/species/*.yaml` by `modules/species_loader.py`.
- During world setup, animals from the registry are spawned by `sim/entities.EntityManager`.
- If a YAML exists in `configs/creatures/<species_id>.yaml`, the modular `sim.creature.Creature` is instantiated using those stats; otherwise, a legacy lightweight dict is used.
- The ASCII map symbols and priority are defined in `sim/world.py:get_ascii_map` and were updated to include `bird` and `worm`.

Guidelines for adding a new creature (for junior devs):

1. Register the species for spawning:
   - Create `modules/species/<id>.yaml` with at minimum:
     ```yaml
     id: <id>
     type: animal  # or plant
     population_weight: <0.1..1.0>
     initial_biomass: <float>
     ```
2. Define the modular creature stats (optional but recommended for animals):
   - Create `configs/creatures/<id>.yaml` with:
     ```yaml
     species_id: <id>
     stats:
       health_max: <float>
       hunger_max: <float>
       thirst_max: <float>
       stamina_max: <float>
       reproduction_rate: <float>
       speed: <int>
       sense_range: <int>
       size: <float>
       diet: carnivore|herbivore|omnivore
     aggression:
       base_mean: <0..1>
       base_std: <0..1>
     lifecycle:
       maturity_age: <int>
       old_age: <int>
       max_age: <int>
     ```
3. Update the ASCII map symbol (optional):
   - Add your species to `species_symbols` and `species_priority` inside `sim/world.py:get_ascii_map`.

Notes for Step 2 (do not implement yet):
- `capabilities.can_fly` and `capabilities.can_burrow` in the creature configs are placeholders to be used when implementing state rules (Flying, Underground, Digging). No mechanics are wired yet.

### Running Tests
```bash
# Run all tests
pytest tests/

# Run specific test category
pytest tests/test_agent.py
pytest tests/test_world.py

# Run with coverage
pytest --cov=sim tests/
```

### Debug Mode
```bash
# Run with ASCII visualization
python run_debug.py

# Run with specific config
python run_debug.py --config=configs/test.yaml
```

## License

MIT License - See LICENSE file for details

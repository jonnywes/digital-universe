# Digital Ecosystem MVP

A headless, grid-based, tick-driven ecosystem simulation with text-only output. Features one AI agent that lives in the world, perceives locally, and writes a journal.

## Features

- **Deterministic Simulation**: Seedable RNG for reproducible runs
- **Modular Architecture**: Easy to add new species and rules
- **Text-First Output**: Human-readable journals and structured event logs
- **Grid-Based World**: Configurable grid size with environmental simulation
- **AI Agent**: Utility-based decision making with perception and memory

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
ecosim-mvp/
├── config/           # Configuration files
├── modules/          # Species and rule definitions
├── sim/             # Core simulation modules
├── data/            # Output data (journals, logs, snapshots)
├── tests/           # Unit tests
├── run.py           # Main CLI entry point
├── replay.py        # Replay simulation from snapshots
└── run_debug.py     # Debug mode with ASCII visualization
```

## Output Files

- `data/journals/agent_01.txt` - Human-readable agent journal
- `data/logs/events.jsonl` - Structured event stream
- `data/snapshots/` - Periodic world state snapshots

## Configuration

Edit `config/default.yaml` to modify:
- Grid size and simulation parameters
- Agent starting position and perception radius
- Species packs and rule modules
- Snapshot and logging intervals

## Adding New Species

1. Create a YAML file in `modules/species/`
2. Follow the template in `modules/species/template_species.py`
3. Restart the simulation to load new species

## Running Tests

```bash
pytest tests/
```

## Determinism

The simulation is fully deterministic when using the same seed. All randomness comes from a single global RNG object passed to each system.

## Performance

Default configuration (20x20 grid, 1 agent) runs efficiently on modest hardware. Configurable to scale upward for more complex scenarios.

## License

MIT License

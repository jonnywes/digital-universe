#!/usr/bin/env python3
"""
Debug script for running a short simulation with ASCII visualization.
"""

import yaml
import sys
from sim.orchestrator import SimulationOrchestrator

def load_config(config_path: str = "config/default.yaml") -> dict:
    """Load configuration from YAML file."""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        print(f"Error: Configuration file '{config_path}' not found.")
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"Error: Invalid YAML in configuration file: {e}")
        sys.exit(1)

def main():
    """Run debug simulation with ASCII visualization."""
    print("Digital Ecosystem - Debug Mode")
    print("=" * 40)
    
    # Load configuration
    config = load_config()
    
    # Override for debug mode
    config["ticks"] = 10
    config["verbosity"] = "info"
    config["log_dir"] = "data/logs"
    config["journal_dir"] = "data/journals"
    config["snapshot_dir"] = "data/snapshots"
    
    print(f"Configuration:")
    print(f"  Seed: {config['seed']}")
    print(f"  Grid size: {config['grid_size'][0]}x{config['grid_size'][1]}")
    print(f"  Ticks: {config['ticks']}")
    print(f"  Agent start: {config['agent']['start_pos']}")
    print()
    
    try:
        # Initialize simulation
        print("Initializing simulation...")
        orchestrator = SimulationOrchestrator(config)
        
        # Run simulation tick by tick with visualization
        print("Running simulation with visualization...")
        print("=" * 50)
        
        for tick in range(config["ticks"]):
            print(f"\n--- Tick {tick + 1} ---")
            
            # Execute one tick
            orchestrator._execute_tick(tick)
            
            # Show ASCII map
            print("\nWorld Map:")
            print(orchestrator.world.get_ascii_map(orchestrator.agent.position))
            
            # Show agent state
            agent_state = orchestrator.agent.get_state()
            print(f"Agent: {agent_state['id']}")
            print(f"Position: {agent_state['position']}")
            print(f"Hunger: {agent_state['hunger']:.2f}")
            print(f"Thirst: {agent_state['thirst']:.2f}")
            
            # Show latest journal entry
            if agent_state['journal']:
                latest_entry = agent_state['journal'][-1]
                print(f"Journal: {latest_entry}")
            
            # Show world summary
            world_summary = orchestrator.get_current_state()["world_summary"]
            print(f"Water sources: {world_summary['water_sources']}")
            print(f"Total biomass: {world_summary['total_biomass']:.1f}")
            
            print("-" * 30)
        
        print("\n" + "=" * 50)
        print("Debug simulation completed!")
        
        # Show final statistics
        print(f"\nFinal Statistics:")
        print(f"Ticks completed: {orchestrator.tick}")
        print(f"Agent position: {orchestrator.agent.position}")
        print(f"Agent hunger: {orchestrator.agent.hunger:.2f}")
        print(f"Agent thirst: {orchestrator.agent.thirst:.2f}")
        print(f"Journal entries: {len(orchestrator.agent.journal)}")
        
        # Show all journal entries
        if orchestrator.agent.journal:
            print(f"\nComplete Journal:")
            for i, entry in enumerate(orchestrator.agent.journal, 1):
                print(f"{i:2d}. {entry}")
        
        # Show output files
        print(f"\nOutput files created:")
        print(f"  Journal: data/journals/{orchestrator.agent.id}.txt")
        print(f"  Events: data/logs/events.jsonl")
        
    except KeyboardInterrupt:
        print("\nSimulation interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"Error running simulation: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

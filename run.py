#!/usr/bin/env python3
"""
Main CLI entry point for the Digital Ecosystem simulation.
"""

import argparse
import yaml
import sys
import os
from sim.orchestrator import SimulationOrchestrator

def load_config(config_path: str) -> dict:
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
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description="Digital Ecosystem Simulation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py --config config/default.yaml
  python run.py --config config/default.yaml --ticks 100
  python run.py --config config/default.yaml --seed 42
        """
    )
    
    parser.add_argument(
        "--config", "-c",
        default="config/default.yaml",
        help="Configuration file path (default: config/default.yaml)"
    )
    
    parser.add_argument(
        "--ticks", "-t",
        type=int,
        help="Number of ticks to run (overrides config file)"
    )
    
    parser.add_argument(
        "--seed", "-s",
        type=int,
        help="Random seed (overrides config file)"
    )
    
    parser.add_argument(
        "--snapshot-interval",
        type=int,
        help="Snapshot interval in ticks (overrides config file)"
    )
    
    parser.add_argument(
        "--verbosity", "-v",
        choices=["debug", "info", "warning", "error"],
        help="Log verbosity level (overrides config file)"
    )
    
    parser.add_argument(
        "--reload-modules",
        action="store_true",
        help="Reload modules on startup"
    )
    
    args = parser.parse_args()
    
    # Load configuration
    print(f"Loading configuration from: {args.config}")
    config = load_config(args.config)
    
    # Override config with command line arguments
    if args.ticks is not None:
        config["ticks"] = args.ticks
    if args.seed is not None:
        config["seed"] = args.seed
    if args.snapshot_interval is not None:
        config["snapshot_interval"] = args.snapshot_interval
    if args.verbosity is not None:
        config["verbosity"] = args.verbosity
    
    # Add data directory paths to config
    config["log_dir"] = "data/logs"
    config["journal_dir"] = "data/journals"
    config["snapshot_dir"] = "data/snapshots"
    
    # Print configuration summary
    print(f"Configuration:")
    print(f"  Seed: {config['seed']}")
    print(f"  Grid size: {config['grid_size'][0]}x{config['grid_size'][1]}")
    print(f"  Ticks: {config['ticks']}")
    print(f"  Snapshot interval: {config['snapshot_interval']}")
    print(f"  Verbosity: {config['verbosity']}")
    print(f"  Agent start position: {config['agent']['start_pos']}")
    print(f"  Agent perception radius: {config['agent']['perception_radius']}")
    print()
    
    try:
        # Initialize simulation
        print("Initializing simulation...")
        orchestrator = SimulationOrchestrator(config)
        
        # Run simulation
        print(f"Starting simulation for {config['ticks']} ticks...")
        print("=" * 50)
        
        summary = orchestrator.run()
        
        print("=" * 50)
        print("Simulation completed!")
        print(f"Ticks completed: {summary['ticks_completed']}")
        print(f"Total time: {summary['total_time']:.2f} seconds")
        print(f"Average tick time: {summary['average_tick_time']:.3f} seconds")
        
        # Show final agent state
        agent_state = summary['final_agent_state']
        print(f"\nFinal Agent State:")
        print(f"  Position: {agent_state['position']}")
        print(f"  Hunger: {agent_state['hunger']:.2f}")
        print(f"  Thirst: {agent_state['thirst']:.2f}")
        print(f"  Journal entries: {len(agent_state['journal'])}")
        
        # Show output files
        print(f"\nOutput files:")
        print(f"  Journal: data/journals/{agent_state['id']}.txt")
        print(f"  Events: data/logs/events.jsonl")
        print(f"  Snapshots: data/snapshots/")
        
        # Show sample journal entries
        if agent_state['journal']:
            print(f"\nSample journal entries:")
            for i, entry in enumerate(agent_state['journal'][-5:], 1):
                print(f"  {i}. {entry}")
        
    except KeyboardInterrupt:
        print("\nSimulation interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"Error running simulation: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

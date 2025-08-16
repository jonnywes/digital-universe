"""
Orchestrator module managing the central tick loop and coordinating all subsystems.
"""

import random
import time
from typing import Dict, List, Any, Optional
from .world import World
from .env_engine import EnvironmentEngine
from .entities import EntityManager
from .agent import Agent
from .body import Body
from .logger import Logger

class SimulationOrchestrator:
    """Central orchestrator managing the simulation tick loop and subsystems."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.seed = config.get("seed", 12345)
        self.grid_size = config.get("grid_size", [60, 20])
        self.snapshot_interval = config.get("snapshot_interval", 50)
        self.verbosity = config.get("verbosity", "info")

        # Initialize RNG with seed
        self.rng = random.Random(self.seed)

        # Initialize subsystems
        self.world = World(self.grid_size[0], self.grid_size[1])
        self.env_engine = EnvironmentEngine(self.world, config)
        self.entity_manager = EntityManager(self.world, config)
        # Replace legacy agent with Body while preserving interface
        self.agent = Body(config.get("agent", {}), self.world)
        self.logger = Logger(config)

        # Simulation state
        self.tick = 0
        self.is_running = False
        self.is_paused = False

        # Performance tracking
        self.start_time = None
        self.tick_times = []

        # Load modules
        self._load_modules()

        self.logger.log(f"Simulation initialized with seed {self.seed}")
        self.logger.log(f"World size: {self.grid_size[0]}x{self.grid_size[1]}")
    
    def _load_modules(self):
        """Load dynamic modules (species, rules)."""
        module_paths = self.config.get("module_paths", [])
        
        for module_path in module_paths:
            try:
                # For now, we'll load species from YAML files in the EntityManager
                # In a full implementation, you'd dynamically import Python modules here
                self.logger.log(f"Module path configured: {module_path}")
            except Exception as e:
                self.logger.log(f"Error loading module from {module_path}: {e}", "error")
    
    def run(self, n_ticks: Optional[int] = None) -> Dict[str, Any]:
        """Run the simulation for a specified number of ticks."""
        if self.is_running:
            self.logger.log("Simulation is already running", "warning")
            return {}
        
        if n_ticks is None:
            n_ticks = self.config.get("ticks", 200)
        
        self.is_running = True
        self.start_time = time.time()
        
        self.logger.log(f"Starting simulation for {n_ticks} ticks")
        
        try:
            for tick in range(n_ticks):
                if self.is_paused:
                    self.logger.log("Simulation paused")
                    break
                
                tick_start = time.time()
                
                # Execute tick
                self._execute_tick(tick)
                
                # Record tick time
                tick_time = time.time() - tick_start
                self.tick_times.append(tick_time)
                
                # Progress update
                if (tick + 1) % 10 == 0:
                    progress = ((tick + 1) / n_ticks) * 100
                    avg_tick_time = sum(self.tick_times[-10:]) / min(10, len(self.tick_times))
                    self.logger.log(f"Progress: {progress:.1f}% (tick {tick + 1}/{n_ticks}, avg: {avg_tick_time:.3f}s)")
                
                # Take snapshot if needed
                if (tick + 1) % self.snapshot_interval == 0:
                    self._take_snapshot(tick + 1)
        
        except KeyboardInterrupt:
            self.logger.log("Simulation interrupted by user")
        except Exception as e:
            self.logger.log(f"Simulation error: {e}", "error")
            raise
        finally:
            self.is_running = False
            self._finalize_simulation()
        
        return self._get_simulation_summary()
    
    def _execute_tick(self, tick: int):
        """Execute a single simulation tick."""
        self.tick = tick
        
        # Collect events for this tick
        events = []
        
        # 1. Environment engine updates
        self.env_engine.on_tick(self.world, self.rng, tick)
        events.append({
            "type": "environment_update",
            "tick": tick,
            "weather": self.env_engine.get_weather_summary()
        })
        
        # 2. Plant growth and seeding
        self.entity_manager.on_tick(self.world, self.rng, tick)
        events.append({
            "type": "entity_update",
            "tick": tick,
            "entity_count": len(self.entity_manager.entities)
        })
        
        # 3. Body actions (replaces legacy agent)
        if self.agent.is_alive:
            self.agent.on_tick(self.world, self.rng, tick)
            agent_state = self.agent.get_state()
        else:
            agent_state = self.agent.get_state()
        
        events.append({
            "type": "agent_action",
            "tick": tick,
            "agent_id": agent_state["id"],
            "position": agent_state["position"],
            "hunger": agent_state["hunger"],
            "thirst": agent_state["thirst"]
        })

        
        # 4. Record events and write journal
        self.logger.record_tick_events(tick, events)
        self.logger.write_journal(self.agent.id, self.agent.journal)
        
        # 5. Update tick counter
        self.tick += 1
    
    def _take_snapshot(self, tick: int):
        """Take a snapshot of the current world state."""
        try:
            world_state = self.world.to_dict()
            agent_state = self.agent.serialize()
            env_state = self.env_engine.serialize()
            
            self.logger.write_snapshot(tick, world_state, agent_state, env_state)
        except Exception as e:
            self.logger.log(f"Error taking snapshot at tick {tick}: {e}", "error")
    
    def _finalize_simulation(self):
        """Finalize the simulation run."""
        if self.start_time:
            total_time = time.time() - self.start_time
            self.logger.log(f"Simulation completed in {total_time:.2f} seconds")
            
            if self.tick_times:
                avg_tick_time = sum(self.tick_times) / len(self.tick_times)
                self.logger.log(f"Average tick time: {avg_tick_time:.3f} seconds")
        
        # Write final journal
        self.logger.write_journal(self.agent.id, self.agent.journal)
        
        # Log final statistics
        stats = self.logger.get_statistics()
        self.logger.log(f"Final statistics: {stats}")
    
    def _get_simulation_summary(self) -> Dict[str, Any]:
        """Get a summary of the simulation run."""
        return {
            "ticks_completed": self.tick,
            "total_time": time.time() - self.start_time if self.start_time else 0,
            "average_tick_time": sum(self.tick_times) / len(self.tick_times) if self.tick_times else 0,
            "final_agent_state": self.agent.get_state(),
            "world_size": self.grid_size,
            "seed": self.seed
        }
    
    def pause(self):
        """Pause the simulation."""
        self.is_paused = True
        self.logger.log("Simulation paused")
    
    def resume(self):
        """Resume the simulation."""
        self.is_paused = False
        self.logger.log("Simulation resumed")
    
    def step(self, n_steps: int = 1):
        """Step the simulation by a specified number of ticks."""
        if not self.is_running:
            self.logger.log("Simulation is not running", "warning")
            return
        
        for _ in range(n_steps):
            if self.is_paused:
                break
            self._execute_tick(self.tick)
    
    def get_current_state(self) -> Dict[str, Any]:
        """Get the current simulation state."""
        return {
            "tick": self.tick,
            "is_running": self.is_running,
            "is_paused": self.is_paused,
            "agent_state": self.agent.get_state(),
            "world_summary": {
                "size": self.grid_size,
                "water_sources": sum(1 for y in range(self.world.height) 
                                   for x in range(self.world.width) 
                                   if self.world.has_water_at(x, y)),
                "total_biomass": sum(self.world.get_biomass_at(x, y) 
                                    for y in range(self.world.height) 
                                    for x in range(self.world.width))
            }
        }
    
    def reset(self):
        """Reset the simulation to initial state."""
        if self.is_running:
            self.logger.log("Cannot reset running simulation", "warning")
            return

        # Reset all subsystems
        self.tick = 0
        self.is_paused = False
        self.tick_times = []
        self.start_time = None

        # Reinitialize world and entities
        self.world = World(self.grid_size[0], self.grid_size[1])
        self.env_engine = EnvironmentEngine(self.world, self.config)
        self.entity_manager = EntityManager(self.world, self.config)
        self.agent = Agent(self.config.get("agent", {}), self.world)

        self.logger.log("Simulation reset to initial state")
    
    def serialize(self) -> Dict[str, Any]:
        """Return minimal state for persistence."""
        return {
            "tick": self.tick,
            "seed": self.seed,
            "grid_size": self.grid_size,
            "is_running": self.is_running,
            "is_paused": self.is_paused
        }

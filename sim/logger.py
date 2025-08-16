"""
Logger module for structured logging and journal writing.
"""

import json
import os
from typing import Dict, List, Any, Optional
from datetime import datetime

class Logger:
    """Handles structured logging and journal writing."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.verbosity = config.get("verbosity", "info")
        self.log_dir = config.get("log_dir", "data/logs")
        self.journal_dir = config.get("journal_dir", "data/journals")
        self.snapshot_dir = config.get("snapshot_dir", "data/snapshots")
        
        # Ensure directories exist
        os.makedirs(self.log_dir, exist_ok=True)
        os.makedirs(self.journal_dir, exist_ok=True)
        os.makedirs(self.snapshot_dir, exist_ok=True)
        
        # Log file paths
        self.events_file = os.path.join(self.log_dir, "events.jsonl")
        self.simulation_log = os.path.join(self.log_dir, "simulation.log")
        
        # Verbosity levels
        self.verbosity_levels = {
            "debug": 0,
            "info": 1,
            "warning": 2,
            "error": 3
        }
        
        self.current_verbosity = self.verbosity_levels.get(self.verbosity, 1)
    
    def log(self, message: str, level: str = "info"):
        """Log a message if it meets the verbosity threshold."""
        if self.verbosity_levels.get(level, 1) >= self.current_verbosity:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_entry = f"[{timestamp}] {level.upper()}: {message}"
            
            # Print to console
            print(log_entry)
            
            # Write to log file
            with open(self.simulation_log, "a", encoding="utf-8") as f:
                f.write(log_entry + "\n")
    
    def record_tick_events(self, tick: int, events: List[Dict[str, Any]]):
        """Record events for a specific tick in JSONL format."""
        if events:
            tick_data = {
                "tick": tick,
                "timestamp": datetime.now().isoformat(),
                "events": events
            }
            
            with open(self.events_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(tick_data) + "\n")
    
    def write_journal(self, agent_id: str, journal_entries: List[str]):
        """Write agent journal to file."""
        journal_file = os.path.join(self.journal_dir, f"{agent_id}.txt")
        
        with open(journal_file, "w", encoding="utf-8") as f:
            for entry in journal_entries:
                f.write(entry + "\n")
        
        self.log(f"Journal written for {agent_id}: {len(journal_entries)} entries")
    
    def write_snapshot(self, tick: int, world_state: Dict[str, Any], 
                       agent_state: Dict[str, Any], env_state: Dict[str, Any]):
        """Write world snapshot to file."""
        snapshot_data = {
            "tick": tick,
            "timestamp": datetime.now().isoformat(),
            "world": world_state,
            "agent": agent_state,
            "environment": env_state
        }
        
        snapshot_file = os.path.join(self.snapshot_dir, f"snapshot_{tick:06d}.json")
        
        with open(snapshot_file, "w", encoding="utf-8") as f:
            json.dump(snapshot_data, f, indent=2, default=str)
        
        self.log(f"Snapshot written for tick {tick}")
    
    def get_latest_journal(self, agent_id: str) -> List[str]:
        """Read the latest journal entries for an agent."""
        journal_file = os.path.join(self.journal_dir, f"{agent_id}.txt")
        
        if os.path.exists(journal_file):
            with open(journal_file, "r", encoding="utf-8") as f:
                return [line.strip() for line in f.readlines() if line.strip()]
        
        return []
    
    def get_events_since_tick(self, since_tick: int) -> List[Dict[str, Any]]:
        """Get all events since a specific tick."""
        events = []
        
        if os.path.exists(self.events_file):
            with open(self.events_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        event_data = json.loads(line.strip())
                        if event_data.get("tick", 0) >= since_tick:
                            events.append(event_data)
                    except json.JSONDecodeError:
                        continue
        
        return events
    
    def get_snapshot_at_tick(self, tick: int) -> Optional[Dict[str, Any]]:
        """Get snapshot data for a specific tick."""
        snapshot_file = os.path.join(self.snapshot_dir, f"snapshot_{tick:06d}.json")
        
        if os.path.exists(snapshot_file):
            with open(snapshot_file, "r", encoding="utf-8") as f:
                return json.load(f)
        
        return None
    
    def list_snapshots(self) -> List[int]:
        """List all available snapshot ticks."""
        snapshots = []
        
        if os.path.exists(self.snapshot_dir):
            for filename in os.listdir(self.snapshot_dir):
                if filename.startswith("snapshot_") and filename.endswith(".json"):
                    try:
                        tick = int(filename.split("_")[1].split(".")[0])
                        snapshots.append(tick)
                    except (ValueError, IndexError):
                        continue
        
        return sorted(snapshots)
    
    def clear_old_logs(self, keep_last_n: int = 10):
        """Clear old log files, keeping only the most recent ones."""
        # Clear old snapshots
        snapshots = self.list_snapshots()
        if len(snapshots) > keep_last_n:
            snapshots_to_remove = snapshots[:-keep_last_n]
            for tick in snapshots_to_remove:
                snapshot_file = os.path.join(self.snapshot_dir, f"snapshot_{tick:06d}.json")
                try:
                    os.remove(snapshot_file)
                    self.log(f"Removed old snapshot: tick {tick}")
                except OSError:
                    pass
        
        # Clear old events (keep only last N ticks worth)
        if os.path.exists(self.events_file):
            events = self.get_events_since_tick(0)
            if len(events) > keep_last_n:
                # Keep only the last N events
                events_to_keep = events[-keep_last_n:]
                
                # Rewrite the events file
                with open(self.events_file, "w", encoding="utf-8") as f:
                    for event_data in events_to_keep:
                        f.write(json.dumps(event_data) + "\n")
                
                self.log(f"Cleared old events, kept {len(events_to_keep)} most recent")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get logging statistics."""
        stats = {
            "log_dir": self.log_dir,
            "journal_dir": self.journal_dir,
            "snapshot_dir": self.snapshot_dir,
            "verbosity": self.verbosity
        }
        
        # Count files
        if os.path.exists(self.log_dir):
            stats["log_files"] = len([f for f in os.listdir(self.log_dir) if f.endswith('.log')])
        
        if os.path.exists(self.journal_dir):
            stats["journal_files"] = len([f for f in os.listdir(self.journal_dir) if f.endswith('.txt')])
        
        if os.path.exists(self.snapshot_dir):
            stats["snapshot_files"] = len([f for f in os.listdir(self.snapshot_dir) if f.endswith('.json')])
        
        # Count events
        if os.path.exists(self.events_file):
            with open(self.events_file, "r", encoding="utf-8") as f:
                stats["total_events"] = sum(1 for line in f)
        
        return stats

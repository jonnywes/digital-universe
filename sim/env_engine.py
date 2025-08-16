"""
Environment engine managing weather, terrain, and environmental factors.
"""

import random
from typing import Dict, Any
from .world import World
from .calendar import Calendar, CalendarConfig

class EnvironmentEngine:
    """Manages environmental factors like weather, temperature, and soil conditions."""
    
    def __init__(self, world: World, config: Dict[str, Any] = None):
        self.world = world
        self.config = config or {}
        self.tick = 0
        
        # Environmental parameters
        self.base_temp = self.config.get("base_temp", 20.0)
        self.temp_variation = self.config.get("temp_variation", 5.0)
        self.rain_probability = self.config.get("rain_probability", 0.1)
        self.evaporation_rate = self.config.get("evaporation_rate", 0.02)
        self.soil_drainage = self.config.get("soil_drainage", 0.01)
        # Wind parameters
        self.wind_strength: float = 0.0  # 0.0 - 1.0
        self._wind_change_chance: float = float(self.config.get("wind_change_chance", 0.1))
        self._heavy_wind_threshold: float = float(self.config.get("heavy_wind_threshold", 0.7))

        # Calendar/time system
        cal_cfg = self.config.get("calendar", {})
        self.calendar = Calendar(CalendarConfig(
            minutes_per_tick=int(cal_cfg.get("minutes_per_tick", 10)),
            hours_per_day=int(cal_cfg.get("hours_per_day", 24)),
            days_per_month=int(cal_cfg.get("days_per_month", 30)),
            months_per_year=int(cal_cfg.get("months_per_year", 12)),
            start_day=int(cal_cfg.get("start_day", 1)),
            start_month=int(cal_cfg.get("start_month", 1)),
            start_year=int(cal_cfg.get("start_year", 1)),
        ))
        
    def on_tick(self, world: World, rng: random.Random, tick: int) -> None:
        """Process environmental updates for this tick."""
        self.tick = tick
        self.calendar.advance_ticks(1)
        
        # Update temperature (daily cycle)
        self._update_temperature(rng)
        
        # Update weather (rain)
        self._update_weather(rng)

        # Update wind
        self._update_wind(rng)
        
        # Update soil moisture
        self._update_soil_moisture()
        
        # Update fertility
        self._update_fertility()

        # Expose environment snapshot to world for consumers (e.g., creatures)
        world.env_state["wind_strength"] = self.wind_strength
        world.env_state["is_heavy_wind"] = self.wind_strength >= self._heavy_wind_threshold
        
    def _update_temperature(self, rng: random.Random):
        """Update temperature with daily cycle and random variation."""
        # Daily cycle from calendar hour
        day_progress = self.calendar.hour / max(1.0, float(self.calendar.cfg.hours_per_day))
        
        # Temperature follows a sine wave pattern
        # Monthly/seasonal variation: colder in months 12..2, warmer in 6..8
        month = self.calendar.month
        seasonal_bias = 0.0
        if month in (12, 1, 2):
            seasonal_bias = -4.0
        elif month in (6, 7, 8):
            seasonal_bias = 4.0
        cycle_temp = self.base_temp + seasonal_bias + self.temp_variation * (2 * day_progress - 1)
        
        # Add some random variation
        random_temp = rng.uniform(-1.0, 1.0)
        
        # Apply to all cells
        for y in range(self.world.height):
            for x in range(self.world.width):
                cell = self.world.get_cell(x, y)
                if cell:
                    cell.temp = cycle_temp + random_temp
    
    def _update_weather(self, rng: random.Random):
        """Update weather conditions (rain)."""
        if rng.random() < self.rain_probability:
            # It's raining! Increase soil moisture
            for y in range(self.world.height):
                for x in range(self.world.width):
                    cell = self.world.get_cell(x, y)
                    if cell and not cell.water:
                        # Rain increases moisture more in fertile areas
                        moisture_gain = 0.1 + (cell.fertility * 0.05)
                        cell.soil_moisture = min(1.0, cell.soil_moisture + moisture_gain)

    def _update_wind(self, rng: random.Random) -> None:
        """Stochastic wind model producing calm to heavy wind conditions."""
        if rng.random() < self._wind_change_chance:
            # Small random walk with clamping
            delta = rng.uniform(-0.2, 0.2)
            self.wind_strength = max(0.0, min(1.0, self.wind_strength + delta))
        else:
            # Gradual decay toward calm
            self.wind_strength = max(0.0, self.wind_strength * 0.98)
    
    def _update_soil_moisture(self):
        """Update soil moisture through evaporation and drainage."""
        for y in range(self.world.height):
            for x in range(self.world.width):
                cell = self.world.get_cell(x, y)
                if cell and not cell.water:
                    # Evaporation
                    if cell.temp > 25:
                        cell.soil_moisture -= self.evaporation_rate * 1.5
                    else:
                        cell.soil_moisture -= self.evaporation_rate
                    
                    # Soil drainage
                    cell.soil_moisture -= self.soil_drainage
                    
                    # Clamp to valid range
                    cell.soil_moisture = max(0.0, min(1.0, cell.soil_moisture))
    
    def _update_fertility(self):
        """Update soil fertility based on moisture and existing biomass."""
        for y in range(self.world.height):
            for x in range(self.world.width):
                cell = self.world.get_cell(x, y)
                if cell and not cell.water:
                    # Fertility increases with moderate moisture
                    optimal_moisture = 0.6
                    moisture_factor = 1.0 - abs(cell.soil_moisture - optimal_moisture)
                    
                    # Fertility also increases with existing biomass (organic matter)
                    biomass_factor = min(1.0, cell.biomass / 10.0)
                    
                    # Gradual fertility change
                    fertility_change = (moisture_factor * 0.001) + (biomass_factor * 0.002)
                    cell.fertility = max(0.1, min(1.0, cell.fertility + fertility_change))
    
    def get_weather_summary(self) -> Dict[str, Any]:
        """Get current weather summary."""
        # Calculate average temperature
        total_temp = 0
        total_moisture = 0
        water_cells = 0
        
        for y in range(self.world.height):
            for x in range(self.world.width):
                cell = self.world.get_cell(x, y)
                if cell:
                    total_temp += cell.temp
                    total_moisture += cell.soil_moisture
                    if cell.water:
                        water_cells += 1
        
        cell_count = self.world.width * self.world.height
        avg_temp = total_temp / cell_count
        avg_moisture = total_moisture / cell_count
        
        return {
            "tick": self.tick,
            "average_temperature": round(avg_temp, 1),
            "average_soil_moisture": round(avg_moisture, 2),
            "water_sources": water_cells,
            "is_raining": self.tick % 24 < 2,  # Simple rain indicator
            "wind_strength": round(self.wind_strength, 2),
            "is_heavy_wind": self.wind_strength >= self._heavy_wind_threshold,
            "calendar": self.calendar.serialize(),
        }
    
    def serialize(self) -> Dict[str, Any]:
        """Return minimal state for persistence."""
        return {
            "tick": self.tick,
            "base_temp": self.base_temp,
            "temp_variation": self.temp_variation,
            "rain_probability": self.rain_probability,
            "calendar": self.calendar.serialize(),
        }

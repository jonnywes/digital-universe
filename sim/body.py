"""
Body module: A hard-coded vessel for the AI character that manages physical needs,
perception, and emits descriptive text signals for a future "brain" to consume.

This replaces the legacy decision-making agent. No high-level planning is done here.
Optionally, a light "autopilot" can move the body slightly so the world view updates.
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Tuple

from .world import World


class Body:
    """Physical vessel with sensors and needs that emits descriptive signals."""

    def __init__(self, config: Dict[str, Any], world: World):
        self.config = config or {}
        self.world = world

        # Identity and placement
        self.id: str = self.config.get("id", "body_01")
        self.position: Tuple[int, int] = tuple(self.config.get("start_pos", [10, 10]))  # type: ignore[assignment]

        # Perception
        self.perception_radius: int = int(self.config.get("perception_radius", 5))

        # Needs (0.0 = satisfied, 1.0 = critical)
        self.hunger: float = float(self.config.get("initial_hunger", 0.3))
        self.thirst: float = float(self.config.get("initial_thirst", 0.2))
        self.fatigue: float = float(self.config.get("initial_fatigue", 0.1))
        self.dehydration: float = 1.0
        self.is_alive: bool = True

        # Signal/Journaling
        self.signals: List[str] = []
        self.journal: List[str] = []  # kept for compatibility with existing logging
        self.max_signals: int = int(self.config.get("max_signals", 100))
        self.max_journal: int = int(self.config.get("max_journal", 100))

        # Autopilot for simple motion while brain is not implemented yet
        self.autopilot_enabled: bool = bool(self.config.get("autopilot", True))

    # -------------------
    # Simulation hooks
    # -------------------
    def on_tick(self, world: World, rng: random.Random, tick: int) -> None:
        if not self.is_alive:
            return

        # 1) Perceive and emit descriptive signals
        perception = self._perceive_environment()
        self._emit_signals_from_perception(tick, perception, rng)

        # 2) Minimal locomotion so the map updates while brain is pending
        if self.autopilot_enabled:
            self._autopilot_step(rng)

        # 3) Needs update
        self._update_needs()

        # 4) Death condition example (dehydration)
        if self.thirst >= self.dehydration:
            self.is_alive = False
            self._append_journal(f"Tick {tick}: The body has succumbed to dehydration.")

    def get_state(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "hunger": self.hunger,
            "thirst": self.thirst,
            "position": self.position,
            "signals": self.signals[-10:],
            "journal": self.journal[-10:],
        }

    def serialize(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "position": self.position,
            "hunger": self.hunger,
            "thirst": self.thirst,
            "fatigue": self.fatigue,
            "signals": len(self.signals),
            "journal": len(self.journal),
        }

    # -------------------
    # Internal helpers
    # -------------------
    def _perceive_environment(self) -> Dict[str, Any]:
        x, y = self.position
        cells = self.world.get_cells_in_radius(x, y, self.perception_radius)

        visible_entities: List[Dict[str, Any]] = []
        water_cells = 0
        biomass_total = 0.0

        for cell in cells:
            if cell.water:
                water_cells += 1
            if cell.biomass > 0:
                biomass_total += cell.biomass
            for entity in cell.entities:
                species = None
                if isinstance(entity, dict):
                    species = entity.get("species") or entity.get("species_id")
                    ex, ey = entity.get("position", (cell.x, cell.y))
                else:
                    species = getattr(entity, "species_id", None) or getattr(entity, "species", None)
                    ex, ey = getattr(entity, "x", cell.x), getattr(entity, "y", cell.y)

                if species:
                    visible_entities.append({
                        "species": species,
                        "x": ex,
                        "y": ey,
                        "size": float(getattr(entity, "size", 1.0)) if not isinstance(entity, dict) else float(entity.get("size", 1.0)),
                    })

        return {
            "x": x,
            "y": y,
            "visible_entities": visible_entities,
            "water_cells": water_cells,
            "biomass_total": biomass_total,
            "weather": getattr(self.world, "weather", None),
        }

    def _emit_signals_from_perception(self, tick: int, perception: Dict[str, Any], rng: random.Random) -> None:
        x, y = perception["x"], perception["y"]
        items: List[str] = []

        # Terrain and water summary
        cell = self.world.get_cell(x, y)
        if cell:
            terrain_desc = {
                "grass": "a patch of grass",
                "dirt": "a stretch of dry dirt",
                "mud": "soft mud",
            }.get(cell.terrain_type, "open ground")
            base = f"You are at ({x},{y}) standing on {terrain_desc}."
            if cell.water:
                base += " The ground is waterlogged here."
            items.append(base)

        # Nearby interesting entities (up to three)
        me_x, me_y = x, y
        entities = sorted(
            perception["visible_entities"],
            key=lambda e: max(abs(e["x"] - me_x), abs(e["y"] - me_y))
        )[:3]

        for ent in entities:
            sx = ent["x"] - me_x
            sy = ent["y"] - me_y
            dist = max(abs(sx), abs(sy))
            direction = self._dir8(sx, sy)
            species = ent["species"]

            if species in ("bluecrest_bird", "bluebird"):
                sentence = (
                    "A small bird with blue feathers and a bright yellow crest "
                    f"is {rng.choice(['perched', 'fluttering', 'hopping'])} {dist} tile(s) to the {direction}."
                )
            elif species == "wolf":
                sentence = f"A lean grey wolf watches from {dist} tile(s) to the {direction}."
            elif species == "rabbit":
                sentence = f"A small brown rabbit is {rng.choice(['nibbling', 'hopping'])} {dist} tile(s) to the {direction}."
            elif species == "berry_bush":
                sentence = f"A berry bush lies {dist} tile(s) to the {direction}."
            else:
                sentence = f"You notice a {species} {dist} tile(s) to the {direction}."
            items.append(sentence)

        # Needs summary
        needs = f"Status: hunger={self.hunger:.2f}, thirst={self.thirst:.2f}, fatigue={self.fatigue:.2f}."
        items.append(needs)

        # Weather snippet if available
        weather = perception.get("weather")
        if weather:
            try:
                # The world WeatherSystem stores base values; produce a short description
                wind = getattr(weather, "wind_strength", 0.0)
                rain = getattr(weather, "rain_intensity", 0.0)
                temp = getattr(weather, "temperature_base", 20.0)
                items.append(
                    f"Ambient: temperature {temp:.1f}C, wind strength {wind:.2f}, rain intensity {rain:.2f}."
                )
            except Exception:
                pass

        # Combine into a single descriptive signal for this tick
        signal = " ".join(items)
        self._append_signal(signal)
        self._append_journal(f"Tick {tick}: {signal}")

    def _autopilot_step(self, rng: random.Random) -> None:
        # Bias lightly towards motion
        if rng.random() < 0.9:
            dx = rng.randint(-1, 1)
            dy = rng.randint(-1, 1)
            nx = max(0, min(self.world.width - 1, self.position[0] + dx))
            ny = max(0, min(self.world.height - 1, self.position[1] + dy))
            self.position = (nx, ny)
            self.fatigue = min(1.0, self.fatigue + 0.03)

    def _update_needs(self) -> None:
        self.hunger = min(1.0, self.hunger + 0.02)
        self.thirst = min(1.0, self.thirst + 0.03)
        # Light recovery when not moving would go here if tracked

    def _append_signal(self, text: str) -> None:
        self.signals.append(text)
        if len(self.signals) > self.max_signals:
            self.signals.pop(0)

    def _append_journal(self, text: str) -> None:
        self.journal.append(text)
        if len(self.journal) > self.max_journal:
            self.journal.pop(0)

    @staticmethod
    def _dir8(dx: int, dy: int) -> str:
        if dx == 0 and dy == 0:
            return "here"
        horiz = "E" if dx > 0 else ("W" if dx < 0 else "")
        vert = "S" if dy > 0 else ("N" if dy < 0 else "")
        if horiz and vert:
            return vert + horiz  # e.g., NE, SW
        return horiz or vert


__all__ = ["Body"]



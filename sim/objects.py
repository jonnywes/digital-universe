from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Optional


@dataclass
class WorldObject:
    id: str
    name: str
    weight: float  # relative weight units
    carry_requirement: int = 0  # hands/skill required to lift/carry
    strength_required: float = 0.0  # strength required to push/drag
    movable: bool = True
    edible_biomass: float = 0.0  # if > 0, can be consumed as biomass

    @staticmethod
    def create(
        name: str,
        *,
        weight: float,
        carry_requirement: int = 0,
        strength_required: float = 0.0,
        movable: bool = True,
        edible_biomass: float = 0.0,
    ) -> "WorldObject":
        return WorldObject(
            id=str(uuid.uuid4()),
            name=name,
            weight=float(weight),
            carry_requirement=int(carry_requirement),
            strength_required=float(strength_required),
            movable=bool(movable),
            edible_biomass=float(edible_biomass),
        )



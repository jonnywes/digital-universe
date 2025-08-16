"""
Calendar system tracking day progression, months, and seasons.

This module provides a deterministic, lightweight time model for the simulation
that other systems (e.g., weather) can consult. Ticks are mapped to minutes,
hours, days, and months with configurable parameters.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CalendarConfig:
    minutes_per_tick: int = 10
    hours_per_day: int = 24
    days_per_month: int = 30
    months_per_year: int = 12
    start_day: int = 1
    start_month: int = 1
    start_year: int = 1


class Calendar:
    def __init__(self, cfg: CalendarConfig | None = None):
        self.cfg = cfg or CalendarConfig()
        self.total_minutes: int = 0

    # ----------------------------
    # Advance time
    # ----------------------------
    def advance_ticks(self, n_ticks: int = 1) -> None:
        self.total_minutes += n_ticks * self.cfg.minutes_per_tick

    # ----------------------------
    # Queries
    # ----------------------------
    @property
    def minute(self) -> int:
        return self.total_minutes % 60

    @property
    def hour(self) -> int:
        return (self.total_minutes // 60) % self.cfg.hours_per_day

    @property
    def day(self) -> int:
        days_since_start = self.total_minutes // (60 * self.cfg.hours_per_day)
        return (self.cfg.start_day + days_since_start) % self.cfg.days_per_month or self.cfg.days_per_month

    @property
    def month(self) -> int:
        total_days = self.total_minutes // (60 * self.cfg.hours_per_day)
        months_since_start = total_days // self.cfg.days_per_month
        return (self.cfg.start_month + months_since_start - 1) % self.cfg.months_per_year + 1

    @property
    def year(self) -> int:
        total_days = self.total_minutes // (60 * self.cfg.hours_per_day)
        months_since_start = total_days // self.cfg.days_per_month
        return self.cfg.start_year + (months_since_start // self.cfg.months_per_year)

    def serialize(self) -> dict:
        return {
            "minute": self.minute,
            "hour": self.hour,
            "day": self.day,
            "month": self.month,
            "year": self.year,
        }



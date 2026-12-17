"""Kilograms quoted to each customer this month, and the discount tier they earn."""

from collections import defaultdict
from datetime import datetime

from quoted.model import Tier


class Volumes:
    def __init__(self, tiers: list[Tier]) -> None:
        self._tiers = sorted(tiers, key=lambda tier: tier.from_kg)
        self._kg: defaultdict[str, int] = defaultdict(int)
        self._month = ""

    def carry_over(self, customer: str, kg: int, month: str) -> None:
        """Start from the month-to-date figure the booking system reports."""
        self._roll(month)
        self._kg[customer] = kg

    def add(self, customer: str, kg: int, now: datetime) -> None:
        self._roll(now.strftime("%Y-%m"))
        self._kg[customer] += kg

    def tier(self, customer: str) -> Tier:
        reached = self._tiers[0]
        for tier in self._tiers:
            if self._kg[customer] >= tier.from_kg:
                reached = tier
        return reached

    def _roll(self, month: str) -> None:
        if month != self._month:
            self._kg.clear()
            self._month = month

    def __len__(self) -> int:
        return len(self._kg)

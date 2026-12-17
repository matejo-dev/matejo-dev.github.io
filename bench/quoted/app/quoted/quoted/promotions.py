"""Temporary price reductions on a lane."""

from collections import defaultdict
from datetime import datetime

from quoted.model import Promotion


class Promotions:
    def __init__(self) -> None:
        self._by_lane: defaultdict[str, list[Promotion]] = defaultdict(list)

    def add(self, promotion: Promotion) -> None:
        self._by_lane[promotion.lane].append(promotion)

    def active(self, lane: str, now: datetime) -> list[Promotion]:
        return [promotion for promotion in self._by_lane[lane] if promotion.valid_to >= now]

    def __len__(self) -> int:
        return sum(len(promotions) for promotions in self._by_lane.values())

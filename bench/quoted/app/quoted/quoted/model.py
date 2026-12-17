"""What the service keeps in memory and what it answers with."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import NamedTuple


@dataclass(frozen=True, slots=True)
class Rate:
    lane: str
    per_kg: Decimal
    min_charge: Decimal
    revision: str
    effective: date
    source: str


@dataclass(frozen=True, slots=True)
class Promotion:
    lane: str
    factor: Decimal
    valid_to: datetime
    source: str


@dataclass(frozen=True, slots=True)
class Agreement:
    customer: str
    discount: Decimal
    source: str


class Tier(NamedTuple):
    name: str
    from_kg: int
    discount: Decimal


@dataclass(frozen=True, slots=True)
class QuoteRequest:
    id: str
    customer: str
    lane: str
    weight_kg: int


@dataclass(frozen=True, slots=True)
class Quote:
    id: str
    customer: str
    lane: str
    weight_kg: int
    amount: Decimal
    currency: str

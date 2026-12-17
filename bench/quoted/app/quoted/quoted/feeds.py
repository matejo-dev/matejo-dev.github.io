"""Reads the files the other systems hand over. A file is deleted once it is read."""

import json
from collections.abc import Iterator
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from quoted.model import Promotion, QuoteRequest, Rate


def handed_over(folder: Path) -> Iterator[dict]:
    """The documents waiting in ``folder``, oldest name first."""
    for path in sorted(folder.glob("*.json")):
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue  # still being written: the next pass reads it
        path.unlink()
        yield document


# The tariff desk exports every field as text.


def rate(document: dict) -> Rate:
    return Rate(
        lane=document["lane"],
        per_kg=Decimal(document["per_kg"]),
        min_charge=Decimal(document["min_charge"]),
        revision=document["revision"],
        effective=date.fromisoformat(document["effective"]),
        source=document["id"],
    )


def promotion(document: dict) -> Promotion:
    return Promotion(
        lane=document["lane"],
        factor=Decimal(document["factor"]),
        valid_to=datetime.fromisoformat(document["valid_to"]),
        source=document["id"],
    )


def request(document: dict) -> QuoteRequest:
    return QuoteRequest(
        id=document["id"],
        customer=document["customer"],
        lane=document["lane"],
        weight_kg=int(document["weight_kg"]),
    )

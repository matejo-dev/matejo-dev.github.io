"""Writes into <updates folder> what the tariff desk publishes when the service starts.

Kept outside the program's folder: the service deletes each file once it has applied
it, so after the start nothing of this is on disk any more.
"""

import json
import sys
from pathlib import Path

LANES = {  # lane: (first revision number, [(per_kg, effective), ...]), revisions arrive in order
    "MIL-HAM": (3, [("0.47", "2026-06-01"), ("0.52", "2026-12-01")]),
    "MIL-MUC": (5, [("0.38", "2026-03-01"), ("0.41", "2026-09-01"), ("0.44", "2026-12-01")]),
    "VRN-HAM": (11, [("0.55", "2026-07-01"), ("0.61", "2026-12-01")]),
    "VRN-RTM": (2, [("0.66", "2026-12-01")]),
    "BLQ-ANR": (6, [("0.59", "2026-05-01"), ("0.63", "2026-11-01")]),
    "BLQ-HAM": (14, [("0.57", "2026-10-01"), ("0.60", "2026-12-01")]),
    "TRN-LYS": (4, [("0.33", "2026-04-01"), ("0.36", "2026-12-01")]),
    "TRN-RTM": (7, [("0.71", "2026-08-01"), ("0.74", "2026-12-01")]),
    "GOA-BCN": (1, [("0.49", "2026-02-01"), ("0.51", "2026-07-01"), ("0.54", "2026-12-01")]),
    "CPH-HAM": (5, [("0.29", "2026-06-01"), ("0.31", "2026-12-01")]),
    "CPH-RTM": (3, [("0.46", "2026-12-01")]),
    "GOT-HAM": (8, [("0.21", "2026-07-01"), ("0.19", "2026-10-01"), ("0.58", "2026-12-01")]),
}
REDELIVERED = {("MIL-MUC", 6), ("TRN-RTM", 8)}  # sent a second time, right after the first
PROMOTIONS = [("MIL-HAM", "0.90"), ("BLQ-ANR", "0.85"), ("TRN-LYS", "0.92"), ("GOA-BCN", "0.88"), ("CPH-RTM", "0.90")]
CUSTOMERS = {  # customer: (discount as sales entered it, month-to-date kg)
    "ALBATROS": ("7.5", 118400),
    "BRENNER": ("0.04", 61250),
    "CALDERA": ("10", 302800),
    "DELTAFRUIT": ("6", 87900),
    "ELBWERK": ("0.08", 143300),
    "FJORDLINE": ("5", 52600),
    "GARDA": ("12.5", 271500),
    "HANSEATIC": ("9", 1094000),
    "NORDVIK": ("5", 41200),
}
FX = {"SEK": "11.24", "DKK": "7.46"}


def main(folder: Path) -> None:
    documents = []
    rounds = max(len(revisions) for _, revisions in LANES.values())
    for position in range(rounds):
        for lane, (first, revisions) in LANES.items():
            if position >= len(revisions):
                continue
            per_kg, effective = revisions[position]
            number = first + position
            update = {
                "kind": "rate",
                "lane": lane,
                "revision": str(number),
                "per_kg": per_kg,
                "min_charge": "45.00",
                "effective": effective,
            }
            documents.append(update)
            if (lane, number) in REDELIVERED:
                documents.append(dict(update))
    for lane, factor in PROMOTIONS:
        documents.append({"kind": "promotion", "lane": lane, "factor": factor, "valid_to": "2027-01-31T23:59:59+00:00"})
    for customer, (discount, kg) in CUSTOMERS.items():
        documents.append({"kind": "agreement", "customer": customer, "discount": discount})
        documents.append({"kind": "volume", "customer": customer, "kg": str(kg), "month": sys.argv[2]})
    for currency, per_eur in FX.items():
        documents.append({"kind": "fx", "currency": currency, "per_eur": per_eur})
    prefixes = {"rate": "RU", "promotion": "PR", "agreement": "AG", "volume": "VO", "fx": "FX"}
    for number, document in enumerate(documents, start=101):
        document["id"] = f"{prefixes[document['kind']]}-{number:04d}"
        (folder / f"{number:06d}.json").write_text(json.dumps(document), encoding="utf-8")
    print(len(documents))


main(Path(sys.argv[1]))

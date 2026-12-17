"""Plays the sales desk: drops one request file into <inbox> every <seconds>, until stopped."""

import json
import os
import random
import sys
import time
from pathlib import Path

TRAFFIC = {  # customer: the lanes it ships on
    "ALBATROS": ["MIL-HAM", "MIL-MUC", "VRN-HAM"],
    "BRENNER": ["VRN-HAM", "VRN-RTM", "MIL-MUC"],
    "CALDERA": ["BLQ-ANR", "BLQ-HAM", "MIL-HAM"],
    "DELTAFRUIT": ["GOA-BCN", "TRN-LYS"],
    "ELBWERK": ["MIL-HAM", "BLQ-HAM", "TRN-RTM"],
    "FJORDLINE": ["CPH-HAM", "CPH-RTM"],
    "GARDA": ["VRN-RTM", "TRN-RTM", "TRN-LYS"],
    "HANSEATIC": ["MIL-HAM", "VRN-HAM", "BLQ-HAM", "TRN-RTM"],
    "NORDVIK": ["GOT-HAM"],
}


def main(inbox: Path, seconds: float) -> None:
    pick = random.Random(20261217)
    customers = sorted(TRAFFIC)
    number = 0
    while True:
        number += 1
        customer = pick.choice(customers)
        request = {
            "id": f"Q-{number:06d}",
            "customer": customer,
            "lane": pick.choice(TRAFFIC[customer]),
            "weight_kg": pick.randrange(120, 2400, 20),
        }
        partial = inbox / f"{number:06d}.part"
        partial.write_text(json.dumps(request), encoding="utf-8")
        os.replace(partial, inbox / f"{number:06d}.json")
        time.sleep(seconds)


main(Path(sys.argv[1]), float(sys.argv[2]))

"""Writes the demo's 60 shipment requests into a spool directory (argv[1]).

The fault: SH-1051 follows SH-1038, but its order system writes the reference in lower case.
The gate's dictionary is case-sensitive, so SH-1051 waits for a booking that never comes under
that key. The file is deleted by the dispatcher once read, so after a run the request exists only
in the process.
"""
import json, os, random, sys

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
rng = random.Random(20261215)
skus = ["CHAIR-01", "CHAIR-02", "DESK-10", "DESK-12", "LAMP-03", "LAMP-05", "SHELF-20", "SHELF-22"]
carriers = ["northline", "parcelway", "fastfreight"]
follows = {1007: "SH-1004", 1013: "SH-1019", 1022: "SH-1021", 1030: "SH-1026", 1044: "SH-1041",
           1051: "sh-1038", 1056: "SH-1053"}
for n in range(1001, 1061):
    lines = [{"sku": rng.choice(skus), "quantity": rng.randint(1, 4)} for _ in range(rng.randint(1, 3))]
    req = {"id": f"SH-{n}", "customer": f"customer-{rng.randint(1, 40):02d}",
           "carrier": rng.choice(carriers), "lines": lines, "after": follows.get(n)}
    with open(os.path.join(out, f"{n - 1000:04d}.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(req, f, indent=2)
print("wrote 60 requests to", out)

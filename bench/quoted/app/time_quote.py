"""Times Quoter.quote for a NORDVIK request on the seeded book (same data as the bench)."""
import sys, time
from datetime import UTC, datetime
from pathlib import Path
sys.path.insert(0, ".")
from quoted.model import QuoteRequest
from quoted.service import Service

service = Service(Path.cwd())
service.take_updates()
request = QuoteRequest("Q-1", "NORDVIK", "GOT-HAM", 1400)
now = datetime.now(UTC)
N = 20000
best = None
for _ in range(5):
    started = time.perf_counter()
    for _ in range(N):
        service.quoter.quote(request, now)
    took = (time.perf_counter() - started) / N
    best = took if best is None else min(best, took)
print(f"Quoter.quote: {best * 1e6:.1f} microseconds per call (best of 5 x {N}), Python {sys.version.split()[0]}")

"""The loop: take what the tariff desk sent, then price what the sales desk asked."""

import json
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from quoted import feeds
from quoted.agreements import Agreements
from quoted.fx import FxTable, UnknownCurrency
from quoted.model import Tier
from quoted.promotions import Promotions
from quoted.quoting import Quoter
from quoted.tariff import RateBook, UnknownLane
from quoted.volumes import Volumes


class Service:
    def __init__(self, root: Path) -> None:
        settings = json.loads((root / "config" / "settings.json").read_text(encoding="utf-8"))
        currencies = json.loads((root / "config" / "customers.json").read_text(encoding="utf-8"))
        tiers = [Tier(t["name"], t["from_kg"], Decimal(t["discount"])) for t in settings["volume_tiers"]]
        self.poll_seconds = settings["poll_seconds"]
        self.updates = root / "updates"
        self.inbox = root / "inbox"
        self.rates = RateBook()
        self.promotions = Promotions()
        self.agreements = Agreements()
        self.volumes = Volumes(tiers)
        self.fx = FxTable()
        self.quoter = Quoter(self.rates, self.promotions, self.agreements, self.volumes, self.fx, currencies)

    def run(self) -> None:
        say("quoted started")
        while True:
            if self.take_updates():
                self.report()
            self.price_requests()
            time.sleep(self.poll_seconds)

    def take_updates(self) -> int:
        taken = 0
        for document in feeds.handed_over(self.updates):
            kind = document["kind"]
            if kind == "rate":
                self.rates.apply(feeds.rate(document))
            elif kind == "promotion":
                self.promotions.add(feeds.promotion(document))
            elif kind == "agreement":
                self.agreements.put(document["customer"], Decimal(document["discount"]), document["id"])
            elif kind == "volume":
                self.volumes.carry_over(document["customer"], int(document["kg"]), document["month"])
            elif kind == "fx":
                self.fx.put(document["currency"], Decimal(document["per_eur"]))
            else:
                say(f"update {document.get('id')} of unknown kind {kind!r} ignored")
                continue
            taken += 1
        return taken

    def report(self) -> None:
        rates = self.rates
        say(
            f"tariff: {len(rates)} lanes, {rates.applied} revisions applied, {rates.not_newer} not newer; "
            f"{len(self.promotions)} promotions; {len(self.agreements)} agreements; "
            f"{len(self.volumes)} volumes; {len(self.fx)} currencies"
        )

    def price_requests(self) -> None:
        for document in feeds.handed_over(self.inbox):
            request = feeds.request(document)
            try:
                quote = self.quoter.quote(request, datetime.now(UTC))
            except (UnknownLane, UnknownCurrency) as error:
                say(f"{request.id} {request.customer} rejected: no {type(error).__name__[7:].lower()} {error}")
                continue
            say(
                f"{quote.id} {quote.customer:<10} {quote.lane}  {quote.weight_kg:>5} kg  "
                f"{quote.amount:>10,.2f} {quote.currency}"
            )


def say(text: str) -> None:
    print(f"{datetime.now():%H:%M:%S} {text}", flush=True)

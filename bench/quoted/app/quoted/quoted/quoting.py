"""Turns a request into a price."""

from datetime import datetime
from decimal import Decimal

from quoted.agreements import Agreements
from quoted.fx import FxTable
from quoted.model import Quote, QuoteRequest
from quoted.promotions import Promotions
from quoted.tariff import RateBook
from quoted.volumes import Volumes

CENT = Decimal("0.01")


class Quoter:
    def __init__(
        self,
        rates: RateBook,
        promotions: Promotions,
        agreements: Agreements,
        volumes: Volumes,
        fx: FxTable,
        currencies: dict[str, str],
    ) -> None:
        self.rates = rates
        self.promotions = promotions
        self.agreements = agreements
        self.volumes = volumes
        self.fx = fx
        self.currencies = currencies

    def quote(self, request: QuoteRequest, now: datetime) -> Quote:
        rate = self.rates.current(request.lane)
        freight = max(rate.per_kg * request.weight_kg, rate.min_charge)
        promotions = self.promotions.active(request.lane, now)
        for promotion in promotions:
            freight *= promotion.factor
        agreement = self.agreements.for_customer(request.customer)
        tier = self.volumes.tier(request.customer)
        net = freight * (1 - agreement.discount - tier.discount)
        currency = self.currencies.get(request.customer, "EUR")
        amount = (net * self.fx.per_eur(currency)).quantize(CENT)
        self.volumes.add(request.customer, request.weight_kg, now)
        return Quote(request.id, request.customer, request.lane, request.weight_kg, amount, currency)

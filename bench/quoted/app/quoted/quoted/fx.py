"""Exchange rates, as units of a currency for one euro."""

from decimal import Decimal


class UnknownCurrency(Exception):
    pass


class FxTable:
    def __init__(self) -> None:
        self._per_eur: dict[str, Decimal] = {"EUR": Decimal(1)}

    def put(self, currency: str, per_eur: Decimal) -> None:
        self._per_eur[currency] = per_eur

    def per_eur(self, currency: str) -> Decimal:
        try:
            return self._per_eur[currency]
        except KeyError:
            raise UnknownCurrency(currency) from None

    def __len__(self) -> int:
        return len(self._per_eur)

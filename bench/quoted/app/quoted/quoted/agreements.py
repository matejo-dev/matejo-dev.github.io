"""What each customer negotiated."""

from decimal import Decimal

from quoted.model import Agreement

NO_AGREEMENT = Agreement(customer="", discount=Decimal(0), source="none")


class Agreements:
    def __init__(self) -> None:
        self._by_customer: dict[str, Agreement] = {}

    def put(self, customer: str, discount: Decimal, source: str) -> None:
        # Sales enters a discount as a percentage (12.5) or as a share (0.125).
        share = discount / 100 if discount > 1 else discount
        self._by_customer[customer] = Agreement(customer, share, source)

    def for_customer(self, customer: str) -> Agreement:
        return self._by_customer.get(customer, NO_AGREEMENT)

    def __len__(self) -> int:
        return len(self._by_customer)

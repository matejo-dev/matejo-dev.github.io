"""The rate in force on each lane."""

from quoted.model import Rate


class UnknownLane(Exception):
    pass


class RateBook:
    def __init__(self) -> None:
        self._rates: dict[str, Rate] = {}
        self.applied = 0
        self.not_newer = 0

    def apply(self, rate: Rate) -> bool:
        """Take a revision, unless the book already holds that one or a later one.

        The tariff desk delivers a revision again when it is not sure the first copy
        arrived, so the same revision can come twice.
        """
        current = self._rates.get(rate.lane)
        if current is not None and rate.revision <= current.revision:
            self.not_newer += 1
            return False
        self._rates[rate.lane] = rate
        self.applied += 1
        return True

    def current(self, lane: str) -> Rate:
        try:
            return self._rates[lane]
        except KeyError:
            raise UnknownLane(lane) from None

    def __len__(self) -> int:
        return len(self._rates)

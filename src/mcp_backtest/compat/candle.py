"""Candle state supplied by the execution context."""
from dataclasses import dataclass
from .series import at_shift

@dataclass(frozen=True)
class CandleState:
    bar: int
    timestamp: int
    closed: bool
    previous_timestamp: int | None = None

    @property
    def new_bar(self):
        return self.previous_timestamp is not None and self.timestamp > self.previous_timestamp

    @property
    def closed_shift(self):
        return 0 if self.closed else 1

    def value(self, values, shift=0):
        return at_shift(values,shift,bar=self.bar)

    def closed_value(self, values, offset=0):
        if offset < 0:
            raise ValueError("Invalid closed offset")
        return self.value(values,self.closed_shift+offset)

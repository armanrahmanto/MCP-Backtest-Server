"""Optional single-symbol account arithmetic; all money in deposit currency."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class MarginSpec:
    leverage: float
    contract_size: float
    mode: str = "notional"
    conversion_rate: float = 1.
    margin_per_lot: float = 0.
    hedge_mode: str = "gross"

    def __post_init__(self):
        if not all(isfinite(x) and x > 0 for x in
                   (self.leverage, self.contract_size, self.conversion_rate)):
            raise ValueError("Invalid margin specification")
        if self.mode not in ("notional", "forex", "fixed"):
            raise ValueError("Invalid margin mode")
        if not isfinite(self.margin_per_lot) or self.margin_per_lot < 0 or (
                self.mode == "fixed" and self.margin_per_lot == 0):
            raise ValueError("Invalid fixed margin")
        if self.hedge_mode not in ("gross", "larger_leg"):
            raise ValueError("Invalid hedge mode")

    def used_margin(self, buy_lots, sell_lots, price):
        if not all(isfinite(x) and x >= 0 for x in (buy_lots, sell_lots)) or not isfinite(price) or price <= 0:
            raise ValueError("Invalid exposure or quote")
        lots = buy_lots + sell_lots if self.hedge_mode == "gross" else max(buy_lots, sell_lots)
        unit = self.margin_per_lot if self.mode == "fixed" else (
            self.contract_size / self.leverage * (price if self.mode == "notional" else 1.))
        margin = lots * unit * self.conversion_rate
        if not isfinite(margin):
            raise ValueError("Nonfinite margin")
        return margin

@dataclass(frozen=True)
class AccountSnapshot:
    balance: float
    floating_pnl: float
    used_margin: float

    def __post_init__(self):
        if not all(map(isfinite, (self.balance, self.floating_pnl, self.used_margin))) or self.used_margin < 0:
            raise ValueError("Invalid account state")
        if not all(map(isfinite, (self.equity, self.free_margin))):
            raise ValueError("Nonfinite account state")

    @property
    def equity(self):
        return self.balance + self.floating_pnl

    @property
    def free_margin(self):
        return self.equity - self.used_margin

    @property
    def margin_level(self):
        return 100. * (self.equity / self.used_margin) if self.used_margin else None

    @property
    def ruined(self):
        return self.equity <= 0

    @property
    def can_open(self):
        """Evaluate projected state including entry commission and spread."""
        return not self.ruined and self.free_margin >= 0

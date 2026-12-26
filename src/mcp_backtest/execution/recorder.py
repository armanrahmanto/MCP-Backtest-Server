"""Opt-in observation of executed trade events; does not determine fills."""
from datetime import datetime, timezone
from math import isfinite
from operator import index
from copy import deepcopy
from json import dumps
from mcp_backtest.compat.trading import tick_pnl


class TradeRecorder:
    DETAIL_LIMIT = 100

    def __init__(self, spread, tick_size, tick_value, margin):
        self.spread, self.tick_size, self.tick_value = map(float,(spread,tick_size,tick_value))
        self.model = "sampled_ohlc_adverse_first_path" if margin else "sampled_entry_exit_close"
        self.time = self.last_time = None
        self.sequence = 0
        self.pending, self.active = {}, {}
        self.details, self.events = [], []
        self.count = self.event_count = 0
        self.rejected = self.cancelled = 0
        self.sides = {s: dict(trades=0, wins=0, losses=0, breakeven=0, net_pnl=0.) for s in ("buy", "sell")}
        self.exit_reasons = {}
        self.periods = {k: {p: {} for p in ("hour", "weekday", "month")} for k in ("entry", "exit")}
        self.holding = dict(count=0, total_seconds=0, min_seconds=None, max_seconds=None)
        self.excursions = dict(sum_mae_pnl=0., sum_mfe_pnl=0., min_mae_pnl=0., max_mfe_pnl=0.)

    def begin_bar(self, timestamp):
        if timestamp is not None:
            timestamp = index(timestamp)
            datetime.fromtimestamp(timestamp, timezone.utc)
            if self.last_time is not None and timestamp < self.last_time:
                raise ValueError("Recorder timestamps must be nondecreasing")
            self.last_time = timestamp
        self.time = timestamp

    @staticmethod
    def validate_context(signal, atr):
        if signal is not None and (not isinstance(signal, str) or len(signal) > 128):
            raise ValueError("Signal label must be a string of at most 128 characters")
        if atr is not None and (not isfinite(atr) or atr <= 0):
            raise ValueError("ATR must be finite and positive")

    def _seq(self):
        self.sequence += 1
        return self.sequence

    def submit(self, order, signal, atr):
        self.pending[order.ticket] = dict(ticket=order.ticket, side="buy" if order.side==1 else "sell",
            order_type=order.kind, lots=float(order.lots), requested_price=float(order.price),
            sl=None if order.sl is None else float(order.sl), tp=None if order.tp is None else float(order.tp),
            submitted_at=self.time, submitted_seq=self._seq(), signal=signal,
            atr_at_submission=None if atr is None else float(atr))

    def fill(self, ticket, price, commission):
        r = self.pending.pop(ticket)
        r.update(entry_price=float(price), filled_at=self.time, filled_seq=self._seq(),
                 entry_commission=float(commission), mae=0., mfe=0.,
                 mae_at=self.time, mfe_at=self.time)
        self.active[ticket] = r
        # Entry's executable close quote includes the fixed spread.
        self._observe(r, price-self.spread if r["side"]=="buy" else price+self.spread)

    def _observe(self, r, exit_quote):
        delta = float(exit_quote)-r["entry_price"]
        if r["side"] == "sell":
            delta = -delta
        if delta < r["mae"]:
            r["mae"], r["mae_at"] = delta, self.time
        if delta > r["mfe"]:
            r["mfe"], r["mfe_at"] = delta, self.time

    def mark(self, bid):
        for r in self.active.values():
            self._observe(r, bid if r["side"]=="buy" else bid+self.spread)

    def _event(self, ticket, kind, reason):
        r = self.pending.pop(ticket, None)
        self.event_count += 1
        seq = self._seq()
        if len(self.events) < self.DETAIL_LIMIT:
            self.events.append(dict(ticket=ticket, event=kind, reason=reason, timestamp=self.time,
                                    sequence=seq, order=r))

    def reject(self, ticket, reason):
        self.rejected += 1
        self._event(ticket, "rejected", reason)

    def cancel(self, ticket, reason):
        self.cancelled += 1
        self._event(ticket, "cancelled", reason)

    def _period(self, cohort, timestamp, net):
        d = datetime.fromtimestamp(timestamp, timezone.utc) if timestamp is not None else None
        keys = (str(d.hour), str(d.weekday()), f"{d.year:04d}-{d.month:02d}") if d else ("unknown",)*3
        for table, key in zip(self.periods[cohort].values(), keys):
            bucket = table.setdefault(key, dict(trades=0, net_pnl=0.))
            bucket["trades"] += 1
            bucket["net_pnl"] += net

    @staticmethod
    def _elapsed(start, end):
        return end-start if start is not None and end is not None else None

    def close(self, ticket, price, gross, commission, net, reason):
        r = self.active.pop(ticket)
        self._observe(r, price)
        mae, mfe = r.pop("mae"), r.pop("mfe")
        mae_pnl = tick_pnl(mae,r["lots"],self.tick_size,self.tick_value)
        mfe_pnl = tick_pnl(mfe,r["lots"],self.tick_size,self.tick_value)
        duration = self._elapsed(r["filled_at"], self.time)
        atr = r["atr_at_submission"] if r["order_type"]=="market" else None
        r.update(exit_price=float(price), exited_at=self.time, exited_seq=self._seq(),
                 exit_reason=reason, gross_pnl=float(gross), exit_commission=float(commission),
                 net_pnl=float(net), holding_seconds=duration,
                 mae_ticks=mae/self.tick_size, mfe_ticks=mfe/self.tick_size,
                 mae_pnl=mae_pnl, mfe_pnl=mfe_pnl,
                 mae_atr=mae/atr if atr else None, mfe_atr=mfe/atr if atr else None,
                 time_to_mae_seconds=self._elapsed(r["filled_at"],r["mae_at"]),
                 time_to_mfe_seconds=self._elapsed(r["filled_at"],r["mfe_at"]),
                 exit_efficiency=gross/mfe_pnl if mfe_pnl>0 else None,
                 giveback_pnl=mfe_pnl-gross)
        self.count += 1
        if len(self.details) < self.DETAIL_LIMIT:
            self.details.append(r)
        side = self.sides[r["side"]]
        side["trades"] += 1
        side["wins" if net>0 else "losses" if net<0 else "breakeven"] += 1
        side["net_pnl"] += net
        self.exit_reasons[reason] = self.exit_reasons.get(reason,0)+1
        self._period("entry",r["filled_at"],net)
        self._period("exit",self.time,net)
        if duration is not None:
            h = self.holding
            h["count"] += 1
            h["total_seconds"] += duration
            h["min_seconds"] = duration if h["min_seconds"] is None else min(h["min_seconds"],duration)
            h["max_seconds"] = duration if h["max_seconds"] is None else max(h["max_seconds"],duration)
        e = self.excursions
        e["sum_mae_pnl"] += mae_pnl
        e["sum_mfe_pnl"] += mfe_pnl
        e["min_mae_pnl"] = min(e["min_mae_pnl"],mae_pnl)
        e["max_mfe_pnl"] = max(e["max_mfe_pnl"],mfe_pnl)

    def report(self):
        """Exact aggregates; first 100 closed records and separate order events."""
        h = dict(self.holding)
        h["mean_seconds"] = h["total_seconds"]/h["count"] if h["count"] else None
        e = dict(self.excursions)
        for name in ("mae","mfe"):
            e["mean_"+name+"_pnl"] = e["sum_"+name+"_pnl"]/self.count if self.count else None
        result = deepcopy(dict(model=self.model, tick_size=self.tick_size, closed_count=self.count,
            details=self.details, details_truncated=self.count>len(self.details),
            events=self.events, events_truncated=self.event_count>len(self.events),
            rejected_orders=self.rejected, cancelled_orders=self.cancelled,
            risk_closed_tickets=self.exit_reasons.get("stop_out",0)+self.exit_reasons.get("account_ruin",0),
            open_count=len(self.active), pending_count=len(self.pending),
            by_side=self.sides, exit_reasons=self.exit_reasons, periods_utc=self.periods,
            holding=h, excursions=e))
        dumps(result, allow_nan=False)
        return result

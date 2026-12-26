"""Streaming observed account statistics and bounded curve samples."""
from json import dumps
from math import isfinite
from operator import index


class _Series:
    def __init__(self, initial):
        self.initial = self.final = self.peak = self.minimum = initial
        self.max_drawdown = self.max_relative_drawdown_pct = 0.

    def observe(self, value, prefix, changed):
        self.final = value
        if value > self.peak:
            self.peak = value
            changed.append(prefix+"_peak")
        if value < self.minimum:
            self.minimum = value
            changed.append(prefix+"_minimum")
        dd = self.peak-value
        pct = 100*(dd/self.peak)
        if dd > self.max_drawdown:
            self.max_drawdown = dd
            changed.append(prefix+"_max_drawdown")
        if pct > self.max_relative_drawdown_pct:
            self.max_relative_drawdown_pct = pct
            changed.append(prefix+"_max_relative_drawdown")
        return dd,pct

    def report(self):
        return dict(initial=self.initial, final=self.final, peak=self.peak, minimum=self.minimum,
                    absolute_drawdown=max(0.,self.initial-self.minimum),
                    max_drawdown=self.max_drawdown,
                    max_relative_drawdown_pct=self.max_relative_drawdown_pct)


class AccountReporter:
    """Observe existing marks/risk snapshots; no account or price calculations rerun."""
    COLUMNS = ("sequence","timestamp","balance","equity","balance_drawdown","balance_drawdown_pct",
               "equity_drawdown","equity_drawdown_pct","used_margin","free_margin","margin_level",
               "deposit_load_pct","risk_closed","ruin")
    SAMPLE_LIMIT = 900
    RISK_LIMIT = 64

    def __init__(self, initial_balance, margin_enabled=False):
        initial = float(initial_balance)
        if not isfinite(initial) or initial <= 0:
            raise ValueError("Initial balance must be finite and positive")
        self.margin_enabled = margin_enabled
        self.balance,self.equity = _Series(initial),_Series(initial)
        self.time = self.last_time = None
        self.count,self.stride = 0,1
        self.samples,self.risk_samples,self.pins = [],[],{}
        self.risk_events = 0
        self.margin = dict(max_used_margin=None,min_free_margin=None,min_margin_level=None,max_deposit_load_pct=None)
        self.observe(initial,initial,0. if margin_enabled else None)
        self.pins["start"] = self.pins["end"]

    def begin_bar(self, timestamp):
        if timestamp is not None:
            timestamp = index(timestamp)
            if self.last_time is not None and timestamp < self.last_time:
                raise ValueError("Account timestamps must be nondecreasing")
            self.last_time = timestamp
        self.time = timestamp

    def balance_change(self, balance):
        # Individual realized balance mutations, even between equity marks.
        if balance != self.balance.final:
            self.observe(balance,None)

    def observe(self, balance, equity, used_margin=None, *, risk_closed=False, ruin=False):
        balance=float(balance)
        equity=None if equity is None else float(equity)
        used_margin=None if used_margin is None else float(used_margin)
        changed=[]
        bd,bp=self.balance.observe(balance,"balance",changed)
        ed=ep=free=level=load=None
        if equity is not None:
            ed,ep=self.equity.observe(equity,"equity",changed)
            if used_margin is not None:
                free=equity-used_margin
                level=100*(equity/used_margin) if used_margin>0 else None
                load=100*(used_margin/equity) if equity>0 else None
                for key,val,want_max in (("max_used_margin",used_margin,True),("min_free_margin",free,False),
                                          ("min_margin_level",level,False),("max_deposit_load_pct",load,True)):
                    old=self.margin[key]
                    if val is not None and (old is None or (val>old if want_max else val<old)):
                        self.margin[key]=val
                        changed.append(key)
        row=(self.count,self.time,balance,equity,bd,bp,ed,ep,used_margin,free,level,load,risk_closed,ruin)
        self.count+=1
        self.pins["end"]=row
        for key in changed:
            self.pins[key]=row
        if risk_closed or ruin:
            self.risk_events+=1
            if len(self.risk_samples)<self.RISK_LIMIT:
                self.risk_samples.append(row)
            if risk_closed:
                self.pins.setdefault("first_stop_out",row)
            if ruin:
                self.pins.setdefault("first_ruin",row)
        if row[0]%self.stride==0:
            self.samples.append(row)
            if len(self.samples)>self.SAMPLE_LIMIT:
                self.stride*=2
                self.samples=[p for p in self.samples if p[0]%self.stride==0]

    def report(self, summary):
        """Use the unmodified Broker.summary() for realized net and risk counters."""
        b,e=self.balance.report(),self.equity.report()
        stop=self.pins.get("first_stop_out")
        ruin=self.pins.get("first_ruin")
        account=dict(model="sampled_ohlc_adverse_first_path" if self.margin_enabled else "marked_equity_not_intrabar",
                     balance=b,equity=e,margin_enabled=self.margin_enabled,
                     recovery_factor=summary["net_profit"]/e["max_drawdown"] if e["max_drawdown"] else None,
                     equity_return_pct=100*(e["final"]-e["initial"])/e["initial"],
                     floating_pnl=e["final"]-b["final"],
                     rejected_orders=summary.get("rejected_orders"),stop_out_count=summary.get("stop_out_count"),
                     account_ruin=summary.get("account_ruin"),
                     first_stop_out_at=stop[1] if stop else None,first_ruin_at=ruin[1] if ruin else None,
                     **self.margin)
        points=sorted({p[0]:p for p in (*self.samples,*self.risk_samples,*self.pins.values())}.values())
        curve=dict(columns=self.COLUMNS,points=points,observations=self.count,
                   returned=len(points),truncated=len(points)<self.count,stride=self.stride,
                   risk_events=self.risk_events,
                   risk_events_omitted=self.risk_events-sum(p[-2] or p[-1] for p in points),
                   pinned={k:p[0] for k,p in self.pins.items()})
        result=dict(account=account,curves=curve)
        dumps(result,allow_nan=False)
        return result

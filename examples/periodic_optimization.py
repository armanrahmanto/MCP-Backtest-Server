"""Optimize periodic execution example; not a trading recommendation."""
from mcp_backtest.research.optimization import optimize
from mcp_backtest.execution import Broker

def strategy(data, params):
    b=Broker(**params["broker"])
    period=int(params["period"])
    if period<2: raise ValueError("period must be >=2")
    ticket=None
    for i,(o,h,l,c) in enumerate(zip(data["open"],data["high"],data["low"],data["close"],strict=True)):
        b.bar(float(o),float(h),float(l),float(c))
        if i%period==0:
            ticket=b.send(1,"market",float(params.get("lots",1)))
        elif i%period==period//2 and ticket is not None:
            b.close(ticket)
            ticket=None
    if ticket is not None: b.close(ticket)
    return b.summary()

def research(data, params):
    return optimize(strategy,data,params["base"],params["grid"],
                    metric=params.get("metric","net_profit"),
                    train_fraction=params.get("train_fraction",.7),
                    maximize=params.get("maximize",True))

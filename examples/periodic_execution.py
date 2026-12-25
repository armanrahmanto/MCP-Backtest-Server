"""Example only: periodic entry/exit, not a trading recommendation."""
from mcp_backtest.execution import Broker

def research(data, params):
    b=Broker(**params["broker"])
    period=int(params.get("period",100))
    lots=float(params.get("lots",1))
    if period<2: raise ValueError("period must be >=2")
    ticket=None
    for i,(o,h,l,c) in enumerate(zip(data["open"],data["high"],data["low"],data["close"],strict=True)):
        b.bar(float(o),float(h),float(l),float(c))
        if i%period==0:
            ticket=b.send(1,"market",lots)
        elif i%period==period//2 and ticket is not None:
            b.close(ticket)
            ticket=None
    if ticket is not None: b.close(ticket)
    return {"candles":i+1 if len(data["close"]) else 0,"trades":len(b.closed),
            "balance":b.balance,"equity":b.equity,"drawdown":b.drawdown,
            "price_model":"bid_ohlc_fixed_spread","execution":"close_market_conservative_intrabar"}

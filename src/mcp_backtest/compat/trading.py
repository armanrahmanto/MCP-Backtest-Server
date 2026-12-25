"""Broker-supplied symbol arithmetic; no implicit pip conversion."""
from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING, ROUND_HALF_UP

def positive(value):
    d = Decimal(str(value))
    if not d.is_finite() or d <= 0:
        raise ValueError("Expected positive finite value")
    return d

def normalize_price(price,tick_size,mode="nearest"):
    tick = positive(tick_size)
    p = Decimal(str(price))
    if not p.is_finite():
        raise ValueError("Invalid price")
    rounding = {"nearest":ROUND_HALF_UP,"down":ROUND_FLOOR,"up":ROUND_CEILING}[mode]
    return float((p/tick).to_integral_value(rounding=rounding)*tick)

def normalize_lots(lots,minimum,maximum,step):
    lo,hi,s = map(positive,(minimum,maximum,step))
    v = Decimal(str(lots))
    if not v.is_finite() or v < 0 or hi < lo:
        raise ValueError("Invalid volume")
    if v < lo:
        return 0.
    return float(lo+((min(v,hi)-lo)/s).to_integral_value(rounding=ROUND_FLOOR)*s)

def points_to_price(points,point):
    return float(Decimal(str(points))*positive(point))

def tick_pnl(price_delta,lots,tick_size,tick_value):
    return float(Decimal(str(price_delta))/positive(tick_size)*positive(tick_value)*Decimal(str(lots)))

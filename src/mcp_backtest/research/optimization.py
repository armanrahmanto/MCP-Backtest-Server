"""Bounded chronological holdout optimization for independent research runs."""
from itertools import product
from math import isfinite, prod

def optimize(research, data, params, grid, metric="net_profit", train_fraction=.7, maximize=True):
    if not .5 <= train_fraction <= .9:
        raise ValueError("Invalid training fraction")
    if not grid or any(not isinstance(v,(list,tuple)) or not v for v in grid.values()):
        raise ValueError("Invalid parameter grid")
    count = prod(map(len,grid.values()))
    if count > 32:
        raise ValueError("Maximum 32 combinations")
    n = len(data["close"])
    cut = int(n*train_fraction)
    if cut < 2 or n-cut < 2 or any(len(v)!=n for v in data.values()):
        raise ValueError("Invalid dataset split")
    train = {k:v[:cut] for k,v in data.items()}
    test = {k:v[cut:] for k,v in data.items()}
    rows = []
    for values in product(*grid.values()):
        candidate = {**params, **dict(zip(grid,values))}
        result = research(train,candidate)
        score = result.get(metric)
        if not isinstance(score,(int,float)) or isinstance(score,bool) or not isfinite(score):
            raise ValueError("Invalid optimization metric")
        rows.append(dict(params=dict(zip(grid,values)),score=score))
    rows.sort(key=lambda r:r["score"],reverse=maximize)
    best = {**params,**rows[0]["params"]}
    return dict(schema_version=1,metric=metric,maximize=maximize,
                train_candles=cut,test_candles=n-cut,combinations=count,
                ranking=rows,best_params=best,train=research(train,best),
                test=research(test,best),split="chronological_cold_start")

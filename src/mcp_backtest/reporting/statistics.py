"""Closed-trade statistics in deposit currency, in close-record order."""
from math import isfinite


def standard_statistics(closed, initial_balance):
    """Consume legacy (ticket, entry, exit, net P/L) records once.

    Loss amounts are signed except gross_loss and the win/loss ratio.
    Zero P/L breaks streaks. Undefined averages and ratios are None.
    ROI is realized, not equity return. The input is not modified.
    """
    if not isfinite(initial_balance) or initial_balance <= 0:
        raise ValueError("Initial balance must be finite and positive")

    counts = {1: 0, -1: 0}
    totals = {1: 0.0, -1: 0.0}
    largest = {1: None, -1: None}
    runs = {1: 0, -1: 0}
    longest = {1: 0, -1: 0}
    cumulative = {1: 0.0, -1: 0.0}
    n = run_side = run_count = 0
    run_amount = 0.0

    for _, _, _, pnl in closed:
        pnl = float(pnl)
        if not isfinite(pnl):
            raise ValueError("Trade P/L must be finite")
        n += 1
        side = 1 if pnl > 0 else -1 if pnl < 0 else 0
        if side != run_side:
            run_side, run_count, run_amount = side, 0, 0.0
            if side:
                runs[side] += 1
        if not side:
            continue
        counts[side] += 1
        totals[side] += pnl
        if largest[side] is None or side * pnl > side * largest[side]:
            largest[side] = pnl
        run_count += 1
        run_amount += pnl
        longest[side] = max(longest[side], run_count)
        if side * run_amount > side * cumulative[side]:
            cumulative[side] = run_amount

    wins, losses = counts[1], counts[-1]
    profit, loss = totals[1], -totals[-1]
    net = profit - loss
    avg_win = profit / wins if wins else None
    avg_loss = -loss / losses if losses else None
    result = dict(
        trades=n, wins=wins, losses=losses, breakeven=n-wins-losses,
        gross_profit=profit, gross_loss=loss if losses else 0.0, net_profit=net,
        profit_factor=profit/loss if losses else None,
        win_rate=100*wins/n if n else None,
        expected_payoff=net/n if n else None,
        realized_roi_pct=net/initial_balance*100,
        largest_win=largest[1], largest_loss=largest[-1],
        average_win=avg_win, average_loss=avg_loss,
        average_win_loss_ratio=avg_win/abs(avg_loss) if wins and losses else None,
        max_consecutive_wins=longest[1], max_consecutive_losses=longest[-1],
        mean_consecutive_wins=wins/runs[1] if runs[1] else None,
        mean_consecutive_losses=losses/runs[-1] if runs[-1] else None,
        max_cumulative_win_streak=cumulative[1],
        max_cumulative_loss_streak=cumulative[-1],
    )
    if not all(v is None or isfinite(v) for v in result.values()):
        raise ValueError("Nonfinite statistics")
    return result

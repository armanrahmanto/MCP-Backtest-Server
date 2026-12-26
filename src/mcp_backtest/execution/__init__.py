"""Offline single-symbol hedging simulator; OHLC is Bid, spread is fixed."""
from dataclasses import dataclass
from math import isfinite
from .account import MarginSpec, AccountSnapshot
from .recorder import TradeRecorder
from mcp_backtest.reporting.curves import AccountReporter
from mcp_backtest.compat.trading import tick_pnl, normalize_price, normalize_lots

@dataclass(frozen=True)
class Order:
    ticket: int
    side: int
    kind: str
    lots: float
    price: float
    sl: float | None = None
    tp: float | None = None

class Broker:
    def __init__(self, balance, spread, tick_size, tick_value, commission=0, min_lot=None, max_lot=None, lot_step=None, margin_spec=None, stop_out_level=50., stop_out_mode='percent', record_trades=False, record_account=False):
        if not all(map(isfinite,(balance,spread,tick_size,tick_value,commission))) or min(balance,tick_size,tick_value)<=0 or min(spread,commission)<0:
            raise ValueError("Invalid broker parameters")
        self.initial_balance=balance
        self.balance=self.equity=self.peak=balance
        self.drawdown=0.
        self.spread,self.tick_size,self.tick_value,self.commission=spread,tick_size,tick_value,commission
        self.pending,self.positions,self.closed={}, {}, []
        if margin_spec is not None and not isinstance(margin_spec, MarginSpec):
            raise ValueError('Invalid margin specification')
        self.margin_spec=margin_spec
        if stop_out_mode not in ('percent','money') or not isfinite(stop_out_level) or stop_out_level<0:
            raise ValueError("Invalid stop out")
        self.stop_out_level,self.stop_out_mode=stop_out_level,stop_out_mode
        self.rejected_orders=0
        self.stop_out_count=0
        self.account_ruin=False
        self.min_equity=balance
        self.ticket=0
        self.bid=None
        self.trade_recorder=TradeRecorder(spread,tick_size,tick_value,margin_spec is not None) if record_trades else None
        self.account_reporter=AccountReporter(balance,margin_spec is not None) if record_account else None
        self.lot_spec=(min_lot,max_lot,lot_step)
        if any(x is not None for x in self.lot_spec):
            if any(x is None for x in self.lot_spec): raise ValueError('Incomplete lot specification')
            normalize_lots(min_lot,*self.lot_spec)

    def send(self, side, kind, lots, price=0., sl=None, tp=None, *, signal=None, atr=None):
        if side not in (-1,1) or kind not in ("market","stop","limit") or not isfinite(lots) or lots<=0:
            raise ValueError("Invalid order")
        if not all(isfinite(x) for x in (price,sl,tp) if x is not None):
            raise ValueError("Invalid price")
        if self.lot_spec[0] is not None and abs(normalize_lots(lots,*self.lot_spec)-lots)>1e-10:
            raise ValueError("Invalid lot step or range")
        for p in (price if kind!="market" else None,sl,tp):
            if p is not None and abs(normalize_price(p,self.tick_size)-p)>self.tick_size*1e-8:
                raise ValueError("Invalid tick alignment")
        if kind=="market":
            if self.bid is None: raise ValueError("No quote")
            price=self.bid+(self.spread if side==1 else 0)
        if (sl is not None and side*(price-sl)<=0) or (tp is not None and side*(tp-price)<=0):
            raise ValueError("Invalid stops")
        if kind!="market" and self.bid is not None:
            quote=self.bid+(self.spread if side==1 else 0)
            if side*(price-quote)*(1 if kind=="stop" else -1)<=0:
                raise ValueError("Invalid pending price")
        if self.trade_recorder is not None:
            self.trade_recorder.validate_context(signal,atr)
        if self.margin_spec is not None and self.account_ruin:
            self.rejected_orders+=1
            if self.trade_recorder is not None:
                self.trade_recorder.reject(None,'account_ruin')
            return -1
        self.ticket+=1
        order=Order(self.ticket,side,kind,lots,price,sl,tp)
        if self.trade_recorder is not None:
            self.trade_recorder.submit(order,signal,atr)
        if kind=="market":
            if not self._fill(order,price): return -1
        else: self.pending[order.ticket]=order
        if self.bid is not None: self._mark()
        return order.ticket

    def account_snapshot(self, bid=None, candidate=None):
        if self.margin_spec is None:
            raise ValueError("Margin simulation disabled")
        bid=self.bid if bid is None else bid
        positions=list(self.positions.values())
        balance=self.balance
        if candidate is not None:
            o,price=candidate
            positions.append(candidate)
            balance-=self.commission*o.lots
        if not positions:
            return AccountSnapshot(balance,0.,0.)
        if bid is None:
            raise ValueError("No quote")
        buy=sum(o.lots for o,_ in positions if o.side==1)
        sell=sum(o.lots for o,_ in positions if o.side==-1)
        floating=sum(self._pnl(o,p,bid+(self.spread if o.side==-1 else 0)) for o,p in positions)
        return AccountSnapshot(balance,floating,self.margin_spec.used_margin(buy,sell,bid))

    def _fill(self,o,price):
        if self.margin_spec is not None:
            bid=price-(self.spread if o.side==1 else 0)
            if self.account_ruin or not self.account_snapshot(bid,(o,price)).can_open:
                self.rejected_orders+=1
                if self.trade_recorder is not None:
                    self.trade_recorder.reject(o.ticket,'account_ruin' if self.account_ruin else 'insufficient_margin')
                return False
        self.positions[o.ticket]=(o,price)
        self.balance-=self.commission*o.lots
        if self.account_reporter is not None:
            self.account_reporter.balance_change(self.balance)
        if self.trade_recorder is not None:
            self.trade_recorder.fill(o.ticket,price,self.commission*o.lots)
        return True

    def cancel(self,ticket):
        del self.pending[ticket]
        if self.trade_recorder is not None:
            self.trade_recorder.cancel(ticket,'manual')

    def _pnl(self,o,entry,exit):
        return tick_pnl((exit-entry)*o.side,o.lots,self.tick_size,self.tick_value)

    def _close(self,ticket,price,reason='manual'):
        o,entry=self.positions.pop(ticket)
        gross=self._pnl(o,entry,price)
        pnl=gross-self.commission*o.lots
        self.balance+=pnl
        if self.account_reporter is not None:
            self.account_reporter.balance_change(self.balance)
        self.closed.append((ticket,entry,price,pnl-self.commission*o.lots))
        if self.trade_recorder is not None:
            self.trade_recorder.close(ticket,price,gross,self.commission*o.lots,self.closed[-1][3],reason)

    def close(self,ticket):
        o,_=self.positions[ticket]
        self._close(ticket,self.bid+(self.spread if o.side==-1 else 0))
        self._mark()

    def _risk(self,bid):
        if self.margin_spec is None:
            return
        a=self.account_snapshot(bid)
        self.min_equity=min(self.min_equity,a.equity)
        self.peak=max(self.peak,a.equity)
        self.drawdown=max(self.drawdown,self.peak-a.equity)
        if self.account_reporter is not None:
            self.account_reporter.observe(a.balance,a.equity,a.used_margin,ruin=a.ruined and not self.account_ruin)
        self.account_ruin=self.account_ruin or a.ruined
        while self.positions:
            level=a.margin_level if self.stop_out_mode=='percent' else a.free_margin
            if not self.account_ruin and (level is None or level>self.stop_out_level):
                break
            t=min(self.positions,key=lambda t: (
                self._pnl(*self.positions[t],bid+(self.spread if self.positions[t][0].side==-1 else 0)),t))
            o,_=self.positions[t]
            self._close(t,bid+(self.spread if o.side==-1 else 0),'account_ruin' if self.account_ruin else 'stop_out')
            self.stop_out_count+=1
            a=self.account_snapshot(bid)
            self.min_equity=min(self.min_equity,a.equity)
            self.drawdown=max(self.drawdown,self.peak-a.equity)
            if self.account_reporter is not None:
                self.account_reporter.observe(a.balance,a.equity,a.used_margin,risk_closed=True,ruin=a.ruined and not self.account_ruin)
            self.account_ruin=self.account_ruin or a.ruined
        if self.account_ruin:
            if self.trade_recorder is not None:
                for t in self.pending:
                    self.trade_recorder.cancel(t,'account_ruin')
            self.pending.clear()

    def _mark(self):
        self._risk(self.bid)
        if self.trade_recorder is not None:
            self.trade_recorder.mark(self.bid)
        self.equity=self.balance+sum(self._pnl(o,p,self.bid+(self.spread if o.side==-1 else 0)) for o,p in self.positions.values())
        self.peak=max(self.peak,self.equity)
        self.drawdown=max(self.drawdown,self.peak-self.equity)
        if self.account_reporter is not None and self.margin_spec is None:
            self.account_reporter.observe(self.balance,self.equity)

    def summary(self):
        profits=[p for _,_,_,p in self.closed]
        n=len(profits)
        gross_profit=sum(p for p in profits if p>0)
        gross_loss=-sum(p for p in profits if p<0)
        wins=sum(p>0 for p in profits)
        losses=sum(p<0 for p in profits)
        net=gross_profit-gross_loss
        result=dict(schema_version=1,initial_balance=self.initial_balance,
                    balance=self.balance,equity=self.equity,trades=n,
                    wins=wins,losses=losses,breakeven=n-wins-losses,
                    gross_profit=gross_profit,gross_loss=gross_loss,net_profit=net,
                    profit_factor=gross_profit/gross_loss if gross_loss else None,
                    win_rate=100*wins/n if n else None,
                    expected_payoff=net/n if n else None,
                    drawdown=self.drawdown,open_positions=len(self.positions),
                    pending_orders=len(self.pending),
                    drawdown_model="marked_equity_not_intrabar")
        if self.margin_spec is not None:
            a=self.account_snapshot()
            result.update(floating_pnl=a.floating_pnl,used_margin=a.used_margin,
                          free_margin=a.free_margin,margin_level=a.margin_level,
                          leverage=self.margin_spec.leverage,rejected_orders=self.rejected_orders,
                          stop_out_count=self.stop_out_count,account_ruin=self.account_ruin,
                          min_equity=self.min_equity,
                          drawdown_model='sampled_ohlc_adverse_first_path')
        return result

    def _quote(self,bid):
        self.bid=bid
        # Existing exits precede pending activation at the same quote.
        for t,(o,_) in list(self.positions.items()):
            q=bid+(self.spread if o.side==-1 else 0)
            if ((o.sl is not None and o.side*(q-o.sl)<=0) or
                    (o.tp is not None and o.side*(q-o.tp)>=0)):
                self._close(t,q,'sl' if o.sl is not None and o.side*(q-o.sl)<=0 else 'tp')
        self._mark()
        for t,o in list(self.pending.items()):
            if t not in self.pending:
                continue
            q=bid+(self.spread if o.side==1 else 0)
            if o.side*(q-o.price)*(1 if o.kind=="stop" else -1)>=0:
                del self.pending[t]
                if self._fill(o,q):
                    exit_quote=bid+(self.spread if o.side==-1 else 0)
                    if ((o.sl is not None and o.side*(exit_quote-o.sl)<=0) or
                            (o.tp is not None and o.side*(exit_quote-o.tp)>=0)):
                        self._close(t,exit_quote,'sl' if o.sl is not None and o.side*(exit_quote-o.sl)<=0 else 'tp')
                    self._mark()

    def _segment(self,end):
        # Walk crossed order levels and account-risk thresholds in price order.
        while self.bid != end:
            start=self.bid
            direction=1 if end>start else -1
            levels=[end]
            for o in self.pending.values():
                levels.append(o.price-(self.spread if o.side==1 else 0))
            for o,_ in self.positions.values():
                levels.extend(p-(self.spread if o.side==-1 else 0)
                              for p in (o.sl,o.tp) if p is not None)
            if self.positions:
                a,b=self.account_snapshot(start),self.account_snapshot(end)
                def risk_value(x):
                    if self.stop_out_mode=="money":
                        return x.free_margin-self.stop_out_level
                    return x.equity-x.used_margin*self.stop_out_level/100.
                for v,w in ((a.equity,b.equity),(risk_value(a),risk_value(b))):
                    if v>0 and w<=0:
                        crossing=start+(end-start)*v/(v-w)
                        # Move one representable quote beyond the threshold.
                        from math import nextafter
                        levels.append(nextafter(crossing,end))
            target=min((p for p in levels if 0<direction*(p-start)<=direction*(end-start)),
                       key=lambda p: direction*(p-start))
            self._quote(target)

    def _margin_bar(self,open,high,low,close):
        if not self.positions and not self.pending:
            self.bid=close
            self._mark()
            return
        self._quote(open)
        # Deterministic adverse-first path for exposure at the open.
        low_first=self.account_snapshot(low).equity<=self.account_snapshot(high).equity
        for target in ((low,high,close) if low_first else (high,low,close)):
            self._segment(target)

    def bar(self,open,high,low,close, *, timestamp=None):
        if not all(map(isfinite,(open,high,low,close))) or low>min(open,close) or high<max(open,close):
            raise ValueError("Invalid OHLC")
        if self.trade_recorder is not None:
            self.trade_recorder.begin_bar(timestamp)
        if self.account_reporter is not None:
            self.account_reporter.begin_bar(timestamp)
        if self.margin_spec is not None:
            self._margin_bar(open,high,low,close)
            return
        # Conservative candle policy: SL wins; new intrabar entries cannot
        # claim TP on the entry candle unless filled at its open.
        new=set()
        for t,o in list(self.pending.items()):
            s=self.spread if o.side==1 else 0
            a,h,l=open+s,high+s,low+s
            upward=(o.side==1)==(o.kind=="stop")
            if (h>=o.price if upward else l<=o.price):
                gap=(a>=o.price if upward else a<=o.price)
                filled=self._fill(o,a if gap else o.price)
                del self.pending[t]
                if filled and not gap: new.add(t)
        for t,(o,entry) in list(self.positions.items()):
            s=self.spread if o.side==-1 else 0
            a,h,l=open+s,high+s,low+s
            sl=o.sl is not None and (l<=o.sl if o.side==1 else h>=o.sl)
            tp=o.tp is not None and (h>=o.tp if o.side==1 else l<=o.tp)
            if t not in new and o.sl is not None and o.side*(a-o.sl)<=0:
                self._close(t,a,'sl')
            elif t not in new and o.tp is not None and o.side*(a-o.tp)>=0:
                self._close(t,a,'tp')
            elif sl:
                price=o.sl if t in new else (min(a,o.sl) if o.side==1 else max(a,o.sl))
                self._close(t,price,'sl')
            elif tp and t not in new:
                self._close(t,max(a,o.tp) if o.side==1 else min(a,o.tp),'tp')
        self.bid=close
        self._mark()

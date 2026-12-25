from mcp_backtest.execution import Broker, MarginSpec, AccountSnapshot

def research(data, params):
    results={}
    def check(name, fn):
        try:
            fn()
            results[name]="PASS"
        except Exception as e:
            results[name]=type(e).__name__+": "+str(e)
    def broker(balance=100, **kw):
        return Broker(balance,0,1,1,margin_spec=MarginSpec(10,1,mode="fixed",margin_per_lot=20),**kw)
    def arithmetic():
        a=AccountSnapshot(100,-20,40)
        assert (a.equity,a.free_margin,a.margin_level)==(80,40,200)
        assert MarginSpec(100,100).used_margin(.01,0,2700)==27
        assert MarginSpec(100,100,hedge_mode="larger_leg").used_margin(.01,.02,2700)==54
    def reject():
        b=broker(); b.bar(100,100,100,100)
        assert b.send(1,"market",6)==-1
        assert b.balance==100 and not b.positions
        b.send(1,"stop",6,110); b.bar(100,120,90,100)
        assert b.rejected_orders==2 and not b.positions and not b.pending
    def stopout():
        b=broker(); b.bar(100,100,100,100); b.send(1,"market",2)
        b.bar(100,120,40,110)
        assert b.stop_out_count==1 and abs(b.balance-20)<1e-8, b.summary()
    def ruin():
        b=broker(); b.bar(100,100,100,100); b.send(1,"market",2)
        b.bar(40,120,30,110)
        assert b.account_ruin and b.balance==-20 and b.send(1,"market",1)==-1
    def gap_sl():
        b=broker(); b.bar(100,100,100,100); b.send(1,"limit",1,90,sl=80)
        b.bar(70,75,70,75)
        assert not b.positions and len(b.closed)==1, b.summary()
    def legacy():
        b=Broker(100,0,1,1); b.bar(100,100,100,100); b.send(1,"market",6)
        assert len(b.positions)==1 and "used_margin" not in b.summary()
    for name,fn in [("arithmetic",arithmetic),("rejection",reject),("intrabar_stopout",stopout),("gap_ruin",ruin),("gap_pending_sl",gap_sl),("legacy",legacy)]:
        check(name,fn)
    def costs():
        b=Broker(100,2,1,1,commission=1,margin_spec=MarginSpec(10,1,mode="fixed",margin_per_lot=20))
        b.bar(100,100,100,100)
        assert b.send(1,"market",5)==-1
        t=b.send(1,"market",2)
        assert b.balance==98 and b.equity==94
        b.close(t)
        assert b.balance==92
    def hedge():
        b=broker(); b.bar(100,100,100,100)
        t=b.send(1,"market",2); u=b.send(-1,"market",1)
        b._segment(20)
        assert b.stop_out_count==1 and t not in b.positions and u in b.positions, b.summary()
        b._segment(100)
        assert b.stop_out_count==2 and not b.positions, b.summary()
    def final_gap():
        b=broker(); b.bar(100,100,100,100); b.send(1,"limit",1,90,sl=80)
        b.bar(70,70,70,70)
        assert not b.positions and len(b.closed)==1
    for name,fn in [("costs",costs),("hedge",hedge),("final_gap",final_gap)]:
        check(name,fn)
    return results


def test_account_margin():
    results=research(None,{})
    assert all(v=='PASS' for v in results.values()), results

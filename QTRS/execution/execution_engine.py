
########## 交易执行引擎 ##########
from datetime import datetime

class ExecutionEngine:
    def __init__(self):
        self.brokers = {
            'simulate': self._simulate_order,
            'futu': self._futu_order,
            'alpaca': self._alpaca_order,
            'ib': self._ib_order
        }

    def execute_order(self, symbol, signal, broker='simulate'):
        return self.brokers[broker](symbol, signal)
    
    def _simulate_order(self, symbol, signal):
        #print(f"Simulated order:\n {signal}")
        order = signal
        time = signal.loc[signal.index[-1], 'time']
        side = signal.loc[signal.index[-1], 'side']
        price = signal.loc[signal.index[-1], 'price']
        qty = signal.loc[signal.index[-1], 'qty']
        if  (side > 0) & (qty > 0):
            print(f'[Action: order to buy]{time} symbol={symbol} qty={qty}, price={price}')
            return 1
        elif (side < 0) & (qty > 0) :
            print(f'[Action: order to sell] {time} symbol={symbol} qty={qty}, price={price}')
            return 0
        return None
    

    def _futu_order(self, signal):
        from futu import OpenSecTradeContext
        trade_ctx = OpenSecTradeContext(host='127.0.0.1', port=11111)
        trade_ctx.place_order(price=signal['price'], qty=signal['qty'])

    def _alpaca_order(self, signal):
        import alpaca_trade_api as tradeapi
        api = tradeapi.REST(os.getenv('ALPACA_KEY').
                        OS.GETENV('ALPACA_SECRET'))
        api.submit_order(symbol=signal['symbol'],
                         qty=signal['qty'],
                        side='buy' if signal['direction'] > 0 else 'sell',
                        type='market')
        
    def _ib_order(self, signal):
        # 盈透证券接口
        from ib_insync import IB, Contract
        ib = IB()
        ib.connect('127.0.0.1', 7496, clientId=1)
        contract = Contract(symbol=signal['symbol'],
                            secType='STK', exchange='SMART')
        ib.placeOrder(contract, MarketOrder('BUY', signal['qty']))
    


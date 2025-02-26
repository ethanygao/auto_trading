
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

    def execute_order(self, symbols, signals, broker='simulate'):
        return self.brokers[broker](symbols, signals)
    
    def _simulate_order(self, symbols, signals):
        #print(f"Simulated order:\n {signal}")
        for symbol, signal in zip(symbols, signals):
            if signal is None:
                continue
            order = signal
            time = signal.loc[signal.index[-1], 'time']
            side = signal.loc[signal.index[-1], 'side']
            price = signal.loc[signal.index[-1], 'price']
            qty = signal.loc[signal.index[-1], 'qty']
            if  (side > 0) & (qty > 0):
                print(f'[Action: order to buy]{time} symbol={symbol} qty={qty}, price={price}')
                return qty
            elif (side < 0) & (qty > 0) :
                print(f'[Action: order to sell] {time} symbol={symbol} qty={qty}, price={price}')
                return -qty
            return None
    

    def _futu_order(self, symbols, signals):
        from futu import OpenSecTradeContext
        trade_ctx = OpenSecTradeContext(host='127.0.0.1', port=11111)
        for symbol, signal in zip(symbols, signals):
            trade_ctx.place_order(price=signal['price'], qty=signal['qty'])

    def _alpaca_order(self, symbols, signals):
        import alpaca_trade_api as tradeapi
        api = tradeapi.REST(os.getenv('ALPACA_KEY').
                        OS.GETENV('ALPACA_SECRET'))
        for symbol, signal in zip(symbols, signals):
            api.submit_order(symbol=signal['symbol'],
                         qty=signal['qty'],
                        side='buy' if signal['direction'] > 0 else 'sell',
                        type='market')
        
    def _ib_order(self, symbols, signals):
        # 盈透证券接口
        from ib_insync import IB, Contract
        ib = IB()
        ib.connect('127.0.0.1', 7496, clientId=1)
        for symbol, signal in zip(symbols, signals):
            contract = Contract(symbol=signal['symbol'],
                            secType='STK', exchange='SMART')
            ib.placeOrder(contract, MarketOrder('BUY', signal['qty']))
    


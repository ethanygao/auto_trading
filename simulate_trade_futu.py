import futu

######### 设置全局变量 #########
futu_opend_address = '127.0.0.1'
futu_opend_port = 11111

trading_environment = futu.TrdEnv.SIMULATE
trading_market = futu.TrdMarket.HK
trading_pwd = '123456'
# 信号K线周期
trading_period = futu.KLType.K_1M
# 交易标的
#trading_security = 'HK.00700'
trading_security = 'HK.01810'
short_moving_average = 1
long_moving_average = 3

quote_context = futu.OpenQuoteContext(host=futu_opend_address, port=futu_opend_port)
trade_context = futu.OpenSecTradeContext(filter_trdmarket=trading_market, host=futu_opend_address, port=futu_opend_port, security_firm=futu.SecurityFirm.FUTUSECURITIES)

# 解锁交易
def unlock_trade():
    if trading_environment == futu.TrdEnv.REAL:
        ret, data = trade_context.unlock_trade(trading_pwd)
        if ret != futu.RET_OK:
            print('Failed to unlock trade: ', data)
            return False
        print('Success to unlock trade!')
    return True

# 获取市场状态
def is_normal_trading_time(code):
    ret, data = quote_context.get_market_state([code])
    if ret != futu.RET_OK:
        print(f'Failed to get market state: {data}')
        return False
    market_state = data['market_state'][0]
    '''
    MarketState.MORNING            港、A 股早盘
    MarketState.AFTERNOON          港、A 股下午盘，美股全天
    MarketState.FUTURE_DAY_OPEN    港、新、日期货日市开盘
    MarketState.FUTURE_OPEN        美期货开盘
    MarketState.FUTURE_BREAK_OVER  美期货休息后开盘
    MarketState.NIGHT_OPEN         港、新、日期货夜市开盘
    '''
    if market_state == futu.MarketState.MORNING or \
                    market_state == futu.MarketState.AFTERNOON or \
                    market_state == futu.MarketState.FUTURE_DAY_OPEN  or \
                    market_state == futu.MarketState.FUTURE_OPEN  or \
                    market_state == futu.MarketState.FUTURE_BREAK_OVER  or \
                    market_state == futu.MarketState.NIGHT_OPEN:
        return True
    print('It\'s not trading time now')
    return False

# 获取持仓数量
def get_holding_position(code):
    holding_position = 0
    ret, data = trade_context.position_list_query(code=code, trd_env=trading_environment)
    if ret != futu.RET_OK:
        print('Failed to get holding position: ', data)
        return None
    else:
        for qty in data['qty'].values.tolist():
            holding_position += qty
        print(f'[持仓状态]{code} holding {holding_position}')
    return holding_position

# 拉取K线, 计算均线, 判断多空
def calculate_bull_bear(code, short_window, long_window):
    if short_window <= 0 or long_window <= 0:
        return 0
    if short_window > long_window:
        return calculate_bull_bear(code, long_window, short_window)
    ret, data = quote_context.get_cur_kline(code=code, num=long_window + 1, ktype=trading_period)
    if ret != futu.RET_OK:
        print('Failed to get K line: ', data)
        return 0
    candlestick_list = data['close'].values.tolist()[::-1]
    short_value = None
    long_value = None
    if len(candlestick_list) > short_window:
        short_value = sum(candlestick_list[1:short_window + 1]) / short_window
    if len(candlestick_list) > long_window:
        long_value = sum(candlestick_list[1:long_window + 1]) / long_window
    if short_value is None or long_value is None:
        return 0
    return 1 if short_value >= long_value else -1

# 获取一档摆盘的ask1和bid1
def get_ask_and_bid(code):
    ret, data = quote_context.get_order_book(code, num=1)
    if ret != futu.RET_OK:
        print('Failed to get ask and bid: ', data)
        return None, None
    return data['Ask'][0][0], data['Bid'][0][0]

# 开仓函数
def open_position(code):
    # 获取摆盘数据
    ask, bid = get_ask_and_bid(code)

    # 计算下单量
    open_quantity = calculate_quantity(code)

    # 判断购买力是否足够
    if is_valid_quantity(trading_security, open_quantity, ask):
        # 下单
        ret, data = trade_context.place_order(price=ask, qty=open_quantity, code=code, trd_side=futu.TrdSide.BUY,
                                              order_type=futu.OrderType.NORMAL, trd_env=trading_environment,
                                              remark='moving_average_strategy')
        if ret != futu.RET_OK:
            print('Failed to place order：', data)
    else:
        print('Place order count is over max count')

# 平仓函数
def close_position(code, quantity):
    # 获取摆盘数据
    asd, bid = get_ask_and_bid(code)

    # 检查平仓数量
    if quantity == 0:
        print(f'Invalidate quantity: {quantity}')
        return False
    
    # 平仓
    ret, data = trade_context.place_order(price = bid, qty=quantity, code=code, trd_side=futu.TrdSide.SELL,
                                          order_type=futu.OrderType.NORMAL, trd_env=trading_environment, remark='moving_average_strategy')
    if ret != futu.RET_OK:
        print(f'Failed to close position: {data}')
        return False
    return True
    
# 计算下单数量
def calculate_quantity(code):
    price_quantity = 0
    # 使用最小交易量
    ret, data = quote_context.get_market_snapshot([code])
    if ret != futu.RET_OK:
        print(f'Failed to get market snapshot: {data}')
        return price_quantity
    # 每手股数
    price_quantity = data['lot_size'][0]
    return price_quantity

# 判断购买力是否足够
def is_valid_quantity(code, quantity, price):
    ret, data = trade_context.acctradinginfo_query(order_type=futu.OrderType.NORMAL, code=code, price=price, trd_env=trading_environment)
    if ret != futu.RET_OK:
        print(f'Failed to query acctradinginfo: {data}')
        return False
    max_can_buy = data['max_cash_buy'][0]
    max_can_sell = data['max_sell_short'][0]
    if quantity > 0:
        return quantity < max_can_buy
    elif quantity < 0:
        return abs(quantity) < max_can_sell
    else:
        return False
    
# 展示订单回调
def show_order_status(data):
    order_status = data['order_status'][0]
    order_info = dict()
    order_info['code'] = data['code'][0]
    order_info['price'] = data['price'][0]
    order_info['trade_side'] = data['trd_side'][0]
    order_info['quantity'] = data['qty'][0]
    print(f'order status: {order_info}')

############################ Strategy ###############################
# 策略启动时运行一次, 用于初始化策略
def on_init():
    # 解锁交易
    if not unlock_trade():
        return False
    print('********** 策略开始运行 ***********')
    return True

# 每个tick运行一次, 策略的主要逻辑写在此处
def on_tick():
    pass

# 每次产生一根新的K线运行一次, 策略的主要逻辑写在此处
def on_bar_open():
    print('**********************')
    
    # 只在常规交易时段交易
    if not is_normal_trading_time(trading_security):
        return
    
    # 获取K线, 计算MA, 判断多空
    bull_or_bear = calculate_bull_bear(trading_security, short_moving_average, long_moving_average)

    # 获取持仓数量
    holding_position = get_holding_position(trading_security)

    # 下单判断
    if holding_position == 0:
        if bull_or_bear == 1:
            print('[操作信号] 做多信号, 建立多单.')
            open_position(trading_security)
        else:
            print('[操作信号] 做空信号, 不开空单.')
    elif holding_position > 0:
        if bull_or_bear == -1:
            print('[操作信号] 做空信号, 平掉持仓.')
            close_position(trading_security, holding_position)
        else:
            print('[操作信号] 做多信号, 无需加仓.')

# 委托成交有变化时运行一次
def on_fill(data):
    pass

# 订单状态有变化时运行一次
def on_order_status(data):
    if data['code'][0] == trading_security:
        show_order_status(data)

############################ 框架实现部分 ############################
class OnTickHandler(futu.TickerHandlerBase):
    def on_recv_rsp(self, rsp_pb):
        on_tick()

class OnBarHandler(futu.CurKlineHandlerBase):
    last_time = None
    def on_recv_rsp(self, rsp_pb):
        ret_code, data = super(OnBarHandler, self).on_recv_rsp(rsp_pb)
        if ret_code == futu.RET_OK:
            cur_time = data['time_key'][0]
            if cur_time != self.last_time and data['k_type'][0] == trading_period:
                if self.last_time is not None:
                    on_bar_open()
                self.last_time = cur_time

class OnOrderHandler(futu.TradeOrderHandlerBase):
    def on_recv_rsp(self, rsp_pb):
        ret, data = super(OnOrderHandler, self).on_recv_rsp(rsp_pb)
        if ret == futu.RET_OK:
            on_order_status(data)

class OnFillHandler(futu.TradeDealHandlerBase):
    def on_recv_rsp(self, rsp_pb):
        ret, data = super(OnFillHandler, self).on_recv_rsp(rsp_pb)
        if ret == futu.RET_OK:
            on_fill(data)

# 自检
def auto_check():
    quote_context.subscribe([trading_security], [futu.SubType.ORDER_BOOK, futu.SubType.K_1M])
    assert unlock_trade(), 'unlock_trade'
    print('is_normal_trading_time:', is_normal_trading_time(trading_security))
    assert get_holding_position('HK.00700') > 0, 'get_holding_position'
    assert calculate_bull_bear(trading_security, 1, 20) != 0, 'calculate_bull_bear'
    ask, bid = get_ask_and_bid(trading_security)
    assert (ask != None) and (bid != None), 'get_ask_and_bid'
    #open_position
    #close_position
    assert calculate_quantity(trading_security) > 0, 'calculate_quantity'
    assert is_valid_quantity(trading_security, 1000000, 50) == False, 'is_valid_quantity'
    assert is_valid_quantity(trading_security, 10, 50) == True, 'is_valid_quantity'

def test():
    quote_context.subscribe([trading_security], [futu.SubType.ORDER_BOOK, futu.SubType.K_1M])
    ask, bid = get_ask_and_bid(trading_security)
    print(ask)
    print(bid)
    print(get_holding_position(trading_security))
    print(calculate_quantity('HK.01810'))
    print(is_valid_quantity('HK.01810', 100000, 40.3))
    return

def main():
    # 初始化策略
    if not on_init():
        print('Failed to init, exit')
        quote_context.close()
        trade_context.close()
    else:
        # 设置回调
        quote_context.set_handler(OnTickHandler())
        quote_context.set_handler(OnBarHandler())
        trade_context.set_handler(OnOrderHandler())
        trade_context.set_handler(OnFillHandler())

        # 订阅标的合约的 逐笔, K线和摆盘, 以便获取数据
        quote_context.subscribe(code_list=[trading_security], subtype_list=[futu.SubType.TICKER, futu.SubType.ORDER_BOOK, trading_period])

if __name__ == '__main__':
    #auto_check()
    main()

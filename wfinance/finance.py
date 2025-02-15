# wfinance.py
import pandas as pd
import numpy as np

class wfinance:
    @staticmethod
    def init_data(data, init_captial:float):
        # 资金
        data['capital'] = float(init_captial)
        # 持仓
        data['position'] = 0
        # 买入信号
        data['buy_signal'] = np.nan
        # 卖出信号
        data['sell_signal'] = np.nan
        # 收益曲线
        data['equity_curve'] = float(init_captial)
        # 上次买入价格
        data['last_buy_price'] = np.nan
        # 成本价格
        data['cost_price'] = np.nan

        # ma均线
        data['ma5'] = 10.0
        data['ma10'] = 10.0
        data['ma20'] = 10.0
        data['ma30'] = 10.0
        data['ma60'] = 10.0
        data['ma120'] = 10.0
        data['ma250'] = 10.0
        return


    @staticmethod
    def calculate_ma(data):
        data.loc[:, 'ma5'] = data.loc[:, 'close'].rolling(window=5, min_periods=1).mean()  # 5日均线
        data.loc[:, 'ma10'] = data.loc[:, 'close'].rolling(window=10, min_periods=1).mean()  # 10日均线
        data.loc[:, 'ma20'] = data.loc[:, 'close'].rolling(window=20, min_periods=1).mean()  # 20日均线
        data.loc[:, 'ma30'] = data.loc[:, 'close'].rolling(window=30, min_periods=1).mean()  # 30日均线
        data.loc[:, 'ma60'] = data.loc[:, 'close'].rolling(window=60, min_periods=1).mean()  # 60日均线
        data.loc[:, 'ma120'] = data.loc[:, 'close'].rolling(window=120, min_periods=1).mean()  # 120日均线
        data.loc[:, 'ma250'] = data.loc[:, 'close'].rolling(window=250, min_periods=1).mean()  # 250日均线
        

    # 预处理最新一条数据
    @staticmethod
    def preprocess_new_data(data):
        lastkey = data.index[-1]
        prekey = data.index[-2]
        data.loc[lastkey, 'capital'] = data.loc[prekey, 'capital']
        data.loc[lastkey, 'position'] = data.loc[prekey, 'position']
        data.loc[lastkey, 'equity_curve'] = data.loc[prekey, 'equity_curve']
        data.loc[lastkey, 'buy_signal'] = data.loc[prekey, 'buy_signal']
        data.loc[lastkey, 'sell_signal'] = data.loc[prekey, 'sell_signal']
        data.loc[lastkey, 'last_buy_price'] = data.loc[prekey, 'last_buy_price']
        data.loc[lastkey, 'cost_price'] = data.loc[prekey, 'cost_price']


    # 将src_data的最后一条数据写入dst_data, 用于回测时回写数据, 或保存历史数据
    @staticmethod
    def write_back_last_data(src_data, dst_data):
        lastkey = src_data.index[-1]
        dst_data.loc[lastkey, 'capital'] = src_data.loc[lastkey, 'capital']  # 回写最新的资金数据
        dst_data.loc[lastkey, 'position'] = src_data.loc[lastkey, 'position']  # 回写最新的持仓数据
        dst_data.loc[lastkey, 'equity_curve'] = src_data.loc[lastkey, 'equity_curve']  # 回写最新的权益曲线数据
        dst_data.loc[lastkey, 'buy_signal'] = src_data.loc[lastkey, 'buy_signal']  # 回写最新的买入信号数据
        dst_data.loc[lastkey, 'sell_signal'] = src_data.loc[lastkey, 'sell_signal']  # 回写最新的卖出信号数据
        dst_data.loc[lastkey, 'last_buy_price'] = src_data.loc[lastkey, 'last_buy_price']  # 回写最新的买入价格数据
        dst_data.loc[lastkey, 'cost_price'] = src_data.loc[lastkey, 'cost_price']  # 回写最新的成本价数据

    @staticmethod
    def print_key_log(data):
        lastkey = data.index[-1] 
        print(f'\n{lastkey}:')
        print(f'capital: {data.loc[lastkey, "capital"]}')
        print(f'position:{data.loc[lastkey, "position"]}')
        print(f'equity_curve:{data.loc[lastkey, "equity_curve"]}')
        print(f'close: {data.loc[lastkey, "close"]}')
    

def is_long_position(data:pd.DataFrame):
    return (data['ma5'] > data['ma10']) & (data['ma10'] > data['ma20']) & (data['ma20'] > data['ma30']) & (data['ma30'] > data['ma60'])

def is_retracement(data : pd.DataFrame):
    return data['close'] < data['ma5']

# 计算买入卖出信号, 并返回最新一个买入卖出信号
def calculate_buy_sell_signals(data : pd.DataFrame):
    #short = 'ma5'
    #long = 'ma10'
    
    # 最佳结合 30%
    short = 'ma10'
    long = 'ma30'

    # 24%
    #short = 'ma30'
    #long = 'ma60'

    # 买入信号：5日均线上穿10日均线
    #data.loc[:, 'buy_signal'] = np.where((data[short] > data[long]) & (data[short].shift(1) <= data[long].shift(1)), data['high'], np.nan)
    
    # 买入信号: 多头排列回踩5日均线
    data.loc[:, 'buy_signal'] = np.where(is_long_position(data) & is_retracement(data), data['high'], np.nan)
    
    # 卖出信号：5日均线下穿10日均线
    data.loc[:, 'sell_signal'] = np.where((data[short] < data[long]) & (data[short].shift(1) >= data[long].shift(1)), data['high'], np.nan)
    return data.loc[:,'buy_signal'].iloc[-1], data.loc[:,'sell_signal'].iloc[-1]




# 买入/卖出
def operate(data, lot_size, take_profit=np.nan, stop_loss=np.nan):
    # 买入信号
    buy_signal = data.iloc[-1]['buy_signal']
    # 卖出信号
    sell_signal = data.iloc[-1]['sell_signal']
    # 当前资金
    current_capital = data.iloc[-1]['capital']
    # 当前持仓股票数量
    current_position = data.iloc[-1]['position']
    # 当前价格
    current_position_price = data.iloc[-1]['close']
    # 操作数量
    count = 0
    max_buy_count = int(current_capital / (lot_size * current_position_price)) * lot_size  # 计算买入股票数量
    if (np.isnan(buy_signal) == False) and (max_buy_count > 0):  # 买入信号
        count = max_buy_count
        current_capital = current_capital - max_buy_count * current_position_price  # 更新资金
        data.loc[data.index[-1], 'capital'] = current_capital  # 更新资金
        current_position += max_buy_count  # 更新持仓股票数量
        data.loc[data.index[-1], 'position'] = current_position  # 更新持仓股票数量
        current_equity_curve = current_capital + current_position * current_position_price  # 更新权益曲线
        data.loc[data.index[-1], 'equity_curve'] = current_equity_curve  # 更新权益曲线
        data.loc[data.index[-1], 'sell_signal'] = np.nan
        print(f'[operation] buy {count} shares at {current_position_price}')

        return buy_signal, np.nan, current_capital, current_position, current_equity_curve
    elif np.isnan(sell_signal) == False and current_position > 0: # 卖出信号
        count = current_position  # 卖出所有持仓股票
        current_capital += count * current_position_price  # 更新资金
        data.loc[data.index[-1], 'capital'] = current_capital  # 更新资金
        current_position = 0  # 更新持仓股票数量
        data.loc[data.index[-1], 'position'] = current_position  # 更新持仓股票数量
        current_equity_curve = current_capital + current_position * current_position_price  # 更新权益曲线
        data.loc[data.index[-1], 'equity_curve'] = current_equity_curve  # 更新权益曲线
        data.loc[data.index[-1], 'buy_signal'] = np.nan
        print(f'[operation] sell {count} shares at {current_position_price}')

        return np.nan, sell_signal, current_capital, current_position, current_equity_curve
    else:   # 无操作信号
        data.loc[data.index[-1], 'buy_signal'] = np.nan
        data.loc[data.index[-1], 'sell_signal'] = np.nan
        data.loc[data.index[-1], 'capital'] = data.iloc[-2]['capital']
        data.loc[data.index[-1], 'position'] = data.iloc[-2]['position']
        current_equity_curve = current_capital + current_position * current_position_price  # 更新权益曲线
        data.loc[data.index[-1], 'equity_curve'] = current_equity_curve  # 更新权益曲线
        
        return np.nan, np.nan, current_capital, current_position, current_equity_curve

def calculate_back_testing(data, lot_size, take_profit=np.nan, stop_loss=np.nan):
    # 初始资金
    initial_capital = 100000
    current_capital = initial_capital
    # 初始股票数量
    current_shares = 0
    data['capital'] = 0
    last_buy_price = np.nan
    for i in range(len(data['close'])):
        if (np.isnan(data['buy_signal'][i]) == False) and (current_shares == 0):  # 买入信号
            current_price = data['close'][i]  # 买入价格
            current_shares = int(current_capital / (lot_size * current_price)) * lot_size  # 计算买入股票数量
            current_capital = current_capital - current_shares * current_price  # 更新资金
            last_buy_price = current_price
        elif (np.isnan(data['sell_signal'][i]) == False) and (current_shares > 0):  # 卖出信号
            current_price = data['close'][i]  # 卖出价格
            current_capital = current_capital + current_shares * current_price  # 更新资金
            current_shares = 0  # 更新股票数量
        elif (current_shares > 0) and (np.isnan(last_buy_price) == False):
            current_price = data['close'][i]  # 当前价格
            # 计算止盈信号
            should_take_profit = (np.isnan(take_profit) == False) and (current_price/last_buy_price - 1 >= take_profit)
            # 计算止损信号
            should_stop_loss = (np.isnan(stop_loss) == False) and (current_price/last_buy_price - 1 <= -stop_loss)
            if should_take_profit or should_stop_loss:  # 止盈止损信号
                current_price = data['close'][i]  # 卖出价格
                current_capital = current_capital + current_shares * current_price  # 更新资金
                current_shares = 0  # 更新股票数量
                data['sell_signal'][i] = data['close'][i]
        # 更新总资产
        data['capital'][i] = current_capital + current_shares * data['close'][i]
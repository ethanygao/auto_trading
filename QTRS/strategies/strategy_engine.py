
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import numpy as np
from datetime import datetime
#import torch

########### 策略引擎 ##########
class StrategyEngine:
    def __init__(self):
        # 如双均线交叉策略, RSI策略, MACD策略, 多头排列回踩策略等
        self.strategies = {
            #'mean_regression': {'func':self._mean_regression, 'weight': 1, 'params': {"buy_window":10, "buy_threshold":0.05, "sell_window":10, "sell_threshold":0.05}},
            #'mean_regression': {'func':self._mean_regression, 'weight': 1, 'params': {"buy_window":5, "buy_threshold":0.03, "sell_window":10, "sell_threshold":0.05}},
            #'mean_regression': {'func':self._mean_regression, 'weight': 1, 'params': {"buy_window":5, "buy_threshold":0.02, "sell_window":10, "sell_threshold":0.02}},

            #'move_mean_regression':{'func':self._move_mean_regression, 'weight':1, 'params':{"buy_window":5, "buy_threshold":0.03, "sell_window":10, "sell_threshold":0.05, "long_position_var":1}},
            #'macd':{'func':self._macd, 'weight':1, 'params':{}},
            #'macd_boll':{'func':self._macd_boll, 'weight':1, 'params':{}},
            #'boll_regression':{'func':self._boll_regression, 'weight':1, 'params':{}},
            'combo_macd_boll':{'func':self._combo_macd_boll, 'weight':1, 'params':{}},

            #'Long_Position_Pullback':{'func':self._long_position_pullback_buy, 'weight': 1, 'params':{'buy_window': 10, 'sell_window':10, 'sell_threshold':0.1}},
            
            #'RL_Strategy': self._rl_policy
        }

    # 多策略并行执行
    def run_parallel(self, data):
        single = self._init_single(data)
        results = None
        with ThreadPoolExecutor() as executor:
            results = list(executor.map(
                lambda s: self.strategies[s]['func'](s, data, self.strategies[s]['params']),
                self.strategies.keys()
            ))
        single['strategies'] = [results]
        self._finalize_single(single)
        return single
    
    def run(self, data):
        single = self._init_single(data)
        results = []
        for strategy in self.strategies:
            results.append(self.strategies[strategy]['func'](strategy, data))
        single['strategies'] = [results]
        self._finalize_single(single)
        return single

    def _combo_macd_boll(self, name:str, data:pd.DataFrame, params):
        is_long_position = self._is_ma_up(data, 10, 20) and self._is_ma_up(data, 20, 30) and self._is_ma_up(data, 30, 60)
        if is_long_position:
            return self._macd_boll_normal(name, data, params)
        else:
            return self._macd_boll(name, data, params)

    ################ MACD Begin ################
    def _macd(self, name:str, data:pd.DataFrame, params):
        current_data = data.iloc[-1]
        last_data = data.iloc[-2]
        macd = current_data['macd']
        last_macd = last_data['macd']
        if last_macd < 0 and macd > 0:
            strategy_result = {'strategy':name, 'side':1}
            return strategy_result
        elif last_macd > 0 and macd < 0:
            strategy_result = {'strategy':name, 'side':-1}
            return strategy_result
        return {'strategy':name, 'side':0}
    ################ MACD End ################

    ################ MACD_BOLL Begin ################
    def _macd_boll_normal(self, name:str, data:pd.DataFrame, params):
        current_data = data.iloc[-1]
        last_data = data.iloc[-2]
        macd = current_data['macd']
        last_macd = last_data['macd']
        if macd > 0 and last_macd < 0:
            strategy_result = {'strategy':name, 'side':1}
            return strategy_result
        elif macd < 0 and last_macd > 0:
            strategy_result = {'strategy':name, 'side':-1}
            return strategy_result
        return {'strategy':name, 'side':0}
    ################ MACD_BOLL End ################

    ################ MACD_BOLL Begin ################
    def _macd_boll(self, name:str, data:pd.DataFrame, params):
        current_data = data.iloc[-1]
        last_data = data.iloc[-2]
        close = current_data['close']
        macd = current_data['macd']
        last_macd = last_data['macd']
        if macd < 0 and macd > last_macd and close <= current_data['boll_lower']:
            strategy_result = {'strategy':name, 'side':1}
            return strategy_result
        elif macd > 0 and macd < last_macd and close >= current_data['boll_upper']:
            strategy_result = {'strategy':name, 'side':-1}
            return strategy_result
        return {'strategy':name, 'side':0}
    ################ MACD_BOLL End ################

    ################ BOLL均值回归 Begin ################
    def _boll_regression(self, name:str, data:pd.DataFrame, params):
        current_data = data.iloc[-1]
        close = current_data['close']
        boll_lower = current_data['boll_lower']
        boll_upper = current_data['boll_upper']
        if close <= current_data['boll_lower']:
            strategy_result = {'strategy':name, 'side':1}
            return strategy_result
        elif close >= current_data['boll_upper']:
            strategy_result = {'strategy':name, 'side':-1}
            return strategy_result
        return {'strategy':name, 'side':0}
    ################ MACD End ################

    ################ 均值回归 Begin ################
    # params : {'buy_window':10, 'buy_threshold':0.05, 'sell_window':10, 'sell_threshold':0.05}
    def _mean_regression(self, name:str, data:pd.DataFrame, params):
        buy_window = params['buy_window']
        buy_threshold = params['buy_threshold']
        sell_window = params['sell_window']
        sell_threshold = params['sell_threshold']
        current_data = data.iloc[-1]
        close = current_data['close']
        ma_buy = current_data[f'ma{buy_window}']
        ma_sell = current_data[f'ma{sell_window}']
        if (close - ma_buy)/ma_buy < -buy_threshold:
            # 均值回归策略, 当天收盘价低于buy_window均线buy_threshold买入
            strategy_result = {'strategy':name, 'side':1}
            return strategy_result
        elif (close - ma_sell)/ma_sell > sell_threshold:
            # 均值回归策略, 当天收盘价高于10日均线5%卖出
            strategy_result = {'strategy':name, 'side':-1}
            return strategy_result
        
        return {'strategy':name, 'side':0}
    ################ 均值回归 End ################

     ################ 移动均值回归 Begin ################
    # params : {'buy_window':10, 'buy_threshold':0.05, 'sell_window':10, 'sell_threshold':0.05, 'long_position_var':0.2}
    def _move_mean_regression(self, name:str, data:pd.DataFrame, params):
        buy_window = params['buy_window']
        buy_threshold = params['buy_threshold']
        sell_window = params['sell_window']
        sell_threshold = params['sell_threshold']
        long_position_var = params['long_position_var']
        # 判断趋势
        is_long_position = self._is_ma_up(data, 5, 10) and self._is_ma_up(data, 10, 20) and self._is_ma_up(data, 20, 30) and self._is_ma_up(data, 30, 60)
        direction = 1 if is_long_position else 0
        # 调整参数
        buy_threshold *= (1.0 - long_position_var * direction)
        sell_threshold *= (1.0 + long_position_var * direction)

        current_data = data.iloc[-1]
        close = current_data['close']
        ma_buy = current_data[f'ma{buy_window}']
        ma_sell = current_data[f'ma{sell_window}']
        if (close - ma_buy)/ma_buy < -buy_threshold:
            # 均值回归策略, 当天收盘价低于buy_window均线buy_threshold买入
            strategy_result = {'strategy':name, 'side':1}
            return strategy_result
        elif (close - ma_sell)/ma_sell > sell_threshold:
            # 均值回归策略, 当天收盘价高于10日均线5%卖出
            strategy_result = {'strategy':name, 'side':-1}
            return strategy_result
        
        return {'strategy':name, 'side':0}
    ################ 均值回归 End ################   

    ################ 多头排列回踩 Begin ################
    # 参数举例 params : {'buy_window': 5, 'sell_window':10, 'sell_threshold':0.1}
    def _long_position_pullback_buy(self, name:str, data:pd.DataFrame, params):
        is_long_position = self._is_ma_up(data, 5, 10) and self._is_ma_up(data, 10, 20) and self._is_ma_up(data, 20, 30) and self._is_ma_up(data, 30, 60)
        buy_window = params['buy_window']
        sell_window = params['sell_window']
        sell_threshold = params['sell_threshold']
        if is_long_position and (self._is_ma_up(data, 1, buy_window) == False):
            # 多头排列回踩策略, 当天回踩5天线买入
            strategy_result = {'strategy':name, 'side':1}
            return strategy_result
        
        if is_long_position:
            # 多头排列, 收盘价大于sell_window日均价sell_threshold卖出
            current_data = data.iloc[-1]
            close = current_data['close']
            ma_sell = current_data[f'ma{sell_window}']
            if (close - ma_sell)/ma_sell > sell_threshold:
                strategy_result = {'strategy':name, 'side':-1}
                return strategy_result
        
        return {'strategy':name, 'side':0}

    ################ 多头排列回踩 End ################


    # 双均线交叉策略5上穿10买入
    def _ma_crossover_5_10_buy(self, name:str, data:pd.DataFrame):
        return self._ma_crossover_up(name, data, 5, 10)
    
    # 双均线交叉策略10上穿20买入
    def _ma_crossover_10_20_buy(self, name:str, data:pd.DataFrame):
        return self._ma_crossover_up(name, data, 10, 20)
    
    # 双均线交叉策略5下穿10卖出
    def _ma_crossover_5_10_sell(self, name:str, data:pd.DataFrame):
        return self._ma_crossover_down(name, data, 5, 10)
    
    # 双均线交叉策略10下穿20卖出
    def _ma_crossover_10_20_sell(self, name:str, data:pd.DataFrame):
        return self._ma_crossover_down(name, data, 10, 20)
    
    # 双均线交叉策略10下穿20卖出
    def _ma_crossover_10_20_sell(self, name:str, data:pd.DataFrame):
        return self._ma_crossover_down(name, data, 10, 20)
        
    def _ma_crossover_up(self, name:str, data:pd.DataFrame, short:int, long:int):
        # 计算短期和长期均线
        ma_short = f'ma{short}'
        ma_short = 'close' if ma_short=='ma1' else ma_short
        ma_long = f'ma{long}'
        # 生成交易信号
        current_data = data.iloc[-1]
        previous_data = data.iloc[-2]
        # 当短期均线从下向上穿过长期均线时，产生买入信号
        single_side = 1 if (current_data[ma_short] > current_data[ma_long]) & (previous_data[ma_short] <= previous_data[ma_long]) else 0
        strategy_result = {'strategy':name, 'side':single_side}
        return strategy_result
    
    def _ma_crossover_down(self, name:str, data:pd.DataFrame, short:int, long:int):
        # 计算短期和长期均线
        ma_short = f'ma{short}'
        ma_long = f'ma{long}'
        # 生成交易信号
        current_data = data.iloc[-1]
        previous_data = data.iloc[-2]
        # 当短期均线从上向下穿过长期均线时，产生卖出信号
        single_side = -1 if (current_data[ma_short] < current_data[ma_long]) & (previous_data[ma_short] > previous_data[ma_long]) else 0
        
        strategy_result = {'strategy':name, 'side':single_side}
        return strategy_result
    
    # 上升趋势判断
    def _is_ma_up(self, data:pd.DataFrame, short:int, long:int):
        ma_short = f'ma{short}'
        ma_short = 'close' if ma_short=='ma1' else ma_short
        ma_long = f'ma{long}'
        current_data = data.iloc[-1]
        return current_data[ma_short] > current_data[ma_long]

    def _rl_policy(self, data):
        # 强化学习策略
        model = torch.load('rl_policy_net_v0.0.0.1.pt')
        states = self._create_state_vectors(data)
        return model(states)
    
    def _init_single(self, data):
        # time: 信号产生时间(datetime)
        # side: 买卖方向: 1: 全买, -1: 全卖, 0: 不操作
        # price: 订单价格
        # strategies: 策略结果[{'strategy': 'ma_crossover', 'side': 1}]
        # qty: 订单数量
        current_data = data.iloc[-1]
        current_close_price = current_data['close']
        current_time = current_data.name
        single = pd.DataFrame({'time':[current_time], 'side':[0.0], 'qty':[0], 'price':[current_close_price]})
        return single
    
    def _finalize_single(self, single):
        # 信号后处理
        strategies = single.loc[single.index[-1], 'strategies']
        side = 0
        for strategy in strategies:
            side += strategy['side'] * self.strategies[strategy['strategy']]['weight']
            #print(f'{strategy["strategy"]}: {strategy["side"]} {self.strategies[strategy["strategy"]]["weight"]}')
        single.loc[single.index[-1], 'side'] = side
        single.loc[single.index[-1], 'qty'] = side * single.loc[single.index[-1], 'qty']
        #print(f'strategy: side={side}')
        return single
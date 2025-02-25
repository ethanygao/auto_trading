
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
            'MA_Crossover_5_10_buy': {'func':self._ma_crossover_5_10_buy, 'weight': 0.5},
            #'MA_Crossover_10_20_buy': {'func':self._ma_crossover_10_20_buy, 'weight': 0.2},
            #'MA_Crossover_5_10_sell': {'func':self._ma_crossover_5_10_sell, 'weight': 0.3},
            'MA_Crossover_10_20_sell': {'func':self._ma_crossover_10_20_sell, 'weight': 0.5},
            #'RL_Strategy': self._rl_policy
        }

    # 多策略并行执行
    def run_parallel(self, data):
        single = self._init_single(data)
        results = None
        with ThreadPoolExecutor() as executor:
            results = list(executor.map(
                lambda s: self.strategies[s]['func'](s, data),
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
        
    def _ma_crossover_up(self, name:str, data:pd.DataFrame, short:int, long:int):
        # 计算短期和长期均线
        ma_short = f'ma{short}'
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
        current_time = datetime.now()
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
        #print(f'strategy: side={side}')
        return single
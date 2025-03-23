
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

            # 移动均值回归买 + MACD低背离买 + MACD顶背离卖 + MACD下降卖: 适合均线附近波动的股票
            #'mean_regression_macd':{'func':self._mean_regression_macd, 'weight':1, 'params':{}},
            # MACD低背离买 + MACD金叉并BOLL扩大买 + MACD顶背离卖 + MACD死叉并BOLL缩小卖: 适合上涨周期的股票:
            'macd_boll':{'func':self._macd_boll, 'weight':1, 'params':{}},

            #'move_mean_regression':{'func':self._move_mean_regression, 'weight':1, 'params':{"buy_window":5, "buy_threshold":0.03, "sell_window":10, "sell_threshold":0.05, "long_position_var":1}},
            #'macd':{'func':self._macd, 'weight':1, 'params':{}},
            #'macd_boll':{'func':self._macd_boll, 'weight':1, 'params':{}},
            #'boll_regression':{'func':self._boll_regression, 'weight':1, 'params':{}},
            #'combo_macd_boll':{'func':self._combo_macd_boll, 'weight':1, 'params':{}},

            #'Long_Position_Pullback':{'func':self._long_position_pullback_buy, 'weight': 1, 'params':{'buy_window': 10, 'sell_window':10, 'sell_threshold':0.1}},
            
            #'RL_Strategy': self._rl_policy
        }

    # 多策略并行执行
    def run_parallel(self, data, position):
        single = self._init_single(data)
        results = None
        with ThreadPoolExecutor() as executor:
            results = list(executor.map(
                lambda s: self.strategies[s]['func'](s, data, position, self.strategies[s]['params']),
                self.strategies.keys()
            ))
        single['strategies'] = [results]
        self._finalize_single(single)
        return single
    
    def run(self, data, position):
        single = self._init_single(data)
        results = []
        for strategy in self.strategies:
            results.append(self.strategies[strategy]['func'](strategy, data, position, self.strategies[strategy]['params']))
        single['strategies'] = [results]
        self._finalize_single(single)
        return single

    def _combo_macd_boll(self, name:str, data:pd.DataFrame, position, params):
        is_long_position = self._is_ma_up(data, 10, 20) and self._is_ma_up(data, 20, 30) and self._is_ma_up(data, 30, 60)
        if is_long_position:
            return self._macd_boll_normal(name, data, params)
        else:
            return self._macd_boll(name, data, params)

    ################ mean_regression_macd Begin ################
    def _mean_regression_macd(self, name:str, data:pd.DataFrame, position, params):
        current_data = data.iloc[-1]
        close = current_data['close']
        boll_mid = current_data['boll_mid']
        std = current_data['std']
        std_coff = 1.6
        #均值回归策略
        if close <= (boll_mid - std_coff * std):
            strategy_result = {'strategy':name, 'reason':f'触及{std_coff}倍方差BOLL下轨', 'side':1}
            return strategy_result
        
        #MACD策略
        # 优先使用顶背离
        top_divergence_window = 100
        # 顶背离三个条件(MACD > 0, 股价新高, MACD未新高)
        top_divergence = data['macd'].iloc[-1] > 0
        top_divergence &=  (data['high'].iloc[-top_divergence_window-1:-1].to_numpy().max() < data['close'].iloc[-1])
        top_divergence &=  (data['macd'].iloc[-top_divergence_window-1:-1].to_numpy().max() > data['macd'].iloc[-1])
        if top_divergence:
            # 顶背离卖出
            strategy_result = {'strategy':name, 'reason':f'{top_divergence_window}天顶背离', 'side':-1}
            return strategy_result
        # 底背离
        bottom_divergence_window = 100
        # 底背离三个条件(MACD < 0, 股价新低, MACD未新低)
        bottom_divergence = data['macd'].iloc[-1] < 0
        bottom_divergence &=  (data['close'].iloc[-bottom_divergence_window-1:-1].to_numpy().min() > data['close'].iloc[-1])
        bottom_divergence &=  (data['macd'].iloc[-bottom_divergence_window-1:-1].to_numpy().min() < data['macd'].iloc[-1])
        if bottom_divergence:
            # 底背离买入
            strategy_result = {'strategy':name, 'reason':f'{bottom_divergence_window}天底背离', 'side':1}
            return strategy_result
        
        # 金叉/死叉窗口
        window_coff = 2
        #golden_cross = (data['macd'].iloc[-window_coff-1:-1].to_numpy() > 0).sum() < (data['macd'].iloc[-window_coff:].to_numpy() > 0).sum()
        dead_cross = (data['macd'].iloc[-window_coff-1:-1].to_numpy() < 0).sum() < (data['macd'].iloc[-window_coff:].to_numpy() < 0).sum()
        if (data['macd'].iloc[-1] > 0) and all(data['macd'].iloc[-window_coff - 1:-1].to_numpy() > data['macd'].iloc[-window_coff:].to_numpy()):
            # macd为正,柱子下降卖出
            strategy_result = {'strategy':name, 'reason':'MACD为正, 柱子下降', 'side':-1}
            return strategy_result
        if dead_cross:
            # 死叉卖出
            strategy_result = {'strategy':name, 'reason':'死叉', 'side':-1}
            return strategy_result
        
        return {'strategy':name, 'reason':'', 'side':0}
    ################ mean_regression_macd End ################

   ################ MACD_BOLL Begin ################
    def _macd_boll(self, name:str, data:pd.DataFrame, position, params):
        current_data = data.iloc[-1]
        last_data = data.iloc[-2]
        close = current_data['close']
        ma5 = current_data['ma5']
        macd = current_data['macd']
        macd_dif = current_data['macd_dea']
        last_macd = last_data['macd']
        last_ma5 = last_data['ma5']
        last_macd_diff = last_data['macd_dea']

        #MACD顶背离和底背离策略
        # 优先使用顶背离
        top_divergence_window = 100
        # 顶背离两个条件(股价新高, MACD未新高)
        #top_divergence = data['macd'].iloc[-1] > 0
        top_divergence =  (data['high'].iloc[-top_divergence_window-1:-1].to_numpy().max() < data['close'].iloc[-1])
        top_divergence &=  (data['macd'].iloc[-top_divergence_window-1:-1].to_numpy().max() > data['macd'].iloc[-1])
        if top_divergence:
            # 顶背离卖出
            strategy_result = {'strategy':name, 'reason':f'{top_divergence_window}天顶背离', 'side':-1}
            return strategy_result
        # 底背离
        bottom_divergence_window = 100
        # 底背离两个条件(股价新低, MACD未新低)
        #bottom_divergence = data['macd'].iloc[-1] < 0
        bottom_divergence =  (data['close'].iloc[-bottom_divergence_window-1:-1].to_numpy().min() > data['close'].iloc[-1])
        bottom_divergence &=  (data['macd'].iloc[-bottom_divergence_window-1:-1].to_numpy().min() < data['macd'].iloc[-1])
        if bottom_divergence:
            # 底背离买入
            strategy_result = {'strategy':name, 'reason':f'{bottom_divergence_window}天底背离', 'side':1}
            return strategy_result
        
        # 回撤卖出
        """pullback_window = 10
        pullback_threshold = 0.2
        if (data['close'].iloc[-pullback_window:].to_numpy().max() - data['close'].iloc[-1]) / data['close'].iloc[-1] >= pullback_threshold:
            strategy_result = {'strategy':name, 'reason':f'{pullback_window}天回撤{100*pullback_threshold:.2f}', 'side':-1}
            return strategy_result"""

        # MACD金叉买入和死叉卖出策略
        if (macd > 0 and last_macd < 0):
            #MACD金叉
            if close <= current_data['boll_lower']:
                #当天收盘价低于BOLL下轨买入
                strategy_result = {'strategy':name, 'reason':'金叉 & 触及BOLL下轨', 'side':1}
                return strategy_result
            elif (ma5 > last_ma5):
                #金叉买入
                strategy_result = {'strategy':name, 'reason':'金叉', 'side':1}
                return strategy_result
        elif (macd < 0 and last_macd > 0):
            if close >= current_data['boll_upper']:
                # MACD死叉, 当天收盘价高于BOOL上轨卖出
                strategy_result = {'strategy':name, 'reason':'死叉 & 触及BOLL上轨', 'side':-1}
                return strategy_result
            elif (current_data['std'] < last_data['std']) and (ma5 < last_ma5):
                # BOLL下轨向下突破
                strategy_result = {'strategy':name, 'reason':'死叉 & 下轨向下突破', 'side':-1}
                return strategy_result
        elif macd > 0 and macd < last_macd and (macd_dif < macd) and (macd_dif < last_macd_diff):
            # MACD下降 & 股价回落 todo: 滤除杂波
            strategy_result = {'strategy':name, 'reason':'MACD下降 & 股价回落', 'side':-1}
            return strategy_result
        return {'strategy':name, 'reason':'', 'side':0}
    ################ MACD_BOLL End ################

    ################ MACD_BOLL Begin ################
    def _macd_boll1(self, name:str, data:pd.DataFrame, position, params):
        current_data = data.iloc[-1]
        last_data = data.iloc[-2]
        close = current_data['close']
        ma5 = current_data['ma5']
        macd = current_data['macd']
        macd_dif = current_data['macd_dea']
        last_macd = last_data['macd']
        last_ma5 = last_data['ma5']
        last_macd_diff = last_data['macd_dea']
        if (macd > 0 and last_macd < 0):
            #MACD金叉
            if close <= current_data['boll_lower']:
                #当天收盘价低于BOLL下轨买入
                strategy_result = {'strategy':name, 'reason':'金叉 & 触及BOLL下轨', 'side':1}
                return strategy_result
            #elif (current_data['std_ema5'] > last_data['std_ema5']) and (ma5 > last_ma5):
            elif (ma5 > last_ma5):
                #BOLL上轨向上突破
                strategy_result = {'strategy':name, 'reason':'金叉 & 上轨向上突破', 'side':1}
                return strategy_result
        elif (macd < 0 and last_macd > 0):
            if close >= current_data['boll_upper']:
                # MACD死叉, 当天收盘价高于BOOL上轨卖出
                strategy_result = {'strategy':name, 'reason':'死叉 & 触及BOLL上轨', 'side':-1}
                return strategy_result
            elif (current_data['std'] < last_data['std']) and (ma5 < last_ma5):
                # BOLL下轨向下突破
                strategy_result = {'strategy':name, 'reason':'死叉 & 下轨向下突破', 'side':-1}
                return strategy_result
        elif macd > 0 and macd < last_macd and (macd_dif < macd) and (macd_dif < last_macd_diff):
            # MACD下降 & 股价回落 todo: 滤除杂波
            strategy_result = {'strategy':name, 'reason':'MACD下降 & 股价回落', 'side':-1}
            return strategy_result
        return {'strategy':name, 'reason':'', 'side':0}
    ################ MACD_BOLL End ################


    ################ MACD Begin ################
    def _macd(self, name:str, data:pd.DataFrame, position, params):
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

    ################ BOLL均值回归 Begin ################
    def _boll_regression(self, name:str, data:pd.DataFrame, position, params):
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
    def _mean_regression(self, name:str, data:pd.DataFrame, position, params):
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
    def _move_mean_regression(self, name:str, data:pd.DataFrame, position, params):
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
    def _long_position_pullback_buy(self, name:str, data:pd.DataFrame, position, params):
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

    def _rl_policy(self, data, position, params):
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
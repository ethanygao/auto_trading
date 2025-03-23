import pandas as pd
import numpy as np
from data import data_engine as de
from strategies import strategy_engine as se
from execution import execution_engine as ee
from risk import risk_manager as rm
from portfolio import portfolio_manager as pm
from compliance import compliance_monitor as cm
from backtesters import back_tester as bt
from line_profiler import LineProfiler
import signal
import sys

"""
todo:
1. 当前持仓, 初始资金都变为数据的一部分
2. 策略引擎直接计算买入卖出的数量, 而不是比例
3. 资金组合管理用于控制资金的分配, 包括股票和现金的比例
"""

# 架构核心模块
class QuantTradingSystem:
    def __init__(self):
        
        #"""
        self.symbol_list = ["NVDA", "BABA", "GOOGL", "HIMS", "TSM", "META", "TEM", "WMT", "NIU", "LLY", "AMZN", "MSFT", "PDD", "TSLA", "JD", "ARM"]  # 交易标的列表
        #self.symbol_list = ["NVDA", "BABA", "GOOGL", "TSM", "META", "WMT", "LLY", "AMZN", "MSFT", "PDD", "TSLA", "JD", "ARM"]  # 交易标的列表
        #self.symbol_list = ['HIMS']  # 交易标的列表
        #self.symbol_list = ['NVDA']  # 交易标的列表
        #self.symbol_list = ['META']  # 交易标的列表
        #self.symbol_list = ['MSTR']  # 交易标的列表
        #self.symbol_list = ['HIMS']  # 交易标的列表
        self.init_capitals = [100000] * len(self.symbol_list)  # 初始资金
        self.init_closes = [None] * len(self.symbol_list) # 初始价格
        self.capital_inflows = [0] * len(self.symbol_list)  # 资金流入
        self.capital_outflows = [0] * len(self.symbol_list)  # 资金流出
        self.init_time = [None] * len(self.symbol_list)  # 开始交易时间

        """
        self.init_capital = 100000  # 初始资金
        self.symbol_list = ['NVDA', 'AAPL', 'MSFT', 'BABA', 'NVO', 'TCEHY', 'PDD']  # 交易标的列表
        self.init_closes = [None, None, None, None, None, None, None] # 初始价格
        self.capital_inflows = [0] * len(self.symbol_list)  # 资金流入
        self.capital_outflows = [0] * len(self.symbol_list)  # 资金流出
        """

        self.period='5y'
        #self.period='4y'
        #self.period='1y'
        #self.period='4mo'
        #self.period='1mo'
        
        self.interval='1d'

        self.backtest_period = 57  # 回测周期(单位: 天)

        symbol_num = len(self.symbol_list)
        self.init_positions = [0] * symbol_num  # 初始持仓
        self.lot_size_list = [1] * symbol_num
        self.symbol_earnings = [0] * symbol_num  # 当前收益

        self.capitals = self.init_capitals.copy()  # 当前资金
        self.positions = self.init_positions.copy()  # 当前持仓
        self.closes = [0] * symbol_num  # 当前收盘价

        self.data_engine = de.DataEngine()  # 数据引擎
        self.strategy_engine = se.StrategyEngine() #策略引擎
        self.execution_engine = ee.ExecutionEngine()   #执行引擎
        self.risk_manager = rm.RiskManager() #风控模块
        self.portfolio = pm.PortfolioManager(self.symbol_list, self.capitals, self.capital_inflows, self.capital_outflows, self.positions, self.lot_size_list, self.symbol_earnings) #资金组合管理
        self.backtester = bt.Backtester()  #回测模块
        self.monitor = cm.ComplianceMonitor()  #合规监控

        assert len(self.symbol_list) == len(self.lot_size_list), 'symbol_list and lot_size_list must have the same length'
        assert len(self.symbol_list) == len(self.init_positions), 'symbol_list and lot_size_list must have the same length'

    def run(self):
        # 获取历史数据
        for symbol in self.symbol_list:
            self.data_engine.prefetch_data(symbol, self.period, self.interval, self.backtest_period)

        symbol_num = len(self.symbol_list)
        finish_markers = [False] * len(self.symbol_list)
        finish_num = 0
        while True:
            # 遍历并处理所有标的
            signals = []
            for index, (symbol, lot_size) in enumerate(zip(self.symbol_list, self.lot_size_list)):
                if finish_markers[index] == 1:
                    signals.append(None)
                    continue
                # 1. 获取实时数据
                data = self.data_engine.fetch_data(symbol=symbol, period='1y', interval='1d')
                if (data is None) or (len(data) == 0):
                    finish_markers[index] = 1
                    finish_num += 1
                    signals.append(None)
                    continue
                # 更新最新价格
                self.closes[index] = data.loc[data.index[-1], 'close']
                if self.init_closes[index] is None:
                    self.init_closes[index] = self.closes[index]
                    self.init_time[index] = data.loc[data.index[-1]].name
                # 2. 策略执行
                current_signal = self.strategy_engine.run_parallel(data, self.positions[index])
                #signal = self.strategy_engine.run(data)
                signals.append(current_signal)
            if finish_num == symbol_num:
                break
            # 3. 风险管理
            self.risk_manager.dynamic_stoploss(signals)
            # 4. 资金分配
            new_positions, new_capitals, new_capital_inflows, new_capital_outflows = self.portfolio.allocate_capital(signals)
            # 5. 执行交易
            orders =self.execution_engine.execute_order(self.symbol_list, signals)
            # 6. 合规检查
            self.monitor.check_rules(self.symbol_list, orders)
            # 7. 监控和报告
            self.monitor.report(self.symbol_list, orders)
            # 8. 更新持仓和资金
            self.positions = new_positions
            self.capitals = new_capitals
            self.capital_inflows = new_capital_inflows
            self.capital_outflows = new_capital_outflows

        # 检查是否所有标的都已完成计算
        if finish_num == symbol_num:
            earning_dt = pd.DataFrame({'symbol': self.symbol_list, 'init_time':self.init_time, 'init_capital':self.init_capitals, 'init_position':self.init_positions, 'init_close':self.init_closes, 'position':self.positions, 'close':self.closes, 'capital_inflow':self.capital_inflows, 'capital_outflow':self.capital_outflows})
            earning_dt['capital_flow'] = earning_dt['capital_inflow'] - earning_dt['capital_outflow']
            earning_dt['init_value'] = earning_dt['init_position'] * earning_dt['init_close']
            # 期末价值
            earning_dt['close_value'] = earning_dt['position'] * earning_dt['close']
            # 收益
            earning_dt['stock_returns'] = earning_dt['close_value'] - earning_dt['init_value'] - earning_dt['capital_flow']
            # 股票涨幅
            earning_dt['stock_rise_rate(%)'] = 100*(earning_dt['close'] - earning_dt['init_close'])/earning_dt['init_close']
            earning_dt['earning_rate(%)'] = 100*earning_dt['stock_returns'] / (earning_dt['init_value'] + earning_dt['init_capital'])
            print(earning_dt)
            # 总收益
            stock_mean_rise = earning_dt['stock_rise_rate(%)'].mean()
            print(f'stocks mean rise: {stock_mean_rise:.2f}%')
            total_init_capital = np.array(self.init_capitals).sum()
            total_init_value = earning_dt['init_value'].sum() + total_init_capital
            total_close_capital = np.array(self.capitals).sum()
            total_close_value = earning_dt['close_value'].sum() + total_close_capital
            total_earning = earning_dt['stock_returns'].sum() 
            total_return_rate = total_earning / total_init_value
            print(f'init_capital: {total_init_capital:.2f}')
            print(f'close_capital: {total_close_capital:.2f}')
            print(f'total earning: {total_earning:.2f}')
            print(f'total init value: {total_init_value}')
            print(f'total close value: {total_close_value:.2f}')
            print(f'total earning rate: {100 * total_return_rate : .2f}%')
            self.monitor.report_output()


if __name__ == "__main__":

    ############### 性能分析 ################
    """
    # 创建 LineProfiler 对象
    lp = LineProfiler()
    lp_wrapper = None

    # 创建交易系统实例
    trading_system = QuantTradingSystem(100000)

    # 启动交易系统
    #trading_system.run()

    # 添加要分析的函数
    lp_wrapper = lp(trading_system.run)

    # 执行函数并分析
    lp_wrapper()

    # 打印分析结果
    lp.print_stats()
    """

    def signal_handler(sig, frame):
       print("Ctrl+C pressed. Exiting...")
       sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    ############### 运行 ################
    #"""
    # 创建交易系统实例
    trading_system = QuantTradingSystem()
    # 启动交易系统
    trading_system.run()
    #"""
    


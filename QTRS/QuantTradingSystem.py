import pandas as pd
from data import data_engine as de
from strategies import strategy_engine as se
from execution import execution_engine as ee
from risk import risk_manager as rm
from portfolio import portfolio_manager as pm
from compliance import compliance_monitor as cm
from backtesters import back_tester as bt
from line_profiler import LineProfiler

"""
todo:
1. 当前持仓, 初始资金都变为数据的一部分
2. 策略引擎直接计算买入卖出的数量, 而不是比例
3. 资金组合管理用于控制资金的分配, 包括股票和现金的比例
"""

# 架构核心模块
class QuantTradingSystem:
    def __init__(self, inital_capital):
        self.init_capital = inital_capital  # 初始资金
        self.symbol_list = ['NVDA', 'AAPL', 'MSFT', 'GOOGL']  # 交易标的列表
        #self.symbol_list = ['AAPL']  # 交易标的列表
        #self.symbol_list = ['NVDA']  # 交易标的列表
        self.init_positions = [0, 0, 0, 0]  # 初始持仓
        self.lot_size_list = [1, 1, 1, 1]
        self.symbol_earnings = [0] * len(self.symbol_list)  # 当前收益

        self.capital = self.init_capital  # 当前资金
        self.positions = self.init_positions  # 当前持仓
        self.closes = [0] * len(self.symbol_list)  # 当前收盘价

        self.data_engine = de.DataEngine()  # 数据引擎
        self.strategy_engine = se.StrategyEngine() #策略引擎
        self.execution_engine = ee.ExecutionEngine()   #执行引擎
        self.risk_manager = rm.RiskManager() #风控模块
        self.portfolio = pm.PortfolioManager() #资金组合管理
        self.backtester = bt.Backtester()  #回测模块
        self.monitor = cm.ComplianceMonitor()  #合规监控

        assert len(self.symbol_list) == len(self.lot_size_list), 'symbol_list and lot_size_list must have the same length'
        assert len(self.symbol_list) == len(self.init_positions), 'symbol_list and lot_size_list must have the same length'

    def run(self):
        # 获取历史数据
        for symbol in self.symbol_list:
            self.data_engine.prefetch_data(symbol)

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
                data = self.data_engine.fetch_data(symbol=symbol)
                if (data is None) or (len(data) == 0):
                    finish_markers[index] = 1
                    finish_num += 1
                    signals.append(None)
                    continue
                # 更新最新价格
                self.closes[index] = data.loc[data.index[-1], 'close']
                # 2. 策略执行
                current_signal = self.strategy_engine.run_parallel(data)
                #signal = self.strategy_engine.run(data)
                signals.append(current_signal)
            if finish_num == symbol_num:
                break
            # 3. 风险管理
            self.risk_manager.dynamic_stoploss(signals)
            # 4. 资金分配
            new_positions, new_capital = self.portfolio.allocate_capital(self.symbol_list, self.symbol_earnings, self.positions, self.capital, signals, self.lot_size_list)
            # 5. 执行交易
            orders =self.execution_engine.execute_order(self.symbol_list, signals)
            # 6. 合规检查
            self.monitor.check_rules(self.symbol_list, orders)
            # 7. 监控和报告
            self.monitor.report(self.symbol_list, orders)
            # 8. 更新持仓和资金
            self.positions = new_positions
            self.capital = new_capital

        # 检查是否所有标的都已完成计算
        if finish_num == symbol_num:
            #############
            print(f'positions: {self.positions}')
            print(f'closes: {self.closes}')
            print(f'capital: {self.capital}')
            # 总价值
            total_value = self.capital
            for position, close in zip(self.positions, self.closes):
                total_value += position * close
            print(f'total value: {total_value}')
            # 总收益率
            total_return = (total_value - self.init_capital) / self.init_capital * 100
            print(f'total return : {total_return}%')
            ##############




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
    ############### 运行 ################
    #"""
    # 创建交易系统实例
    trading_system = QuantTradingSystem(100000)
    # 启动交易系统
    trading_system.run()
    #"""
    


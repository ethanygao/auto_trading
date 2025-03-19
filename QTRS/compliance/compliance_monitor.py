import pandas as pd

########## 合规监控模块 ##########
class ComplianceMonitor:
    def __init__(self):
        self.records = {}

    def check_rules(self, symbol_list, orders):
        # 监控每秒订单数, 撤单率等
        pass

    def report(self, symbol_list, orders):
        for index, symbol in enumerate(symbol_list):
            order = orders[index]
            if symbol not in self.records:
                self.records[symbol] = []
            self.records[symbol].append(order)
            #print(f'AAAAAAAAAAAAA {order}')
        

    def report_output(self):
        #print(self.records)
        pass
########## 资金管理模块 ##########
class PortfolioManager:
    def __init__(self, symbol_list, capitals, capital_inflows, capital_outflows, positions, lot_size_list, symbol_earnings):
        self.symbol_list = symbol_list
        self.capitals = capitals # 资金列表
        self.capital_inflows = capital_inflows # 资金流入列表
        self.capital_outflows = capital_outflows # 资金流出列表
        self.positions = positions # 持仓列表
        self.lot_size_list = lot_size_list # 手数列表
        self.symbol_earnings = symbol_earnings # 单个品种收益率
        pass

    def allocate_capital(self, signals):
        # 计算投资比例
        #ratio_list = [0.25, 0.25, 0.25, 0.25]
        #capital_list = [capital * ratio for ratio in ratio_list]
        
        for index, symbol in enumerate(self.symbol_list):
            cur_position = self.positions[index]
            cur_signal = signals[index]
            lot_size = self.lot_size_list[index]
            if cur_signal is None:
                continue

            cur_last_signal = cur_signal.loc[cur_signal.index[-1], :]
            side = cur_last_signal['side']
            if side == 0:
                continue
            price = cur_last_signal['price']
            if side > 0:
                # 买入信号
                if self.capitals[index] >= price * lot_size:
                    # 买
                    qty = int(self.capitals[index]/price/lot_size) * lot_size
                    cur_signal.loc[cur_signal.index[-1], 'qty'] =  qty
                    self.capitals[index] -= price * qty
                    self.positions[index] += qty
                    # 流入资金
                    self.capital_inflows[index] += price * qty
            elif side < 0:
                if cur_position > 0:
                    # 卖出信号
                    qty = cur_position
                    cur_signal.loc[cur_signal.index[-1], 'qty'] = qty
                    self.capitals[index] += price * qty
                    self.positions[index] -= qty
                    # 流出资金
                    self.capital_outflows[index] += price * qty
        return (self.positions, self.capitals, self.capital_inflows, self.capital_outflows)
    
    def update_capital(self):
        pass
########## 资金管理模块 ##########
class PortfolioManager:
    def __init__(self, initial_capital):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.positions = {}

    def allocate_capital(self, symbol, signals, lot_size):
        # 凯利公式资金分配
        # 计算最优投资比例
        side = signals.loc[signals.index[-1], 'side']
        if side == 0:
            return
        price = signals.loc[signals.index[-1], 'price']
        if side > 0:
            # 买入信号
            if self.current_capital >= price * lot_size:
                # 买一手
                qty = int(self.current_capital/price/lot_size) * lot_size
                signals.loc[signals.index[-1], 'qty'] =  qty
                self.current_capital -= price * qty
                if self.positions.get(symbol) is None:
                    self.positions[symbol] = qty
                else:
                    self.positions[symbol] += qty
                print(f'AAAAAAAAAAAAA {self.current_capital + self.positions[symbol] * price}')
        elif side < 0:
            if (self.positions.get(symbol) is not None) and self.positions[symbol] > 0:
                # 卖出信号
                qty = self.positions[symbol]
                signals.loc[signals.index[-1], 'qty'] = qty
                self.current_capital += price * qty
                assert not (self.positions.get(symbol) is None), 'positions is mismatch'
                self.positions[symbol] -= qty
                print(f'SSSSSSSSSSSSSSSSS {self.current_capital + self.positions[symbol] * price}')
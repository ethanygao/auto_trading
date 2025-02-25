########## 资金管理模块 ##########
class PortfolioManager:
    def __init__(self):
        pass

    def allocate_capital(self, symbol, position, capital, signals, lot_size):
        # 凯利公式资金分配
        # 计算最优投资比例
        side = signals.loc[signals.index[-1], 'side']
        if side == 0:
            return (position, capital)
        price = signals.loc[signals.index[-1], 'price']
        if side > 0:
            # 买入信号
            if capital >= price * lot_size:
                # 买一手
                qty = int(capital/price/lot_size) * lot_size
                signals.loc[signals.index[-1], 'qty'] =  qty
                capital -= price * qty
                position += qty
        elif side < 0:
            if position > 0:
                # 卖出信号
                qty = position
                signals.loc[signals.index[-1], 'qty'] = qty
                capital += price * qty
                position -= qty
        return (position, capital)
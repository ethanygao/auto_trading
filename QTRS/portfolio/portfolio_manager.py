########## 资金管理模块 ##########
class PortfolioManager:
    def __init__(self):
        pass

    def allocate_capital(self, symbol_list, symbol_earnings, positions, capital, signals, lot_size_list):
        # 计算投资比例
        #ratio_list = [0.25, 0.25, 0.25, 0.25]
        #capital_list = [capital * ratio for ratio in ratio_list]
        
        new_capital = capital
        for index, symbol in enumerate(symbol_list):
            cur_position = positions[index]
            cur_signal = signals[index]
            lot_size = lot_size_list[index]
            if cur_signal is None:
                continue

            cur_last_signal = cur_signal.loc[cur_signal.index[-1], :]
            side = cur_last_signal['side']
            if side == 0:
                continue
            price = cur_last_signal['price']
            if side > 0:
                # 买入信号
                if new_capital >= price * lot_size:
                    # 买一手
                    qty = int(new_capital/price/lot_size) * lot_size
                    cur_signal.loc[cur_signal.index[-1], 'qty'] =  qty
                    new_capital -= price * qty
                    positions[index] += qty
            elif side < 0:
                if cur_position > 0:
                    # 卖出信号
                    qty = cur_position
                    cur_signal.loc[cur_signal.index[-1], 'qty'] = qty
                    new_capital += price * qty
                    positions[index] -= qty
        return (positions, new_capital)
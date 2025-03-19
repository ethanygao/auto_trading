import sys
import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from argparse import ArgumentParser
import mplfinance as mpf

def plot(data, title, external_axes = None, warn_too_much_data=600):
    # 定义显示效果
    market_colors = mpf.make_marketcolors(up='red', down='green', edge='inherit', wick='inherit', volume='inherit')
    style = mpf.make_mpf_style(base_mpf_style='yahoo', marketcolors=market_colors)
    if external_axes == None:
        # 第一次绘制
        # 显示MA
        ma_plot = [mpf.make_addplot(data['ma5'], color='orange', label='ma5'),
               mpf.make_addplot(data['ma10'], color='deepskyblue', label='ma10'),
               mpf.make_addplot(data['ma20'], color='violet', label='ma20'),
               mpf.make_addplot(data['ma30'], color='blue', label='ma30'),
               mpf.make_addplot(data['ma60'], color='limegreen', label='ma60'),
               mpf.make_addplot(data['ma120'], color='tomato', label='ma120'),
               mpf.make_addplot(data['ma250'], color='skyblue', label='ma250')]
        #addplot = ma_plot

        # 定义 MACD 子图
        macd_plot = [mpf.make_addplot(data['macd_dif'], panel=2, color='orange', ylabel='DIF'),  # DIF 线（蓝色）
                mpf.make_addplot(data['macd_dea'], panel=2, color='deepskyblue', ylabel='DEA'),  # DEA 线（橙色）
                mpf.make_addplot(data['macd'], 
                     type='bar', 
                     width=0.7, 
                     panel=2, 
                     color=list((data['macd'] > 0).map({True: 'red', False: 'green'})),  # 柱状图按正负分色
                     alpha=1.0, 
                     secondary_y=False)]
        addplot = macd_plot

        # 定义 BOLL 子图
        boll_plot = [mpf.make_addplot(data['boll_upper'], color='orange', label='boll_upper', secondary_y=False),  # 上轨线
                mpf.make_addplot(data['boll_mid'], color='deepskyblue', label='boll_mid', secondary_y=False),  # 中轨线
                mpf.make_addplot(data['boll_lower'], color='violet', ylabel='boll_lower', secondary_y=False)]
        addplot += boll_plot

        """
        # 显示回测结果
        back_testing_plot = [mpf.make_addplot(data['capital'], type='line', color='red', label='equity_curve', secondary_y=True)]
        addplot += buy_sell_plot
        
        # 显示买卖信号
        buy_sell_plot = [mpf.make_addplot(data['buy_signal'], type='scatter', markersize=50, marker='^', color='green', label='buy', secondary_y=False),
                     mpf.make_addplot(data['sell_signal'], type='scatter', markersize=50, marker='v', color='red', label='sell', secondary_y=False)]
        addplot += back_testing_plot
        """

        type = 'candle' if len(data) < warn_too_much_data else 'line'

        ret_figure, ret_axes = mpf.plot(data, type=type, style=style, title=title, ylabel='Price (HKD)',addplot=addplot, volume=True, returnfig=True, warn_too_much_data=warn_too_much_data)

        return ret_figure, ret_axes
    else:
        # 更新
        # 显示MA
        ma_plot = [mpf.make_addplot(data['ma5'], color='orange', label='ma5', ax=external_axes[0]),
               mpf.make_addplot(data['ma10'], color='deepskyblue', label='ma10', ax=external_axes[0]),
               mpf.make_addplot(data['ma20'], color='violet', label='ma20', ax=external_axes[0]),
               mpf.make_addplot(data['ma30'], color='blue', label='ma30', ax=external_axes[0]),
               mpf.make_addplot(data['ma60'], color='limegreen', label='ma60', ax=external_axes[0]),
               mpf.make_addplot(data['ma120'], color='tomato', label='ma120', ax=external_axes[0]),
               mpf.make_addplot(data['ma250'], color='skyblue', label='ma250', ax=external_axes[0])]

        # 显示回测结果
        back_testing_plot = [mpf.make_addplot(data['equity_curve'], type='line', color='red', label='equity_curve', secondary_y=True, ax=external_axes[1])]

        # 显示买卖信号
        buy_sell_plot = [mpf.make_addplot(data['buy_signal'], type='scatter', markersize=50, marker='^', color='green', label='buy', secondary_y=False, ax=external_axes[0]),
                     mpf.make_addplot(data['sell_signal'], type='scatter', markersize=50, marker='v', color='red', label='sell', secondary_y=False, ax=external_axes[0])]

        type = 'candle' if len(data) < warn_too_much_data else 'line'
        mpf.plot(data, type=type, ax=external_axes[0], style=style, ylabel='Price (USD)',addplot=ma_plot + buy_sell_plot + back_testing_plot, volume=external_axes[2])        

        return None, None
    
if __name__ == '__main__':
    parser = ArgumentParser(description='Plot a backtest dataform')
    parser.add_argument('--csv', type=str, help='csv file for backtest')
    args = parser.parse_args(sys.argv[1:])

    if args.csv is None:
        parser.print_help()
        exit()

    if not os.path.exists(args.csv):
        print(f'{args.csv} file is not exist')
    
    data = pd.read_csv(args.csv)
    data = data.set_index('date')
    data.index = pd.to_datetime(data.index, utc=True)
    plot(data, f'{args.csv}')

    plt.show()

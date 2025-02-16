import sys
import pandas as pd
import numpy as np
import pickle
from datetime import datetime
from argparse import ArgumentParser
import mplfinance as mpf
from wnetwork import network_connector as nc
import matplotlib.animation as animation
import matplotlib.pyplot as plt
import _thread
import time

# 定义显示效果
market_colors = mpf.make_marketcolors(up='red', down='green', edge='inherit', wick='inherit', volume='inherit')
style = mpf.make_mpf_style(base_mpf_style='yahoo', marketcolors=market_colors)
figure = None
axes = None
data = None

def plot(data, title, external_axes = None, warn_too_much_data=5000):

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

        # 显示回测结果
        back_testing_plot = [mpf.make_addplot(data['capital'], type='line', color='red', label='equity_curve', secondary_y=True)]

        # 显示买卖信号
        buy_sell_plot = [mpf.make_addplot(data['buy_signal'], type='scatter', markersize=50, marker='^', color='green', label='buy', secondary_y=False),
                     mpf.make_addplot(data['sell_signal'], type='scatter', markersize=50, marker='v', color='red', label='sell', secondary_y=False)]
        
        type = 'candle' if len(data) < warn_too_much_data else 'line'
        
        ret_figure, ret_axes = mpf.plot(data, type=type, style=style, title=title, ylabel='Price (HKD)',addplot=ma_plot + buy_sell_plot + back_testing_plot, volume=True, returnfig=True, warn_too_much_data=warn_too_much_data)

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
        mpf.plot(data, type=type, ax=external_axes[0], style=style, ylabel='Price (HKD)',addplot=ma_plot + buy_sell_plot + back_testing_plot, volume=external_axes[2])        

        return None, None

# 刷新显示
def update_plot(frame):
    global data
    global axes

    if axes is None:
        return
    for axes_elem in axes:
        axes_elem.clear()  # 清除当前图表
    plot(data, f'BackTest', axes)

def view():
    global data
    global axes
    while (data is None):
        time.sleep(0.1)
        continue
    figure, axes = plot(data, f'BackTest')

    # 创建动画
    ani = animation.FuncAnimation(figure, update_plot, frames=60, interval=100)  #更新间隔单位为ms
    plt.show()

def recv_thread_loop(ip, port):
    global data
    server = nc.socket_server(ip, port)
    server.listen()
    while True:
        socket, addr = server.accept()
        while socket != None:
            recv_data = server.recv()
            if recv_data != None and len(recv_data) > 0:
                new_line = pickle.loads(recv_data)
                if data is None:
                    data = new_line.to_frame().T
                else:
                    data = pd.concat([data, new_line.to_frame().T])
                
                convert_float_columns = ['open', 'high', 'low', 'close', 'volume', 'capital', 'buy_signal', 'sell_signal', 'equity_curve', 'last_buy_price', 'cost_price', 'ma5', 'ma10', 'ma20', 'ma30', 'ma60', 'ma120', 'ma250']
                convert_int_columns = ['position']
                data[convert_float_columns] = data[convert_float_columns].astype(float)
                data[convert_int_columns] = data[convert_int_columns].astype(int)
                
                print(f'BBBBBBBBBBBBBBBB {len(data)}\n{new_line}')
    server.close()


if __name__ == '__main__':
    parser = ArgumentParser(description='Receive data from socket and plot it')
    parser.add_argument('--ip', type=str, default='127.0.0.1', help='IP address of the socket')
    parser.add_argument('--port', type=int, default=6009, help='Port of the socket')
    args = parser.parse_args(sys.argv[1:])

    _thread.start_new_thread(recv_thread_loop, (args.ip, args.port))

    view()

    print('exit network viewer')
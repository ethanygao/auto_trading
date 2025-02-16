import futu as ft
import mplfinance as mpf
import pandas as pd
import numpy as np
import pickle
from datetime import datetime, timedelta
import os
import sys
import threading
import time
import json
import wfinance.finance as wf
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from wnetwork import network_connector as nc

# 股票代码
#code = 'HK.00700'
code = 'HK.01810'
# 每手股数
lot_size = 200
interval = ft.KLType.K_DAY
# K线条数
# 一年约为250
# 一天的分钟线约为330 = (16-9)*60 + 30 - 60，开盘9:30-12:00, 13:00-16:00
k_len = 250*5

csv_filename = f'data/{code}_{interval}_{k_len}.csv'

########################## 获取K线数据 ##########################
if os.path.exists(csv_filename):
    # 从文件读取
    data = pd.read_csv(csv_filename)
    print(f'read data from csv:{csv_filename}')
else:
    quote_contex = ft.OpenQuoteContext(host='127.0.0.1', port=11111)
    # 订阅K线数据
    ret_sub, err_message = quote_contex.subscribe([code], [interval], subscribe_push=False)
    # 先订阅 K 线类型。订阅成功后 OpenD 将持续收到服务器的推送，False 代表暂时不需要推送给脚本
    if ret_sub == ft.RET_OK:  # 订阅成功
        # 330 = (16-9)*60 + 30 - 60，开盘9:30-12:00, 13:00-16:00
        ret, data = quote_contex.get_cur_kline(code, k_len, interval, ft.AuType.QFQ)  # 获取港股00700最近的每分钟K线数据
        if ret == ft.RET_OK:
            print(type(data))
            print(data)
            print(data['turnover_rate'][0])   # 取第一条的换手率
            print(data['turnover_rate'].values.tolist())   # 转为 list
            # 保存数据
            data.to_csv(csv_filename)
        else:
            print('error:', data)
    else:
        print('subscription failed', err_message)
    quote_contex.close()  # 关闭当条连接，OpenD 会在1分钟后自动取消相应股票相应类型的订阅

# 数据类型为pandas的DataFrame
# 数据格式如下
'''
        code  name             time_key   open  close   high    low   volume     turnover  pe_ratio  turnover_rate  last_close    
0   HK.00700  腾讯控股  2025-02-06 15:01:00  418.4  418.6  418.6  418.0   117000   48936500.0       0.0            0.0       418.2
1   HK.00700  腾讯控股  2025-02-06 15:02:00  418.6  418.6  418.8  418.4    76400   31985905.5       0.0            0.0       418.6
2   HK.00700  腾讯控股  2025-02-06 15:03:00  418.8  419.0  419.0  418.6   123400   51687950.0       0.0            0.0       418.6
3   HK.00700  腾讯控股  2025-02-06 15:04:00  419.0  419.0  419.2  418.8    72500   30377900.0       0.0            0.0       419.0
'''

########################## 转换为mplfinance可读的格式 ##########################
# 设置index为DatetimeIndex
data = data.set_index('time_key')
data.index = pd.to_datetime(data.index)

########################## 初始化数据 ##########################
init_capital = 100000
wf.wfinance.init_data(data, init_captial=init_capital)

########################## 使用mplfinance显示 ##########################
# 定义显示效果
market_colors = mpf.make_marketcolors(up='red', down='green', edge='inherit', wick='inherit', volume='inherit')
style = mpf.make_mpf_style(base_mpf_style='yahoo', marketcolors=market_colors)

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

        #ret_figure, ret_axes = mpf.plot(data, type='candle', style=style, title=title, ylabel='Price (HKD)', volume=True, returnfig=True)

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

# 更新数据
def update(interval):
    global data
    global new_data

    # 更新数据
    global end_index
    end_index += 1
    
    is_finish = end_index > len(data)
    if is_finish:
        return True

    new_data = data.iloc[0:end_index]
    
    # 写入上一个交易时段的数据到最新交易时段数据
    wf.wfinance.preprocess_new_data(new_data)

    # 数据处理
    # 更新ma
    wf.wfinance.calculate_ma(new_data)

    # 计算买卖信号
    buy_singal, sell_singal = wf.calculate_buy_sell_signals(new_data)    

    # 操作
    final_buy_singal, final_sell_singal, final_capital, final_position, final_equity_curve = wf.operate(new_data, lot_size, take_profit=0.2, stop_loss=0.2)

    # 回写历史数据
    wf.wfinance.write_back_last_data(new_data, data)

    # 输出关键日志
    if (np.isnan(final_buy_singal) == False) or (np.isnan(final_sell_singal) == False):
        wf.wfinance.print_key_log(new_data)

    return False

# 设置初始数据
end_index = 10
new_data = data.iloc[0:end_index]
send_index = 0
 # 更新ma
wf.wfinance.calculate_ma(new_data)
figure, axes = plot(new_data, f'{code} Price')

def update_thread_loop(thread_name, update_interval):
    global data
    while True:
        is_finish = update(update_interval)

        if(is_finish):
            print(f'finish to back testing: last capital is {data.iloc[-1, :]["equity_curve"]}')
            break

# 发送数据
def send_thread_loop():
    global new_data, data, send_index
    client = nc.socket_client('127.0.0.1', 6009)
    success = client.try_connect()
    if success == False:
        return
    while success:
        if send_index >= len(data):
            print('finish to send data')
            break
        if send_index >= len(new_data):
            continue
        raw_data = pickle.dumps(new_data.iloc[send_index])
        send_index += 1
        client.send_raw(raw_data)
        time.sleep(0.01)
        

thread_name = 'update_data'
update_interval = None
update_thread = threading.Thread(target=update_thread_loop, args=(thread_name, update_interval))
update_thread.start()
send_thread = threading.Thread(target=send_thread_loop, args=())
send_thread.start()

# 刷新显示
def update_plot(frame):
    global new_data

    for axes_elem in axes:
        axes_elem.clear()  # 清除当前图表
    plot(new_data, f'{code} Price', axes)


# 创建动画
#ani = animation.FuncAnimation(figure, update_plot, interval=100)  #更新间隔单位为ms

# 显示图表
#plt.show()

update_thread.join()
send_thread.join()
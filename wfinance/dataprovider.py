# -*- coding: UTF-8 -*-

import futu as ft
import pandas as pd
import os

class wdataprovider:
    def __init__(self, code : str, kline_type : str, start_datetime : pd.Timestamp, k_len:int):
        self.code = code
        self.kline_type = kline_type
        self.start_datetime = start_datetime
        self.k_len = k_len

        # 检查输入类型
        if (kline_type != ft.KLType.K_DAY) and (kline_type != ft.KLType.K_1M):
            raise TypeError('kline_type must be ft.KLType.K_DAY or ft.KLType.K_1M')

        #start_datetime_str = start_datetime.strftime('%Y-%m-%d %H-%M-%S')
        #self.cache_filename = f'cache/{self.code}_{self.kline_type}_{start_datetime_str}_{self.k_len}.csv'

        self.cache_filename = f'cache/{self.code}_{self.kline_type}_{self.k_len}.csv'

        # 检查缓存文件目录是否存在，不存在则创建
        if os.path.exists(os.path.dirname(self.cache_filename)) == False:
            os.mkdir(os.path.dirname(self.cache_filename))

        # 检查缓存文件是否存在，存在则从文件读取，不存在则从服务器获取
        if os.path.exists(self.cache_filename):
            # 从文件读取
            self.data = pd.read_csv(self.cache_filename)
            print(f'read data from csv:{self.cache_filename}')
        else:
            # 从服务器获取
            quote_contex = ft.OpenQuoteContext(host='127.0.0.1', port=11111)
            # 订阅K线数据
            ret_sub, err_message = quote_contex.subscribe([code], [kline_type], subscribe_push=False)
            # 先订阅 K 线类型。订阅成功后 OpenD 将持续收到服务器的推送，False 代表暂时不需要推送给脚本
            if ret_sub == ft.RET_OK:  # 订阅成功
                # 330 = (16-9)*60 + 30 - 60，开盘9:30-12:00, 13:00-16:00
                ret, self.data = quote_contex.get_cur_kline(code, k_len, kline_type, ft.AuType.QFQ)  # 获取港股00700最近的每分钟K线数据
                if ret == ft.RET_OK:
                    print("get data from server success")
                    # 保存数据
                    self.data.to_csv(self.cache_filename)
                else:
                    print('error:', self.data)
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
        self.data = self.data.set_index('time_key')
        self.data.index = pd.to_datetime(self.data.index)
    
    def get_data(self):
        return self.data
    
    def data_iter(self):
        for i in range(len(self.data)):
            yield self.data.iloc[i]
    
    
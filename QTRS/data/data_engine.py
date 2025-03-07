import pandas as pd
import datetime as dt
import os


########### 数据引擎 ##########
class DataEngine:
    def __init__(self):
        self.sources = {
            'yfinance': self._fetch_yfinance,
            'futu': self._fetch_futu}
        # 存储模拟交易数据, key: symbol, value: DataFrame
        self.simulate_generator = {}
        self.simulate_data = {}

    def prefetch_data(self, symbol, period, interval, source='simulate'):
        if source == 'simulate':
            #period = '5y'
            #period = '6mo'
            #period = 'max'
            #interval = '1d'
            cache_path = 'cache'

            if self.simulate_data.get(symbol) is None:
                cache_history_file_name = f"{symbol}_{period}_{interval}_{dt.date.today()}_data.csv"
                cache_history_full_path = f'{cache_path}/{cache_history_file_name}'
                if(os.path.exists(cache_history_full_path)):
                    # 从缓存文件读取数据
                    self.simulate_data[symbol] = pd.read_csv(cache_history_full_path)
                    print(f'fetch data for {symbol} from cache {cache_history_full_path}')
                    self.simulate_data[symbol] = self.simulate_data[symbol].set_index('Date')
                    #self.simulate_data[symbol].index = pd.to_datetime(self.simulate_data[symbol].index)
                else:
                    # 使用yfinance获取数据
                    self.simulate_data[symbol] = self._fetch_yfinance(symbol, period, interval)
                    if len(self.simulate_data[symbol]) == 0:
                        self.simulate_data[symbol] = self._fetch_futu(symbol, period, interval)
                        print(f'fetch data for {symbol} from futu')
                    else:
                        print(f'fetch data for {symbol} from yfinance')
            # 创建模拟数据生成器
            if self.simulate_generator.get(symbol) is None:
                self.simulate_generator[symbol] = self._simulate_generator(self.simulate_data[symbol])

    def fetch_data(self, symbol, period, interval, source='simulate'):
        data = None
        if source == 'simulate':
            # 获取模拟交易数据
            data = self._fetch_simulate(symbol, period, interval)
        elif source == 'yfinance':
            # 使用yfinance获取数据
            data = self._fetch_yfinance(symbol, period, interval)
        elif source == 'futu':
            # 使用富途获取数据
            data = self._fetch_futu(symbol, period, interval)
        #assert (len(data) != 0), f'获取{symbol}数据失败'
        return self._preprocess(data)

    def _preprocess(self, data):
        # 数据清洗与提取特征
        if data is None:
            return None
        # 列名切换小写
        data.index.name = data.index.name.lower()
        data.columns = data.columns.str.lower()
        # 计算ma
        self._preprocess_ma(data)
        return data

    def _fetch_simulate(self, symbol, period, interval):
        try:
            return next(self.simulate_generator[symbol])
        except StopIteration:
            return None

    def _simulate_generator(self, data):
        data_len = len(data)
        for i in range(data_len - 10):
            # 返回部分数据的拷贝
            yield data.iloc[0:i + 10].copy()
 

    def _fetch_yfinance(self, symbol, period, interval):
        import yfinance as yf
        #period = '5y'
        #period = '1y'
        #period = '6mo'
        #period = 'max'
        #interval = '1d'

        cache_path = 'cache'
        cache_history_file_name = f"{symbol}_{period}_{interval}_{dt.date.today()}_data.csv"
        cache_history_full_path = f'{cache_path}/{cache_history_file_name}'

        if(os.path.exists(cache_history_full_path)):
            data = pd.read_csv(cache_history_full_path)
        else:
            # 使用yfinance获取数据
            data = yf.Ticker(symbol).history(period=period, interval=interval)
            if len(data) != 0:
                # 保存数据到CSV文件
                if (os.path.exists('cache') == False):
                    os.mkdir('cache')
                data.to_csv(cache_history_full_path)
        
        return data
    
    def _fetch_futu(self, symbol, period, interval):
        from futu import OpenQuoteContext
        quote_ctx = OpenQuoteContext(host='127.0.0.1', port=11111)
        ret, data = quote_ctx.get_market_snapshot([symbol])
        quote_ctx.close()
        return data

    def _preprocess_ma(self, data):
        # 计算ma
        data.loc[:,'ma5'] = data.loc[:, 'close'].rolling(window=5, min_periods=1).mean() #5日移动均线
        data.loc[:,'ma10'] = data.loc[:, 'close'].rolling(window=10, min_periods=1).mean() #10日移动均线
        data.loc[:,'ma20'] = data.loc[:, 'close'].rolling(window=20, min_periods=1).mean() #20日移动均线
        data.loc[:,'ma30'] = data.loc[:, 'close'].rolling(window=30, min_periods=1).mean() #30日移动均线
        data.loc[:,'ma60'] = data.loc[:, 'close'].rolling(window=60, min_periods=1).mean() #60日移动均线
        data.loc[:,'ma120'] = data.loc[:, 'close'].rolling(window=120, min_periods=1).mean() #120日移动均线
        data.loc[:,'ma250'] = data.loc[:, 'close'].rolling(window=250, min_periods=1).mean() #250日移动均线
        return data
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

    def prefetch_data(self, symbol, period, interval, backtest_period, source='simulate'):
        if source == 'simulate':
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

                    #################################
                    # 以下代码用于测试，实际使用时请删除
                    """
                    self._preprocess(self.simulate_data[symbol])
                    basename = os.path.basename(cache_history_full_path)
                    self.simulate_data[symbol].to_csv(f'output/{basename}_preprocessed.csv')
                    print(f'AAAAAAAAAAAA {cache_history_full_path + "_preprocessed"}')
                    """
                    #################################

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
                self.simulate_generator[symbol] = self._simulate_generator(self.simulate_data[symbol], backtest_period)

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

    def _simulate_generator(self, data, backtest_period):
        data_len = len(data)
        for i in range(backtest_period):
            # 返回部分数据的拷贝
            yield data.iloc[i : i + data_len - backtest_period].copy()
 

    def _fetch_yfinance(self, symbol, period, interval):
        import yfinance as yf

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
        ma_period_list = [5, 10, 12, 20, 26, 30, 60, 120, 250]
        for period in ma_period_list:
            self._calculate_ma(data, period)
        # 计算macd
        self._calculate_macd(data)
        # 计算boll
        self._calculate_boll(data)

        return data
    
    def _calculate_ma(self, data, period):
        ma_name = f'ma{period}'
        data.loc[:, ma_name] = data.loc[:, 'close'].rolling(window=period, min_periods=1).mean() #周期为period的移动均值
        return data

    def _calculate_macd(self, data, short_span=12, long_span=26, signal_span=9):
        # 计算短周期的EMA
        ema_short_name = f'ema_{short_span}'
        ema_long_name = f'ema_{long_span}'
        data[ema_short_name] = data['close'].ewm(span=short_span, adjust=False).mean()
        # 计算长周期的EMA
        data[ema_long_name] = data['close'].ewm(span=long_span, adjust=False).mean()
        # 计算dif
        data['macd_dif'] = data[ema_short_name] - data[ema_long_name]
        # 计算dea
        data['macd_dea'] = data['macd_dif'].ewm(span=signal_span, adjust=False).mean()
        # 计算histogram
        data['macd'] = (data['macd_dif'] - data['macd_dea']) * 2
        return data
    
    # 计算布林线
    def _calculate_boll(self, data, period=20, std_num=1):
        ma_name = f'ma{period}'
        if ma_name not in data.columns:
            data = self._calculate_ma(data, period)
        data['boll_mid'] = data[ma_name]
        data['std'] = data['close'].rolling(window=period, min_periods=1).std()
        data['std_ema5'] = data['std'].ewm(span=5, adjust=False).mean()
        data['boll_upper'] = data[ma_name] + std_num * data['std']
        data['boll_lower'] = data[ma_name] - std_num * data['std']
        return data

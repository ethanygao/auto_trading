#package wfinance

#from dataprovider import wdataprovider

if __name__ == "__main__":
    from dataprovider import wdataprovider
    import pandas as pd
    from datetime import datetime
    import futu as ft

    start_datetime = pd.to_datetime(datetime.now())
    start_datetime_str = start_datetime.strftime('%Y-%m-%d %H-%M-%S')
    print(start_datetime_str)

    data_provider = wdataprovider('HK.00700', ft.KLType.K_DAY, start_datetime, 1000)
    #print(data_provider.get_data())
    for data in data_provider.data_iter():
        print("\n\n")
        print(data)

"""一次性：在本機抓取各年份真實資料，存成 data/seed/ 供部署時當初始快取。
用法（專案根目錄）：python make_seed.py，完成後把 data/seed/ 一起 commit。"""
import os, time
os.environ['CACHE_DIR'] = 'data/seed'
os.makedirs('data/seed', exist_ok=True)
from datetime import date
from services import metrics

for y in range(2015, date.today().year):
    print('載入', y, flush=True)
    while metrics.snapshot(y)['loading']:
        time.sleep(2)
time.sleep(20)  # 等前一年人口等背景工作寫檔
print('完成：', sorted(os.listdir('data/seed')))

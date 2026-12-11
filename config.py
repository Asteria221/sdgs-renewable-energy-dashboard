import os
FRESH_SECONDS = int(os.environ.get('CACHE_TTL_SECONDS', '21600'))
STALE_SECONDS = 7 * 86400
CACHE_DIR = os.environ.get('CACHE_DIR', '/tmp')
DEFAULT_YEARS = [2024, 2025]
BUILD_BUDGET = 26
COUNTRIES = [
    {'code': 'NOR', 'name_zh': '挪威', 'name_en': 'Norway', 'aliases': ['norway']},
    {'code': 'DEU', 'name_zh': '德國', 'name_en': 'Germany', 'aliases': ['germany']},
    {'code': 'AUS', 'name_zh': '澳洲', 'name_en': 'Australia', 'aliases': ['australia']},
    {'code': 'USA', 'name_zh': '美國', 'name_en': 'United States', 'aliases': ['usa', 'united states of america']},
    {'code': 'CHN', 'name_zh': '中國', 'name_en': 'China', 'aliases': ['china']},
    {'code': 'JPN', 'name_zh': '日本', 'name_en': 'Japan', 'aliases': ['japan']},
    {'code': 'BRA', 'name_zh': '巴西', 'name_en': 'Brazil', 'aliases': ['brazil']},
    {'code': 'GBR', 'name_zh': '英國', 'name_en': 'United Kingdom', 'aliases': ['uk', 'united kingdom']},
    {'code': 'TWN', 'name_zh': '台灣', 'name_en': 'Taiwan', 'aliases': ['chinese taipei', 'taiwan']},
    {'code': 'KOR', 'name_zh': '韓國', 'name_en': 'South Korea', 'aliases': ['korea rep', 'korea (republic of)', 'republic of korea']},
]
REN_ITEMS = [
    ('Renewable hydropower', '水力（再生）'), ('Solar photovoltaic', '太陽光電'), ('Solar thermal energy', '太陽熱能發電'),
    ('Onshore wind energy', '陸域風力'), ('Offshore wind energy', '離岸風力'), ('Marine energy', '海洋能'),
    ('Solid biofuels', '固態生質燃料'), ('Liquid biofuels', '液態生質燃料'), ('Gas biofuels', '氣態生質燃料'),
    ('Renewable waste', '可再生廢棄物'), ('Geothermal energy', '地熱'),
]
NON_ITEMS = [
    ('Coal', '煤'), ('Natural gas', '天然氣'), ('Oil', '石油'), ('Other fossil fuels', '其他化石燃料'),
    ('Nuclear energy', '核能'), ('Mechanical storage (Pumped hydro)', '抽蓄水力'),
    ('Non-renewable waste', '非再生廢棄物'), ('Other non-renewable energy', '其他非再生能源'),
    ('Oil shale-sands', '油頁岩／油砂'), ('Peat and peat products', '泥煤'),
]
# 跨國比較用的能源類別：key, 中文, 英文, IRENA 項目, 台灣能源署欄位
TYPES = [
    ('hydro', '水力', 'Hydropower', ['Renewable hydropower'], 'hydro'),
    ('solar_pv', '太陽光電', 'Solar PV', ['Solar photovoltaic'], 'solar'),
    ('wind', '風力', 'Wind', ['Onshore wind energy', 'Offshore wind energy'], 'wind'),
    ('bio', '生質能', 'Bioenergy', ['Solid biofuels', 'Liquid biofuels', 'Gas biofuels'], 'bio'),
    ('waste', '再生廢棄物', 'Renewable waste', ['Renewable waste'], 'waste'),
    ('geothermal', '地熱', 'Geothermal', ['Geothermal energy'], 'geothermal'),
    ('solar_thermal', '太陽熱能發電', 'Solar thermal', ['Solar thermal energy'], None),
    ('marine', '海洋能', 'Marine', ['Marine energy'], None),
]

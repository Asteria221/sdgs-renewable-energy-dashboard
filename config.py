import os
CACHE_TTL_SECONDS = int(os.environ.get('CACHE_TTL_SECONDS', '21600'))
COUNTRIES = [
    {'code': 'NOR', 'name_zh': '挪威', 'name_en': 'Norway', 'aliases': ['norway']},
    {'code': 'DEU', 'name_zh': '德國', 'name_en': 'Germany', 'aliases': ['germany']},
    {'code': 'AUS', 'name_zh': '澳洲', 'name_en': 'Australia', 'aliases': ['australia']},
    {'code': 'USA', 'name_zh': '美國', 'name_en': 'United States', 'aliases': ['united states of america', 'united states']},
    {'code': 'CHN', 'name_zh': '中國', 'name_en': 'China', 'aliases': ['china']},
    {'code': 'JPN', 'name_zh': '日本', 'name_en': 'Japan', 'aliases': ['japan']},
    {'code': 'BRA', 'name_zh': '巴西', 'name_en': 'Brazil', 'aliases': ['brazil']},
    {'code': 'GBR', 'name_zh': '英國', 'name_en': 'United Kingdom', 'aliases': ['united kingdom of great britain and northern ireland', 'united kingdom']},
    {'code': 'TWN', 'name_zh': '台灣', 'name_en': 'Taiwan', 'aliases': ['chinese taipei', 'taiwan']},
    {'code': 'KOR', 'name_zh': '韓國', 'name_en': 'South Korea', 'aliases': ['korea (republic of)', 'republic of korea', 'korea, republic of', 'south korea']},
]

import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

def build_export(data):
    wb = Workbook(); ws = wb.active; ws.title = str(data['year'])
    ws.append(['排名', '國碼', '國家', '年份', '再生能源容量 (MW)', '人口', '人均容量 (W/人)', '年增率 (%)', '容量來源', '人口來源', '狀態'])
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='0B2447')
    for r in data['ranked'] + [r for r in data['countries'] if not r['w_per_capita']]:
        ws.append([r['rank'], r['code'], r['name_zh'], data['year'], r['capacity_mw'], r['population'],
                   r['w_per_capita'], r['yoy_pct'], r['capacity_source'], r['population_source'], r['status']])
    for col, w in zip('ABCDEFGHIJK', [6, 8, 10, 8, 18, 16, 16, 12, 14, 14, 10]):
        ws.column_dimensions[col].width = w
    ws2 = wb.create_sheet('說明')
    for line in ['SDG 7.b.1：再生能源發電裝置容量（人均瓦特）',
                 'W/人 = 容量(MW) × 1,000,000 ÷ 人口',
                 '容量：IRENA Power Capacity and Generation；台灣為經濟部能源署開放資料（單位千瓩，1 千瓩 = 1 MW）',
                 '人口：World Bank SP.POP.TOTL；台灣為內政部戶政司開放 API（12 月底）',
                 '無資料者留空，不推估。']:
        ws2.append([line])
    ws2.column_dimensions['A'].width = 100
    s = io.BytesIO(); wb.save(s); s.seek(0)
    return s

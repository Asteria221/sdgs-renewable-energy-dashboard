import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

HEAD = PatternFill('solid', fgColor='1D4ED8')

def _sheet(wb, title, header, rows, widths):
    ws = wb.create_sheet(title)
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = HEAD
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w

def build_export(data):
    wb = Workbook(); wb.remove(wb.active); y = data['year']
    order = data['ranked'] + [r for r in data['countries'] if not r['w_per_capita']]
    _sheet(wb, '總覽', ['排名', '國碼', '國家', '年份', '再生能源容量 (MW)', '非再生能源容量 (MW)', '再生占比 (%)', '非再生占比 (%)',
                      '人口', '人均容量 (W/人)', '年增率 (%)', '容量來源', '人口來源'],
           [[r['rank'], r['code'], r['name_zh'], y, r['capacity_mw'], r['non_mw'], r['ren_share'], r['non_share'], r['population'],
             r['w_per_capita'], r['yoy_pct'], r['capacity_source'], r['population_source']] for r in order],
           [6, 8, 10, 8, 18, 20, 12, 14, 16, 16, 12, 24, 14])
    for key, title, label in (('ren_items', '再生能源明細', '再生能源'), ('non_items', '非再生能源明細', '非再生能源')):
        rows = [[r['code'], r['name_zh'], y, label, i['name_zh'], i['name_en'], i['mw'], i['pct_group'], i['pct_total'], '是' if i['residual'] else '']
                for r in order for i in r[key]]
        _sheet(wb, title, ['國碼', '國家', '年份', '類別', '項目', '英文名稱', '容量 (MW)', '占該類 (%)', '占總容量 (%)', '差額項'],
               rows, [8, 10, 8, 12, 18, 30, 16, 12, 14, 8])
    rows = [[r['code'], r['name_zh'], y, t['name_zh'], t['name_en'], t['mw'], t['w']] for r in order for t in r.get('types', [])]
    _sheet(wb, '各類再生能源比較', ['國碼', '國家', '年份', '能源類別', '英文', '容量 (MW)', '人均 (W/人)'], rows, [8, 10, 8, 16, 18, 16, 14])
    ws = wb.create_sheet('說明')
    for line in ['SDG 7.b.1：再生能源發電裝置容量（人均瓦特）',
                 'W/人 = 再生能源容量(MW) × 1,000,000 ÷ 人口',
                 '占比 = 項目容量 ÷（再生能源合計 + 非再生能源合計），為裝置容量占比，非發電量占比。',
                 '九國：IRENA Power Capacity and Generation（Installed Capacity, MW）與 World Bank SP.POP.TOTL',
                 '台灣：經濟部能源署「發電裝置容量年資料」（千瓩，1 千瓩 = 1 MW）與內政部戶政司人口',
                 '各類再生能源比較：風力＝陸域＋離岸；生質能＝固態＋液態＋氣態生質燃料（IRENA）。台灣無「太陽熱能發電」「海洋能」分項。',
                 '「其他／彙總差額」= 來源提供的合計值 − 已列出細項之和，僅在差額大於 0.5 MW 時列出。無資料者留空，不推估。']:
        ws.append([line])
    ws.column_dimensions['A'].width = 120
    s = io.BytesIO(); wb.save(s); s.seek(0)
    return s

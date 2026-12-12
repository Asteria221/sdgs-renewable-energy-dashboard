import threading
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from config import COUNTRIES
from services import excel_io, metrics

app = Flask(__name__)
VALID = {c['code'] for c in COUNTRIES}

def _year():
    try:
        y = int(request.args.get('year', 2024))
    except ValueError:
        return None
    return y if 2005 <= y <= datetime.now().year - 1 else None

def _warm():
    for y in (2024, 2025):
        metrics.snapshot(y)

threading.Thread(target=_warm, daemon=True).start()

@app.route('/')
def index():
    return render_template('index.html', current_year=datetime.now().year, countries=COUNTRIES)

@app.route('/healthz')
def healthz():
    return 'ok'

@app.route('/api/metrics')
def api_metrics():
    y = _year()
    if not y:
        return jsonify({'error': '年份無效'}), 400
    return jsonify(metrics.snapshot(y, force=request.args.get('force') == '1'))

@app.route('/api/export')
def api_export():
    y = _year()
    if not y:
        return jsonify({'error': '年份無效'}), 400
    snap = metrics.snapshot(y)
    if snap['loading']:
        return jsonify({'error': '資料仍在載入，請稍候再匯出'}), 409
    codes = {c for c in request.args.get('countries', '').split(',') if c in VALID}
    return send_file(excel_io.build_export(metrics.select(snap, codes)), as_attachment=True, download_name=f'SDG7b1_{y}.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

if __name__ == '__main__':
    app.run(debug=True, port=5000)

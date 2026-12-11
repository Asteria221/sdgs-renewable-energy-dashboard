import threading
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file, abort
from config import COUNTRIES, DEFAULT_YEARS
from services import store, excel_io
from services.metrics import select

app = Flask(__name__)
VALID = {c['code']: c for c in COUNTRIES}
threading.Thread(target=store.warm, args=(DEFAULT_YEARS,), daemon=True).start()

def _year():
    try:
        y = int(request.args.get('year', 2024))
    except ValueError:
        return None
    return y if 2005 <= y <= datetime.now().year - 1 else None

@app.after_request
def nocache(r):
    if request.path.startswith('/api/'):
        r.headers['Cache-Control'] = 'no-store'
    return r

@app.route('/')
def index():
    return render_template('index.html', current_year=datetime.now().year, countries=COUNTRIES)

@app.route('/country/<code>')
def country(code):
    code = code.upper()
    if code not in VALID:
        abort(404)
    return render_template('country.html', current_year=datetime.now().year, countries=COUNTRIES, code=code, cinfo=VALID[code])

@app.route('/api/metrics')
def metrics():
    y = _year()
    if not y:
        return jsonify({'error': '年份無效'}), 400
    return jsonify(store.get(y, force=request.args.get('force') == '1'))

@app.route('/api/export')
def export():
    y = _year()
    if not y:
        return jsonify({'error': '年份無效'}), 400
    codes = {c for c in request.args.get('countries', '').split(',') if c in VALID}
    return send_file(excel_io.build_export(select(store.get(y), codes)), as_attachment=True, download_name=f'SDG7b1_{y}.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

if __name__ == '__main__':
    app.run(debug=True, port=5000)

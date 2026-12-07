from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from services import cache, excel_io
from services.metrics import build

app = Flask(__name__)

def _year():
    try:
        y = int(request.args.get('year', datetime.now().year - 2))
    except ValueError:
        return None
    return y if 2005 <= y <= datetime.now().year else None

@app.route('/')
def index():
    return render_template('index.html', current_year=datetime.now().year)

@app.route('/api/metrics')
def metrics():
    y = _year()
    return (jsonify(build(y)) if y else (jsonify({'error': '年份無效'}), 400))

@app.route('/api/export')
def export():
    y = _year()
    if not y:
        return jsonify({'error': '年份無效'}), 400
    return send_file(excel_io.build_export(build(y)), as_attachment=True, download_name=f'SDG7b1_{y}.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@app.route('/api/refresh', methods=['POST'])
def refresh():
    cache.clear()
    return jsonify({'ok': True})

if __name__ == '__main__':
    app.run(debug=True, port=5000)

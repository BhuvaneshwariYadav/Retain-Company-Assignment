from flask import Flask, request, jsonify, redirect, g, abort
import sqlite3
import re
import string
import random
from datetime import datetime

app = Flask(__name__)
DATABASE = 'url_shortener.db'

# --- Database Helpers ---

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE, detect_types=sqlite3.PARSE_DECLTYPES)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db:
        db.close()

def init_db():
    db = get_db()
    db.execute('''
        CREATE TABLE IF NOT EXISTS urls (
            short_code TEXT PRIMARY KEY,
            original_url TEXT NOT NULL,
            created_at TEXT NOT NULL,
            click_count INTEGER DEFAULT 0
        )
    ''')
    db.commit()

# --- URL Validation ---

def is_valid_url(url):
    regex = re.compile(
        r'^(http://|https://)'
        r'([A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+)(:[0-9]+)?(/[^\s]*)?$'
    )
    return bool(regex.match(url))

# --- Short Code Generation ---

def generate_short_code(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choices(chars, k=length))

def create_unique_short_code(db, length=6):
    for _ in range(10):
        code = generate_short_code(length)
        exists = db.execute('SELECT 1 FROM urls WHERE short_code=?', (code,)).fetchone()
        if not exists:
            return code
    raise Exception("Could not generate unique short code.")

# --- Endpoints ---

@app.route('/')
def health_check():
    return jsonify({"status": "healthy", "service": "URL Shortener API"}), 200

@app.route('/api/health')
def api_health():
    return jsonify({"status": "ok", "message": "URL Shortener API is running"}), 200

@app.route('/api/shorten', methods=['POST'])
def shorten_url():
    if not request.is_json:
        return jsonify({'error': 'Request must be JSON'}), 400
    data = request.get_json()
    url = data.get('url')
    if not url or not isinstance(url, str):
        return jsonify({'error': 'Missing or invalid url'}), 400
    if not is_valid_url(url):
        return jsonify({'error': 'Invalid URL: must start with http:// or https:// and be properly formed'}), 400

    db = get_db()

    # OPTIONAL: prevent duplicate shortens for same URL
    already = db.execute('SELECT short_code FROM urls WHERE original_url=?', (url,)).fetchone()
    if already:
        return jsonify({"short_code": already['short_code']}), 200

    try:
        code = create_unique_short_code(db)
        db.execute(
            'INSERT INTO urls (short_code, original_url, created_at) VALUES (?, ?, ?)',
            (code, url, datetime.utcnow().isoformat())
        )
        db.commit()
    except Exception:
        return jsonify({'error': 'Failed to create short code'}), 500

    return jsonify({'short_code': code}), 201

@app.route('/<short_code>')
def redirect_url(short_code):
    db = get_db()
    row = db.execute('SELECT original_url FROM urls WHERE short_code=?', (short_code,)).fetchone()
    if not row:
        abort(404, description="Short code not found")
    db.execute('UPDATE urls SET click_count = click_count + 1 WHERE short_code=?', (short_code,))
    db.commit()
    return redirect(row['original_url'], code=302)

@app.route('/api/stats/<short_code>')
def stats(short_code):
    db = get_db()
    row = db.execute('SELECT original_url, created_at, click_count FROM urls WHERE short_code=?', (short_code,)).fetchone()
    if not row:
        abort(404, description="Short code not found")
    return jsonify({
        "original_url": row['original_url'],
        "created_at": row['created_at'],
        "click_count": row['click_count']
    }), 200

# --- Main ---

if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(host='0.0.0.0', port=5000, debug=False)
from flask import Flask, request, jsonify, g
import sqlite3
import re
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
DATABASE = 'users.db'

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db:
        db.close()

def is_valid_email(email):
    return re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email)

def is_valid_password(password):
    return password and len(password) >= 8

@app.route('/')
def home():
    return "User Management System", 200

@app.route('/users', methods=['GET'])
def get_all_users():
    db = get_db()
    users = db.execute("SELECT id, name, email FROM users").fetchall()
    return jsonify([dict(u) for u in users]), 200

@app.route('/user/<int:user_id>', methods=['GET'])
def get_user(user_id):
    db = get_db()
    user = db.execute("SELECT id, name, email FROM users WHERE id=?", (user_id,)).fetchone()
    if user:
        return jsonify(dict(user)), 200
    return jsonify({"error": "User not found"}), 404

@app.route('/users', methods=['POST'])
def create_user():
    if not request.is_json:
        return jsonify({"error": "JSON required"}), 400
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    if not name or not email or not password:
        return jsonify({"error": "Missing fields"}), 400
    if not is_valid_email(email):
        return jsonify({"error": "Invalid email"}), 400
    if not is_valid_password(password):
        return jsonify({"error": "Password too short"}), 400
    password_hash = generate_password_hash(password)
    db = get_db()
    try:
        db.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                   (name, email, password_hash))
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "Email already exists"}), 409
    return jsonify({"message": "User created"}), 201

@app.route('/user/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    if not request.is_json:
        return jsonify({"error": "JSON required"}), 400
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    if not name or not email or not is_valid_email(email):
        return jsonify({"error": "Invalid input"}), 400
    db = get_db()
    db.execute("UPDATE users SET name=?, email=? WHERE id=?", (name, email, user_id))
    db.commit()
    return jsonify({"message": "User updated"}), 200

@app.route('/user/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    db = get_db()
    db.execute("DELETE FROM users WHERE id=?", (user_id,))
    db.commit()
    return jsonify({"message": f"User {user_id} deleted"}), 200

@app.route('/search', methods=['GET'])
def search_users():
    name = request.args.get('name')
    if not name:
        return jsonify({"error": "Name arg required"}), 400
    db = get_db()
    users = db.execute("SELECT id, name, email FROM users WHERE name LIKE ?", (f'%{name}%',)).fetchall()
    return jsonify([dict(u) for u in users]), 200

@app.route('/login', methods=['POST'])
def login():
    if not request.is_json:
        return jsonify({"error": "JSON required"}), 400
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        return jsonify({"status": "failed"}), 400
    db = get_db()
    user = db.execute("SELECT id, password FROM users WHERE email=?", (email,)).fetchone()
    if user and check_password_hash(user['password'], password):
        return jsonify({"status": "success", "user_id": user['id']}), 200
    return jsonify({"status": "failed"}), 401

if __name__ == '__main__':
    app.run(port=5009, debug=False)
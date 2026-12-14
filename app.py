from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
app.secret_key = 'bpms_super_secret_key'
DB_NAME = 'bpms.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'Author'
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS manuscripts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        genre TEXT NOT NULL,
        version TEXT DEFAULT 'v1.0',
        status TEXT DEFAULT 'Submitted',
        editor_notes TEXT DEFAULT '',
        isbn TEXT UNIQUE,
        edition TEXT DEFAULT 'Paperback',
        units_sold INTEGER DEFAULT 0,
        book_price REAL DEFAULT 0.0,
        royalty_rate REAL DEFAULT 10.0,
        royalty_earned REAL DEFAULT 0.0
    )''')
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_role'] = user['role']
            flash(f"Welcome back, {user['name']}!", 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid email or password! Please try again.', 'danger')
    return render_template('auth.html', mode='login')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = generate_password_hash(request.form['password'])
        role = request.form.get('role', 'Author')
        try:
            conn = get_db()
            conn.execute('INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)',
                         (name, email, password, role))
            conn.commit()
            conn.close()
            flash('Account created successfully! Please login now.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('This email is already registered! Please login.', 'warning')
    return render_template('auth.html', mode='register')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

@app.route('/')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    manuscripts = conn.execute('SELECT * FROM manuscripts ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('dashboard.html', manuscripts=manuscripts)

@app.route('/submit', methods=['GET', 'POST'])
def submit_manuscript():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        genre = request.form['genre']
        version = request.form.get('version', 'v1.0')
        conn = get_db()
        conn.execute('INSERT INTO manuscripts (title, author, genre, version) VALUES (?, ?, ?, ?)',
                     (title, author, genre, version))
        conn.commit()
        conn.close()
        flash(f'Manuscript "{title}" submitted successfully!', 'success')
        return redirect(url_for('manage'))
    return render_template('submit.html')

@app.route('/manage')
def manage():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    manuscripts = conn.execute('SELECT * FROM manuscripts ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('manage.html', manuscripts=manuscripts)

@app.route('/review/<int:id>', methods=['POST'])
def review_manuscript(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    status = request.form['status']
    notes = request.form['editor_notes']
    conn = get_db()
    conn.execute('UPDATE manuscripts SET status = ?, editor_notes = ? WHERE id = ?', (status, notes, id))
    conn.commit()
    conn.close()
    flash('Editorial status updated!', 'info')
    return redirect(url_for('manage'))

@app.route('/isbn/<int:id>', methods=['POST'])
def assign_isbn(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    isbn = request.form['isbn'].strip()
    edition = request.form['edition']
    try:
        conn = get_db()
        conn.execute('UPDATE manuscripts SET isbn = ?, edition = ?, status = "Published" WHERE id = ?',
                     (isbn, edition, id))
        conn.commit()
        conn.close()
        flash(f'ISBN {isbn} assigned and book Published!', 'success')
    except sqlite3.IntegrityError:
        flash('Error: This ISBN is already assigned to another book!', 'danger')
    return redirect(url_for('manage'))

@app.route('/royalty/<int:id>', methods=['POST'])
def calculate_royalty(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    units_sold = int(request.form['units_sold'])
    book_price = float(request.form['book_price'])
    royalty_rate = float(request.form['royalty_rate'])
    royalty_earned = round(units_sold * book_price * (royalty_rate / 100.0), 2)
    conn = get_db()
    conn.execute('UPDATE manuscripts SET units_sold=?, book_price=?, royalty_rate=?, royalty_earned=? WHERE id=?',
                 (units_sold, book_price, royalty_rate, royalty_earned, id))
    conn.commit()
    conn.close()
    flash(f'Royalty calculated: ₹{royalty_earned}', 'success')
    return redirect(url_for('manage'))
@app.route('/delete/<int:id>', methods=['POST'])
def delete_manuscript(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    conn.execute('DELETE FROM manuscripts WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Book deleted successfully!', 'danger')
    return redirect(request.referrer or url_for('manage'))
init_db()

if __name__ == '__main__':
    app.run(debug=True)

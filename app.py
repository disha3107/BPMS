from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "bpms_secret_key"
DB_NAME = "bpms.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS manuscripts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            genre TEXT NOT NULL,
            version TEXT DEFAULT 'v1.0',
            status TEXT DEFAULT 'Submitted',
            editor_notes TEXT DEFAULT '',
            isbn TEXT UNIQUE,
            edition TEXT DEFAULT '',
            units_sold INTEGER DEFAULT 0,
            book_price REAL DEFAULT 0.0,
            royalty_rate REAL DEFAULT 10.0,
            royalty_earned REAL DEFAULT 0.0
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    manuscripts = conn.execute('SELECT * FROM manuscripts ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('index.html', manuscripts=manuscripts)

# 1. Manuscript Submission
@app.route('/submit', methods=['POST'])
def submit_manuscript():
    title = request.form['title']
    author = request.form['author']
    genre = request.form['genre']
    version = request.form['version'] or 'v1.0'

    conn = sqlite3.connect(DB_NAME)
    conn.execute(
        'INSERT INTO manuscripts (title, author, genre, version) VALUES (?, ?, ?, ?)',
        (title, author, genre, version)
    )
    conn.commit()
    conn.close()
    flash(f'Manuscript "{title}" submitted successfully!', 'success')
    return redirect(url_for('index'))

# 2. Editorial Review & Status Update
@app.route('/review/<int:id>', methods=['POST'])
def review_manuscript(id):
    status = request.form['status']
    notes = request.form['editor_notes']

    conn = sqlite3.connect(DB_NAME)
    conn.execute(
        'UPDATE manuscripts SET status = ?, editor_notes = ? WHERE id = ?',
        (status, notes, id)
    )
    conn.commit()
    conn.close()
    flash('Editorial status updated!', 'info')
    return redirect(url_for('index'))

# 3. Production & ISBN Assignment
@app.route('/isbn/<int:id>', methods=['POST'])
def assign_isbn(id):
    isbn = request.form['isbn'].strip()
    edition = request.form['edition']

    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute(
            'UPDATE manuscripts SET isbn = ?, edition = ?, status = "Published" WHERE id = ?',
            (isbn, edition, id)
        )
        conn.commit()
        flash(f'ISBN {isbn} assigned and book marked as Published!', 'success')
    except sqlite3.IntegrityError:
        flash('Error: This ISBN is already assigned to another book!', 'danger')
    finally:
        conn.close()
    return redirect(url_for('index'))

# 4. Sales & Automated Royalty Calculation
@app.route('/royalty/<int:id>', methods=['POST'])
def calculate_royalty(id):
    units_sold = int(request.form['units_sold'])
    book_price = float(request.form['book_price'])
    royalty_rate = float(request.form['royalty_rate'])

    royalty_earned = round(units_sold * book_price * (royalty_rate / 100.0), 2)

    conn = sqlite3.connect(DB_NAME)
    conn.execute(
        '''UPDATE manuscripts 
           SET units_sold = ?, book_price = ?, royalty_rate = ?, royalty_earned = ? 
           WHERE id = ?''',
        (units_sold, book_price, royalty_rate, royalty_earned, id)
    )
    conn.commit()
    conn.close()
    flash(f'Royalty calculated: ₹{royalty_earned}', 'success')
    return redirect(url_for('index'))
init_db()
if __name__ == '__main__':
    
    app.run(debug=True)

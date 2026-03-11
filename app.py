from functools import wraps
import os
import sqlite3
import datetime
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect, url_for, session, flash, g

app = Flask(__name__)
app.secret_key = 'super_secret_factory_key'
DATABASE = 'database.db'
UPLOAD_FOLDER = os.path.join(app.static_folder, 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        cursor = db.cursor()

        # Create Tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                location TEXT NOT NULL,
                status TEXT NOT NULL,
                image_filename TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS maintenance_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id INTEGER NOT NULL,
                maintenance_date DATE NOT NULL,
                description TEXT,
                status TEXT NOT NULL,
                FOREIGN KEY (asset_id) REFERENCES assets (id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS asset_issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id INTEGER NOT NULL,
                reported_by INTEGER NOT NULL,
                description TEXT NOT NULL,
                status TEXT DEFAULT 'Open',
                reported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (asset_id) REFERENCES assets (id),
                FOREIGN KEY (reported_by) REFERENCES users (id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS asset_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                comment TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (asset_id) REFERENCES assets (id),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        # Insert sample data if empty
        cursor.execute('SELECT COUNT(*) FROM users')
        if cursor.fetchone()[0] == 0:
            # Sample Users
            admin_pw_hash = generate_password_hash('admin123')
            worker_pw_hash = generate_password_hash('worker123')
            cursor.execute(
                'INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                ('admin',
                 admin_pw_hash,
                 'Admin'))
            cursor.execute(
                'INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                ('worker1',
                 worker_pw_hash,
                 'Worker'))

            # Sample Assets
            assets_data = [
                ('CNC Machine A1', 'Machinery', 'Sector 1', 'Active', ''),
                ('Forklift F2', 'Vehicle', 'Warehouse B', 'Active', ''),
                ('Welding Robot X', 'Robotics', 'Sector 2', 'Maintenance', ''),
                ('Conveyor Belt C1', 'Equipment', 'Assembly Line 1', 'Damaged', '')
            ]
            cursor.executemany(
                'INSERT INTO assets (name, type, location, status, image_filename) VALUES (?, ?, ?, ?, ?)',
                assets_data)

            # Sample Issues
            cursor.execute(
                'INSERT INTO asset_issues (asset_id, reported_by, description, status) VALUES (?, ?, ?, ?)',
                (4,
                 2,
                 'Belt is tearing apart and causing delays.',
                 'Open'))

            db.commit()


# Ensure DB is initialized
if not os.path.exists(DATABASE):
    init_db()
else:
    init_db()  # Run anyway to ensure tables, etc.

# Helper decorator for login required


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'role' not in session or session['role'] != 'Admin':
            flash('Admin privilege required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Routes


@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        db = get_db()
        user = db.execute(
            'SELECT * FROM users WHERE username = ?', (username,)).fetchone()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash('Logged in successfully.', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']

        if role not in ['Admin', 'Worker']:
            flash('Invalid role selected.', 'danger')
            return redirect(url_for('register'))

        db = get_db()
        try:
            db.execute(
                'INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                (username,
                 generate_password_hash(password),
                 role))
            db.commit()
            flash('Registration successful. You can now log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists.', 'danger')

    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()

    # Handle search
    search_query = request.args.get('search', '')
    if search_query:
        assets = db.execute(
            'SELECT * FROM assets WHERE name LIKE ? OR id LIKE ? ORDER BY last_updated DESC',
            ('%' + search_query + '%',
             '%' + search_query + '%')).fetchall()
    else:
        assets = db.execute(
            'SELECT * FROM assets ORDER BY last_updated DESC').fetchall()

    # Stats
    total_assets = db.execute('SELECT COUNT(*) FROM assets').fetchone()[0]
    active_assets = db.execute(
        'SELECT COUNT(*) FROM assets WHERE status = "Active"').fetchone()[0]
    maintenance_assets = db.execute(
        'SELECT COUNT(*) FROM assets WHERE status = "Maintenance"').fetchone()[0]

    # Recent issues
    recent_issues = db.execute('''
        SELECT i.*, a.name as asset_name, u.username as reporter_name
        FROM asset_issues i
        JOIN assets a ON i.asset_id = a.id
        JOIN users u ON i.reported_by = u.id
        ORDER BY i.reported_at DESC LIMIT 5
    ''').fetchall()

    return render_template(
        'dashboard.html',
        assets=assets,
        search_query=search_query,
        total_assets=total_assets,
        active_assets=active_assets,
        maintenance_assets=maintenance_assets,
        recent_issues=recent_issues)


@app.route('/add_asset', methods=['GET', 'POST'])
@login_required
@admin_required
def add_asset():
    if request.method == 'POST':
        name = request.form['name']
        asset_type = request.form['type']
        location = request.form['location']
        status = request.form['status']

        image_filename = ''
        if 'image' in request.files:
            file = request.files['image']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                # Ensure unique filename
                filename = f"{
                    datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_filename = filename

        db = get_db()
        db.execute(
            'INSERT INTO assets (name, type, location, status, image_filename) VALUES (?, ?, ?, ?, ?)',
            (name,
             asset_type,
             location,
             status,
             image_filename))
        db.commit()
        flash('Asset added successfully.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('add_asset.html')


@app.route('/edit_asset/<int:asset_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_asset(asset_id):
    db = get_db()
    asset = db.execute('SELECT * FROM assets WHERE id = ?',
                       (asset_id,)).fetchone()

    if not asset:
        flash('Asset not found.', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name = request.form['name']
        asset_type = request.form['type']
        location = request.form['location']
        status = request.form['status']

        image_filename = asset['image_filename']
        if 'image' in request.files:
            file = request.files['image']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filename = f"{
                    datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                # Optional: Delete old image
                if image_filename:
                    old_path = os.path.join(
                        app.config['UPLOAD_FOLDER'], image_filename)
                    if os.path.exists(old_path):
                        os.remove(old_path)
                image_filename = filename

        db.execute(
            '''
            UPDATE assets
            SET name = ?, type = ?, location = ?, status = ?, image_filename = ?, last_updated = CURRENT_TIMESTAMP
            WHERE id = ?''',
            (name,
             asset_type,
             location,
             status,
             image_filename,
             asset_id))
        db.commit()
        flash('Asset updated successfully.', 'success')
        return redirect(url_for('asset_details', asset_id=asset_id))

    return render_template('edit_asset.html', asset=asset)


@app.route('/delete_asset/<int:asset_id>', methods=['POST'])
@login_required
@admin_required
def delete_asset(asset_id):
    db = get_db()
    # Also delete related logs, issues, comments or cascade
    db.execute('DELETE FROM maintenance_logs WHERE asset_id = ?', (asset_id,))
    db.execute('DELETE FROM asset_issues WHERE asset_id = ?', (asset_id,))
    db.execute('DELETE FROM asset_comments WHERE asset_id = ?', (asset_id,))
    db.execute('DELETE FROM assets WHERE id = ?', (asset_id,))
    db.commit()
    flash('Asset deleted successfully.', 'success')
    return redirect(url_for('dashboard'))


@app.route('/asset_details/<int:asset_id>')
@login_required
def asset_details(asset_id):
    db = get_db()
    asset = db.execute('SELECT * FROM assets WHERE id = ?',
                       (asset_id,)).fetchone()

    if not asset:
        flash('Asset not found.', 'danger')
        return redirect(url_for('dashboard'))

    issues = db.execute('''
        SELECT i.*, u.username as reporter_name
        FROM asset_issues i
        JOIN users u ON i.reported_by = u.id
        WHERE i.asset_id = ? ORDER BY i.reported_at DESC
    ''', (asset_id,)).fetchall()

    comments = db.execute('''
        SELECT c.*, u.username
        FROM asset_comments c
        JOIN users u ON c.user_id = u.id
        WHERE c.asset_id = ? ORDER BY c.created_at DESC
    ''', (asset_id,)).fetchall()

    maintenance_logs = db.execute(
        'SELECT * FROM maintenance_logs WHERE asset_id = ? ORDER BY maintenance_date DESC',
        (asset_id,
         )).fetchall()

    return render_template(
        'asset_details.html',
        asset=asset,
        issues=issues,
        comments=comments,
        maintenance_logs=maintenance_logs)


@app.route('/report_issue/<int:asset_id>', methods=['POST'])
@login_required
def report_issue(asset_id):
    description = request.form['description']
    if description:
        db = get_db()
        db.execute(
            'INSERT INTO asset_issues (asset_id, reported_by, description, status) VALUES (?, ?, ?, ?)',
            (asset_id,
             session['user_id'],
             description,
             'Open'))
        db.commit()
        flash('Issue reported successfully.', 'success')
    return redirect(url_for('asset_details', asset_id=asset_id))


@app.route('/add_comment/<int:asset_id>', methods=['POST'])
@login_required
def add_comment(asset_id):
    comment = request.form['comment']
    if comment:
        db = get_db()
        db.execute(
            'INSERT INTO asset_comments (asset_id, user_id, comment) VALUES (?, ?, ?)',
            (asset_id,
             session['user_id'],
             comment))
        db.commit()
        flash('Comment added.', 'success')
    return redirect(url_for('asset_details', asset_id=asset_id))


@app.route('/update_issue/<int:issue_id>', methods=['POST'])
@login_required
@admin_required
def update_issue(issue_id):
    status = request.form.get('status')
    if status:
        db = get_db()
        issue = db.execute(
            'SELECT asset_id FROM asset_issues WHERE id = ?', (issue_id,)).fetchone()
        db.execute(
            'UPDATE asset_issues SET status = ? WHERE id = ?',
            (status,
             issue_id))
        db.commit()
        flash('Issue status updated.', 'success')
        if issue:
            return redirect(
                url_for(
                    'asset_details',
                    asset_id=issue['asset_id']))
    return redirect(url_for('dashboard'))


@app.route('/add_maintenance/<int:asset_id>', methods=['POST'])
@login_required
@admin_required
def add_maintenance(asset_id):
    date = request.form.get('date')
    description = request.form.get('description')
    status = request.form.get('status')

    if date and status:
        db = get_db()
        db.execute(
            'INSERT INTO maintenance_logs (asset_id, maintenance_date, description, status) VALUES (?, ?, ?, ?)',
            (asset_id,
             date,
             description,
             status))

        # update asset status if needed
        if status == 'In Progress':
            db.execute(
                'UPDATE assets SET status = "Maintenance" WHERE id = ?', (asset_id,))
        elif status == 'Completed':
            db.execute(
                'UPDATE assets SET status = "Active" WHERE id = ?', (asset_id,))

        db.commit()
        flash('Maintenance log added.', 'success')

    return redirect(url_for('asset_details', asset_id=asset_id))


if __name__ == '__main__':
    app.run(debug=True)

from flask import Flask, render_template, request, redirect, session, url_for, send_file, jsonify
import sqlite3, os, time
from datetime import datetime
from werkzeug.utils import secure_filename
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

app = Flask(__name__)
app.secret_key = "super_secret_key_change_me"

# ----------- Uploads -----------
UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs("static/certificates", exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def db_connect():
    return sqlite3.connect("database.db", timeout=10)

# ----------------- Helpers -----------------
def get_current_user():
    if 'username' not in session:
        return None
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, username, email, role, COALESCE(profile_pic, '') FROM users WHERE username=?",
                    (session['username'],))
        row = cur.fetchone()
    if not row: 
        return None
    return {'id': row[0], 'username': row[1], 'email': row[2], 'role': row[3], 'profile_pic': row[4]}

def require_login():
    if 'username' not in session:
        return redirect('/login')
    return None

def require_admin():
    if 'username' not in session or session.get('role') != 'admin':
        return "Access Denied! Only admins can access this page."
    return None

# ----------------- Routes -----------------
@app.route('/')
def index():
    if 'username' in session:
        return redirect('/admin_dashboard' if session.get('role') == 'admin' else '/dashboard')
    return render_template('index.html')

# ----------------- Auth -----------------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password'].strip()
        try:
            with db_connect() as conn:
                cur = conn.cursor()
                cur.execute("SELECT 1 FROM users WHERE username=?",(username,))
                if cur.fetchone():
                    return render_template('register.html', error="Username already exists")
                cur.execute("INSERT INTO users (username, email, password, role) VALUES (?,?,?, 'student')",
                            (username, email, password))
                conn.commit()
            return redirect('/login')
        except Exception as e:
            return render_template('register.html', error=str(e))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()
        with db_connect() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, username, email, role, profile_pic FROM users WHERE username=? AND password=?",
                        (username, password))
            user = cur.fetchone()
        if user:
            session['username'] = user[1]
            session['email'] = user[2]
            session['role'] = user[3]
            session['profile_pic'] = user[4] if user[4] else None
            return redirect('/admin_dashboard' if session['role']=='admin' else '/dashboard')
        return render_template('login.html', error="Invalid credentials")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ----------------- Dashboard (Student) -----------------
@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect('/login')
    user = get_current_user()
    # stats
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM enrollments WHERE user_id=?", (user['id'],))
        enrolled = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM enrollments WHERE user_id=? AND completed=1", (user['id'],))
        completed = cur.fetchone()[0]
        progress_pct = 0
        if enrolled > 0:
            progress_pct = int((completed/enrolled)*100)
        # fetch courses for grid
        cur.execute("""SELECT c.id, c.title, c.description, c.image, c.link,
                       COALESCE((SELECT completed FROM enrollments e WHERE e.course_id=c.id AND e.user_id=?),0)
                       AS completed
                       FROM courses c ORDER BY c.id DESC""", (user['id'],))
        courses = cur.fetchall()
    return render_template('dashboard.html', user=user, enrolled=enrolled, completed=completed,
                           progress_pct=progress_pct, courses=courses)

# ----------------- Admin Dashboard -----------------
@app.route('/admin_dashboard')
def admin_dashboard():
    if 'username' not in session or session.get('role') != 'admin':
        return "Access Denied! Only admins can view this page."
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
        total_users = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM courses")
        total_courses = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM quiz_attempts")
        total_attempts = cur.fetchone()[0]
    return render_template('admin_dashboard.html', total_users=total_users, total_courses=total_courses, total_attempts=total_attempts)

# ----------------- Manage Users (Admin) -----------------
@app.route('/manage_users')
def manage_users():
    if (resp := require_admin()) is not None: return resp
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, username, email, role FROM users ORDER BY id DESC")
        users = cur.fetchall()
    return render_template('manage_users.html', users=users)

@app.route('/update_role/<int:user_id>/<string:new_role>')
def update_role(user_id, new_role):
    if (resp := require_admin()) is not None: return resp
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE users SET role=? WHERE id=?", (new_role, user_id))
        conn.commit()
    return redirect('/manage_users')

@app.route('/delete_user/<int:user_id>')
def delete_user(user_id):
    if (resp := require_admin()) is not None: return resp
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM users WHERE id=?", (user_id,))
        conn.commit()
    return redirect('/manage_users')

# ----------------- Courses (Admin) -----------------
@app.route('/add_course', methods=['GET','POST'])
def add_course():
    if (resp := require_admin()) is not None: return resp
    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form['description'].strip()
        link = request.form['link'].strip()
        image_file = request.files.get('image')
        image_path = None
        if image_file and allowed_file(image_file.filename):
            filename = secure_filename(image_file.filename)
            save_to = os.path.join(UPLOAD_FOLDER, filename)
            image_file.save(save_to)
            image_path = f"uploads/{filename}"
        with db_connect() as conn:
            cur = conn.cursor()
            cur.execute("INSERT INTO courses (title, description, image, link) VALUES (?,?,?,?)",
                        (title, description, image_path, link))
            conn.commit()
        return redirect('/admin_dashboard')
    return render_template('add_course.html')

@app.route('/edit_course/<int:course_id>', methods=['GET','POST'])
def edit_course(course_id):
    if (resp := require_admin()) is not None: return resp
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        link = request.form['link']
        image_file = request.files.get('image')
        with db_connect() as conn:
            cur = conn.cursor()
            if image_file and allowed_file(image_file.filename):
                filename = secure_filename(image_file.filename)
                save_to = os.path.join(UPLOAD_FOLDER, filename)
                image_file.save(save_to)
                image_path = f"uploads/{filename}"
                cur.execute("UPDATE courses SET title=?, description=?, link=?, image=? WHERE id=?",
                            (title, description, link, image_path, course_id))
            else:
                cur.execute("UPDATE courses SET title=?, description=?, link=? WHERE id=?",
                            (title, description, link, course_id))
            conn.commit()
        return redirect('/dashboard')
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM courses WHERE id=?", (course_id,))
        course = cur.fetchone()
    return render_template('edit_course.html', course=course)

@app.route('/delete_course/<int:course_id>')
def delete_course(course_id):
    if (resp := require_admin()) is not None: return resp
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM courses WHERE id=?", (course_id,))
        conn.commit()
    return redirect('/dashboard')

# ----------------- Course Detail + Enrollment -----------------
@app.route('/course/<int:course_id>')
def course_detail(course_id):
    if 'username' not in session:
        return redirect('/login')
    user = get_current_user()
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, title, description, image, link FROM courses WHERE id=?", (course_id,))
        course = cur.fetchone()
        cur.execute("SELECT id, completed FROM enrollments WHERE user_id=? AND course_id=?", (user['id'], course_id))
        enroll = cur.fetchone()
        cur.execute("SELECT COUNT(*) FROM quiz_questions WHERE course_id=?", (course_id,))
        qcount = cur.fetchone()[0]
        cur.execute("SELECT content, created_at, u.username FROM comments cm JOIN users u ON cm.user_id=u.id WHERE course_id=? ORDER BY created_at DESC", (course_id,))
        comments = cur.fetchall()
    return render_template('course_detail.html', course=course, enrolled=enroll is not None,
                           completed=(enroll[1]==1 if enroll else False), qcount=qcount, comments=comments)

@app.route('/enroll/<int:course_id>')
def enroll(course_id):
    if 'username' not in session:
        return redirect('/login')
    user = get_current_user()
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM enrollments WHERE user_id=? AND course_id=?", (user['id'], course_id))
        if not cur.fetchone():
            cur.execute("INSERT INTO enrollments (user_id, course_id, progress, completed) VALUES (?,?,0,0)",
                        (user['id'], course_id))
            conn.commit()
    return redirect(url_for('course_detail', course_id=course_id))

# ----------------- Comments (simple forum per course) -----------------
@app.route('/comment/<int:course_id>', methods=['POST'])
def comment(course_id):
    if 'username' not in session:
        return redirect('/login')
    user = get_current_user()
    content = request.form['content'].strip()
    if content:
        with db_connect() as conn:
            cur = conn.cursor()
            cur.execute("INSERT INTO comments (user_id, course_id, content, created_at) VALUES (?,?,?,?)",
                        (user['id'], course_id, content, datetime.now().isoformat(timespec='seconds')))
            conn.commit()
    return redirect(url_for('course_detail', course_id=course_id))

# ----------------- Quiz -----------------
@app.route('/quiz/<int:course_id>', methods=['GET','POST'])
def quiz(course_id):
    if 'username' not in session:
        return redirect('/login')
    user = get_current_user()
    if request.method == 'POST':
        # Evaluate answers
        answers = {}
        for k,v in request.form.items():
            if k.startswith('q_'):
                qid = int(k.split('_')[1])
                answers[qid] = int(v)
        score = 0
        total = 0
        with db_connect() as conn:
            cur = conn.cursor()
            for qid, optid in answers.items():
                cur.execute("SELECT is_correct FROM quiz_options WHERE id=?", (optid,))
                row = cur.fetchone()
                if row and row[0] == 1:
                    score += 1
                total += 1
            # store attempt
            cur.execute("INSERT INTO quiz_attempts (user_id, course_id, score, total, taken_at) VALUES (?,?,?,?,?)",
                        (user['id'], course_id, score, total, datetime.now().isoformat(timespec='seconds')))
            # mark completed if >= 50% score
            if total > 0 and score/total >= 0.5:
                cur.execute("UPDATE enrollments SET completed=1, completed_at=? WHERE user_id=? AND course_id=?",
                            (datetime.now().isoformat(timespec='seconds'), user['id'], course_id))
            conn.commit()
        return render_template('quiz_result.html', score=score, total=total, course_id=course_id)
    # GET -> show quiz
    GLOBAL_QUIZ_COURSE_ID = 1
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, text FROM quiz_options WHERE question_id=?", (GLOBAL_QUIZ_COURSE_ID,))

        questions = cur.fetchall()
        q_with_opts = []
        for q in questions:
            cur.execute("SELECT id, text FROM quiz_options WHERE question_id=?", (q[0],))
            opts = cur.fetchall()
            q_with_opts.append((q, opts))
    return render_template('quiz.html', course_id=course_id, q_with_opts=q_with_opts, duration_sec=60)

# ----------------- Certificate -----------------
@app.route('/certificate/<int:course_id>')
def certificate(course_id):
    if 'username' not in session:
        return redirect('/login')
    user = get_current_user()
    # Check completion
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT completed FROM enrollments WHERE user_id=? AND course_id=?", (user['id'], course_id))
        row = cur.fetchone()
        if not row or row[0] != 1:
            return "You must complete the course first."
        cur.execute("SELECT title FROM courses WHERE id=?", (course_id,))
        course = cur.fetchone()
    course_name = course[0] if course else f"Course {course_id}"
    date_now = datetime.now().strftime("%d-%m-%Y")

    filename = f"certificate_{user['username']}_{course_id}.pdf"
    file_path = os.path.join("static/certificates", filename)

    c = canvas.Canvas(file_path, pagesize=A4)
    width, height = A4

    # Background (optional)
    try:
        bg = ImageReader("static/images/certificate_bg.png")
        c.drawImage(bg, 0, 0, width=width, height=height)
    except:
        pass

    # Border
    c.setStrokeColorRGB(0.2, 0.2, 0.7)
    c.setLineWidth(6)
    c.rect(40, 40, width - 80, height - 80)

    # Logo
    try:
        logo = ImageReader("static/images/logo.png")
        c.drawImage(logo, width/2 - 50, height - 120, width=100, height=80, mask='auto')
    except:
        pass

    # Title
    c.setFont("Helvetica-Bold", 30)
    c.setFillColorRGB(0.1, 0.1, 0.5)
    c.drawCentredString(width / 2, height - 180, "Certificate of Completion")

    # Subtitle
    c.setFont("Helvetica", 16)
    c.setFillColorRGB(0, 0, 0)
    c.drawCentredString(width / 2, height - 220, "This certificate is proudly presented to")

    # Student Name
    c.setFont("Helvetica-Bold", 24)
    c.setFillColorRGB(0.2, 0.2, 0.8)
    c.drawCentredString(width / 2, height - 270, user['username'])

    # Course Info
    c.setFont("Helvetica", 16)
    c.setFillColorRGB(0, 0, 0)
    c.drawCentredString(width / 2, height - 320, "for successfully completing the course")

    c.setFont("Helvetica-Bold", 20)
    c.setFillColorRGB(0.1, 0.5, 0.1)
    c.drawCentredString(width / 2, height - 360, course_name)

    # Date
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2, height - 420, f"Date: {date_now}")

    # Signature line
    c.line(width - 250, height - 500, width - 100, height - 500)
    c.setFont("Helvetica-Oblique", 14)
    c.drawString(width - 240, height - 520, "Authorized Signature")

    c.save()
    return redirect(url_for('static', filename=f"certificates/{filename}"))

# ----------------- Profile -----------------
@app.route('/profile')
def profile():
    if 'username' not in session:
        return redirect('/login')
    user = get_current_user()
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("""SELECT c.title FROM enrollments e 
                       JOIN courses c ON e.course_id=c.id
                       WHERE e.user_id=?""", (user['id'],))
        courses = cur.fetchall()
    return render_template('profile.html', user=user, courses=courses)

@app.route('/edit_profile', methods=['GET','POST'])
def edit_profile():
    if 'username' not in session:
        return redirect('/login')
    user = get_current_user()
    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password'].strip()
        file = request.files.get('profile_pic')
        with db_connect() as conn:
            cur = conn.cursor()
            if file and file.filename:
                if allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    save_to = os.path.join(UPLOAD_FOLDER, filename)
                    file.save(save_to)
                    cur.execute("UPDATE users SET email=?, password=?, profile_pic=? WHERE id=?",
                                (email, password, filename, user['id']))
                    session['profile_pic'] = filename
                else:
                    cur.execute("UPDATE users SET email=?, password=? WHERE id=?",
                                (email, password, user['id']))
            else:
                cur.execute("UPDATE users SET email=?, password=? WHERE id=?",
                            (email, password, user['id']))
            conn.commit()
        session['email'] = email
        return redirect('/profile')
    return render_template('edit_profile.html', user=user)

# ----------------- Course Stats (Admin) -----------------
@app.route('/course_stats')
def course_stats():
    if (resp := require_admin()) is not None: return resp
    with db_connect() as conn:
        cur = conn.cursor()
        cur.execute("""SELECT c.title,
                              COUNT(e.id) as enrolled,
                              SUM(CASE WHEN e.completed=1 THEN 1 ELSE 0 END) as completed
                       FROM courses c
                       LEFT JOIN enrollments e ON c.id=e.course_id
                       GROUP BY c.id, c.title
                       ORDER BY c.id DESC""")
        stats = cur.fetchall()
    return render_template('course_stats.html', stats=stats)

# ----------------- Dark Mode Toggle (simple) -----------------
@app.route('/theme')
def theme():
    # placeholder endpoint if needed later
    return jsonify({"theme":"ok"})

# ----------------- Run -----------------
if __name__ == "__main__":
    app.run(debug=True)

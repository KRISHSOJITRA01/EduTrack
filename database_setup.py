import sqlite3, os
conn = sqlite3.connect("database.db")
cur = conn.cursor()

# Users with role and profile pic
cur.execute("""CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT NOT NULL,
    password TEXT NOT NULL,
    role TEXT DEFAULT 'student',
    profile_pic TEXT
)""")

# Courses
cur.execute("""CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    image TEXT,
    link TEXT
)""")

# Enrollments
cur.execute("""CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    course_id INTEGER,
    progress INTEGER DEFAULT 0,
    completed INTEGER DEFAULT 0,
    completed_at TEXT,
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY(course_id) REFERENCES courses(id)
)""")

# Quiz questions + options
cur.execute("""CREATE TABLE quiz_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER,
    question TEXT,
    option1 TEXT,
    option2 TEXT,
    option3 TEXT,
    option4 TEXT,
    correct_option INTEGER,
    FOREIGN KEY(course_id) REFERENCES courses(id)
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS quiz_options (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER,
    text TEXT NOT NULL,
    is_correct INTEGER DEFAULT 0,
    FOREIGN KEY(question_id) REFERENCES quiz_questions(id)
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    course_id INTEGER,
    score INTEGER,
    total INTEGER,
    taken_at TEXT
)""")

# Comments (simple forum)
cur.execute("""CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    course_id INTEGER,
    content TEXT NOT NULL,
    created_at TEXT
)""")

# Seed admin and a student
try:
    cur.execute("INSERT INTO users (username, email, password, role) VALUES ('admin','admin@example.com','admin123','admin')")
except sqlite3.IntegrityError:
    pass
try:
    cur.execute("INSERT INTO users (username, email, password, role) VALUES ('student1','student1@example.com','pass123','student')")
except sqlite3.IntegrityError:
    pass

# Seed sample courses
cur.execute("INSERT INTO courses (title, description, image, link) VALUES (?,?,?,?)",
            ('Python Basics', 'Introductory Python course', None, 'https://docs.python.org/3/tutorial/'))
cur.execute("INSERT INTO courses (title, description, image, link) VALUES (?,?,?,?)",
            ('Web Development', 'HTML, CSS, JS fundamentals', None, 'https://developer.mozilla.org/'))
cur.execute("INSERT INTO courses (title, description, image, link) VALUES (?,?,?,?)",
            ('Data Science 101', 'Data analysis essentials', None, 'https://pandas.pydata.org/docs/'))

# Seed quiz for course 1 (Python Basics)
cur.execute("INSERT INTO quiz_questions (course_id, text) VALUES (1, 'What is the correct file extension for Python files?')")
qid1 = cur.lastrowid
cur.executemany("INSERT INTO quiz_options (question_id, text, is_correct) VALUES (?,?,?)",
                [(qid1, '.py', 1), (qid1, '.pt', 0), (qid1, '.p', 0), (qid1, '.python', 0)])

cur.execute("INSERT INTO quiz_questions (course_id, text) VALUES (1, 'Which keyword is used to create a function in Python?')")
qid2 = cur.lastrowid
cur.executemany("INSERT INTO quiz_options (question_id, text, is_correct) VALUES (?,?,?)",
                [(qid2, 'func', 0), (qid2, 'def', 1), (qid2, 'function', 0), (qid2, 'lambda', 0)])


conn.commit()
conn.close()
print("Database initialized with sample data.")
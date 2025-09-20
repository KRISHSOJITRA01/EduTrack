import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

questions = [
    (1,"What is the output of print(3*2)?", "5", "6", "7", "8", 2),
    (2,"Which keyword is used to define a function in Python?", "func", "def", "define", "lambda", 2),
    (3,"Which data type is immutable in Python?", "List", "Set", "Tuple", "Dictionary", 3),
    (4,"Which operator is used for exponentiation?", "^", "**", "//", "exp", 2),
    (5,"Which of these is NOT a Python data type?", "int", "float", "char", "list", 3),
    (6,"Which method is used to add an item to a list?", "add()", "append()", "insert()", "push()", 2),
    (7,"What does len([10,20,30]) return?", "2", "3", "4", "error", 2),
    (8,"Which symbol is used for comments in Python?", "//", "#", "/* */", "--", 2),
    (9,"What is the output of print(type('Hello'))?", "<class 'str'>", "<class 'char'>", "<class 'text'>", "<class 'string'>", 1),
    (10,"Which library is used for data analysis in Python?", "pandas", "numpy", "matplotlib", "requests", 1),
]

for q in questions:
    cursor.execute('''
    INSERT INTO quiz_questions (course_id, question, option1, option2, option3, option4, correct_option)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (1, q[0], q[1], q[2], q[3], q[4], q[5]))

conn.commit()
conn.close()

print("✅ 10 quiz questions added successfully!")

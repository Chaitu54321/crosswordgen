# database.py
import sqlite3

def get_db():
    return sqlite3.connect("data.db", check_same_thread=False)

def setup():
    db = get_db()
    cur = db.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS quizzes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS answers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id INTEGER,
        question TEXT,
        answer TEXT,
        FOREIGN KEY(quiz_id) REFERENCES quizzes(id)
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id INTEGER,
        roll TEXT,
        score INTEGER,
        submission TEXT,
        FOREIGN KEY(quiz_id) REFERENCES quizzes(id)
    );
    """)
    db.commit()

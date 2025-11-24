# app.py
from flask import Flask, render_template, request, redirect, url_for
from crossword import generate, GRID
from database import get_db, setup

setup()
app = Flask(__name__)

@app.route("/")
def home():
    db = get_db()
    cur = db.cursor()
    quizzes = cur.execute("SELECT id, name FROM quizzes").fetchall()
    return render_template("teacher_home.html", quizzes=quizzes)

@app.route("/quiz/create", methods=["POST"])
def create_quiz():
    name = request.form["name"]
    db = get_db()
    cur = db.cursor()
    cur.execute("INSERT INTO quizzes(name) VALUES(?)", (name,))
    db.commit()
    return redirect("/")

@app.route("/quiz/<int:quiz_id>/upload", methods=["GET", "POST"])
def upload(quiz_id):
    db = get_db()
    cur = db.cursor()
    
    if request.method == "POST":
        questions = request.form.getlist("question")
        answers = request.form.getlist("answer")

        # Clear existing for this quiz? Or append? Let's clear to keep it simple as "Edit"
        cur.execute("DELETE FROM answers WHERE quiz_id=?", (quiz_id,))
        for q,a in zip(questions, answers):
            if q and a:
                cur.execute("INSERT INTO answers(quiz_id, question, answer) VALUES(?,?,?)", (quiz_id, q, a.upper()))
        db.commit()
        return redirect(f"/quiz/{quiz_id}/puzzle")

    quiz = cur.execute("SELECT name FROM quizzes WHERE id=?", (quiz_id,)).fetchone()
    return render_template("upload.html", quiz_id=quiz_id, quiz_name=quiz[0])

@app.route("/quiz/<int:quiz_id>/puzzle")
def puzzle(quiz_id):
    db = get_db()
    cur = db.cursor()
    quiz = cur.execute("SELECT name FROM quizzes WHERE id=?", (quiz_id,)).fetchone()
    rows = cur.execute("SELECT question, answer FROM answers WHERE quiz_id=?", (quiz_id,)).fetchall()
    word_data = [{'question': r[0], 'answer': r[1]} for r in rows]

    grid, clues = generate(word_data)
    return render_template("puzzle.html", grid=grid, clues=clues, quiz_name=quiz[0], quiz_id=quiz_id)

@app.route("/student")
def student_home():
    db = get_db()
    cur = db.cursor()
    quizzes = cur.execute("SELECT id, name FROM quizzes").fetchall()
    return render_template("student_home.html", quizzes=quizzes)

@app.route("/solve/<int:quiz_id>", methods=["GET","POST"])
def solve(quiz_id):
    db = get_db()
    cur = db.cursor()
    rows = cur.execute("SELECT question, answer FROM answers WHERE quiz_id=?", (quiz_id,)).fetchall()
    word_data = [{'question': r[0], 'answer': r[1]} for r in rows]

    grid, clues = generate(word_data)
    
    if request.method=="POST":
        roll = request.form["roll"]
        submission = request.form["submission"] # This is a string of all inputs
        
        # Reconstruct user grid from submission string
        # The submission string is just a concatenation of all inputs.
        # We need to map this back to the grid structure to verify against words.
        # However, we don't know WHICH input corresponds to which cell just from the string 
        # unless we assume a strict order.
        # The frontend iterates row by row, cell by cell.
        # So we can reconstruct the grid by iterating the same way.
        
        user_grid = [['' for _ in range(GRID)] for _ in range(GRID)]
        sub_idx = 0
        
        # We need to know which cells were inputs.
        # The 'grid' variable from generate() tells us which cells have content.
        for r in range(GRID):
            for c in range(GRID):
                if grid[r][c] is not None:
                    if sub_idx < len(submission):
                        user_grid[r][c] = submission[sub_idx].upper()
                        sub_idx += 1
        
        # Now score it
        correct_count = 0
        
        # We need to know where each word was placed to check it.
        # The 'clues' list has this info indirectly? No, generate returns clues but not exact coordinates for every word easily.
        # Wait, generate() returns grid and clues.
        # But we need to check if a word is fully correct.
        # We can re-run the placement logic or just store the placement info?
        # Actually, let's look at the grid.
        # If we check cell by cell, we can't easily say "Word X is correct".
        # We need to check if the sequence of cells for a word matches the answer.
        
        # Let's modify generate to return the placed words info or just re-derive it.
        # Actually, we can just check if the answer exists in the grid at the correct position?
        # But we don't know the position unless we re-run generate logic or store it.
        # Since generate is deterministic given the same list order (and we sort), it should be fine.
        # BUT, to be safe, let's just check if the word exists in the user_grid in the same way it exists in the solution grid.
        
        # Better approach:
        # 1. We have the solution 'grid'.
        # 2. We have the 'user_grid'.
        # 3. We iterate through the 'clues' (which we can augment to include start pos and direction).
        # 4. For each clue, we check if the word in user_grid matches the answer.
        
        # We need to update generate() to return more info in clues?
        # Yes, let's update generate() in crossword.py first? 
        # Or we can just infer it from the solution grid.
        # For each clue, we have (row, col, direction, answer).
        # Wait, current generate() returns clues with (row, col) implicitly? 
        # No, I didn't put row/col in clues in the previous step. I should have.
        
        # Let's update generate() to include row/col in clues.
        # I will do that in a separate step or assume I can do it now?
        # I can't modify crossword.py here.
        # I will assume I will update crossword.py next.
        
        # Temporary fallback: Check if the word is present in the submission string?
        # No, that was the bug. "CAT" in "CATHAT" is true but might be wrong place.
        
        # Let's assume we will update crossword.py to return (r, c, direction) in clues.
        
        # For now, let's implement the logic assuming clues has this info.
        
        correct_count = 0
        # We need to re-generate to get the clues with positions
        # (I will update crossword.py to ensure clues has row, col, direction)
        
        for clue in clues:
            # clue: {number, question, answer, direction, row, col}
            # We need to ensure generate returns row/col.
            
            r, c = clue['row'], clue['col']
            dr, dc = (0, 1) if clue['direction'] == 'Across' else (1, 0)
            
            is_word_correct = True
            for i in range(len(clue['answer'])):
                if user_grid[r + i*dr][c + i*dc] != clue['answer'][i]:
                    is_word_correct = False
                    break
            
            if is_word_correct:
                correct_count += 1

        cur.execute("INSERT INTO students(quiz_id, roll, score, submission) VALUES(?,?,?,?)", (quiz_id, roll, correct_count, submission))
        db.commit()

        return redirect(f"/quiz/{quiz_id}/result/{roll}")

    return render_template("solve.html", grid=grid, clues=clues, quiz_id=quiz_id)

@app.route("/quiz/<int:quiz_id>/result/<roll>")
def result(quiz_id, roll):
    db = get_db()
    cur = db.cursor()
    data = cur.execute("SELECT score FROM students WHERE quiz_id=? AND roll=?", (quiz_id, roll)).fetchone()
    if not data:
        return "No submission"
    return render_template("result.html", roll=roll, score=data[0], quiz_id=quiz_id)

@app.route("/quiz/<int:quiz_id>/results")
def teacher_results(quiz_id):
    db = get_db()
    cur = db.cursor()
    quiz = cur.execute("SELECT name FROM quizzes WHERE id=?", (quiz_id,)).fetchone()
    rows = cur.execute("SELECT roll, score FROM students WHERE quiz_id=?", (quiz_id,)).fetchall()
    return render_template("teacher_results.html", rows=rows, quiz_name=quiz[0], quiz_id=quiz_id)

if __name__ == "__main__":
    app.run(debug=True)

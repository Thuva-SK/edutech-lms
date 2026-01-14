from app import app
from models import Quiz
import json

with app.app_context():
    quizzes = Quiz.query.all()
    print(f"Found {len(quizzes)} quizzes.")
    for quiz in quizzes:
        print(f"\nQuiz ID: {quiz.id}, Title: {quiz.title}")
        try:
            questions = json.loads(quiz.questions)
            for i, q in enumerate(questions):
                print(f"  Q{i+1}: {q.get('question')}")
                print(f"    Options: {q.get('options')}")
                print(f"    Correct Answer: '{q.get('correct_answer')}'")
                
                # Check if correct answer is in options
                if q.get('correct_answer') not in q.get('options'):
                     print(f"    [WARNING] Correct answer NOT found in options!")
                else:
                     print(f"    [OK] Correct answer is in options.")
        except Exception as e:
            print(f"    Error parsing questions: {e}")

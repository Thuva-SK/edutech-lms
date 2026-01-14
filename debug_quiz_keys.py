from app import app
from models import Quiz
import json

with app.app_context():
    quizzes = Quiz.query.all()
    for quiz in quizzes:
        try:
            questions = json.loads(quiz.questions)
            if questions:
                print(f"Quiz ID: {quiz.id}")
                print(f"Keys in first question: {list(questions[0].keys())}")
                print(f"Raw first question: {questions[0]}")
                break
        except:
            pass

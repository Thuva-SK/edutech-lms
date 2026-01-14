from app import app
from models import Quiz
import json

with app.app_context():
    quizzes = Quiz.query.all()
    for quiz in quizzes:
        try:
            questions = json.loads(quiz.questions)
            if questions:
                # print all keys of the first question
                print(f"Quiz ID: {quiz.id} Keys: {list(questions[0].keys())}")
        except:
            pass

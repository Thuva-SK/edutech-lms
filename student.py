# Student Name: Thuva
# Project: Individual Project - HNDIT 1052
# This file handles all the student-related features like viewing lessons and quizzes.

from flask import Blueprint, jsonify, request
from flask_cors import CORS
from models import db, Lesson, Quiz, QuizResult, LessonProgress
from auth import token_required, get_current_user
import json
from datetime import datetime, timezone
from utils.validation import role_required, validate_required_fields


students_bp = Blueprint("students_bp", __name__, url_prefix="/api/student")
CORS(students_bp)


# Get lessons for the logged-in student
@students_bp.route("/lessons", methods=["GET"])
@token_required
@role_required("student")
def get_student_lessons():
    user = get_current_user()

    # Parse user subjects (stored as a JSON string in the database)
    try:
        user_subjects = json.loads(user.subjects) if user.subjects else []
    except json.JSONDecodeError:
        user_subjects = []

    # If subjects is a string (just in case of old data), wrap in list
    if isinstance(user_subjects, str):
        user_subjects = [user_subjects]

    # Filter lessons by grade and make sure they are approved by admin
    lessons = Lesson.query.filter_by(grade=user.grade, status="approved").all()

    # Further filter by the subjects the student is enrolled in
    filtered_lessons = [
        lesson.to_dict() for lesson in lessons if lesson.subject in user_subjects
    ]

    return jsonify(filtered_lessons)


@students_bp.route("/lessons", methods=["OPTIONS"])
def options_student_lessons():
    return "", 200


@students_bp.route("/quizzes", methods=["GET"])
@token_required
@role_required("student")
def get_student_quizzes():
    import logging

    logger = logging.getLogger(__name__)
    user = get_current_user()
    logger.info(f"get_student_quizzes called by user_id: {user.id if user else 'None'}")
    logger.info(f"get_student_quizzes role: {user.role if user else 'None'}, email: {user.email if user else 'None'}")

    try:
        user_subjects = json.loads(user.subjects) if user.subjects else []
    except json.JSONDecodeError:
        user_subjects = []

    if isinstance(user_subjects, str):
        user_subjects = [user_subjects]

    quizzes = Quiz.query.filter_by(grade=user.grade, status="approved").all()

    filtered_quizzes = [
        quiz.to_dict() for quiz in quizzes if quiz.subject in user_subjects
    ]

    return jsonify(filtered_quizzes)


@students_bp.route("/quizzes", methods=["OPTIONS"])
def options_student_quizzes():
    return "", 200


@students_bp.route("/quizzes/attempts", methods=["GET"])
@token_required
@role_required("student")
def get_quiz_attempts():
    user = get_current_user()
    attempts = QuizResult.query.filter_by(student_id=user.id).all()
    return jsonify([attempt.to_dict() for attempt in attempts])


@students_bp.route("/dashboard", methods=["GET"])
@token_required
@role_required("student")
def get_student_dashboard():
    user = get_current_user()

    try:
        # Parse user subjects to filter lessons/quizzes properly
        try:
            user_subjects = json.loads(user.subjects) if user.subjects else []
        except json.JSONDecodeError:
            user_subjects = []

        if isinstance(user_subjects, str):
            user_subjects = [user_subjects]

        # Get all approved lessons for this grade
        all_lessons = Lesson.query.filter_by(grade=user.grade, status="approved").all()
        # Filter by student's enrolled subjects (same logic as lessons page)
        filtered_lessons = [
            lesson for lesson in all_lessons if lesson.subject in user_subjects
        ]
        total_lessons = len(filtered_lessons)

        # Get all approved quizzes for this grade, filtered by subjects
        all_quizzes = Quiz.query.filter_by(grade=user.grade, status="approved").all()
        filtered_quizzes = [
            quiz for quiz in all_quizzes if quiz.subject in user_subjects
        ]
        total_quizzes = len(filtered_quizzes)

        # Calculate quizzes taken and average score
        quiz_results = QuizResult.query.filter_by(student_id=user.id).all()
        quizzes_taken = len(quiz_results)

        avg_score = 0
        if quizzes_taken > 0:
            total_score = sum(r.score for r in quiz_results)
            avg_score = round(total_score / quizzes_taken, 1)

        latest_result = (
            QuizResult.query.filter_by(student_id=user.id)
            .order_by(QuizResult.submitted_date.desc())
            .first()
        )

        # Calculate completed lessons and overall progress
        lesson_progress = LessonProgress.query.filter_by(user_id=user.id).all()
        completed_lessons = sum(1 for p in lesson_progress if p.completed)

        overall_progress = 0
        if total_lessons > 0:
            total_p = sum(p.progress_percentage for p in lesson_progress)
            overall_progress = round(total_p / total_lessons, 1)

        dashboard = {
            "total_lessons": total_lessons,
            "total_quizzes": total_quizzes,
            "quizzes_taken": quizzes_taken,
            "avg_score": avg_score,
            "completed_lessons": completed_lessons,
            "overall_progress": min(overall_progress, 100),
            "latest_result": latest_result.to_dict() if latest_result else None,
            "name": user.username,
        }
        return jsonify(dashboard)
    except Exception as e:
        import traceback

        traceback.print_exc()
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500


@students_bp.route("/dashboard", methods=["OPTIONS"])
def options_student_dashboard():
    return "", 200


@students_bp.route("/quizzes/<int:quiz_id>/submit", methods=["POST"])
@token_required
@role_required("student")
@validate_required_fields(["answers"])
def submit_quiz(quiz_id):
    user = get_current_user()
    data = request.get_json()
    answers = data.get("answers")

    quiz = Quiz.query.get_or_404(quiz_id)

    # Check retake limit
    attempts_count = QuizResult.query.filter_by(
        quiz_id=quiz.id, student_id=user.id
    ).count()
    if attempts_count >= quiz.retake_limit:
        return (
            jsonify(
                {
                    "error": f"You have reached the maximum number of attempts ({quiz.retake_limit}) for this quiz."
                }
            ),
            403,
        )

    # Calculate score
    score = 0
    total_questions = 0

    if quiz.questions:
        try:
            questions = json.loads(quiz.questions)
            total_questions = len(questions)

            # Create a map of question index to correct answer for easier checking
            # The frontend sends answers as a list/dict. Let's assume a list of answer strings
            # corresponding to the question order, OR a dict with question index keys.
            # Based on common patterns, let's assume 'answers' is a dict/object: { "0": "Answer A", "1": "Answer B" }
            # OR a list ["Answer A", "Answer B"]

            # Since JSON keys are strings, if it's a dict, keys are strings.

            correct_count = 0

            if isinstance(answers, list):
                for i, user_answer in enumerate(answers):
                    if i < len(questions):
                        correct_answer = questions[i].get("correct_answer") or questions[i].get("correct")
                        if user_answer == correct_answer:
                            correct_count += 1
            elif isinstance(answers, dict):
                for i, question in enumerate(questions):
                    user_answer = answers.get(str(i))
                    correct_answer = question.get("correct_answer") or question.get("correct")
                    if user_answer and user_answer == correct_answer:
                        correct_count += 1

            if total_questions > 0:
                score = (correct_count / total_questions) * 100

        except json.JSONDecodeError:
            # Fallback if questions are malformed
            score = 0

    quiz_result = QuizResult(
        quiz_id=quiz.id,
        student_id=user.id,
        answers=json.dumps(answers),
        submitted_date=datetime.now(timezone.utc),
        score=score,
        total_questions=total_questions,
        completed=True,
    )
    db.session.add(quiz_result)
    db.session.commit()

    return jsonify(
        {
            "message": "Quiz submitted successfully",
            "score": score,
            "attempts_remaining": quiz.retake_limit - (attempts_count + 1),
        }
    )


@students_bp.route("/lessons/<int:lesson_id>/view", methods=["POST"])
@token_required
@role_required("student")
def view_lesson(lesson_id):
    """Marks a lesson as completed when viewed."""
    user = get_current_user()
    from models import LessonProgress

    progress = LessonProgress.query.filter_by(
        user_id=user.id, lesson_id=lesson_id
    ).first()
    if not progress:
        progress = LessonProgress(
            user_id=user.id,
            lesson_id=lesson_id,
            progress_percentage=100.0,
            completed=True,
            last_accessed=datetime.now(timezone.utc),
        )
        db.session.add(progress)
    else:
        progress.progress_percentage = 100.0
        progress.completed = True
        progress.last_accessed = datetime.now(timezone.utc)

    try:
        db.session.commit()
        return jsonify({"message": "Lesson marked as completed"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@students_bp.route("/profile", methods=["PUT"])
@token_required
@role_required("student")
def update_profile():
    user = get_current_user()
    data = request.get_json()

    # Allow updating grade, stream, and subjects
    # If grade changes, we need to re-validate everything.

    grade_str = data.get("grade", user.grade)
    stream = data.get("stream", user.stream)

    # If grade or stream is changing, we need to re-calculate subjects
    # Or if the user is just updating basket subjects for the same grade.

    # Let's assume the frontend sends the full set of data needed to re-calculate subjects
    # if the grade/stream changes.

    # Logic similar to registration:
    try:
        grade_num = int(grade_str.replace("Grade ", ""))
    except ValueError:
        return jsonify({"error": "Invalid grade format"}), 400

    subjects = []

    from utils.curriculum import (
        get_subjects_for_grade,
        STREAMS,
        GRADE_6_TO_9_SUBJECTS,
        GRADE_6_TO_9_AESTHETIC_SUBJECTS,
        GRADE_10_TO_11_BASKET_1,
        GRADE_10_TO_11_BASKET_2,
        GRADE_10_TO_11_BASKET_3,
    )

    if 1 <= grade_num <= 5:
        subjects = get_subjects_for_grade(grade_str)
        stream = None  # Reset stream if moving to lower grade

    elif 6 <= grade_num <= 9:
        # Check if aesthetic subject is provided if grade is changing or if it's being updated
        aesthetic_subject = data.get("aesthetic_subject")

        # If not provided, and we are staying in same grade, maybe keep existing?
        # But existing subjects is a JSON string.
        # Simplest is to require aesthetic_subject if updating profile for these grades.

        if not aesthetic_subject:
            # If we are already in this grade, try to extract current aesthetic subject?
            # Too complex. Let's require it if it's missing.
            return jsonify({"error": "Aesthetic subject is required"}), 400

        if aesthetic_subject not in GRADE_6_TO_9_AESTHETIC_SUBJECTS:
            return jsonify({"error": "Invalid aesthetic subject"}), 400

        subjects = GRADE_6_TO_9_SUBJECTS + [aesthetic_subject]
        stream = None

    elif 10 <= grade_num <= 11:
        basket1 = data.get("basket_subject_1")
        basket2 = data.get("basket_subject_2")
        basket3 = data.get("basket_subject_3")

        if not all([basket1, basket2, basket3]):
            return jsonify({"error": "All basket subjects are required"}), 400

        basket_selections = {"basket1": basket1, "basket2": basket2, "basket3": basket3}

        if basket_selections["basket1"] not in GRADE_10_TO_11_BASKET_1:
            return jsonify({"error": "Invalid subject for Basket 1"}), 400
        if basket_selections["basket2"] not in GRADE_10_TO_11_BASKET_2:
            return jsonify({"error": "Invalid subject for Basket 2"}), 400
        if basket_selections["basket3"] not in GRADE_10_TO_11_BASKET_3:
            return jsonify({"error": "Invalid subject for Basket 3"}), 400

        subjects = get_subjects_for_grade(
            grade_str, basket_selections=basket_selections
        )
        stream = None

    elif 12 <= grade_num <= 13:
        if not stream:
            return jsonify({"error": "Stream is required"}), 400

        if stream not in STREAMS:
            return jsonify({"error": "Invalid stream selected"}), 400

        subjects = get_subjects_for_grade(grade_str, stream=stream)

    else:
        return jsonify({"error": "Grade not supported"}), 400

    # Update user
    user.grade = grade_str
    user.stream = stream
    user.subjects = json.dumps(subjects)

    db.session.commit()

    return jsonify(
        {
            "message": "Profile updated successfully",
            "user": {
                "id": user.id,
                "username": user.username,
                "role": user.role,
                "grade": user.grade,
                "stream": user.stream,
                "subjects": subjects,
            },
        }
    )

# Student Name: Thuva
# Project: Individual Project - HNDIT 1052
# This file handles teacher features like dashboard stats and grading.

from flask import Blueprint, jsonify
import json
from models import db, User, Lesson, Quiz, QuizResult, LessonProgress
from auth import token_required, get_current_user
from utils.validation import role_required

teacher_bp = Blueprint("teacher_bp", __name__, url_prefix="/api/teacher")


# Teacher Dashboard Stats
@teacher_bp.route("/dashboard", methods=["GET"])
@token_required
@role_required("teacher")
def get_dashboard():
    try:
        user = get_current_user()

        teacher_id = user.id

        # Get lessons created by this teacher
        teacher_lessons = Lesson.query.filter_by(teacher_id=teacher_id).all()

        # Find out which grades this teacher teaches
        grades = list(set([lesson.grade for lesson in teacher_lessons]))

        # Count total students in those grades
        total_students = User.query.filter(
            User.role == "student", User.grade.in_(grades)
        ).count()

        # Count active lessons (approved ones)
        active_lessons = Lesson.query.filter_by(
            teacher_id=teacher_id, status="approved"
        ).count()

        # Count quizzes that need grading
        pending_grades = (
            QuizResult.query.join(Quiz)
            .filter(Quiz.teacher_id == teacher_id, QuizResult.completed.is_(True))
            .count()
        )

        # Calculate average performance of students
        avg_performance = (
            db.session.query(db.func.avg(QuizResult.score))
            .join(Quiz)
            .filter(Quiz.teacher_id == teacher_id)
            .scalar()
        )
        avg_performance = round(avg_performance, 1) if avg_performance else 0

        dashboard_data = {
            "total_students": total_students,
            "active_lessons": active_lessons,
            "pending_grades": pending_grades,
            "avg_performance": avg_performance,
            "name": user.username if user else None,
        }
        return jsonify(dashboard_data)
    except Exception as e:
        import traceback

        traceback.print_exc()
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500


@teacher_bp.route("/classes", methods=["GET"])
@token_required
@role_required("teacher")
def get_classes():
    try:
        user = get_current_user()

        teacher_id = user.id
        lessons = Lesson.query.filter_by(teacher_id=teacher_id, status="approved").all()

        classes = {}
        for lesson in lessons:
            key = f"{lesson.grade} - {lesson.subject}"
            if key not in classes:
                # Calculate aggregated stats for this class (grade + subject)

                # Avg Score
                # Find all quizzes for this grade and subject created by this teacher
                class_quizzes = Quiz.query.filter_by(
                    teacher_id=teacher_id, grade=lesson.grade, subject=lesson.subject
                ).all()

                quiz_ids = [q.id for q in class_quizzes]

                avg_score = 0
                pending_grading = 0

                if quiz_ids:
                    results = QuizResult.query.filter(
                        QuizResult.quiz_id.in_(quiz_ids)
                    ).all()
                    if results:
                        avg_score = sum(r.score for r in results) / len(results)
                        avg_score = round(
                            avg_score, 1
                        )  # No * 100 here if score is 0-100 already?
                        # Check student.py: score = (correct_count / total) * 100. So it is 0-100.

                    # Pending grading: we treat completed submissions as 'submitted'.
                    # There is no separate 'graded' flag in the current schema,
                    # so we'll return the total submission count here.
                    pending_grading = len(results)

                student_count = User.query.filter_by(role="student", grade=lesson.grade).count()

                classes[key] = {
                    "grade": lesson.grade,
                    "subject": lesson.subject,
                    "lesson_count": 0,
                    "student_count": student_count,
                    "avg_score": avg_score,
                    "pending_grading": pending_grading,
                    "attendance": None,  # Not implemented
                }
            classes[key]["lesson_count"] += 1

        return jsonify(list(classes.values()))
    except Exception as e:
        import traceback

        traceback.print_exc()
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500


@teacher_bp.route("/progress", methods=["GET"])
@token_required
@role_required("teacher")
def get_progress():
    try:
        user = get_current_user()

        teacher_id = user.id
        lessons = Lesson.query.filter_by(teacher_id=teacher_id).all()
        lesson_ids = [lesson.id for lesson in lessons]

        progress_records = LessonProgress.query.filter(
            LessonProgress.lesson_id.in_(lesson_ids)
        ).all()

        total_progress = len(progress_records)
        completed = sum(1 for p in progress_records if p.completed)
        avg_progress = (
            sum(p.progress_percentage for p in progress_records) / total_progress
            if total_progress > 0
            else 0
        )

        quiz_attempts = (
            QuizResult.query.join(Quiz).filter(Quiz.teacher_id == teacher_id).all()
        )
        avg_score = (
            sum(a.score for a in quiz_attempts) / len(quiz_attempts)
            if quiz_attempts
            else 0
        )

        return jsonify(
            {
                "total_students": len(set(p.user_id for p in progress_records)),
                "avg_progress": round(avg_progress, 1),
                "completion_rate": (
                    round(completed / total_progress * 100, 1)
                    if total_progress > 0
                    else 0
                ),
                "avg_score": round(avg_score * 100, 1),
            }
        )
    except Exception as e:
        import traceback

        traceback.print_exc()
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500


@teacher_bp.route("/grading", methods=["GET"])
@token_required
@role_required("teacher")
def get_grading():
    try:
        user = get_current_user()

        teacher_id = user.id
        quizzes = Quiz.query.filter_by(teacher_id=teacher_id).all()

        grading_queue = []
        for quiz in quizzes:
            attempts = QuizResult.query.filter_by(quiz_id=quiz.id, completed=True).all()

            # Since quizzes are auto-graded, 'submitted' means 'graded'
            submission_count = len(attempts)

            # Missing: Total students in grade - submissions
            # Note: This checks strictly by grade. If a student from another grade takes it (unlikely), it might skew.
            total_students = User.query.filter_by(
                role="student", grade=quiz.grade
            ).count()
            missing_count = max(0, total_students - submission_count)

            # Parse questions to get count
            q_count = 0
            if quiz.questions:
                try:
                    q_data = json.loads(quiz.questions)
                    if isinstance(q_data, list):
                        q_count = len(q_data)
                except Exception:
                    import traceback

                    traceback.print_exc()
                    q_count = 0

            grading_queue.append(
                {
                    "quiz_id": quiz.id,
                    "title": quiz.title,
                    "grade": quiz.grade,
                    "subject": quiz.subject,
                    "pending_count": submission_count,  # Using this as "Submitted"
                    "graded_count": submission_count,  # Auto-graded
                    "missing_count": missing_count,
                    "late_count": 0,  # Not implemented
                    "total_questions": q_count,
                }
            )

        return jsonify(grading_queue)
    except Exception as e:
        import traceback

        traceback.print_exc()
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500


@teacher_bp.route("/lessons", methods=["GET"])
@token_required
@role_required("teacher")
def get_teacher_lessons():
    try:
        user = get_current_user()

        teacher_id = user.id
        lessons = (
            Lesson.query.filter_by(teacher_id=teacher_id)
            .order_by(Lesson.created_date.desc())
            .all()
        )
        lesson_list = []
        for lesson in lessons:
            # Calculate views
            view_count = LessonProgress.query.filter_by(lesson_id=lesson.id).count()

            lesson_list.append(
                {
                    "id": lesson.id,
                    "title": lesson.title,
                    "grade": lesson.grade,
                    "subject": lesson.subject,
                    "status": lesson.status,
                    "attachment_type": lesson.attachment_type,
                    "created_date": lesson.created_date.strftime("%Y-%m-%d"),
                    "views": view_count,
                }
            )
        return jsonify(lesson_list)
    except Exception as e:
        import traceback

        traceback.print_exc()
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500


@teacher_bp.route("/quizzes", methods=["GET"])
@token_required
@role_required("teacher")
def get_teacher_quizzes():
    try:
        user = get_current_user()
        teacher_id = user.id
        quizzes = (
            Quiz.query.filter_by(teacher_id=teacher_id)
            .order_by(Quiz.created_date.desc())
            .all()
        )

        quiz_list = []
        for quiz in quizzes:
            # Calculate submissions/views
            submissions = QuizResult.query.filter_by(quiz_id=quiz.id).count()
            questions_count = 0
            try:
                if quiz.questions:
                    questions_count = len(json.loads(quiz.questions))
            except Exception:
                import traceback

                traceback.print_exc()
                questions_count = 0

            quiz_list.append(
                {
                    "id": quiz.id,
                    "title": quiz.title,
                    "grade": quiz.grade,
                    "subject": quiz.subject,
                    "status": quiz.status,
                    "created_date": quiz.created_date.strftime("%Y-%m-%d"),
                    "views": submissions,  # Treating submissions as views/interactions
                    "questions_count": questions_count,
                }
            )
        return jsonify(quiz_list)
    except Exception as e:
        import traceback

        traceback.print_exc()
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500


@teacher_bp.route("/quizzes/<int:quiz_id>/results", methods=["GET"])
@token_required
@role_required("teacher")
def get_quiz_results(quiz_id):
    try:
        user = get_current_user()
        quiz = Quiz.query.get_or_404(quiz_id)
        if quiz.teacher_id != user.id:
            return jsonify({"error": "Unauthorized"}), 403

        results = QuizResult.query.filter_by(quiz_id=quiz_id).all()

        return jsonify(
            [
                {
                    "id": r.id,
                    "student_id": r.student_id,
                    "student_name": User.query.get(r.student_id).username,
                    "score": r.score,
                    "total": r.total_questions,
                    "submitted_date": (
                        r.submitted_date.strftime("%Y-%m-%d %H:%M")
                        if r.submitted_date
                        else None
                    ),
                }
                for r in results
            ]
        )
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500

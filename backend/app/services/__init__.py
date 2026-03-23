from app.services.auth_service import (
    hash_password,
    verify_password,
    get_user_by_email,
    get_user_by_id,
    create_user,
    authenticate_user,
    login_user,
    get_all_users,
    update_user_status
)

from app.services.quiz_service import (
    create_quiz,
    get_quiz_by_id,
    get_quizzes_by_teacher,
    get_active_quizzes,
    get_all_quizzes,
    update_quiz,
    delete_quiz,
    update_question_count
)

from app.services.question_service import (
    create_question,
    get_question_by_id,
    get_questions_by_quiz,
    get_questions_for_attempt,
    update_question,
    delete_question,
    bulk_upload_questions
)

from app.services.attempt_service import (
    start_attempt,
    resume_attempt,
    get_attempt_by_id,
    save_answer,
    update_question_index,
    record_tab_switch,
    submit_attempt,
    get_student_attempts,
    get_in_progress_attempt
)

from app.services.scoring_service import (
    calculate_result,
    get_result_by_id,
    get_result_by_attempt,
    get_student_results,
    get_quiz_leaderboard,
    get_student_analytics
)

__all__ = [
    # Auth
    "hash_password", "verify_password", "get_user_by_email", "get_user_by_id",
    "create_user", "authenticate_user", "login_user", "get_all_users", "update_user_status",
    # Quiz
    "create_quiz", "get_quiz_by_id", "get_quizzes_by_teacher", "get_active_quizzes",
    "get_all_quizzes", "update_quiz", "delete_quiz", "update_question_count",
    # Question
    "create_question", "get_question_by_id", "get_questions_by_quiz",
    "get_questions_for_attempt", "update_question", "delete_question", "bulk_upload_questions",
    # Attempt
    "start_attempt", "resume_attempt", "get_attempt_by_id", "save_answer",
    "update_question_index", "record_tab_switch", "submit_attempt",
    "get_student_attempts", "get_in_progress_attempt",
    # Scoring
    "calculate_result", "get_result_by_id", "get_result_by_attempt",
    "get_student_results", "get_quiz_leaderboard", "get_student_analytics"
]

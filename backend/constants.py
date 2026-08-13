"""
Shared constants for the AI Interview System backend.
Single source of truth for default values used across modules.
"""

DEFAULT_SETTINGS = {
    'questions_per_test': 15,
    'time_limit_minutes': 25,
    'pass_percentage': 60,
    'difficulty_mix': {'easy': 30, 'medium': 50, 'hard': 20},
    'interview_question_count': 3,
    'interview_language': 'English',
    'enable_practice_interview': True
}

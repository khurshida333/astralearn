"""
Enrollment Query Selectors
Optimized database queries for enrollment data
"""
from django.db.models import Count, Avg, Q, Sum, Prefetch
from .models import Enrollment, LessonProgress, QuizAttempt, AssignmentSubmission

def get_enrollment_progress(enrollment):
    """
    Get comprehensive progress data for an enrollment
    """
    from apps.courses.models import Module, Lesson, Quiz, Assignment
    
    course = enrollment.course
    
    # Get all lessons in course
    total_lessons = Lesson.objects.filter(module__course=course).count()
    
    # Get completed lessons
    completed_lessons = LessonProgress.objects.filter(
        enrollment=enrollment,
        status='completed'
    ).count()
    
    # Get quiz stats
    total_quizzes = Quiz.objects.filter(lesson__module__course=course).count()
    passed_quizzes = enrollment.quizzes_passed
    
    # Get assignment stats
    total_assignments = Assignment.objects.filter(lesson__module__course=course).count()
    submitted_assignments = enrollment.assignments_submitted
    
    # Calculate time spent
    time_spent_hours = enrollment.total_time_spent_seconds / 3600
    
    # Get current module
    current_module = None
    if enrollment.current_lesson:
        current_module = enrollment.current_lesson.module.title
    
    # Get next lesson
    next_lesson = None
    if enrollment.current_lesson:
        next_lesson_obj = Lesson.objects.filter(
            module__course=course,
            module__order__gte=enrollment.current_lesson.module.order,
            order__gt=enrollment.current_lesson.order
        ).first()
        
        if next_lesson_obj:
            next_lesson = {
                'id': str(next_lesson_obj.id),
                'title': next_lesson_obj.title,
                'content_type': next_lesson_obj.content_type
            }
    
    return {
        'enrollment_id': str(enrollment.id),
        'progress_percentage': float(enrollment.progress_percentage),
        'lessons_completed': completed_lessons,
        'total_lessons': total_lessons,
        'quizzes_passed': passed_quizzes,
        'total_quizzes': total_quizzes,
        'assignments_submitted': submitted_assignments,
        'total_assignments': total_assignments,
        'time_spent_hours': round(time_spent_hours, 2),
        'current_module': current_module,
        'next_lesson': next_lesson
    }


def get_student_enrollments(student, status=None):
    """Get all enrollments for a student"""
    queryset = Enrollment.objects.filter(
        student=student
    ).select_related('course', 'course__instructor', 'course__category')
    
    if status:
        queryset = queryset.filter(status=status)
    
    return queryset.order_by('-enrolled_at')


def get_instructor_students(instructor):
    """Get all students enrolled in instructor's courses"""
    return Enrollment.objects.filter(
        course__instructor=instructor
    ).select_related('student', 'course').order_by('-enrolled_at')


def get_pending_assignments_for_instructor(instructor):
    """Get assignments pending grading"""
    return AssignmentSubmission.objects.filter(
        enrollment__course__instructor=instructor,
        status='submitted'
    ).select_related('assignment', 'enrollment__student', 'enrollment__course')


def get_quiz_statistics(quiz):
    """Get statistics for a quiz"""
    attempts = QuizAttempt.objects.filter(quiz=quiz, status='graded')
    
    if not attempts.exists():
        return {
            'total_attempts': 0,
            'pass_rate': 0,
            'average_score': 0
        }
    
    total = attempts.count()
    passed = attempts.filter(passed=True).count()
    avg_score = attempts.aggregate(Avg('score_percentage'))['score_percentage__avg']
    
    return {
        'total_attempts': total,
        'pass_rate': (passed / total * 100) if total > 0 else 0,
        'average_score': round(avg_score, 2) if avg_score else 0
    }
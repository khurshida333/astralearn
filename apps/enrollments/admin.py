"""
Enrollment Admin Configuration
"""
from django.contrib import admin
from .models import (
    Enrollment, LessonProgress, QuizAttempt,
    AssignmentSubmission, Certificate
)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = [
        'student', 'course', 'status',
        'progress_percentage', 'enrolled_at', 'certificate_issued'
    ]
    list_filter = ['status', 'certificate_issued', 'enrolled_at']
    search_fields = ['student__email', 'course__title']
    readonly_fields = [
        'id', 'enrolled_at', 'completed_at', 'last_accessed',
        'trial_started_at', 'trial_ends_at', 'certificate_issued_at'
    ]
    
    fieldsets = (
        ('Basic Information', {
           'fields': ('id', 'student', 'course', 'enrollment_type')
        }),

        ('Progress', {
            'fields': (
                'progress_percentage', 'lessons_completed', 'quizzes_passed',
                'assignments_submitted', 'current_lesson'
            )
        }),
        ('Status', {
            'fields': (
                'status', 'enrolled_at', 'completed_at', 'last_accessed',
                'dropped_at', 'total_time_spent_seconds', 'completion_time_days'
            )
        }),
        ('Certificate', {
            'fields': ('certificate_issued', 'certificate_issued_at')
        }),
    )


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = [
        'enrollment', 'lesson', 'status', 'video_completed',
        'time_spent_seconds', 'last_accessed'
    ]
    list_filter = ['status', 'video_completed']
    search_fields = ['enrollment__student__email', 'lesson__title']


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = [
        'enrollment', 'quiz', 'attempt_number', 'score_percentage',
        'passed', 'status', 'submitted_at'
    ]
    list_filter = ['passed', 'status', 'started_at']
    search_fields = ['enrollment__student__email', 'quiz__title']


@admin.register(AssignmentSubmission)
class AssignmentSubmissionAdmin(admin.ModelAdmin):
    list_display = [
        'enrollment', 'assignment', 'grade', 'percentage',
        'is_late', 'status', 'submitted_at'
    ]
    list_filter = ['status', 'is_late', 'submitted_at']
    search_fields = ['enrollment__student__email', 'assignment__title']


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = [
        'certificate_number', 'enrollment', 'is_revoked',
        'issued_at', 'completion_time_days'
    ]
    list_filter = ['is_revoked', 'issued_at']
    search_fields = ['certificate_number', 'verification_code', 'enrollment__student__email']
    readonly_fields = ['certificate_number', 'verification_code', 'issued_at']



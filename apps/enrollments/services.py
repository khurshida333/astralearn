"""
Enrollment Business Logic
All enrollment-related operations including payment, grading, and certificate generation
"""
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
import stripe

from .models import (
    Enrollment, LessonProgress, QuizAttempt,
    AssignmentSubmission, Certificate
)
from apps.courses.models import Lesson
from apps.courses.models import Notification


# ==================== ENROLLMENT SERVICES ====================

@transaction.atomic
def create_free_enrollment(student, course):
    """
    Create enrollment for free course
    """
    # Create enrollment
    enrollment = Enrollment.objects.create(
        student=student,
        course=course,
        enrollment_type='free',
        status='active'
    )
    
    # Create lesson progress for all lessons
    _create_lesson_progress_records(enrollment)
    
    # Update course stats
    course.total_enrollments += 1
    course.active_students += 1
    course.save(update_fields=['total_enrollments', 'active_students'])
    
    # Send notifications
    _send_enrollment_notifications(enrollment)
    
    return enrollment

def _create_lesson_progress_records(enrollment):
    """Create LessonProgress for all lessons in course"""
    lessons = Lesson.objects.filter(
        module__course=enrollment.course
    ).order_by('module__order', 'order')
    
    lesson_progress_objects = [
        LessonProgress(
            enrollment=enrollment,
            lesson=lesson,
            status='not_started'
        )
        for lesson in lessons
    ]
    
    LessonProgress.objects.bulk_create(lesson_progress_objects)


def _send_enrollment_notifications(enrollment):
    """Send notifications to student and instructor"""
    # Notify student
    Notification.objects.create(
        user=enrollment.student,
        notification_type='enrollment_success',
        title='Enrollment Successful!',
        message=f'You are now enrolled in "{enrollment.course.title}". Start learning now!',
        course=enrollment.course,
        send_email=True
    )
    
    # Notify instructor
    Notification.objects.create(
        user=enrollment.course.instructor,
        notification_type='new_enrollment',
        title='New Student Enrolled!',
        message=f'{enrollment.student.email} enrolled in your course "{enrollment.course.title}".',
        course=enrollment.course,
        related_data={
            'student_email': enrollment.student.email,
           
        },
        send_email=True
    )



# ==================== PROGRESS TRACKING SERVICES ====================

@transaction.atomic
def update_lesson_progress(enrollment, lesson, status=None, video_progress=None, notes=None):
    """Update progress for a specific lesson"""
    progress, created = LessonProgress.objects.get_or_create(
        enrollment=enrollment,
        lesson=lesson,
        defaults={'status': 'not_started'}
    )
    
    # Update fields
    if status:
        progress.status = status
        if status == 'completed' and not progress.completed_at:
            progress.completed_at = timezone.now()
    
    if video_progress is not None:
        progress.video_progress_seconds = video_progress
        # Check if video completed
        if lesson.video_duration_seconds > 0:
            watch_pct = (video_progress / lesson.video_duration_seconds) * 100
            if watch_pct >= lesson.minimum_watch_percentage:
                progress.video_completed = True
                if progress.status != 'completed':
                    progress.status = 'completed'
                    progress.completed_at = timezone.now()
    
    if notes is not None:
        progress.notes = notes
    
    # Update access tracking
    if not progress.first_accessed:
        progress.first_accessed = timezone.now()
    progress.last_accessed = timezone.now()
    progress.view_count += 1
    
    progress.save()
    
    # Update enrollment current lesson
    enrollment.current_lesson = lesson
    enrollment.save(update_fields=['current_lesson'])
    
    # Recalculate enrollment progress
    calculate_enrollment_progress(enrollment)
    
    return progress


@transaction.atomic
def calculate_enrollment_progress(enrollment):
    """Recalculate enrollment progress percentage"""
    # Count total and completed lessons
    total_lessons = LessonProgress.objects.filter(enrollment=enrollment).count()
    
    if total_lessons == 0:
        return enrollment
    
    completed_lessons = LessonProgress.objects.filter(
        enrollment=enrollment,
        status='completed'
    ).count()
    
    # Calculate percentage
    progress_pct = (completed_lessons / total_lessons) * 100
    
    # Update enrollment
    enrollment.progress_percentage = round(progress_pct, 2)
    enrollment.lessons_completed = completed_lessons
    enrollment.save(update_fields=['progress_percentage', 'lessons_completed'])
    
    # Check if course completed
    if progress_pct >= 100 and enrollment.status != 'completed':
        _complete_enrollment(enrollment)
    
    return enrollment


@transaction.atomic
def _complete_enrollment(enrollment):
    """Mark enrollment as completed and generate certificate"""
    enrollment.status = 'completed'
    enrollment.completed_at = timezone.now()
    
    # Calculate completion time
    delta = enrollment.completed_at - enrollment.enrolled_at
    enrollment.completion_time_days = delta.days
    
    enrollment.save()
    
    # Update course stats
    enrollment.course.completed_students += 1
    enrollment.course.save(update_fields=['completed_students'])
    
    # Generate certificate if enabled
    if enrollment.course.issues_certificate:
        generate_certificate(enrollment)
    
    # Send notification
    Notification.objects.create(
        user=enrollment.student,
        notification_type='course_completed',
        title='🎉 Course Completed!',
        message=f'Congratulations! You have completed "{enrollment.course.title}"!',
        course=enrollment.course,
        send_email=True
    )


# ==================== QUIZ SERVICES ====================

@transaction.atomic
def start_quiz_attempt(enrollment, quiz):
    """Start a new quiz attempt"""
    # Check max attempts
    if quiz.max_attempts > 0:
        attempt_count = QuizAttempt.objects.filter(
            enrollment=enrollment,
            quiz=quiz
        ).count()
        
        if attempt_count >= quiz.max_attempts:
            raise ValueError(f"Maximum {quiz.max_attempts} attempts allowed")
    
    # Get attempt number
    last_attempt = QuizAttempt.objects.filter(
        enrollment=enrollment,
        quiz=quiz
    ).order_by('-attempt_number').first()
    
    attempt_number = (last_attempt.attempt_number + 1) if last_attempt else 1
    
    # Calculate expiry time
    expires_at = None
    if quiz.time_limit_minutes > 0:
        expires_at = timezone.now() + timedelta(minutes=quiz.time_limit_minutes)
    
    # Create attempt
    attempt = QuizAttempt.objects.create(
        enrollment=enrollment,
        quiz=quiz,
        attempt_number=attempt_number,
        expires_at=expires_at,
        status='in_progress'
    )
    
    return attempt


@transaction.atomic
def submit_quiz_attempt(attempt, answers):
    """
    Submit and auto-grade quiz attempt
    """
    if attempt.status != 'in_progress':
        raise ValueError("Quiz already submitted")
    
    # Check if expired
    if attempt.is_expired:
        attempt.status = 'expired'
        attempt.save()
        raise ValueError("Quiz attempt has expired")
    
    quiz = attempt.quiz
    questions = quiz.questions.all()
    
    total_points = 0
    earned_points = 0
    graded_answers = {}
    
    # Grade each question
    for question in questions:
        total_points += question.points
        question_id = str(question.id)
        student_answer = answers.get(question_id, '')
        
        is_correct = False
        points_earned = 0
        
        # Auto-grade based on question type
        if question.question_type in ['multiple_choice', 'true_false']:
            # Find correct choice
            correct_choices = [
                choice['text'] 
                for choice in question.choices 
                if choice.get('is_correct', False)
            ]
            
            if student_answer in correct_choices:
                is_correct = True
                points_earned = question.points
                earned_points += points_earned
        
        elif question.question_type == 'short_answer':
            # Simple exact match (case-insensitive)
            if student_answer.lower().strip() == question.correct_answer.lower().strip():
                is_correct = True
                points_earned = question.points
                earned_points += points_earned
        
        # Store graded answer
        graded_answers[question_id] = {
            'selected_answer': student_answer,
            'is_correct': is_correct,
            'points_earned': points_earned,
            'correct_answer': question.correct_answer or correct_choices[0] if correct_choices else None,
            'explanation': question.explanation
        }
    
    # Calculate score
    score_pct = (earned_points / total_points * 100) if total_points > 0 else 0
    passed = score_pct >= quiz.passing_score_percentage
    
    # Calculate time taken
    time_taken = (timezone.now() - attempt.started_at).total_seconds()
    
    # Update attempt
    attempt.answers = graded_answers
    attempt.total_points = total_points
    attempt.earned_points = earned_points
    attempt.score_percentage = round(score_pct, 2)
    attempt.passed = passed
    attempt.status = 'graded'
    attempt.submitted_at = timezone.now()
    attempt.time_taken_seconds = int(time_taken)
    attempt.save()
    
    # Update enrollment stats
    if passed:
        enrollment = attempt.enrollment
        enrollment.quizzes_passed += 1
        enrollment.save(update_fields=['quizzes_passed'])
    
    # Send notification
    Notification.objects.create(
        user=attempt.enrollment.student,
        notification_type='quiz_graded',
        title=f'Quiz Graded: {"✅ PASSED" if passed else "❌ FAILED"}',
        message=f'You scored {score_pct:.1f}% on "{quiz.title}". {"Great job!" if passed else "Keep trying!"}',
        course=attempt.enrollment.course,
        related_data={
            'quiz_title': quiz.title,
            'score': float(score_pct),
            'passed': passed,
            'earned_points': earned_points,
            'total_points': total_points
        },
        send_email=True
    )
    
    return attempt


# ==================== ASSIGNMENT SERVICES ====================

@transaction.atomic
def submit_assignment(enrollment, assignment, submission_data):
    """Submit assignment for grading"""
    # Check if already submitted
    existing = AssignmentSubmission.objects.filter(
        enrollment=enrollment,
        assignment=assignment,
        status__in=['submitted', 'grading', 'graded']
    ).first()
    
    # Determine revision number
    revision_number = 1
    previous_submission = None
    if existing:
        revision_number = existing.revision_number + 1
        previous_submission = existing
    
    # Check if late
    is_late = False
    late_penalty = 0
    if assignment.due_date and timezone.now() > assignment.due_date:
        is_late = True
        if not assignment.allow_late_submission:
            raise ValueError("Late submissions not allowed for this assignment")
        late_penalty = assignment.late_penalty_percentage
    
    # Create submission
    submission = AssignmentSubmission.objects.create(
        enrollment=enrollment,
        assignment=assignment,
        submission_type=submission_data.get('submission_type'),
        submission_content=submission_data.get('submission_content', ''),
        submission_url=submission_data.get('submission_url', ''),
        file_name=submission_data.get('file_name', ''),
        file_size_mb=submission_data.get('file_size_mb'),
        submitted_at=timezone.now(),
        is_late=is_late,
        late_penalty_applied=late_penalty,
        max_score=assignment.max_score,
        status='submitted',
        revision_number=revision_number,
        previous_submission=previous_submission
    )
    
    # Update enrollment stats
    enrollment.assignments_submitted += 1
    enrollment.save(update_fields=['assignments_submitted'])
    
    # Notify instructor
    Notification.objects.create(
        user=enrollment.course.instructor,
        notification_type='assignment_submitted',
        title='New Assignment Submission',
        message=f'{enrollment.student.email} submitted "{assignment.title}"',
        course=enrollment.course,
        related_data={
            'student_email': enrollment.student.email,
            'assignment_title': assignment.title,
            'submission_id': str(submission.id)
        },
        send_email=True
    )
    
    return submission


@transaction.atomic
def grade_assignment(submission, grade, feedback='', rubric_scores=None, graded_by=None):
    """Grade an assignment (instructor action)"""
    if submission.status == 'graded':
        # Allow re-grading
        pass
    
    # Calculate percentage
    percentage = (grade / submission.max_score) * 100
    
    # Apply late penalty
    final_grade = grade
    if submission.is_late and submission.late_penalty_applied > 0:
        final_grade = grade * (1 - submission.late_penalty_applied / 100)
    
    # Update submission
    submission.grade = final_grade
    submission.percentage = round(percentage, 2)
    submission.feedback = feedback
    submission.rubric_scores = rubric_scores or {}
    submission.graded_by = graded_by
    submission.graded_at = timezone.now()
    submission.status = 'graded'
    submission.save()
    
    # Notify student
    Notification.objects.create(
        user=submission.enrollment.student,
        notification_type='assignment_graded',
        title='Assignment Graded',
        message=f'Your assignment "{submission.assignment.title}" has been graded: {final_grade}/{submission.max_score}',
        course=submission.enrollment.course,
        related_data={
            'assignment_title': submission.assignment.title,
            'grade': float(final_grade),
            'max_score': submission.max_score,
            'feedback': feedback
        },
        send_email=True
    )
    
    return submission


# ==================== CERTIFICATE SERVICES ====================

@transaction.atomic
def generate_certificate(enrollment):
    """Generate certificate for completed course"""
    if enrollment.progress_percentage < 100:
        raise ValueError("Course not completed yet")
    
    # Check if certificate already exists
    if hasattr(enrollment, 'certificate'):
        return enrollment.certificate
    
    # Calculate completion time
    if not enrollment.completion_time_days:
        delta = timezone.now() - enrollment.enrolled_at
        enrollment.completion_time_days = delta.days
        enrollment.save()
    
    # Generate certificate
    # Note: PDF generation would be done here using ReportLab or similar
    # For now, we'll just create the record
    
    certificate = Certificate.objects.create(
        enrollment=enrollment,
        completion_time_days=enrollment.completion_time_days,
        # pdf_url will be set after PDF generation
    )
    
    # Update enrollment
    enrollment.certificate_issued = True
    enrollment.certificate_issued_at = timezone.now()
    enrollment.save()
    
    # Send notification
    Notification.objects.create(
        user=enrollment.student,
        notification_type='certificate_earned',
        title='🎓 Certificate Ready!',
        message=f'Your certificate for "{enrollment.course.title}" is ready to download!',
        course=enrollment.course,
        related_data={
            'certificate_number': certificate.certificate_number,
            'verification_code': certificate.verification_code
        },
        send_email=True
    )
    
    return certificate

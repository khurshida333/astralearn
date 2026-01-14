"""
Analytics Celery Tasks
Scheduled tasks for computing and aggregating analytics
"""
from celery import shared_task
from django.db import transaction
from django.db.models import Count, Sum, Avg, Q, Max
from django.utils import timezone
from datetime import timedelta, datetime
from decimal import Decimal

from .models import (
    CourseAnalytics, LessonAnalytics, UserLearningAnalytics,
    InstructorAnalytics, PlatformAnalytics, CategoryAnalytics,
    CohortAnalytics
)
from apps.courses.models import Course, Lesson, Category
from apps.enrollments.models import Enrollment, LessonProgress, QuizAttempt, AssignmentSubmission
from apps.activity.models import UserActivity, UserSession, VideoWatchEvent, EngagementMetric
from apps.accounts.models import User


# ==================== COURSE ANALYTICS TASKS ====================

@shared_task(name='analytics.compute_daily_course_analytics')
def compute_daily_course_analytics(date=None):
    """
    Compute daily analytics for all courses
    Run daily at midnight
    """
    if date is None:
        date = (timezone.now() - timedelta(days=1)).date()
    else:
        date = datetime.strptime(date, '%Y-%m-%d').date()
    
    courses = Course.objects.filter(status='published')
    count = 0
    
    for course in courses:
        _compute_course_analytics_for_date(course, date)
        count += 1
    
    return f"Computed analytics for {count} courses on {date}"


@transaction.atomic
def _compute_course_analytics_for_date(course, date):
    """Compute analytics for a single course on a specific date"""
    start_of_day = datetime.combine(date, datetime.min.time())
    end_of_day = datetime.combine(date, datetime.max.time())
    
    # Get enrollments data
    total_enrollments = Enrollment.objects.filter(
        course=course,
        enrolled_at__lte=end_of_day
    ).count()
    
    new_enrollments = Enrollment.objects.filter(
        course=course,
        enrolled_at__date=date
    ).count()
    
    active_students = UserActivity.objects.filter(
        course=course,
        timestamp__range=(start_of_day, end_of_day)
    ).values('user').distinct().count()
    
    completed_enrollments = Enrollment.objects.filter(
        course=course,
        status='completed',
        completed_at__date=date
    ).count()
    
    dropped_enrollments = Enrollment.objects.filter(
        course=course,
        status='dropped',
        updated_at__date=date
    ).count()
    
    # Get engagement metrics
    activities = UserActivity.objects.filter(
        course=course,
        timestamp__range=(start_of_day, end_of_day)
    )
    
    total_views = activities.filter(activity_type='course_view').count()
    unique_viewers = activities.filter(
        activity_type='course_view'
    ).values('user').distinct().count()
    
    # Get completion rate
    enrollments = Enrollment.objects.filter(course=course)
    avg_completion = enrollments.aggregate(
        avg=Avg('progress_percentage')
    )['avg'] or 0
    
    # Get time spent
    sessions = UserSession.objects.filter(
        started_at__date=date
    )
    course_session_time = 0
    for session in sessions:
        # Check if user had activity on this course
        had_activity = UserActivity.objects.filter(
            user=session.user,
            course=course,
            session_id=session.session_id
        ).exists()
        if had_activity:
            course_session_time += session.duration_seconds
    
    avg_time_spent = course_session_time / active_students / 60 if active_students > 0 else 0
    
    # Content engagement
    lessons_completed = activities.filter(
        activity_type='lesson_complete'
    ).count()
    
    quizzes_taken = activities.filter(
        activity_type='quiz_submit'
    ).count()
    
    assignments_submitted = activities.filter(
        activity_type='assignment_submit'
    ).count()
    
    videos_watched = activities.filter(
        activity_type='video_complete'
    ).count()
    
    # Performance metrics
    quiz_attempts = QuizAttempt.objects.filter(
        quiz__module__course=course,
        submitted_at__date=date,
        status='graded'
    )
    avg_quiz_score = quiz_attempts.aggregate(avg=Avg('score'))['avg'] or 0
    
    assignment_subs = AssignmentSubmission.objects.filter(
        assignment__module__course=course,
        submitted_at__date=date,
        status='graded'
    )
    avg_assignment_score = assignment_subs.aggregate(avg=Avg('score'))['avg'] or 0
    
    # Reviews
    from apps.courses.models import CourseReview
    new_reviews = CourseReview.objects.filter(
        course=course,
        created_at__date=date
    ).count()
    
    total_reviews = CourseReview.objects.filter(course=course).count()
    avg_rating = CourseReview.objects.filter(
        course=course
    ).aggregate(avg=Avg('rating'))['avg'] or 0
    
    # Revenue (placeholder - implement based on payment model)
    revenue = Decimal('0.00')
    
    # Create or update analytics
    analytics, created = CourseAnalytics.objects.update_or_create(
        course=course,
        date=date,
        defaults={
            'total_enrollments': total_enrollments,
            'new_enrollments': new_enrollments,
            'active_students': active_students,
            'completed_enrollments': completed_enrollments,
            'dropped_enrollments': dropped_enrollments,
            'total_views': total_views,
            'unique_viewers': unique_viewers,
            'avg_completion_rate': round(Decimal(str(avg_completion)), 2),
            'avg_time_spent_minutes': int(avg_time_spent),
            'lessons_completed': lessons_completed,
            'quizzes_taken': quizzes_taken,
            'assignments_submitted': assignments_submitted,
            'videos_watched': videos_watched,
            'avg_quiz_score': round(Decimal(str(avg_quiz_score)), 2),
            'avg_assignment_score': round(Decimal(str(avg_assignment_score)), 2),
            'new_reviews': new_reviews,
            'avg_rating': round(Decimal(str(avg_rating)), 2),
            'total_reviews': total_reviews,
            'revenue': revenue
        }
    )
    
    return analytics


# ==================== LESSON ANALYTICS TASKS ====================

@shared_task(name='analytics.compute_daily_lesson_analytics')
def compute_daily_lesson_analytics(date=None):
    """
    Compute daily analytics for all lessons
    """
    if date is None:
        date = (timezone.now() - timedelta(days=1)).date()
    else:
        date = datetime.strptime(date, '%Y-%m-%d').date()
    
    lessons = Lesson.objects.filter(module__course__status='published')
    count = 0
    
    for lesson in lessons:
        _compute_lesson_analytics_for_date(lesson, date)
        count += 1
    
    return f"Computed analytics for {count} lessons on {date}"


@transaction.atomic
def _compute_lesson_analytics_for_date(lesson, date):
    """Compute analytics for a single lesson"""
    start_of_day = datetime.combine(date, datetime.min.time())
    end_of_day = datetime.combine(date, datetime.max.time())
    
    # Get engagement
    activities = UserActivity.objects.filter(
        lesson=lesson,
        timestamp__range=(start_of_day, end_of_day)
    )
    
    views = activities.filter(activity_type='lesson_start').count()
    unique_viewers = activities.filter(
        activity_type='lesson_start'
    ).values('user').distinct().count()
    completions = activities.filter(activity_type='lesson_complete').count()
    
    # Video metrics
    video_events = VideoWatchEvent.objects.filter(
        lesson=lesson,
        timestamp__range=(start_of_day, end_of_day)
    )
    
    video_plays = video_events.filter(event_type='play').count()
    video_completions = video_events.filter(event_type='complete').count()
    
    # Calculate average watch time
    watch_sessions = video_events.values('watch_session_id').distinct()
    total_watch_time = 0
    total_completion_pct = 0
    
    for ws in watch_sessions:
        from apps.activity.services import calculate_video_watch_time
        stats = calculate_video_watch_time(
            user=video_events.filter(watch_session_id=ws['watch_session_id']).first().user,
            lesson=lesson,
            watch_session_id=ws['watch_session_id']
        )
        total_watch_time += stats['watch_time_seconds']
        total_completion_pct += stats['completion_percentage']
    
    avg_watch_time = total_watch_time / watch_sessions.count() if watch_sessions.count() > 0 else 0
    avg_completion_pct = total_completion_pct / watch_sessions.count() if watch_sessions.count() > 0 else 0
    
    # Time to complete
    progress_records = LessonProgress.objects.filter(
        lesson=lesson,
        completed=True,
        completed_at__date=date
    )
    avg_time_to_complete = progress_records.aggregate(
        avg=Avg('time_spent_seconds')
    )['avg'] or 0
    avg_time_to_complete_minutes = int(avg_time_to_complete / 60)
    
    # Drop-off rate
    drop_off_rate = 0
    if views > 0:
        drop_off_rate = ((views - completions) / views) * 100
    
    # Create or update analytics
    analytics, created = LessonAnalytics.objects.update_or_create(
        lesson=lesson,
        date=date,
        defaults={
            'views': views,
            'unique_viewers': unique_viewers,
            'completions': completions,
            'video_plays': video_plays,
            'video_completions': video_completions,
            'avg_watch_time_seconds': int(avg_watch_time),
            'avg_completion_percentage': round(Decimal(str(avg_completion_pct)), 2),
            'avg_time_to_complete_minutes': avg_time_to_complete_minutes,
            'drop_off_rate': round(Decimal(str(drop_off_rate)), 2)
        }
    )
    
    return analytics


# ==================== USER LEARNING ANALYTICS TASKS ====================

@shared_task(name='analytics.compute_weekly_user_analytics')
def compute_weekly_user_analytics():
    """
    Compute weekly learning analytics for all users
    Run weekly on Monday
    """
    # Get last week's Monday
    today = timezone.now().date()
    days_since_monday = today.weekday()
    last_monday = today - timedelta(days=days_since_monday + 7)
    
    users = User.objects.filter(role='student', is_active=True)
    count = 0
    
    for user in users:
        _compute_user_weekly_analytics(user, last_monday)
        count += 1
    
    return f"Computed weekly analytics for {count} users"


@transaction.atomic
def _compute_user_weekly_analytics(user, week_start_date):
    """Compute weekly analytics for a user"""
    week_end_date = week_start_date + timedelta(days=6)
    
    # Enrollment status
    active_courses = Enrollment.objects.filter(
        user=user,
        status='active',
        enrolled_at__lte=week_end_date
    ).count()
    
    completed_courses = Enrollment.objects.filter(
        user=user,
        status='completed',
        completed_at__range=(week_start_date, week_end_date)
    ).count()
    
    # Learning activity
    activities = UserActivity.objects.filter(
        user=user,
        timestamp__range=(
            datetime.combine(week_start_date, datetime.min.time()),
            datetime.combine(week_end_date, datetime.max.time())
        )
    )
    
    lessons_completed = activities.filter(activity_type='lesson_complete').count()
    quizzes_taken = activities.filter(activity_type='quiz_submit').count()
    assignments_submitted = activities.filter(activity_type='assignment_submit').count()
    
    # Time investment
    engagement_metrics = EngagementMetric.objects.filter(
        user=user,
        date__range=(week_start_date, week_end_date)
    )
    
    total_time = engagement_metrics.aggregate(
        total=Sum('total_time_seconds')
    )['total'] or 0
    total_time_minutes = int(total_time / 60)
    
    avg_daily_time = total_time / 7 / 60  # Convert to minutes
    
    # Performance
    quiz_attempts = QuizAttempt.objects.filter(
        enrollment__user=user,
        submitted_at__range=(
            datetime.combine(week_start_date, datetime.min.time()),
            datetime.combine(week_end_date, datetime.max.time())
        ),
        status='graded'
    )
    avg_quiz_score = quiz_attempts.aggregate(avg=Avg('score'))['avg'] or 0
    
    assignment_subs = AssignmentSubmission.objects.filter(
        enrollment__user=user,
        submitted_at__range=(
            datetime.combine(week_start_date, datetime.min.time()),
            datetime.combine(week_end_date, datetime.max.time())
        ),
        status='graded'
    )
    avg_assignment_score = assignment_subs.aggregate(avg=Avg('score'))['avg'] or 0
    
    # Engagement
    login_days = engagement_metrics.filter(engagement_score__gt=0).count()
    avg_engagement = engagement_metrics.aggregate(
        avg=Avg('engagement_score')
    )['avg'] or 0
    
    # Achievements
    certificates = 0  # Implement based on certificate model
    badges = 0  # Implement based on badge model
    
    # Learning pace
    lessons_per_week = Decimal(str(lessons_completed))
    
    # Completion velocity (progress made this week)
    enrollments = Enrollment.objects.filter(user=user, status='active')
    velocity = 0
    if enrollments.exists():
        # Calculate average progress increase
        for enrollment in enrollments:
            # This is simplified - you'd need to track progress history
            velocity += enrollment.progress_percentage
        velocity = velocity / enrollments.count() / 4  # Rough weekly rate
    
    # Risk assessment
    at_risk = False
    risk_score = 0
    
    if login_days == 0:
        risk_score += 50
        at_risk = True
    elif login_days < 2:
        risk_score += 25
    
    if avg_engagement < 30:
        risk_score += 30
        at_risk = True
    elif avg_engagement < 50:
        risk_score += 15
    
    if lessons_completed == 0:
        risk_score += 20
    
    # Create or update analytics
    analytics, created = UserLearningAnalytics.objects.update_or_create(
        user=user,
        week_start_date=week_start_date,
        defaults={
            'active_courses': active_courses,
            'completed_courses': completed_courses,
            'lessons_completed': lessons_completed,
            'quizzes_taken': quizzes_taken,
            'assignments_submitted': assignments_submitted,
            'total_learning_time_minutes': total_time_minutes,
            'avg_daily_time_minutes': int(avg_daily_time),
            'avg_quiz_score': round(Decimal(str(avg_quiz_score)), 2),
            'avg_assignment_score': round(Decimal(str(avg_assignment_score)), 2),
            'login_days': login_days,
            'engagement_score': int(avg_engagement),
            'certificates_earned': certificates,
            'badges_earned': badges,
            'lessons_per_week': lessons_per_week,
            'completion_velocity': round(Decimal(str(velocity)), 2),
            'at_risk': at_risk,
            'risk_score': min(100, risk_score)
        }
    )
    
    return analytics


# ==================== INSTRUCTOR ANALYTICS TASKS ====================

@shared_task(name='analytics.compute_monthly_instructor_analytics')
def compute_monthly_instructor_analytics():
    """
    Compute monthly analytics for all instructors
    Run on 1st of each month
    """
    # Get last month
    today = timezone.now().date()
    first_of_this_month = today.replace(day=1)
    last_month = (first_of_this_month - timedelta(days=1)).replace(day=1)
    
    instructors = User.objects.filter(role='instructor', is_active=True)
    count = 0
    
    for instructor in instructors:
        _compute_instructor_monthly_analytics(instructor, last_month)
        count += 1
    
    return f"Computed monthly analytics for {count} instructors"


@transaction.atomic
def _compute_instructor_monthly_analytics(instructor, month):
    """Compute monthly analytics for an instructor"""
    month_start = datetime.combine(month, datetime.min.time())
    month_end = datetime.combine(
        (month.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1),
        datetime.max.time()
    )
    
    # Course metrics
    courses = Course.objects.filter(instructor=instructor)
    total_courses = courses.count()
    published_courses = courses.filter(status='published').count()
    
    # Student metrics
    all_enrollments = Enrollment.objects.filter(course__instructor=instructor)
    total_students = all_enrollments.values('user').distinct().count()
    
    new_students = all_enrollments.filter(
        enrolled_at__range=(month_start, month_end)
    ).values('user').distinct().count()
    
    active_students = UserActivity.objects.filter(
        course__instructor=instructor,
        timestamp__range=(month_start, month_end)
    ).values('user').distinct().count()
    
    # Engagement
    course_analytics = CourseAnalytics.objects.filter(
        course__instructor=instructor,
        date__month=month.month,
        date__year=month.year
    )
    
    total_views = course_analytics.aggregate(sum=Sum('total_views'))['sum'] or 0
    
    # Reviews
    from apps.courses.models import CourseReview
    reviews = CourseReview.objects.filter(
        course__instructor=instructor
    )
    total_reviews = reviews.count()
    new_reviews = reviews.filter(
        created_at__range=(month_start, month_end)
    ).count()
    avg_rating = reviews.aggregate(avg=Avg('rating'))['avg'] or 0
    
    # Revenue
    revenue = course_analytics.aggregate(sum=Sum('revenue'))['sum'] or 0
    
    # Quality indicators
    avg_completion = all_enrollments.aggregate(
        avg=Avg('progress_percentage')
    )['avg'] or 0
    
    avg_satisfaction = Decimal(str(avg_rating)) * Decimal('20')  # Convert 5-star to 100 scale
    
    # Create or update analytics
    analytics, created = InstructorAnalytics.objects.update_or_create(
        instructor=instructor,
        month=month,
        defaults={
            'total_courses': total_courses,
            'published_courses': published_courses,
            'total_students': total_students,
            'new_students': new_students,
            'active_students': active_students,
            'total_views': total_views,
            'avg_rating': round(Decimal(str(avg_rating)), 2),
            'total_reviews': total_reviews,
            'new_reviews': new_reviews,
            'revenue': revenue,
            'avg_completion_rate': round(Decimal(str(avg_completion)), 2),
            'avg_student_satisfaction': round(avg_satisfaction, 2)
        }
    )
    
    return analytics


# ==================== PLATFORM ANALYTICS TASKS ====================

@shared_task(name='analytics.compute_daily_platform_analytics')
def compute_daily_platform_analytics(date=None):
    """
    Compute platform-wide analytics
    Run daily at midnight
    """
    if date is None:
        date = (timezone.now() - timedelta(days=1)).date()
    else:
        date = datetime.strptime(date, '%Y-%m-%d').date()
    
    start_of_day = datetime.combine(date, datetime.min.time())
    end_of_day = datetime.combine(date, datetime.max.time())
    
    # User metrics
    total_users = User.objects.filter(
        date_joined__lte=end_of_day
    ).count()
    
    new_users = User.objects.filter(
        date_joined__date=date
    ).count()
    
    active_users = UserActivity.objects.filter(
        timestamp__range=(start_of_day, end_of_day)
    ).values('user').distinct().count()
    
    # Course metrics
    total_courses = Course.objects.filter(
        created_at__lte=end_of_day
    ).count()
    
    published_courses = Course.objects.filter(
        status='published',
        published_at__lte=end_of_day
    ).count()
    
    new_courses = Course.objects.filter(
        created_at__date=date
    ).count()
    
    # Enrollment metrics
    enrollments = Enrollment.objects.filter(enrolled_at__lte=end_of_day)
    total_enrollments = enrollments.count()
    new_enrollments = enrollments.filter(enrolled_at__date=date).count()
    active_enrollments = enrollments.filter(status='active').count()
    completed_enrollments = enrollments.filter(
        status='completed',
        completed_at__date=date
    ).count()
    
    # Engagement
    sessions = UserSession.objects.filter(started_at__date=date)
    total_sessions = sessions.count()
    avg_duration = sessions.aggregate(avg=Avg('duration_seconds'))['avg'] or 0
    avg_duration_minutes = int(avg_duration / 60)
    
    total_time = sessions.aggregate(sum=Sum('duration_seconds'))['sum'] or 0
    total_hours = int(total_time / 3600)
    
    # Content metrics
    activities = UserActivity.objects.filter(
        timestamp__range=(start_of_day, end_of_day)
    )
    
    lessons_completed = activities.filter(activity_type='lesson_complete').count()
    quizzes_taken = activities.filter(activity_type='quiz_submit').count()
    assignments_submitted = activities.filter(activity_type='assignment_submit').count()
    videos_watched = activities.filter(activity_type='video_complete').count()
    
    # Performance
    quiz_attempts = QuizAttempt.objects.filter(
        submitted_at__date=date,
        status='graded'
    )
    avg_quiz_score = quiz_attempts.aggregate(avg=Avg('score'))['avg'] or 0
    
    avg_completion = enrollments.aggregate(avg=Avg('progress_percentage'))['avg'] or 0
    
    # Reviews
    from apps.courses.models import CourseReview
    new_reviews = CourseReview.objects.filter(created_at__date=date).count()
    avg_rating = CourseReview.objects.aggregate(avg=Avg('rating'))['avg'] or 0
    
    # Revenue
    revenue = Decimal('0.00')  # Implement based on payment system
    
    # Create or update analytics
    analytics, created = PlatformAnalytics.objects.update_or_create(
        date=date,
        defaults={
            'total_users': total_users,
            'new_users': new_users,
            'active_users': active_users,
            'total_courses': total_courses,
            'published_courses': published_courses,
            'new_courses': new_courses,
            'total_enrollments': total_enrollments,
            'new_enrollments': new_enrollments,
            'active_enrollments': active_enrollments,
            'completed_enrollments': completed_enrollments,
            'total_sessions': total_sessions,
            'avg_session_duration_minutes': avg_duration_minutes,
            'total_learning_time_hours': total_hours,
            'lessons_completed': lessons_completed,
            'quizzes_taken': quizzes_taken,
            'assignments_submitted': assignments_submitted,
            'videos_watched': videos_watched,
            'avg_quiz_score': round(Decimal(str(avg_quiz_score)), 2),
            'avg_completion_rate': round(Decimal(str(avg_completion)), 2),
            'revenue': revenue,
            'avg_course_rating': round(Decimal(str(avg_rating)), 2),
            'new_reviews': new_reviews
        }
    )
    
    return f"Computed platform analytics for {date}"


# ==================== SCHEDULER SETUP ====================

"""
Add these to your Celery Beat schedule in settings:

from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    'compute-daily-course-analytics': {
        'task': 'analytics.compute_daily_course_analytics',
        'schedule': crontab(hour=1, minute=0),  # 1 AM daily
    },
    'compute-daily-lesson-analytics': {
        'task': 'analytics.compute_daily_lesson_analytics',
        'schedule': crontab(hour=2, minute=0),  # 2 AM daily
    },
    'compute-daily-platform-analytics': {
        'task': 'analytics.compute_daily_platform_analytics',
        'schedule': crontab(hour=3, minute=0),  # 3 AM daily
    },
    'compute-weekly-user-analytics': {
        'task': 'analytics.compute_weekly_user_analytics',
        'schedule': crontab(day_of_week=1, hour=4, minute=0),  # Monday 4 AM
    },
    'compute-monthly-instructor-analytics': {
        'task': 'analytics.compute_monthly_instructor_analytics',
        'schedule': crontab(day_of_month=1, hour=5, minute=0),  # 1st of month, 5 AM
    },
}
"""
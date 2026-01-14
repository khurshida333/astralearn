"""
Analytics Query Selectors
Complex analytical queries and aggregations
"""
from django.db.models import (
    Count, Sum, Avg, Q, F, Max, Min, 
    Case, When, Value, IntegerField, DecimalField
)
from django.utils import timezone
from datetime import timedelta, datetime
from decimal import Decimal

from .models import (
    CourseAnalytics, LessonAnalytics, UserLearningAnalytics,
    InstructorAnalytics, PlatformAnalytics, CategoryAnalytics,
    CohortAnalytics
)
from apps.activity.models import UserActivity, EngagementMetric
from apps.enrollments.models import Enrollment, LessonProgress
from apps.courses.models import Course


# ==================== COURSE ANALYTICS ====================

def get_course_performance_summary(course, days=30):
    """
    Get comprehensive performance summary for a course
    """
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=days)
    
    analytics = CourseAnalytics.objects.filter(
        course=course,
        date__range=(start_date, end_date)
    )
    
    if not analytics.exists():
        return None
    
    # Aggregate metrics
    totals = analytics.aggregate(
        total_enrollments=Max('total_enrollments'),
        new_enrollments=Sum('new_enrollments'),
        total_views=Sum('total_views'),
        unique_viewers=Sum('unique_viewers'),
        avg_completion=Avg('avg_completion_rate'),
        avg_rating=Avg('avg_rating'),
        total_revenue=Sum('revenue')
    )
    
    # Calculate trends
    first_week = analytics.filter(
        date__gte=end_date - timedelta(days=7)
    ).aggregate(enrollments=Sum('new_enrollments'))
    
    prev_week = analytics.filter(
        date__range=(end_date - timedelta(days=14), end_date - timedelta(days=7))
    ).aggregate(enrollments=Sum('new_enrollments'))
    
    enrollment_trend = 0
    if prev_week['enrollments'] and prev_week['enrollments'] > 0:
        enrollment_trend = (
            (first_week['enrollments'] - prev_week['enrollments']) / 
            prev_week['enrollments'] * 100
        )
    
    return {
        'period_days': days,
        'total_enrollments': totals['total_enrollments'] or 0,
        'new_enrollments': totals['new_enrollments'] or 0,
        'total_views': totals['total_views'] or 0,
        'unique_viewers': totals['unique_viewers'] or 0,
        'avg_completion_rate': round(totals['avg_completion'] or 0, 2),
        'avg_rating': round(totals['avg_rating'] or 0, 2),
        'total_revenue': float(totals['total_revenue'] or 0),
        'enrollment_trend_percentage': round(enrollment_trend, 2)
    }


def get_course_enrollment_trend(course, days=90):
    """
    Get daily enrollment trend for charting
    """
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=days)
    
    analytics = CourseAnalytics.objects.filter(
        course=course,
        date__range=(start_date, end_date)
    ).order_by('date')
    
    return [
        {
            'date': str(item.date),
            'enrollments': item.total_enrollments,
            'new_enrollments': item.new_enrollments,
            'active_students': item.active_students
        }
        for item in analytics
    ]


def get_course_engagement_breakdown(course, days=30):
    """
    Get detailed engagement metrics
    """
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=days)
    
    analytics = CourseAnalytics.objects.filter(
        course=course,
        date__range=(start_date, end_date)
    ).aggregate(
        total_lessons=Sum('lessons_completed'),
        total_quizzes=Sum('quizzes_taken'),
        total_assignments=Sum('assignments_submitted'),
        total_videos=Sum('videos_watched'),
        avg_time=Avg('avg_time_spent_minutes')
    )
    
    return {
        'lessons_completed': analytics['total_lessons'] or 0,
        'quizzes_taken': analytics['total_quizzes'] or 0,
        'assignments_submitted': analytics['total_assignments'] or 0,
        'videos_watched': analytics['total_videos'] or 0,
        'avg_time_spent_minutes': round(analytics['avg_time'] or 0, 2)
    }


def get_top_performing_lessons(course, limit=10):
    """
    Get lessons with highest engagement
    """
    recent_date = timezone.now().date() - timedelta(days=30)
    
    lessons = LessonAnalytics.objects.filter(
        lesson__module__course=course,
        date__gte=recent_date
    ).values(
        'lesson__id',
        'lesson__title'
    ).annotate(
        total_views=Sum('views'),
        total_completions=Sum('completions'),
        avg_completion_pct=Avg('avg_completion_percentage'),
        completion_rate=Case(
            When(total_views__gt=0, then=F('total_completions') * 100.0 / F('total_views')),
            default=Value(0),
            output_field=DecimalField()
        )
    ).order_by('-total_completions')[:limit]
    
    return [
        {
            'lesson_id': str(item['lesson__id']),
            'lesson_title': item['lesson__title'],
            'views': item['total_views'],
            'completions': item['total_completions'],
            'completion_rate': round(item['completion_rate'], 2),
            'avg_watch_completion': round(item['avg_completion_pct'], 2)
        }
        for item in lessons
    ]


def get_struggling_lessons(course, min_attempts=10):
    """
    Identify lessons where students struggle (low completion, high drop-off)
    """
    recent_date = timezone.now().date() - timedelta(days=30)
    
    lessons = LessonAnalytics.objects.filter(
        lesson__module__course=course,
        date__gte=recent_date,
        views__gte=min_attempts
    ).values(
        'lesson__id',
        'lesson__title'
    ).annotate(
        total_views=Sum('views'),
        total_completions=Sum('completions'),
        avg_drop_off=Avg('drop_off_rate')
    ).annotate(
        completion_rate=Case(
            When(total_views__gt=0, then=F('total_completions') * 100.0 / F('total_views')),
            default=Value(0),
            output_field=DecimalField()
        )
    ).filter(
        completion_rate__lt=50  # Less than 50% completion
    ).order_by('completion_rate')[:10]
    
    return [
        {
            'lesson_id': str(item['lesson__id']),
            'lesson_title': item['lesson__title'],
            'views': item['total_views'],
            'completions': item['total_completions'],
            'completion_rate': round(item['completion_rate'], 2),
            'avg_drop_off_rate': round(item['avg_drop_off'], 2)
        }
        for item in lessons
    ]


# ==================== STUDENT ANALYTICS ====================

def get_student_progress_overview(user):
    """
    Get comprehensive learning progress for a student
    """
    # Get active enrollments
    active_enrollments = Enrollment.objects.filter(
        user=user,
        status='active'
    ).select_related('course')
    
    progress_data = []
    for enrollment in active_enrollments:
        progress = LessonProgress.objects.filter(
            enrollment=enrollment
        ).aggregate(
            total_lessons=Count('id'),
            completed=Count('id', filter=Q(completed=True)),
            avg_time=Avg('time_spent_seconds')
        )
        
        completion_rate = 0
        if progress['total_lessons'] > 0:
            completion_rate = (progress['completed'] / progress['total_lessons']) * 100
        
        progress_data.append({
            'course_id': str(enrollment.course.id),
            'course_title': enrollment.course.title,
            'enrollment_date': enrollment.enrolled_at,
            'total_lessons': progress['total_lessons'],
            'completed_lessons': progress['completed'],
            'completion_percentage': round(completion_rate, 2),
            'avg_time_per_lesson_minutes': round((progress['avg_time'] or 0) / 60, 2),
            'current_progress': enrollment.progress_percentage
        })
    
    return progress_data


def get_student_performance_metrics(user, days=30):
    """
    Get student's performance metrics
    """
    start_date = timezone.now().date() - timedelta(days=days)
    
    # Get learning analytics
    analytics = UserLearningAnalytics.objects.filter(
        user=user,
        week_start_date__gte=start_date
    ).aggregate(
        total_lessons=Sum('lessons_completed'),
        total_quizzes=Sum('quizzes_taken'),
        total_assignments=Sum('assignments_submitted'),
        avg_quiz_score=Avg('avg_quiz_score'),
        avg_assignment_score=Avg('avg_assignment_score'),
        total_time=Sum('total_learning_time_minutes'),
        avg_engagement=Avg('engagement_score')
    )
    
    # Get engagement metrics
    engagement = EngagementMetric.objects.filter(
        user=user,
        date__gte=start_date
    ).aggregate(
        days_active=Count('id', filter=Q(engagement_score__gt=0)),
        max_streak=Max('daily_streak'),
        avg_daily_time=Avg('active_time_seconds')
    )
    
    return {
        'period_days': days,
        'lessons_completed': analytics['total_lessons'] or 0,
        'quizzes_taken': analytics['total_quizzes'] or 0,
        'assignments_submitted': analytics['total_assignments'] or 0,
        'avg_quiz_score': round(analytics['avg_quiz_score'] or 0, 2),
        'avg_assignment_score': round(analytics['avg_assignment_score'] or 0, 2),
        'total_learning_hours': round((analytics['total_time'] or 0) / 60, 2),
        'avg_engagement_score': round(analytics['avg_engagement'] or 0, 2),
        'days_active': engagement['days_active'] or 0,
        'longest_streak': engagement['max_streak'] or 0,
        'avg_daily_minutes': round((engagement['avg_daily_time'] or 0) / 60, 2)
    }


def get_student_learning_path(user):
    """
    Get student's learning journey with milestones
    """
    enrollments = Enrollment.objects.filter(
        user=user
    ).select_related('course').order_by('enrolled_at')
    
    journey = []
    for enrollment in enrollments:
        # Get milestones
        milestones = []
        
        if enrollment.first_lesson_at:
            milestones.append({
                'type': 'first_lesson',
                'date': enrollment.first_lesson_at,
                'description': 'Started first lesson'
            })
        
        if enrollment.last_activity_at:
            milestones.append({
                'type': 'last_activity',
                'date': enrollment.last_activity_at,
                'description': 'Most recent activity'
            })
        
        if enrollment.completed_at:
            milestones.append({
                'type': 'completion',
                'date': enrollment.completed_at,
                'description': 'Completed course'
            })
        
        journey.append({
            'course_id': str(enrollment.course.id),
            'course_title': enrollment.course.title,
            'enrolled_date': enrollment.enrolled_at,
            'status': enrollment.status,
            'progress': enrollment.progress_percentage,
            'milestones': sorted(milestones, key=lambda x: x['date'])
        })
    
    return journey


def identify_at_risk_students(course, risk_threshold=70):
    """
    Identify students at risk of dropping out
    """
    recent_week = timezone.now().date() - timedelta(days=7)
    
    # Students enrolled but with low recent activity
    enrollments = Enrollment.objects.filter(
        course=course,
        status='active'
    ).select_related('user')
    
    at_risk = []
    for enrollment in enrollments:
        # Check recent activity
        recent_activity = UserActivity.objects.filter(
            user=enrollment.user,
            course=course,
            timestamp__gte=timezone.now() - timedelta(days=14)
        ).count()
        
        # Get latest analytics
        analytics = UserLearningAnalytics.objects.filter(
            user=enrollment.user
        ).order_by('-week_start_date').first()
        
        risk_score = 0
        risk_factors = []
        
        # Factor 1: No recent activity (40 points)
        if recent_activity == 0:
            risk_score += 40
            risk_factors.append('No activity in 14 days')
        elif recent_activity < 5:
            risk_score += 20
            risk_factors.append('Low activity')
        
        # Factor 2: Low progress (30 points)
        days_enrolled = (timezone.now().date() - enrollment.enrolled_at.date()).days
        expected_progress = min(100, days_enrolled * 2)  # Expect 2% per day
        
        if enrollment.progress_percentage < expected_progress * 0.5:
            risk_score += 30
            risk_factors.append('Behind expected pace')
        elif enrollment.progress_percentage < expected_progress * 0.7:
            risk_score += 15
            risk_factors.append('Slightly behind pace')
        
        # Factor 3: Low engagement (30 points)
        if analytics and analytics.engagement_score < 30:
            risk_score += 30
            risk_factors.append('Low engagement score')
        elif analytics and analytics.engagement_score < 50:
            risk_score += 15
            risk_factors.append('Moderate engagement')
        
        if risk_score >= risk_threshold:
            at_risk.append({
                'user_id': str(enrollment.user.id),
                'user_name': enrollment.user.get_full_name(),
                'user_email': enrollment.user.email,
                'enrollment_id': str(enrollment.id),
                'enrolled_date': enrollment.enrolled_at,
                'days_enrolled': days_enrolled,
                'progress': enrollment.progress_percentage,
                'recent_activity_count': recent_activity,
                'risk_score': risk_score,
                'risk_factors': risk_factors
            })
    
    return sorted(at_risk, key=lambda x: x['risk_score'], reverse=True)


# ==================== INSTRUCTOR ANALYTICS ====================

def get_instructor_dashboard(instructor, month=None):
    """
    Get complete instructor dashboard data
    """
    if month is None:
        month = timezone.now().date().replace(day=1)
    
    analytics = InstructorAnalytics.objects.filter(
        instructor=instructor,
        month=month
    ).first()
    
    if not analytics:
        return None
    
    # Get course breakdown
    courses = Course.objects.filter(instructor=instructor)
    course_stats = []
    
    for course in courses:
        course_analytics = CourseAnalytics.objects.filter(
            course=course,
            date__year=month.year,
            date__month=month.month
        ).aggregate(
            enrollments=Max('total_enrollments'),
            new_enrollments=Sum('new_enrollments'),
            avg_rating=Avg('avg_rating'),
            revenue=Sum('revenue')
        )
        
        course_stats.append({
            'course_id': str(course.id),
            'course_title': course.title,
            'enrollments': course_analytics['enrollments'] or 0,
            'new_enrollments': course_analytics['new_enrollments'] or 0,
            'rating': round(course_analytics['avg_rating'] or 0, 2),
            'revenue': float(course_analytics['revenue'] or 0)
        })
    
    return {
        'month': month.strftime('%B %Y'),
        'total_courses': analytics.total_courses,
        'published_courses': analytics.published_courses,
        'total_students': analytics.total_students,
        'new_students': analytics.new_students,
        'active_students': analytics.active_students,
        'avg_rating': float(analytics.avg_rating),
        'total_reviews': analytics.total_reviews,
        'new_reviews': analytics.new_reviews,
        'revenue': float(analytics.revenue),
        'avg_completion_rate': float(analytics.avg_completion_rate),
        'courses': sorted(course_stats, key=lambda x: x['revenue'], reverse=True)
    }


def get_instructor_student_insights(instructor, days=30):
    """
    Get insights about instructor's students
    """
    courses = Course.objects.filter(instructor=instructor)
    
    # Get all enrollments
    enrollments = Enrollment.objects.filter(
        course__in=courses,
        status='active'
    ).select_related('user', 'course')
    
    # Analyze student activity
    active_count = 0
    at_risk_count = 0
    high_performers = []
    
    for enrollment in enrollments:
        recent_activity = UserActivity.objects.filter(
            user=enrollment.user,
            course=enrollment.course,
            timestamp__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        if recent_activity > 10:
            active_count += 1
            if enrollment.progress_percentage > 70:
                high_performers.append({
                    'user_name': enrollment.user.get_full_name(),
                    'course': enrollment.course.title,
                    'progress': enrollment.progress_percentage
                })
        elif recent_activity == 0:
            at_risk_count += 1
    
    return {
        'total_students': enrollments.count(),
        'active_students': active_count,
        'at_risk_students': at_risk_count,
        'high_performers': sorted(high_performers, key=lambda x: x['progress'], reverse=True)[:10]
    }


# ==================== PLATFORM ANALYTICS ====================

def get_platform_overview(days=30):
    """
    Get platform-wide overview
    """
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=days)
    
    analytics = PlatformAnalytics.objects.filter(
        date__range=(start_date, end_date)
    ).aggregate(
        total_users=Max('total_users'),
        new_users=Sum('new_users'),
        avg_active=Avg('active_users'),
        total_courses=Max('total_courses'),
        new_courses=Sum('new_courses'),
        new_enrollments=Sum('new_enrollments'),
        total_sessions=Sum('total_sessions'),
        avg_session=Avg('avg_session_duration_minutes'),
        total_hours=Sum('total_learning_time_hours'),
        avg_rating=Avg('avg_course_rating'),
        revenue=Sum('revenue')
    )
    
    return {
        'period_days': days,
        'total_users': analytics['total_users'] or 0,
        'new_users': analytics['new_users'] or 0,
        'avg_daily_active_users': round(analytics['avg_active'] or 0, 2),
        'total_courses': analytics['total_courses'] or 0,
        'new_courses': analytics['new_courses'] or 0,
        'new_enrollments': analytics['new_enrollments'] or 0,
        'total_sessions': analytics['total_sessions'] or 0,
        'avg_session_minutes': round(analytics['avg_session'] or 0, 2),
        'total_learning_hours': analytics['total_hours'] or 0,
        'avg_course_rating': round(analytics['avg_rating'] or 0, 2),
        'total_revenue': float(analytics['revenue'] or 0)
    }


def get_growth_metrics(months=6):
    """
    Get month-over-month growth trends
    """
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=months * 30)
    
    # Get monthly data points
    analytics = PlatformAnalytics.objects.filter(
        date__gte=start_date
    ).extra(
        select={'month': "DATE_TRUNC('month', date)"}
    ).values('month').annotate(
        users=Max('total_users'),
        courses=Max('total_courses'),
        enrollments=Sum('new_enrollments'),
        revenue=Sum('revenue')
    ).order_by('month')
    
    growth_data = []
    prev_users = None
    
    for item in analytics:
        growth = {
            'month': item['month'].strftime('%B %Y'),
            'users': item['users'],
            'courses': item['courses'],
            'enrollments': item['enrollments'],
            'revenue': float(item['revenue'] or 0)
        }
        
        if prev_users:
            growth['user_growth_pct'] = round(
                ((item['users'] - prev_users) / prev_users * 100), 2
            )
        
        prev_users = item['users']
        growth_data.append(growth)
    
    return growth_data


def get_popular_categories(limit=10):
    """
    Get most popular course categories
    """
    recent_month = timezone.now().date().replace(day=1)
    
    categories = CategoryAnalytics.objects.filter(
        month=recent_month
    ).select_related('category').order_by('-total_enrollments')[:limit]
    
    return [
        {
            'category_id': str(item.category.id),
            'category_name': item.category.name,
            'total_courses': item.total_courses,
            'total_enrollments': item.total_enrollments,
            'avg_rating': float(item.avg_rating),
            'revenue': float(item.revenue),
            'growth_rate': float(item.growth_rate)
        }
        for item in categories
    ]


# ==================== COHORT ANALYSIS ====================

def get_cohort_retention(months=12):
    """
    Get cohort retention analysis
    """
    cohorts = CohortAnalytics.objects.filter(
        months_since_signup__lte=months
    ).order_by('cohort_month', 'months_since_signup')
    
    # Group by cohort
    cohort_data = {}
    for item in cohorts:
        cohort_key = item.cohort_month.strftime('%Y-%m')
        if cohort_key not in cohort_data:
            cohort_data[cohort_key] = {
                'cohort': item.cohort_month.strftime('%B %Y'),
                'size': item.cohort_size,
                'retention': []
            }
        
        cohort_data[cohort_key]['retention'].append({
            'month': item.months_since_signup,
            'retained': item.retained_users,
            'rate': float(item.retention_rate)
        })
    
    return list(cohort_data.values())
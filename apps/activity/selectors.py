"""
Activity Query Selectors
Optimized database queries for retrieving activity data
"""
from django.db.models import Count, Sum, Avg, Q, F, Max, Min
from django.utils import timezone
from datetime import timedelta, datetime

from .models import (
    UserActivity, UserSession, VideoWatchEvent,
    PageView, SearchQuery, DownloadEvent, EngagementMetric
)


# ==================== USER ACTIVITY QUERIES ====================

def get_user_recent_activities(user, limit=50, activity_types=None):
    """Get recent activities for a user"""
    queryset = UserActivity.objects.filter(user=user).select_related(
        'course', 'lesson', 'enrollment'
    )
    
    if activity_types:
        queryset = queryset.filter(activity_type__in=activity_types)
    
    return queryset[:limit]


def get_user_activity_timeline(user, days=30):
    """
    Get activity timeline with counts per day
    
    Returns:
        List of dicts: [{'date': '2025-01-01', 'count': 25}, ...]
    """
    start_date = timezone.now() - timedelta(days=days)
    
    activities = UserActivity.objects.filter(
        user=user,
        timestamp__gte=start_date
    ).extra(
        select={'day': 'DATE(timestamp)'}
    ).values('day').annotate(
        count=Count('id')
    ).order_by('day')
    
    return [
        {'date': str(item['day']), 'count': item['count']}
        for item in activities
    ]


def get_activity_by_type(user, days=30):
    """
    Get activity counts grouped by type
    
    Returns:
        Dict: {'lesson_start': 15, 'video_play': 30, ...}
    """
    start_date = timezone.now() - timedelta(days=days)
    
    activities = UserActivity.objects.filter(
        user=user,
        timestamp__gte=start_date
    ).values('activity_type').annotate(
        count=Count('id')
    )
    
    return {
        item['activity_type']: item['count']
        for item in activities
    }


def get_course_activity_stats(course, days=30):
    """Get activity statistics for a course"""
    start_date = timezone.now() - timedelta(days=days)
    
    activities = UserActivity.objects.filter(
        course=course,
        timestamp__gte=start_date
    )
    
    return {
        'total_activities': activities.count(),
        'unique_users': activities.values('user').distinct().count(),
        'lessons_started': activities.filter(activity_type='lesson_start').count(),
        'lessons_completed': activities.filter(activity_type='lesson_complete').count(),
        'quizzes_taken': activities.filter(activity_type='quiz_submit').count(),
        'by_type': activities.values('activity_type').annotate(
            count=Count('id')
        )
    }


# ==================== SESSION QUERIES ====================

def get_user_sessions(user, days=30, active_only=False):
    """Get user sessions"""
    start_date = timezone.now() - timedelta(days=days)
    
    queryset = UserSession.objects.filter(
        user=user,
        started_at__gte=start_date
    )
    
    if active_only:
        queryset = queryset.filter(ended_at__isnull=True)
    
    return queryset.order_by('-started_at')


def get_session_statistics(user, days=30):
    """
    Get session statistics for a user
    
    Returns:
        Dict with avg_duration, total_sessions, avg_pages, etc.
    """
    start_date = timezone.now() - timedelta(days=days)
    
    sessions = UserSession.objects.filter(
        user=user,
        started_at__gte=start_date
    )
    
    stats = sessions.aggregate(
        total_sessions=Count('id'),
        avg_duration=Avg('duration_seconds'),
        total_duration=Sum('duration_seconds'),
        avg_pages=Avg('pages_viewed'),
        avg_actions=Avg('actions_count')
    )
    
    return {
        'total_sessions': stats['total_sessions'] or 0,
        'avg_duration_minutes': round((stats['avg_duration'] or 0) / 60, 2),
        'total_duration_hours': round((stats['total_duration'] or 0) / 3600, 2),
        'avg_pages_per_session': round(stats['avg_pages'] or 0, 2),
        'avg_actions_per_session': round(stats['avg_actions'] or 0, 2)
    }


def get_active_sessions_count():
    """Get count of currently active sessions (last activity < 30 min)"""
    cutoff = timezone.now() - timedelta(minutes=30)
    
    return UserSession.objects.filter(
        ended_at__isnull=True,
        last_activity_at__gte=cutoff
    ).count()


def get_peak_usage_hours(days=30):
    """
    Get peak usage hours across all users
    
    Returns:
        List of dicts: [{'hour': 14, 'sessions': 50}, ...]
    """
    start_date = timezone.now() - timedelta(days=days)
    
    sessions = UserSession.objects.filter(
        started_at__gte=start_date
    ).extra(
        select={'hour': 'EXTRACT(HOUR FROM started_at)'}
    ).values('hour').annotate(
        count=Count('id')
    ).order_by('hour')
    
    return [
        {'hour': int(item['hour']), 'sessions': item['count']}
        for item in sessions
    ]


# ==================== VIDEO ANALYTICS ====================

def get_video_watch_stats(lesson, days=30):
    """Get video watching statistics for a lesson"""
    start_date = timezone.now() - timedelta(days=days)
    
    events = VideoWatchEvent.objects.filter(
        lesson=lesson,
        timestamp__gte=start_date
    )
    
    total_plays = events.filter(event_type='play').count()
    total_completions = events.filter(event_type='complete').count()
    
    # Average watch position
    avg_position = events.filter(
        event_type='pause'
    ).aggregate(
        avg=Avg('video_position_seconds')
    )['avg'] or 0
    
    # Unique viewers
    unique_viewers = events.values('user').distinct().count()
    
    # Completion rate
    completion_rate = (total_completions / total_plays * 100) if total_plays > 0 else 0
    
    return {
        'total_plays': total_plays,
        'total_completions': total_completions,
        'unique_viewers': unique_viewers,
        'completion_rate': round(completion_rate, 2),
        'avg_watch_position_seconds': round(avg_position, 2),
        'avg_watch_position_minutes': round(avg_position / 60, 2)
    }


def get_video_drop_off_points(lesson, segments=10):
    """
    Analyze where users drop off in a video
    
    Args:
        lesson: Lesson with video
        segments: Number of segments to divide video into
    
    Returns:
        List of dicts with segment and drop-off count
    """
    events = VideoWatchEvent.objects.filter(
        lesson=lesson,
        event_type__in=['pause', 'seek']
    )
    
    if not events.exists():
        return []
    
    # Get video duration from first event
    video_duration = events.first().video_duration_seconds
    segment_length = video_duration / segments
    
    drop_offs = {}
    for i in range(segments):
        drop_offs[i] = 0
    
    for event in events:
        segment = int(event.video_position_seconds / segment_length)
        if segment < segments:
            drop_offs[segment] += 1
    
    return [
        {
            'segment': i,
            'start_time': int(i * segment_length),
            'end_time': int((i + 1) * segment_length),
            'drop_offs': drop_offs[i]
        }
        for i in range(segments)
    ]


def get_user_video_progress(user, lesson):
    """Get user's progress on a specific video"""
    events = VideoWatchEvent.objects.filter(
        user=user,
        lesson=lesson
    ).order_by('-timestamp')
    
    if not events.exists():
        return {
            'watched': False,
            'last_position': 0,
            'completion_percentage': 0
        }
    
    last_event = events.first()
    
    # Get all watch sessions for this video
    watch_sessions = events.values('watch_session_id').distinct()
    
    total_watch_time = 0
    max_position = 0
    
    for ws in watch_sessions:
        from .services import calculate_video_watch_time
        stats = calculate_video_watch_time(user, lesson, ws['watch_session_id'])
        total_watch_time += stats['watch_time_seconds']
        
    max_position = events.aggregate(Max('video_position_seconds'))['video_position_seconds__max']
    
    video_duration = last_event.video_duration_seconds
    completion = (max_position / video_duration * 100) if video_duration > 0 else 0
    
    return {
        'watched': True,
        'last_position': max_position,
        'completion_percentage': round(completion, 2),
        'total_watch_time_seconds': total_watch_time,
        'video_duration_seconds': video_duration
    }


# ==================== PAGE VIEW ANALYTICS ====================

def get_popular_pages(days=30, limit=20):
    """Get most viewed pages"""
    start_date = timezone.now() - timedelta(days=days)
    
    pages = PageView.objects.filter(
        timestamp__gte=start_date
    ).values('url_path', 'page_title').annotate(
        views=Count('id'),
        unique_visitors=Count('user', distinct=True),
        avg_time=Avg('time_on_page_seconds')
    ).order_by('-views')[:limit]
    
    return [
        {
            'url': item['url_path'],
            'title': item['page_title'],
            'views': item['views'],
            'unique_visitors': item['unique_visitors'],
            'avg_time_seconds': round(item['avg_time'] or 0, 2)
        }
        for item in pages
    ]


def get_user_navigation_path(user, session_id):
    """Get navigation path for a user session"""
    pages = PageView.objects.filter(
        user=user,
        session_id=session_id
    ).order_by('timestamp')
    
    return [
        {
            'url': page.url_path,
            'title': page.page_title,
            'timestamp': page.timestamp,
            'time_on_page': page.time_on_page_seconds
        }
        for page in pages
    ]


def get_page_funnel(url_sequence, days=30):
    """
    Analyze conversion through a sequence of pages
    
    Args:
        url_sequence: List of URLs in order ['page1', 'page2', 'page3']
        days: Days to look back
    
    Returns:
        Dict with funnel statistics
    """
    start_date = timezone.now() - timedelta(days=days)
    
    # Get sessions that visited first page
    sessions_at_step = []
    
    for i, url in enumerate(url_sequence):
        if i == 0:
            # First step: all sessions that visited this page
            sessions = PageView.objects.filter(
                url_path=url,
                timestamp__gte=start_date
            ).values_list('session_id', flat=True).distinct()
            sessions_at_step.append(set(sessions))
        else:
            # Subsequent steps: sessions from previous step that also visited this page
            prev_sessions = sessions_at_step[i-1]
            sessions = PageView.objects.filter(
                url_path=url,
                session_id__in=prev_sessions,
                timestamp__gte=start_date
            ).values_list('session_id', flat=True).distinct()
            sessions_at_step.append(set(sessions))
    
    # Calculate conversion rates
    total_entered = len(sessions_at_step[0]) if sessions_at_step else 0
    
    funnel = []
    for i, url in enumerate(url_sequence):
        count = len(sessions_at_step[i])
        conversion = (count / total_entered * 100) if total_entered > 0 else 0
        drop_off = 0
        
        if i > 0:
            prev_count = len(sessions_at_step[i-1])
            drop_off = (1 - count / prev_count) * 100 if prev_count > 0 else 0
        
        funnel.append({
            'step': i + 1,
            'url': url,
            'sessions': count,
            'conversion_from_start': round(conversion, 2),
            'drop_off_from_previous': round(drop_off, 2)
        })
    
    return {
        'total_entered': total_entered,
        'total_completed': len(sessions_at_step[-1]) if sessions_at_step else 0,
        'overall_conversion': round((len(sessions_at_step[-1]) / total_entered * 100) if total_entered > 0 else 0, 2),
        'funnel': funnel
    }


# ==================== SEARCH ANALYTICS ====================

def get_popular_searches(days=30, limit=20):
    """Get most popular search queries"""
    start_date = timezone.now() - timedelta(days=days)
    
    searches = SearchQuery.objects.filter(
        timestamp__gte=start_date
    ).values('query_text').annotate(
        count=Count('id'),
        avg_results=Avg('results_count'),
        click_through_rate=Count('clicked_course') * 100.0 / Count('id')
    ).order_by('-count')[:limit]
    
    return [
        {
            'query': item['query_text'],
            'searches': item['count'],
            'avg_results': round(item['avg_results'] or 0, 2),
            'ctr': round(item['click_through_rate'] or 0, 2)
        }
        for item in searches
    ]


def get_zero_result_searches(days=30, limit=20):
    """Get searches with no results (for content gap analysis)"""
    start_date = timezone.now() - timedelta(days=days)
    
    searches = SearchQuery.objects.filter(
        timestamp__gte=start_date,
        results_count=0
    ).values('query_text').annotate(
        count=Count('id')
    ).order_by('-count')[:limit]
    
    return [
        {'query': item['query_text'], 'count': item['count']}
        for item in searches
    ]


# ==================== ENGAGEMENT METRICS ====================

def get_user_engagement_trend(user, days=30):
    """Get engagement trend for a user"""
    start_date = (timezone.now() - timedelta(days=days)).date()
    
    metrics = EngagementMetric.objects.filter(
        user=user,
        date__gte=start_date
    ).order_by('date')
    
    return [
        {
            'date': str(metric.date),
            'engagement_score': metric.engagement_score,
            'time_minutes': round(metric.total_time_seconds / 60, 2),
            'lessons_completed': metric.lessons_completed,
            'daily_streak': metric.daily_streak
        }
        for metric in metrics
    ]


def get_user_engagement_summary(user, days=30):
    """Get engagement summary for a user"""
    start_date = (timezone.now() - timedelta(days=days)).date()
    
    metrics = EngagementMetric.objects.filter(
        user=user,
        date__gte=start_date
    )
    
    if not metrics.exists():
        return {
            'avg_engagement_score': 0,
            'total_time_hours': 0,
            'total_lessons_completed': 0,
            'total_quizzes_taken': 0,
            'current_streak': 0,
            'days_active': 0
        }
    
    aggregates = metrics.aggregate(
        avg_score=Avg('engagement_score'),
        total_time=Sum('total_time_seconds'),
        total_lessons=Sum('lessons_completed'),
        total_quizzes=Sum('quizzes_taken'),
        max_streak=Max('daily_streak')
    )
    
    days_active = metrics.filter(engagement_score__gt=0).count()
    
    return {
        'avg_engagement_score': round(aggregates['avg_score'] or 0, 2),
        'total_time_hours': round((aggregates['total_time'] or 0) / 3600, 2),
        'total_lessons_completed': aggregates['total_lessons'] or 0,
        'total_quizzes_taken': aggregates['total_quizzes'] or 0,
        'current_streak': aggregates['max_streak'] or 0,
        'days_active': days_active,
        'days_active_percentage': round((days_active / days * 100), 2)
    }


def get_platform_engagement_overview(days=7):
    """Get platform-wide engagement overview"""
    start_date = (timezone.now() - timedelta(days=days)).date()
    
    metrics = EngagementMetric.objects.filter(date__gte=start_date)
    
    aggregates = metrics.aggregate(
        total_users=Count('user', distinct=True),
        avg_engagement=Avg('engagement_score'),
        total_time=Sum('total_time_seconds'),
        total_lessons=Sum('lessons_completed'),
        total_quizzes=Sum('quizzes_taken')
    )
    
    return {
        'active_users': aggregates['total_users'] or 0,
        'avg_engagement_score': round(aggregates['avg_engagement'] or 0, 2),
        'total_learning_hours': round((aggregates['total_time'] or 0) / 3600, 2),
        'total_lessons_completed': aggregates['total_lessons'] or 0,
        'total_quizzes_taken': aggregates['total_quizzes'] or 0
    }
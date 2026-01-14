
"""
Activity Tracking Services
Business logic for logging and processing user activities
"""
from django.db import transaction
from django.utils import timezone
from datetime import timedelta, datetime
import uuid

from .models import (
    UserActivity, UserSession, VideoWatchEvent,
    PageView, SearchQuery, DownloadEvent, EngagementMetric
)


# ==================== ACTIVITY TRACKING ====================

def track_activity(
    user,
    activity_type,
    session_id,
    course=None,
    lesson=None,
    enrollment=None,
    metadata=None,
    duration_seconds=0,
    request=None
):
    """
    Log a user activity
    
    Args:
        user: User instance
        activity_type: Type of activity (from UserActivity.ACTIVITY_TYPES)
        session_id: Browser session ID
        course: Related course (optional)
        lesson: Related lesson (optional)
        enrollment: Related enrollment (optional)
        metadata: Additional data (dict)
        duration_seconds: Time spent on activity
        request: Django request object for device/IP info
    """
    device_type = 'desktop'
    ip_address = None
    user_agent = ''
    
    if request:
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        device_type = _detect_device_type(user_agent)
        ip_address = _get_client_ip(request)
    
    activity = UserActivity.objects.create(
        user=user,
        activity_type=activity_type,
        session_id=session_id,
        course=course,
        lesson=lesson,
        enrollment=enrollment,
        metadata=metadata or {},
        duration_seconds=duration_seconds,
        ip_address=ip_address,
        user_agent=user_agent[:500],
        device_type=device_type
    )
    
    # Update session
    update_session_activity(user, session_id, request)
    
    return activity


def track_bulk_activities(activities_data):
    """
    Bulk create activities for performance
    Used by async tasks to batch-insert activities
    
    Args:
        activities_data: List of dicts with activity data
    """
    activities = [
        UserActivity(
            user=data['user'],
            activity_type=data['activity_type'],
            session_id=data['session_id'],
            course=data.get('course'),
            lesson=data.get('lesson'),
            enrollment=data.get('enrollment'),
            metadata=data.get('metadata', {}),
            duration_seconds=data.get('duration_seconds', 0),
            ip_address=data.get('ip_address'),
            user_agent=data.get('user_agent', '')[:500],
            device_type=data.get('device_type', 'desktop'),
            timestamp=data.get('timestamp', timezone.now())
        )
        for data in activities_data
    ]
    
    UserActivity.objects.bulk_create(activities, batch_size=500)
    return len(activities)


# ==================== SESSION MANAGEMENT ====================

def start_session(user, session_id, request=None):
    """Create or retrieve user session"""
    
    # Check if session already exists
    session = UserSession.objects.filter(session_id=session_id).first()
    
    if session:
        # Reactivate existing session
        session.last_activity_at = timezone.now()
        session.save(update_fields=['last_activity_at'])
        return session
    
    # Create new session
    entry_page = request.path if request else '/'
    referrer = request.META.get('HTTP_REFERER', '') if request else ''
    user_agent = request.META.get('HTTP_USER_AGENT', '') if request else ''
    ip_address = _get_client_ip(request) if request else None
    device_type = _detect_device_type(user_agent)
    
    session = UserSession.objects.create(
        user=user,
        session_id=session_id,
        entry_page=entry_page,
        referrer=referrer,
        user_agent=user_agent[:500],
        ip_address=ip_address,
        device_type=device_type
    )
    
    return session


def update_session_activity(user, session_id, request=None):
    """Update session with latest activity"""
    session = UserSession.objects.filter(session_id=session_id).first()
    
    if not session:
        session = start_session(user, session_id, request)
    
    session.last_activity_at = timezone.now()
    session.actions_count += 1
    
    if request:
        session.exit_page = request.path
    
    # Calculate duration
    duration = (session.last_activity_at - session.started_at).total_seconds()
    session.duration_seconds = int(duration)
    
    session.save()
    return session


def end_session(session_id):
    """Mark session as ended"""
    session = UserSession.objects.filter(session_id=session_id).first()
    
    if session and not session.ended_at:
        session.ended_at = timezone.now()
        duration = (session.ended_at - session.started_at).total_seconds()
        session.duration_seconds = int(duration)
        session.save()
    
    return session


def cleanup_inactive_sessions(hours=24):
    """
    Mark sessions as ended if no activity in X hours
    Should be run periodically via Celery task
    """
    cutoff = timezone.now() - timedelta(hours=hours)
    
    inactive_sessions = UserSession.objects.filter(
        ended_at__isnull=True,
        last_activity_at__lt=cutoff
    )
    
    count = 0
    for session in inactive_sessions:
        session.ended_at = session.last_activity_at
        duration = (session.ended_at - session.started_at).total_seconds()
        session.duration_seconds = int(duration)
        session.save()
        count += 1
    
    return count


# ==================== VIDEO TRACKING ====================

def track_video_event(
    user,
    lesson,
    event_type,
    video_position_seconds,
    video_duration_seconds,
    session_id,
    watch_session_id,
    enrollment=None,
    playback_speed=1.0
):
    """
    Track video watching event
    
    Args:
        user: User instance
        lesson: Lesson with video
        event_type: 'play', 'pause', 'seek', 'complete', 'speed_change'
        video_position_seconds: Current position in video
        video_duration_seconds: Total video length
        session_id: Browser session ID
        watch_session_id: Unique ID for this video watch session
        enrollment: Related enrollment (optional)
        playback_speed: Playback speed (0.5, 1.0, 1.5, 2.0)
    """
    event = VideoWatchEvent.objects.create(
        user=user,
        lesson=lesson,
        enrollment=enrollment,
        event_type=event_type,
        video_position_seconds=video_position_seconds,
        video_duration_seconds=video_duration_seconds,
        playback_speed=playback_speed,
        session_id=session_id,
        watch_session_id=watch_session_id
    )
    
    return event


def calculate_video_watch_time(user, lesson, watch_session_id):
    """
    Calculate actual watch time for a video session
    Accounts for seeks and replays
    
    Returns:
        dict with watch_time_seconds and completion_percentage
    """
    events = VideoWatchEvent.objects.filter(
        user=user,
        lesson=lesson,
        watch_session_id=watch_session_id
    ).order_by('timestamp')
    
    if not events.exists():
        return {'watch_time_seconds': 0, 'completion_percentage': 0}
    
    # Track which segments were watched
    watched_segments = set()
    last_play_position = None
    
    for event in events:
        if event.event_type == 'play':
            last_play_position = event.video_position_seconds
        
        elif event.event_type in ['pause', 'seek', 'complete']:
            if last_play_position is not None:
                # Add watched segment
                start = last_play_position
                end = event.video_position_seconds
                
                # Add each second to watched set
                for second in range(int(start), int(end) + 1):
                    watched_segments.add(second)
                
                last_play_position = None
    
    watch_time = len(watched_segments)
    video_duration = events.first().video_duration_seconds
    completion = (watch_time / video_duration * 100) if video_duration > 0 else 0
    
    return {
        'watch_time_seconds': watch_time,
        'completion_percentage': round(completion, 2)
    }


# ==================== PAGE VIEW TRACKING ====================

def track_page_view(
    url_path,
    session_id,
    user=None,
    page_title='',
    referrer='',
    course=None,
    lesson=None,
    request=None
):
    """Track page view"""
    device_type = 'desktop'
    
    if request:
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        device_type = _detect_device_type(user_agent)
    
    page_view = PageView.objects.create(
        user=user,
        url_path=url_path,
        page_title=page_title,
        referrer=referrer,
        course=course,
        lesson=lesson,
        session_id=session_id,
        device_type=device_type
    )
    
    # Update session page count
    if user:
        session = UserSession.objects.filter(session_id=session_id).first()
        if session:
            session.pages_viewed += 1
            session.save(update_fields=['pages_viewed'])
    
    return page_view


def update_page_view_duration(page_view_id, duration_seconds):
    """Update time spent on page"""
    PageView.objects.filter(id=page_view_id).update(
        time_on_page_seconds=duration_seconds
    )


# ==================== SEARCH TRACKING ====================

def track_search(
    query_text,
    results_count,
    session_id,
    user=None,
    search_filters=None
):
    """Track search query"""
    search = SearchQuery.objects.create(
        user=user,
        query_text=query_text,
        results_count=results_count,
        session_id=session_id,
        search_filters=search_filters or {}
    )
    
    return search


def track_search_click(search_id, clicked_position, clicked_course):
    """Track which search result was clicked"""
    SearchQuery.objects.filter(id=search_id).update(
        clicked_result_position=clicked_position,
        clicked_course=clicked_course
    )


# ==================== DOWNLOAD TRACKING ====================

def track_download(
    user,
    file_name,
    file_type,
    file_size_mb,
    session_id,
    course=None,
    lesson=None
):
    """Track file download"""
    download = DownloadEvent.objects.create(
        user=user,
        file_name=file_name,
        file_type=file_type,
        file_size_mb=file_size_mb,
        session_id=session_id,
        course=course,
        lesson=lesson
    )
    
    return download


# ==================== ENGAGEMENT METRICS ====================

@transaction.atomic
def calculate_daily_engagement(user, date):
    """
    Calculate engagement metrics for a user for a specific date
    Should be run daily via Celery task
    
    Args:
        user: User instance
        date: Date to calculate metrics for
    """
    start_of_day = datetime.combine(date, datetime.min.time())
    end_of_day = datetime.combine(date, datetime.max.time())
    
    # Get all activities for the day
    activities = UserActivity.objects.filter(
        user=user,
        timestamp__range=(start_of_day, end_of_day)
    )
    
    # Get sessions for the day
    sessions = UserSession.objects.filter(
        user=user,
        started_at__date=date
    )
    
    # Calculate metrics
    total_time = sum(s.duration_seconds for s in sessions)
    active_time = sum(s.active_time_seconds for s in sessions)
    
    # Video watch time
    video_events = VideoWatchEvent.objects.filter(
        user=user,
        timestamp__range=(start_of_day, end_of_day)
    )
    video_time = sum(
        calculate_video_watch_time(user, lesson, ws_id)['watch_time_seconds']
        for lesson, ws_id in video_events.values_list('lesson', 'watch_session_id').distinct()
    )
    
    # Activity counts
    lessons_viewed = activities.filter(activity_type='lesson_start').count()
    lessons_completed = activities.filter(activity_type='lesson_complete').count()
    quizzes_taken = activities.filter(activity_type='quiz_submit').count()
    assignments_submitted = activities.filter(activity_type='assignment_submit').count()
    
    # Calculate engagement score (0-100)
    engagement_score = _calculate_engagement_score(
        total_time=total_time,
        lessons_completed=lessons_completed,
        quizzes_taken=quizzes_taken,
        assignments_submitted=assignments_submitted
    )
    
    # Calculate daily streak
    daily_streak = _calculate_daily_streak(user, date)
    
    # Create or update metric
    metric, created = EngagementMetric.objects.update_or_create(
        user=user,
        date=date,
        defaults={
            'total_time_seconds': total_time,
            'active_time_seconds': active_time,
            'video_watch_time_seconds': video_time,
            'sessions_count': sessions.count(),
            'lessons_viewed': lessons_viewed,
            'lessons_completed': lessons_completed,
            'quizzes_taken': quizzes_taken,
            'assignments_submitted': assignments_submitted,
            'engagement_score': engagement_score,
            'daily_streak': daily_streak
        }
    )
    
    return metric


def _calculate_engagement_score(total_time, lessons_completed, quizzes_taken, assignments_submitted):
    """
    Calculate engagement score (0-100) based on activity
    
    Formula:
    - Time: 40 points (15+ minutes = max)
    - Lessons: 30 points (3+ lessons = max)
    - Quizzes: 15 points (2+ quizzes = max)
    - Assignments: 15 points (1+ assignment = max)
    """
    score = 0
    
    # Time component (0-40 points)
    minutes = total_time / 60
    score += min(40, (minutes / 15) * 40)
    
    # Lessons component (0-30 points)
    score += min(30, (lessons_completed / 3) * 30)
    
    # Quizzes component (0-15 points)
    score += min(15, (quizzes_taken / 2) * 15)
    
    # Assignments component (0-15 points)
    score += min(15, assignments_submitted * 15)
    
    return int(round(score))


def _calculate_daily_streak(user, current_date):
    """Calculate consecutive days of activity"""
    streak = 1  # Current day
    check_date = current_date - timedelta(days=1)
    
    while True:
        has_activity = EngagementMetric.objects.filter(
            user=user,
            date=check_date,
            engagement_score__gt=0
        ).exists()
        
        if not has_activity:
            break
        
        streak += 1
        check_date -= timedelta(days=1)
        
        # Prevent infinite loops
        if streak > 365:
            break
    
    return streak


# ==================== HELPER FUNCTIONS ====================

def _detect_device_type(user_agent):
    """Detect device type from user agent"""
    user_agent_lower = user_agent.lower()
    
    if any(device in user_agent_lower for device in ['mobile', 'android', 'iphone']):
        return 'mobile'
    elif 'tablet' in user_agent_lower or 'ipad' in user_agent_lower:
        return 'tablet'
    return 'desktop'


def _get_client_ip(request):
    """Get client IP from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
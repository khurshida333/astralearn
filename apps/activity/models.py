"""
User Activity Tracking Models
Tracks all user interactions with the platform for analytics and insights
"""
from django.db import models
from django.contrib.postgres.fields import ArrayField
from django.utils import timezone
from apps.accounts.models import User
from apps.courses.models import Course, Lesson, Module, Quiz, Assignment
from apps.enrollments.models import Enrollment
import uuid


# ==================== USER ACTIVITY MODEL ====================

class UserActivity(models.Model):
    """
    Generic activity tracking for all user actions
    Time-series optimized for analytics
    """
    ACTIVITY_TYPES = [
        # Authentication
        ('login', 'User Login'),
        ('logout', 'User Logout'),
        
        # Course Browsing
        ('course_view', 'Course Page View'),
        ('course_search', 'Course Search'),
        ('category_browse', 'Category Browse'),
        
        # Learning Activities
        ('lesson_start', 'Lesson Started'),
        ('lesson_complete', 'Lesson Completed'),
        ('video_play', 'Video Played'),
        ('video_pause', 'Video Paused'),
        ('video_complete', 'Video Completed'),
        
        # Assessments
        ('quiz_start', 'Quiz Started'),
        ('quiz_submit', 'Quiz Submitted'),
        ('assignment_view', 'Assignment Viewed'),
        ('assignment_submit', 'Assignment Submitted'),
        
        # Engagement
        ('note_create', 'Note Created'),
        ('note_update', 'Note Updated'),
        ('review_create', 'Review Created'),
        ('comment_create', 'Comment Created'),
        
        # Navigation
        ('page_view', 'Page View'),
        ('link_click', 'Link Clicked'),
        ('download', 'File Downloaded'),
        
        # Enrollment
        ('enrollment_create', 'Course Enrolled'),
        ('enrollment_drop', 'Course Dropped'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='activities',
        db_index=True
    )
    
    # Activity Details
    activity_type = models.CharField(max_length=50, choices=ACTIVITY_TYPES, db_index=True)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    
    # Related Objects (nullable for flexibility)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='activities'
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='activities'
    )
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='activities'
    )
    
    # Activity Metadata (flexible JSON for different activity types)
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="""
        Flexible metadata for different activities:
        - video_play: {"video_position": 120, "video_duration": 600}
        - search: {"query": "python", "results_count": 15}
        - page_view: {"url": "/courses/python-101", "referrer": "/dashboard"}
        """
    )
    
    # Session Tracking
    session_id = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Browser session ID for grouping activities"
    )
    
    # Device & Location Info
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    device_type = models.CharField(
        max_length=20,
        choices=[
            ('desktop', 'Desktop'),
            ('mobile', 'Mobile'),
            ('tablet', 'Tablet'),
        ],
        default='desktop'
    )
    
    # Performance Tracking
    duration_seconds = models.IntegerField(
        default=0,
        help_text="Time spent on activity (e.g., video watch time, page time)"
    )
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['activity_type', '-timestamp']),
            models.Index(fields=['course', '-timestamp']),
            models.Index(fields=['session_id', '-timestamp']),
            models.Index(fields=['-timestamp']),  # For time-series queries
        ]
        verbose_name_plural = "User Activities"
    
    def __str__(self):
        return f"{self.user.email} - {self.activity_type} - {self.timestamp}"


# ==================== USER SESSION MODEL ====================

class UserSession(models.Model):
    """
    Track user sessions for engagement analysis
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sessions',
        db_index=True
    )
    
    session_id = models.CharField(max_length=100, unique=True, db_index=True)
    
    # Session Timing
    started_at = models.DateTimeField(default=timezone.now)
    last_activity_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    
    # Session Duration
    duration_seconds = models.IntegerField(
        default=0,
        help_text="Total session duration"
    )
    active_time_seconds = models.IntegerField(
        default=0,
        help_text="Actual active time (excluding idle)"
    )
    
    # Session Stats
    pages_viewed = models.IntegerField(default=0)
    actions_count = models.IntegerField(default=0)
    lessons_viewed = models.IntegerField(default=0)
    
    # Device Info
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    device_type = models.CharField(max_length=20, default='desktop')
    
    # Location (can be enriched with IP geolocation)
    country = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    
    # Entry/Exit
    entry_page = models.CharField(
        max_length=500,
        blank=True,
        help_text="First page visited in session"
    )
    exit_page = models.CharField(
        max_length=500,
        blank=True,
        help_text="Last page visited before session end"
    )
    referrer = models.CharField(
        max_length=500,
        blank=True,
        help_text="Where user came from"
    )
    
    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['user', '-started_at']),
            models.Index(fields=['session_id']),
            models.Index(fields=['-started_at']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - Session {self.started_at}"
    
    @property
    def is_active(self):
        """Check if session is still active (last activity < 30 min ago)"""
        if self.ended_at:
            return False
        return (timezone.now() - self.last_activity_at).total_seconds() < 1800


# ==================== VIDEO WATCH EVENT MODEL ====================

class VideoWatchEvent(models.Model):
    """
    Detailed video watching analytics
    Tracks play, pause, seek, and completion events
    """
    EVENT_TYPES = [
        ('play', 'Video Played'),
        ('pause', 'Video Paused'),
        ('seek', 'User Seeked'),
        ('complete', 'Video Completed'),
        ('speed_change', 'Playback Speed Changed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='video_events')
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='video_events')
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    
    # Event Details
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    
    # Video Position
    video_position_seconds = models.IntegerField(
        help_text="Current position in video when event occurred"
    )
    video_duration_seconds = models.IntegerField(
        help_text="Total video duration"
    )
    
    # Playback Info
    playback_speed = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=1.00,
        help_text="Playback speed (0.5x, 1.0x, 1.5x, 2.0x)"
    )
    
    # Session Context
    session_id = models.CharField(max_length=100, db_index=True)
    watch_session_id = models.CharField(
        max_length=100,
        help_text="Unique ID for this video watch session"
    )
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['lesson', '-timestamp']),
            models.Index(fields=['user', 'lesson', '-timestamp']),
            models.Index(fields=['watch_session_id', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.event_type} at {self.video_position_seconds}s"


# ==================== PAGE VIEW MODEL ====================

class PageView(models.Model):
    """
    Track page views for navigation analysis
    Optimized for high-volume inserts
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='page_views',
        help_text="Null for anonymous users"
    )
    
    # Page Info
    url_path = models.CharField(max_length=500, db_index=True)
    page_title = models.CharField(max_length=200, blank=True)
    referrer = models.CharField(max_length=500, blank=True)
    
    # Timing
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    time_on_page_seconds = models.IntegerField(
        default=0,
        help_text="Time spent on page before next navigation"
    )
    
    # Related Course (if applicable)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    
    # Session
    session_id = models.CharField(max_length=100, db_index=True)
    
    # Device
    device_type = models.CharField(max_length=20, default='desktop')
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['url_path', '-timestamp']),
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.url_path} - {self.timestamp}"


# ==================== SEARCH QUERY MODEL ====================

class SearchQuery(models.Model):
    """
    Track search queries for content discovery insights
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='search_queries'
    )
    
    # Query Details
    query_text = models.CharField(max_length=500, db_index=True)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    
    # Results
    results_count = models.IntegerField(default=0)
    clicked_result_position = models.IntegerField(
        null=True,
        blank=True,
        help_text="Position of result user clicked (1-based)"
    )
    clicked_course = models.ForeignKey(
        Course,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Course user clicked from results"
    )
    
    # Search Context
    search_filters = models.JSONField(
        default=dict,
        blank=True,
        help_text="Applied filters: category, difficulty, etc."
    )
    
    # Session
    session_id = models.CharField(max_length=100)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['query_text', '-timestamp']),
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
        verbose_name_plural = "Search Queries"
    
    def __str__(self):
        return f'"{self.query_text}" - {self.timestamp}'


# ==================== DOWNLOAD EVENT MODEL ====================

class DownloadEvent(models.Model):
    """
    Track file/resource downloads
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='downloads')
    
    # Download Details
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=50)
    file_size_mb = models.DecimalField(max_digits=8, decimal_places=2)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    
    # Context
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    
    # Session
    session_id = models.CharField(max_length=100)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['course', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.file_name}"


# ==================== ENGAGEMENT METRIC MODEL ====================

class EngagementMetric(models.Model):
    """
    Daily aggregated engagement metrics per user
    Pre-computed for fast analytics queries
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='engagement_metrics')
    date = models.DateField(db_index=True)
    
    # Time Metrics
    total_time_seconds = models.IntegerField(default=0)
    active_time_seconds = models.IntegerField(default=0)
    video_watch_time_seconds = models.IntegerField(default=0)
    
    # Activity Counts
    sessions_count = models.IntegerField(default=0)
    lessons_viewed = models.IntegerField(default=0)
    lessons_completed = models.IntegerField(default=0)
    quizzes_taken = models.IntegerField(default=0)
    assignments_submitted = models.IntegerField(default=0)
    
    # Engagement Score (0-100)
    engagement_score = models.IntegerField(
        default=0,
        help_text="Calculated engagement score based on activity"
    )
    
    # Streaks
    daily_streak = models.IntegerField(
        default=0,
        help_text="Consecutive days of activity"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'date']
        ordering = ['-date']
        indexes = [
            models.Index(fields=['user', '-date']),
            models.Index(fields=['-date']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.date}"
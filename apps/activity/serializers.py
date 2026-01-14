# ==================== serializers.py ====================
"""
Activity API Serializers
"""
from rest_framework import serializers
from .models import (
    UserActivity, UserSession, VideoWatchEvent,
    PageView, SearchQuery, EngagementMetric
)


class UserActivitySerializer(serializers.ModelSerializer):
    """Serializer for user activities"""
    course_title = serializers.CharField(source='course.title', read_only=True)
    lesson_title = serializers.CharField(source='lesson.title', read_only=True)
    
    class Meta:
        model = UserActivity
        fields = [
            'id', 'activity_type', 'timestamp', 'course', 'course_title',
            'lesson', 'lesson_title', 'metadata', 'duration_seconds',
            'device_type'
        ]
        read_only_fields = ['id', 'timestamp']


class UserSessionSerializer(serializers.ModelSerializer):
    """Serializer for user sessions"""
    duration_minutes = serializers.SerializerMethodField()
    is_active = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = UserSession
        fields = [
            'id', 'session_id', 'started_at', 'ended_at', 'last_activity_at',
            'duration_seconds', 'duration_minutes', 'active_time_seconds',
            'pages_viewed', 'actions_count', 'lessons_viewed',
            'device_type', 'entry_page', 'exit_page', 'is_active'
        ]
        read_only_fields = ['id', 'started_at']
    
    def get_duration_minutes(self, obj):
        return round(obj.duration_seconds / 60, 2)


class VideoWatchEventSerializer(serializers.ModelSerializer):
    """Serializer for video watch events"""
    
    class Meta:
        model = VideoWatchEvent
        fields = [
            'id', 'event_type', 'timestamp', 'video_position_seconds',
            'video_duration_seconds', 'playback_speed'
        ]
        read_only_fields = ['id', 'timestamp']


class VideoTrackingSerializer(serializers.Serializer):
    """Serializer for tracking video events"""
    lesson_id = serializers.UUIDField()
    event_type = serializers.ChoiceField(choices=VideoWatchEvent.EVENT_TYPES)
    video_position_seconds = serializers.IntegerField(min_value=0)
    video_duration_seconds = serializers.IntegerField(min_value=1)
    watch_session_id = serializers.CharField()
    playback_speed = serializers.DecimalField(max_digits=3, decimal_places=2, default=1.0)


class PageViewSerializer(serializers.ModelSerializer):
    """Serializer for page views"""
    
    class Meta:
        model = PageView
        fields = [
            'id', 'url_path', 'page_title', 'referrer', 'timestamp',
            'time_on_page_seconds', 'device_type'
        ]
        read_only_fields = ['id', 'timestamp']


class SearchQuerySerializer(serializers.ModelSerializer):
    """Serializer for search queries"""
    
    class Meta:
        model = SearchQuery
        fields = [
            'id', 'query_text', 'timestamp', 'results_count',
            'clicked_result_position', 'clicked_course', 'search_filters'
        ]
        read_only_fields = ['id', 'timestamp']


class EngagementMetricSerializer(serializers.ModelSerializer):
    """Serializer for engagement metrics"""
    time_hours = serializers.SerializerMethodField()
    video_time_hours = serializers.SerializerMethodField()
    
    class Meta:
        model = EngagementMetric
        fields = [
            'id', 'date', 'total_time_seconds', 'time_hours',
            'active_time_seconds', 'video_watch_time_seconds', 'video_time_hours',
            'sessions_count', 'lessons_viewed', 'lessons_completed',
            'quizzes_taken', 'assignments_submitted', 'engagement_score',
            'daily_streak'
        ]
        read_only_fields = ['id']
    
    def get_time_hours(self, obj):
        return round(obj.total_time_seconds / 3600, 2)
    
    def get_video_time_hours(self, obj):
        return round(obj.video_watch_time_seconds / 3600, 2)


class ActivityTrackingSerializer(serializers.Serializer):
    """Generic activity tracking serializer"""
    activity_type = serializers.ChoiceField(choices=UserActivity.ACTIVITY_TYPES)
    course_id = serializers.UUIDField(required=False, allow_null=True)
    lesson_id = serializers.UUIDField(required=False, allow_null=True)
    enrollment_id = serializers.UUIDField(required=False, allow_null=True)
    metadata = serializers.JSONField(default=dict)
    duration_seconds = serializers.IntegerField(default=0, min_value=0)


class PageTrackingSerializer(serializers.Serializer):
    """Page view tracking serializer"""
    url_path = serializers.CharField()
    page_title = serializers.CharField(required=False, allow_blank=True)
    referrer = serializers.CharField(required=False, allow_blank=True)
    course_id = serializers.UUIDField(required=False, allow_null=True)
    lesson_id = serializers.UUIDField(required=False, allow_null=True)


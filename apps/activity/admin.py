# ==================== admin.py ====================
"""
Activity Admin Interface
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import (
    UserActivity, UserSession, VideoWatchEvent,
    PageView, SearchQuery, DownloadEvent, EngagementMetric
)


@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    list_display = [
        'user_email', 'activity_type', 'course_title', 
        'lesson_title', 'timestamp', 'device_type'
    ]
    list_filter = ['activity_type', 'device_type', 'timestamp']
    search_fields = ['user__email', 'course__title', 'lesson__title']
    date_hierarchy = 'timestamp'
    readonly_fields = ['id', 'timestamp', 'session_id']
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    
    def course_title(self, obj):
        return obj.course.title if obj.course else '-'
    course_title.short_description = 'Course'
    
    def lesson_title(self, obj):
        return obj.lesson.title if obj.lesson else '-'
    lesson_title.short_description = 'Lesson'


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = [
        'user_email', 'session_id_short', 'started_at', 
        'duration_display', 'pages_viewed', 'device_type', 'is_active_display'
    ]
    list_filter = ['device_type', 'started_at']
    search_fields = ['user__email', 'session_id']
    date_hierarchy = 'started_at'
    readonly_fields = [
        'id', 'session_id', 'started_at', 'last_activity_at',
        'duration_seconds', 'pages_viewed', 'actions_count'
    ]
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    
    def session_id_short(self, obj):
        return obj.session_id[:20] + '...'
    session_id_short.short_description = 'Session ID'
    
    def duration_display(self, obj):
        minutes = obj.duration_seconds / 60
        return f"{minutes:.1f} min"
    duration_display.short_description = 'Duration'
    
    def is_active_display(self, obj):
        if obj.is_active:
            return format_html('<span style="color: green;">●</span> Active')
        return format_html('<span style="color: gray;">○</span> Ended')
    is_active_display.short_description = 'Status'


@admin.register(VideoWatchEvent)
class VideoWatchEventAdmin(admin.ModelAdmin):
    list_display = [
        'user_email', 'lesson_title', 'event_type',
        'position_display', 'timestamp', 'playback_speed'
    ]
    list_filter = ['event_type', 'timestamp']
    search_fields = ['user__email', 'lesson__title']
    date_hierarchy = 'timestamp'
    readonly_fields = ['id', 'timestamp']
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    
    def lesson_title(self, obj):
        return obj.lesson.title
    lesson_title.short_description = 'Lesson'
    
    def position_display(self, obj):
        minutes = obj.video_position_seconds / 60
        total_minutes = obj.video_duration_seconds / 60
        return f"{minutes:.1f} / {total_minutes:.1f} min"
    position_display.short_description = 'Position'


@admin.register(PageView)
class PageViewAdmin(admin.ModelAdmin):
    list_display = [
        'user_display', 'url_path', 'timestamp', 
        'time_on_page_display', 'device_type'
    ]
    list_filter = ['device_type', 'timestamp']
    search_fields = ['user__email', 'url_path', 'page_title']
    date_hierarchy = 'timestamp'
    readonly_fields = ['id', 'timestamp']
    
    def user_display(self, obj):
        return obj.user.email if obj.user else 'Anonymous'
    user_display.short_description = 'User'
    
    def time_on_page_display(self, obj):
        return f"{obj.time_on_page_seconds}s"
    time_on_page_display.short_description = 'Time on Page'


@admin.register(SearchQuery)
class SearchQueryAdmin(admin.ModelAdmin):
    list_display = [
        'user_display', 'query_text', 'results_count',
        'clicked_display', 'timestamp'
    ]
    list_filter = ['timestamp']
    search_fields = ['query_text', 'user__email']
    date_hierarchy = 'timestamp'
    readonly_fields = ['id', 'timestamp']
    
    def user_display(self, obj):
        return obj.user.email if obj.user else 'Anonymous'
    user_display.short_description = 'User'
    
    def clicked_display(self, obj):
        if obj.clicked_course:
            return f"#{obj.clicked_result_position}: {obj.clicked_course.title}"
        return '-'
    clicked_display.short_description = 'Clicked Result'


@admin.register(DownloadEvent)
class DownloadEventAdmin(admin.ModelAdmin):
    list_display = [
        'user_email', 'file_name', 'file_type',
        'file_size_display', 'course_title', 'timestamp'
    ]
    list_filter = ['file_type', 'timestamp']
    search_fields = ['user__email', 'file_name']
    date_hierarchy = 'timestamp'
    readonly_fields = ['id', 'timestamp']
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    
    def file_size_display(self, obj):
        return f"{obj.file_size_mb} MB"
    file_size_display.short_description = 'Size'
    
    def course_title(self, obj):
        return obj.course.title if obj.course else '-'
    course_title.short_description = 'Course'


@admin.register(EngagementMetric)
class EngagementMetricAdmin(admin.ModelAdmin):
    list_display = [
        'user_email', 'date', 'engagement_score',
        'time_display', 'lessons_completed', 'daily_streak'
    ]
    list_filter = ['date', 'engagement_score']
    search_fields = ['user__email']
    date_hierarchy = 'date'
    readonly_fields = [
        'id', 'date', 'total_time_seconds', 'engagement_score',
        'daily_streak', 'created_at'
    ]
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    
    def time_display(self, obj):
        hours = obj.total_time_seconds / 3600
        return f"{hours:.2f}h"
    time_display.short_description = 'Total Time'
    
    def get_readonly_fields(self, request, obj=None):
        # All fields are readonly for existing objects
        if obj:
            return [f.name for f in self.model._meta.fields]
        return self.readonly_fields

from django.contrib import admin
from .models import (
    StudentInsight, CourseInsight, InstructorInsight,
    PlatformInsight, InsightAlert
)


@admin.register(StudentInsight)
class StudentInsightAdmin(admin.ModelAdmin):
    list_display = ('student', 'title', 'insight_type', 'priority', 'generated_at')
    list_filter = ('insight_type', 'priority', 'category', 'generated_at')
    search_fields = ('student__email', 'title', 'description')
    readonly_fields = ('generated_at',)
    date_hierarchy = 'generated_at'


@admin.register(CourseInsight)
class CourseInsightAdmin(admin.ModelAdmin):
    list_display = ('course', 'title', 'insight_type', 'priority', 'generated_at')
    list_filter = ('insight_type', 'priority', 'category', 'course')
    search_fields = ('course__title', 'title', 'description')
    readonly_fields = ('generated_at',)


@admin.register(InstructorInsight)
class InstructorInsightAdmin(admin.ModelAdmin):
    list_display = ('instructor', 'title', 'insight_type', 'priority', 'generated_at')
    list_filter = ('insight_type', 'priority', 'category')
    search_fields = ('instructor__email', 'title', 'description')
    readonly_fields = ('generated_at',)


@admin.register(PlatformInsight)
class PlatformInsightAdmin(admin.ModelAdmin):
    list_display = ('title', 'insight_type', 'priority', 'audience', 'generated_at')
    list_filter = ('insight_type', 'priority', 'audience', 'category')
    search_fields = ('title', 'description')
    readonly_fields = ('generated_at',)


@admin.register(InsightAlert)
class InsightAlertAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'alert_type', 'priority', 'is_read', 'created_at')
    list_filter = ('alert_type', 'priority', 'is_read', 'created_at')
    search_fields = ('user__email', 'title', 'message')
    readonly_fields = ('created_at',)
    actions = ['mark_as_read']

    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True, read_at=timezone.now())
        self.message_user(request, f"{queryset.count()} alerts marked as read.")
    mark_as_read.short_description = "Mark selected alerts as read"
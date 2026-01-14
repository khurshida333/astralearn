

# ==================== admin.py ====================
"""
Analytics Admin Interface
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import (
    CourseAnalytics, LessonAnalytics, UserLearningAnalytics,
    InstructorAnalytics, PlatformAnalytics, CategoryAnalytics,
    CohortAnalytics
)


@admin.register(CourseAnalytics)
class CourseAnalyticsAdmin(admin.ModelAdmin):
    list_display = [
        'course_title', 'date', 'new_enrollments', 'active_students',
        'avg_completion_display', 'avg_rating_display', 'revenue_display'
    ]
    list_filter = ['date', 'course__category']
    search_fields = ['course__title']
    date_hierarchy = 'date'
    readonly_fields = [
        'id', 'course', 'date', 'total_enrollments', 'new_enrollments',
        'active_students', 'completed_enrollments', 'total_views',
        'avg_completion_rate', 'avg_rating', 'revenue', 'created_at'
    ]
    
    def course_title(self, obj):
        return obj.course.title
    course_title.short_description = 'Course'
    
    def avg_completion_display(self, obj):
        return f"{obj.avg_completion_rate}%"
    avg_completion_display.short_description = 'Avg Completion'
    
    def avg_rating_display(self, obj):
        stars = '★' * int(obj.avg_rating)
        return format_html(f'<span style="color: gold;">{stars}</span> {obj.avg_rating}')
    avg_rating_display.short_description = 'Rating'
    
    def revenue_display(self, obj):
        return f"${obj.revenue}"
    revenue_display.short_description = 'Revenue'


@admin.register(LessonAnalytics)
class LessonAnalyticsAdmin(admin.ModelAdmin):
    list_display = [
        'lesson_title', 'date', 'views', 'completions',
        'completion_rate_display', 'drop_off_display'
    ]
    list_filter = ['date']
    search_fields = ['lesson__title']
    date_hierarchy = 'date'
    readonly_fields = ['id', 'lesson', 'date', 'created_at']
    
    def lesson_title(self, obj):
        return obj.lesson.title
    lesson_title.short_description = 'Lesson'
    
    def completion_rate_display(self, obj):
        rate = (obj.completions / obj.views * 100) if obj.views > 0 else 0
        color = 'green' if rate > 70 else 'orange' if rate > 40 else 'red'
        return format_html(f'<span style="color: {color};">{rate:.1f}%</span>')
    completion_rate_display.short_description = 'Completion'
    
    def drop_off_display(self, obj):
        return f"{obj.drop_off_rate}%"
    drop_off_display.short_description = 'Drop-off'


@admin.register(UserLearningAnalytics)
class UserLearningAnalyticsAdmin(admin.ModelAdmin):
    list_display = [
        'user_email', 'week_start_date', 'engagement_score',
        'lessons_completed', 'at_risk_display'
    ]
    list_filter = ['at_risk', 'week_start_date']
    search_fields = ['user__email', 'user__first_name', 'user__last_name']
    date_hierarchy = 'week_start_date'
    readonly_fields = ['id', 'user', 'week_start_date', 'created_at']
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    
    def at_risk_display(self, obj):
        if obj.at_risk:
            return format_html(
                '<span style="color: red; font-weight: bold;">⚠ At Risk ({})</span>',
                obj.risk_score
            )
        return format_html('<span style="color: green;">✓ OK</span>')
    at_risk_display.short_description = 'Status'


@admin.register(InstructorAnalytics)
class InstructorAnalyticsAdmin(admin.ModelAdmin):
    list_display = [
        'instructor_name', 'month_display', 'total_students',
        'new_students', 'avg_rating_display', 'revenue_display'
    ]
    list_filter = ['month']
    search_fields = ['instructor__email', 'instructor__first_name', 'instructor__last_name']
    date_hierarchy = 'month'
    readonly_fields = ['id', 'instructor', 'month', 'created_at']
    
    def instructor_name(self, obj):
        return obj.instructor.get_full_name()
    instructor_name.short_description = 'Instructor'
    
    def month_display(self, obj):
        return obj.month.strftime('%B %Y')
    month_display.short_description = 'Month'
    
    def avg_rating_display(self, obj):
        return f"{obj.avg_rating}/5.0"
    avg_rating_display.short_description = 'Rating'
    
    def revenue_display(self, obj):
        return f"${obj.revenue}"
    revenue_display.short_description = 'Revenue'


@admin.register(PlatformAnalytics)
class PlatformAnalyticsAdmin(admin.ModelAdmin):
    list_display = [
        'date', 'total_users', 'new_users', 'active_users',
        'new_enrollments', 'revenue_display'
    ]
    list_filter = ['date']
    date_hierarchy = 'date'
    readonly_fields = ['id', 'date', 'created_at']
    
    def revenue_display(self, obj):
        return f"${obj.revenue:,.2f}"
    revenue_display.short_description = 'Revenue'


@admin.register(CategoryAnalytics)
class CategoryAnalyticsAdmin(admin.ModelAdmin):
    list_display = [
        'category_name', 'month', 'total_courses', 'total_enrollments',
        'growth_rate_display'
    ]
    list_filter = ['month']
    search_fields = ['category__name']
    date_hierarchy = 'month'
    
    def category_name(self, obj):
        return obj.category.name
    category_name.short_description = 'Category'
    
    def growth_rate_display(self, obj):
        color = 'green' if obj.growth_rate > 0 else 'red'
        return format_html(
            '<span style="color: {};">{:+.1f}%</span>',
            color, obj.growth_rate
        )
    growth_rate_display.short_description = 'Growth'


@admin.register(CohortAnalytics)
class CohortAnalyticsAdmin(admin.ModelAdmin):
    list_display = [
        'cohort_display', 'months_since_signup', 'cohort_size',
        'retained_users', 'retention_rate_display'
    ]
    list_filter = ['cohort_month']
    date_hierarchy = 'cohort_month'
    
    def cohort_display(self, obj):
        return obj.cohort_month.strftime('%B %Y')
    cohort_display.short_description = 'Cohort'
    
    def retention_rate_display(self, obj):
        color = 'green' if obj.retention_rate > 50 else 'orange' if obj.retention_rate > 25 else 'red'
        return format_html(
            '<span style="color: {};">{:.1f}%</span>',
            color, obj.retention_rate
        )
    retention_rate_display.short_description = 'Retention'
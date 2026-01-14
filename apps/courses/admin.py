from django.contrib import admin
from .models import (
    Category, PricingTier, Course, Module, Lesson, Quiz, Question,
    Assignment, CourseReview, CourseFAQ, LearningObjective, Prerequisite,
    InstructorEarnings, InstructorPayout, InstructorAnalytics, Notification
)
#==================== CATEGORY ADMIN ====================
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'created_at')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


#==================== COURSE ADMIN ====================
class ModuleInline(admin.TabularInline):
    model = Module
    extra = 0


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'instructor', 'category',
        'approval_status', 'is_published', 'created_at'
    )
    list_filter = (
        'approval_status', 'is_published',
        'difficulty', 'category'
    )
    search_fields = ('title', 'instructor__email')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = (
        'total_revenue', 'instructor_earnings', 'platform_earnings',
        'average_rating', 'total_reviews'
    )
    inlines = [ModuleInline]

#==================== MODULE & LESSON ADMIN ====================
class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 0


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'order')
    inlines = [LessonInline]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('title', 'module', 'content_type', 'order', 'is_preview')
    list_filter = ('content_type', 'is_preview')

#=================== QUIZ & QUESTION ADMIN ====================
class QuestionInline(admin.TabularInline):
    model = Question
    extra = 0


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('title', 'lesson', 'passing_score_percentage')
    inlines = [QuestionInline]

#==================== ASSIGNMENT & REVIEW ====================
@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'lesson', 'due_date', 'allow_late_submission')


@admin.register(CourseReview)
class CourseReviewAdmin(admin.ModelAdmin):
    list_display = ('course', 'student', 'rating', 'created_at')
    list_filter = ('rating',)

#==================== FAQ / OBJECTIVE / PREREQUISITE ====================
@admin.register(CourseFAQ)
class CourseFAQAdmin(admin.ModelAdmin):
    list_display = ('course', 'question', 'order')


@admin.register(LearningObjective)
class LearningObjectiveAdmin(admin.ModelAdmin):
    list_display = ('course', 'objective', 'order')


@admin.register(Prerequisite)
class PrerequisiteAdmin(admin.ModelAdmin):
    list_display = ('course', 'prerequisite_course', 'is_required')


#====================NOTIFICATIONS ====================

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'title', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read')
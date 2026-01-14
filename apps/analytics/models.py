"""
Analytics Models
Pre-aggregated analytics data for fast queries and reporting
"""
from django.db import models
from django.contrib.postgres.fields import ArrayField
from django.utils import timezone
from apps.accounts.models import User
from apps.courses.models import Course, Lesson, Module, Category
from decimal import Decimal
import uuid


# ==================== COURSE ANALYTICS ====================

class CourseAnalytics(models.Model):
    """
    Daily aggregated analytics for courses
    Pre-computed metrics for instructor dashboards
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='analytics'
    )
    date = models.DateField(db_index=True)
    
    # Enrollment Metrics
    total_enrollments = models.IntegerField(
        default=0,
        help_text="Cumulative enrollments up to this date"
    )
    new_enrollments = models.IntegerField(
        default=0,
        help_text="New enrollments on this date"
    )
    active_students = models.IntegerField(
        default=0,
        help_text="Students with activity on this date"
    )
    completed_enrollments = models.IntegerField(
        default=0,
        help_text="Students who completed course on this date"
    )
    dropped_enrollments = models.IntegerField(
        default=0,
        help_text="Students who dropped on this date"
    )
    
    # Engagement Metrics
    total_views = models.IntegerField(
        default=0,
        help_text="Course page views"
    )
    unique_viewers = models.IntegerField(
        default=0,
        help_text="Unique users who viewed course page"
    )
    avg_completion_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Average completion % across all enrollments"
    )
    avg_time_spent_minutes = models.IntegerField(
        default=0,
        help_text="Average time spent by active students"
    )
    
    # Content Engagement
    lessons_completed = models.IntegerField(
        default=0,
        help_text="Total lesson completions on this date"
    )
    quizzes_taken = models.IntegerField(default=0)
    assignments_submitted = models.IntegerField(default=0)
    videos_watched = models.IntegerField(default=0)
    
    # Performance Metrics
    avg_quiz_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Average quiz score %"
    )
    avg_assignment_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    
    # Reviews & Ratings
    new_reviews = models.IntegerField(default=0)
    avg_rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )
    total_reviews = models.IntegerField(
        default=0,
        help_text="Cumulative reviews"
    )
    
    # Revenue (if applicable)
    revenue = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Revenue generated on this date"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['course', 'date']
        ordering = ['-date']
        indexes = [
            models.Index(fields=['course', '-date']),
            models.Index(fields=['-date']),
        ]
        verbose_name_plural = "Course Analytics"
    
    def __str__(self):
        return f"{self.course.title} - {self.date}"


# ==================== LESSON ANALYTICS ====================

class LessonAnalytics(models.Model):
    """
    Analytics for individual lessons
    Tracks engagement and completion
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='analytics'
    )
    date = models.DateField(db_index=True)
    
    # Engagement Metrics
    views = models.IntegerField(default=0)
    unique_viewers = models.IntegerField(default=0)
    completions = models.IntegerField(default=0)
    
    # Video Metrics (if applicable)
    video_plays = models.IntegerField(default=0)
    video_completions = models.IntegerField(default=0)
    avg_watch_time_seconds = models.IntegerField(default=0)
    avg_completion_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    
    # Time Metrics
    avg_time_to_complete_minutes = models.IntegerField(
        default=0,
        help_text="Average time users take to complete lesson"
    )
    
    # Drop-off Analysis
    drop_off_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="% of users who start but don't complete"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['lesson', 'date']
        ordering = ['-date']
        indexes = [
            models.Index(fields=['lesson', '-date']),
            models.Index(fields=['-date']),
        ]
        verbose_name_plural = "Lesson Analytics"
    
    def __str__(self):
        return f"{self.lesson.title} - {self.date}"


# ==================== USER LEARNING ANALYTICS ====================

class UserLearningAnalytics(models.Model):
    """
    Learning analytics for individual users
    Weekly snapshots of learning progress
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='learning_analytics'
    )
    week_start_date = models.DateField(
        db_index=True,
        help_text="Monday of the week"
    )
    
    # Enrollment Status
    active_courses = models.IntegerField(default=0)
    completed_courses = models.IntegerField(default=0)
    
    # Learning Activity
    lessons_completed = models.IntegerField(default=0)
    quizzes_taken = models.IntegerField(default=0)
    assignments_submitted = models.IntegerField(default=0)
    
    # Time Investment
    total_learning_time_minutes = models.IntegerField(default=0)
    avg_daily_time_minutes = models.IntegerField(default=0)
    
    # Performance
    avg_quiz_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    avg_assignment_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    
    # Engagement
    login_days = models.IntegerField(
        default=0,
        help_text="Days user logged in this week"
    )
    engagement_score = models.IntegerField(
        default=0,
        help_text="Calculated engagement score (0-100)"
    )
    
    # Achievements
    certificates_earned = models.IntegerField(default=0)
    badges_earned = models.IntegerField(default=0)
    
    # Learning Pace
    lessons_per_week = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    completion_velocity = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Rate of progress through courses (%/week)"
    )
    
    # Risk Indicators
    at_risk = models.BooleanField(
        default=False,
        help_text="Flag for students at risk of dropping out"
    )
    risk_score = models.IntegerField(
        default=0,
        help_text="Risk score (0-100, higher = more risk)"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'week_start_date']
        ordering = ['-week_start_date']
        indexes = [
            models.Index(fields=['user', '-week_start_date']),
            models.Index(fields=['-week_start_date']),
            models.Index(fields=['at_risk']),
        ]
        verbose_name_plural = "User Learning Analytics"
    
    def __str__(self):
        return f"{self.user.email} - Week of {self.week_start_date}"


# ==================== INSTRUCTOR ANALYTICS ====================

class InstructorAnalytics(models.Model):
    """
    Analytics dashboard for instructors
    Monthly aggregated metrics
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    instructor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='instructor_analytics',
        limit_choices_to={'role': 'instructor'}
    )
    month = models.DateField(
        db_index=True,
        help_text="First day of the month"
    )
    
    # Course Metrics
    total_courses = models.IntegerField(default=0)
    published_courses = models.IntegerField(default=0)
    
    # Student Metrics
    total_students = models.IntegerField(
        default=0,
        help_text="Total students across all courses"
    )
    new_students = models.IntegerField(
        default=0,
        help_text="New enrollments this month"
    )
    active_students = models.IntegerField(
        default=0,
        help_text="Students with activity this month"
    )
    
    # Engagement
    total_views = models.IntegerField(default=0)
    avg_rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )
    total_reviews = models.IntegerField(default=0)
    new_reviews = models.IntegerField(default=0)
    
    # Revenue
    revenue = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    
    # Teaching Quality Indicators
    avg_completion_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    avg_student_satisfaction = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Based on reviews and feedback"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['instructor', 'month']
        ordering = ['-month']
        indexes = [
            models.Index(fields=['instructor', '-month']),
            models.Index(fields=['-month']),
        ]
        verbose_name_plural = "Instructor Analytics"
    
    def __str__(self):
        return f"{self.instructor.get_full_name()} - {self.month.strftime('%B %Y')}"


# ==================== PLATFORM ANALYTICS ====================

class PlatformAnalytics(models.Model):
    """
    Platform-wide analytics
    Daily aggregated metrics for admin dashboard
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    date = models.DateField(unique=True, db_index=True)
    
    # User Metrics
    total_users = models.IntegerField(default=0)
    new_users = models.IntegerField(default=0)
    active_users = models.IntegerField(
        default=0,
        help_text="Users with activity on this date"
    )
    
    # Course Metrics
    total_courses = models.IntegerField(default=0)
    published_courses = models.IntegerField(default=0)
    new_courses = models.IntegerField(default=0)
    
    # Enrollment Metrics
    total_enrollments = models.IntegerField(default=0)
    new_enrollments = models.IntegerField(default=0)
    active_enrollments = models.IntegerField(default=0)
    completed_enrollments = models.IntegerField(default=0)
    
    # Engagement Metrics
    total_sessions = models.IntegerField(default=0)
    avg_session_duration_minutes = models.IntegerField(default=0)
    total_learning_time_hours = models.IntegerField(default=0)
    
    # Content Metrics
    lessons_completed = models.IntegerField(default=0)
    quizzes_taken = models.IntegerField(default=0)
    assignments_submitted = models.IntegerField(default=0)
    videos_watched = models.IntegerField(default=0)
    
    # Performance Metrics
    avg_quiz_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    avg_completion_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    
    # Revenue
    revenue = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    
    # Quality Metrics
    avg_course_rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )
    new_reviews = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date']
        verbose_name_plural = "Platform Analytics"
    
    def __str__(self):
        return f"Platform - {self.date}"


# ==================== CATEGORY ANALYTICS ====================

class CategoryAnalytics(models.Model):
    """
    Analytics for course categories
    Helps identify popular topics and content gaps
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='analytics'
    )
    month = models.DateField(
        db_index=True,
        help_text="First day of the month"
    )
    
    # Course Metrics
    total_courses = models.IntegerField(default=0)
    new_courses = models.IntegerField(default=0)
    
    # Enrollment Metrics
    total_enrollments = models.IntegerField(default=0)
    new_enrollments = models.IntegerField(default=0)
    active_students = models.IntegerField(default=0)
    
    # Engagement
    total_views = models.IntegerField(default=0)
    avg_rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )
    
    # Search Interest
    search_volume = models.IntegerField(
        default=0,
        help_text="Times this category was searched"
    )
    
    # Revenue
    revenue = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    
    # Growth
    growth_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Month-over-month growth %"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['category', 'month']
        ordering = ['-month']
        indexes = [
            models.Index(fields=['category', '-month']),
            models.Index(fields=['-month']),
        ]
        verbose_name_plural = "Category Analytics"
    
    def __str__(self):
        return f"{self.category.name} - {self.month.strftime('%B %Y')}"


# ==================== COHORT ANALYSIS ====================

class CohortAnalytics(models.Model):
    """
    Cohort analysis - track user retention by signup date
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cohort_month = models.DateField(
        db_index=True,
        help_text="Month users signed up"
    )
    months_since_signup = models.IntegerField(
        default=0,
        help_text="Months elapsed since signup"
    )
    
    # Cohort Size
    cohort_size = models.IntegerField(
        default=0,
        help_text="Total users in this cohort"
    )
    
    # Retention
    retained_users = models.IntegerField(
        default=0,
        help_text="Users still active"
    )
    retention_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    
    # Engagement
    avg_courses_enrolled = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    avg_courses_completed = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    
    # Revenue (LTV)
    avg_revenue_per_user = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['cohort_month', 'months_since_signup']
        ordering = ['cohort_month', 'months_since_signup']
        indexes = [
            models.Index(fields=['cohort_month', 'months_since_signup']),
        ]
        verbose_name_plural = "Cohort Analytics"
    
    def __str__(self):
        return f"Cohort {self.cohort_month.strftime('%B %Y')} - Month {self.months_since_signup}"
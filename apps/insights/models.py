"""
Insights Generation Models
Stores generated insights and alerts for users - FREE COURSES VERSION
"""
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.accounts.models import User
from apps.courses.models import Course
import uuid


class BaseInsight(models.Model):
    """Base model for all insights"""
    
    INSIGHT_TYPES = [
        ('info', 'Information'),
        ('success', 'Success'),
        ('warning', 'Warning'),
        ('danger', 'Critical'),
    ]
    
    PRIORITY_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Insight details
    insight_type = models.CharField(max_length=20, choices=INSIGHT_TYPES, default='info')
    title = models.CharField(max_length=200)
    description = models.TextField()
    priority = models.CharField(max_length=20, choices=PRIORITY_LEVELS, default='medium')
    
    # Actionable insight
    action = models.CharField(
        max_length=100,
        blank=True,
        help_text="Recommended action to take"
    )
    action_completed = models.BooleanField(default=False)
    action_completed_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional data related to the insight"
    )
    
    # Timestamps
    generated_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this insight is no longer relevant"
    )
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        abstract = True
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"{self.title} ({self.insight_type})"


class StudentInsight(BaseInsight):
    """Insights for individual students"""
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='insights',
        limit_choices_to={'role': 'student'}
    )
    
    # Context
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='student_insights'
    )
    
    # Insight category
    CATEGORY_CHOICES = [
        ('engagement', 'Engagement'),
        ('performance', 'Performance'),
        ('progress', 'Progress'),
        ('behavior', 'Learning Behavior'),
        ('risk', 'Risk Assessment'),
        ('achievement', 'Achievement'),
    ]
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='engagement')
    
    # Impact score (0-100)
    impact_score = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Estimated impact of addressing this insight"
    )
    
    # Learning style indicators
    learning_style = models.CharField(
        max_length=50,
        blank=True,
        help_text="Detected learning style (e.g., visual, auditory, kinesthetic)"
    )
    preferred_learning_time = models.CharField(
        max_length=50,
        blank=True,
        help_text="Preferred time for learning (e.g., morning, evening)"
    )
    
    # Progress tracking
    progress_velocity = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Rate of progress (% per week)"
    )
    consistency_score = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Consistency in learning habits"
    )
    
    class Meta:
        indexes = [
            models.Index(fields=['student', '-generated_at']),
            models.Index(fields=['student', 'priority', '-generated_at']),
            models.Index(fields=['category', '-generated_at']),
        ]
        verbose_name = "Student Insight"
        verbose_name_plural = "Student Insights"
    
    def save(self, *args, **kwargs):
        # Auto-set expiration for low priority insights
        if not self.expires_at and self.priority in ['low', 'medium']:
            self.expires_at = self.generated_at + timezone.timedelta(days=30)
        super().save(*args, **kwargs)


class CourseInsight(BaseInsight):
    """Insights for courses"""
    
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='insights'
    )
    
    # Insight category
    CATEGORY_CHOICES = [
        ('engagement', 'Student Engagement'),
        ('completion', 'Completion Rates'),
        ('content', 'Content Quality'),
        ('difficulty', 'Difficulty Level'),
        ('retention', 'Student Retention'),
        ('popularity', 'Course Popularity'),
        ('structure', 'Course Structure'),
    ]
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='engagement')
    
    # Affected metrics
    affected_metrics = models.JSONField(
        default=list,
        blank=True,
        help_text="List of metrics this insight affects"
    )
    
    # Impact estimation
    estimated_impact = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Estimated impact on key metric (e.g., completion rate improvement %)"
    )
    
    # Course-specific metrics
    avg_completion_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Average completion rate for this course"
    )
    student_satisfaction = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0,
        help_text="Average student satisfaction rating"
    )
    dropout_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Percentage of students who drop out"
    )
    
    # Content analysis
    difficult_lessons = models.JSONField(
        default=list,
        blank=True,
        help_text="List of lesson IDs with high drop-off rates"
    )
    popular_lessons = models.JSONField(
        default=list,
        blank=True,
        help_text="List of lesson IDs with high engagement"
    )
    
    class Meta:
        indexes = [
            models.Index(fields=['course', '-generated_at']),
            models.Index(fields=['course', 'category', '-generated_at']),
            models.Index(fields=['-generated_at']),
        ]
        verbose_name = "Course Insight"
        verbose_name_plural = "Course Insights"
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"


class InstructorInsight(BaseInsight):
    """Insights for instructors"""
    
    instructor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='insights',
        limit_choices_to={'role': 'instructor'}
    )
    
    # Insight category
    CATEGORY_CHOICES = [
        ('teaching', 'Teaching Effectiveness'),
        ('engagement', 'Student Engagement'),
        ('content', 'Content Quality'),
        ('growth', 'Student Growth'),
        ('satisfaction', 'Student Satisfaction'),
        ('communication', 'Communication'),
        ('course_management', 'Course Management'),
    ]
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='teaching')
    
    # Related course (optional)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='instructor_insights'
    )
    
    # Instructor metrics
    student_retention_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Percentage of students who continue learning"
    )
    avg_response_time_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Average response time to student questions"
    )
    course_completion_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Average completion rate across all courses"
    )
    
    # Improvement areas
    improvement_areas = models.JSONField(
        default=list,
        blank=True,
        help_text="Areas for instructor improvement"
    )
    strengths = models.JSONField(
        default=list,
        blank=True,
        help_text="Instructor's strengths"
    )
    
    class Meta:
        indexes = [
            models.Index(fields=['instructor', '-generated_at']),
            models.Index(fields=['instructor', 'priority', '-generated_at']),
        ]
        verbose_name = "Instructor Insight"
        verbose_name_plural = "Instructor Insights"
    
    def __str__(self):
        return f"{self.instructor.email} - {self.title}"


class PlatformInsight(BaseInsight):
    """Platform-wide insights for administrators"""
    
    AUDIENCE_CHOICES = [
        ('admin', 'Administrators'),
        ('all', 'All Users'),
        ('instructors', 'Instructors Only'),
        ('students', 'Students Only'),
    ]
    
    audience = models.CharField(max_length=20, choices=AUDIENCE_CHOICES, default='admin')
    
    # Insight category
    CATEGORY_CHOICES = [
        ('growth', 'Platform Growth'),
        ('engagement', 'User Engagement'),
        ('retention', 'User Retention'),
        ('content', 'Content Ecosystem'),
        ('technical', 'Technical Performance'),
        ('community', 'Community Health'),
        ('learning_outcomes', 'Learning Outcomes'),
    ]
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='growth')
    
    # Scope
    SCOPE_CHOICES = [
        ('global', 'Global'),
        ('regional', 'Regional'),
        ('segment', 'User Segment'),
        ('feature', 'Specific Feature'),
        ('content_type', 'Content Type'),
    ]
    scope = models.CharField(max_length=20, choices=SCOPE_CHOICES, default='global')
    
    # Impact metrics
    affected_users_count = models.IntegerField(
        null=True,
        blank=True,
        help_text="Number of users affected by this insight"
    )
    
    # Platform metrics
    user_growth_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Monthly user growth rate (%)"
    )
    engagement_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Overall platform engagement score"
    )
    avg_course_rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0,
        help_text="Average course rating across platform"
    )
    
    # Trend analysis
    trend_direction = models.CharField(
        max_length=20,
        choices=[('improving', 'Improving'), ('declining', 'Declining'), ('stable', 'Stable')],
        default='stable'
    )
    trend_magnitude = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Magnitude of trend change"
    )
    
    class Meta:
        indexes = [
            models.Index(fields=['category', '-generated_at']),
            models.Index(fields=['audience', '-generated_at']),
            models.Index(fields=['priority', '-generated_at']),
        ]
        verbose_name = "Platform Insight"
        verbose_name_plural = "Platform Insights"
    
    def __str__(self):
        return f"Platform - {self.title}"


class InsightAlert(models.Model):
    """Immediate alerts for urgent insights"""
    
    ALERT_TYPES = [
        ('student_risk', 'Student at Risk'),
        ('course_issue', 'Course Issue Detected'),
        ('platform_issue', 'Platform Issue'),
        ('performance', 'Performance Alert'),
        ('engagement_drop', 'Engagement Drop'),
        ('content_quality', 'Content Quality Issue'),
        ('technical', 'Technical Issue'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='insight_alerts'
    )
    
    # Alert details
    alert_type = models.CharField(max_length=50, choices=ALERT_TYPES, default='student_risk')
    title = models.CharField(max_length=200)
    message = models.TextField()
    priority = models.CharField(
        max_length=20, 
        choices=BaseInsight.PRIORITY_LEVELS,
        default='medium'
    )
    
    # Related object (generic reference)
    related_object_type = models.CharField(
        max_length=50,
        blank=True,
        choices=[
            ('course', 'Course'),
            ('student', 'Student'),
            ('instructor', 'Instructor'),
            ('lesson', 'Lesson'),
            ('platform', 'Platform'),
        ]
    )
    related_object_id = models.UUIDField(null=True, blank=True)
    
    # Context data
    alert_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional data related to the alert"
    )
    
    # Delivery status
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # Notification settings
    send_email = models.BooleanField(default=True)
    email_sent = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    
    send_push = models.BooleanField(default=False)
    push_sent = models.BooleanField(default=False)
    push_sent_at = models.DateTimeField(null=True, blank=True)
    
    # In-app notification
    in_app_delivered = models.BooleanField(default=False)
    in_app_delivered_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this alert expires"
    )
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read', '-created_at']),
            models.Index(fields=['alert_type', '-created_at']),
            models.Index(fields=['priority', '-created_at']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = "Insight Alert"
        verbose_name_plural = "Insight Alerts"
    
    def __str__(self):
        return f"{self.user.email} - {self.title}"
    
    def save(self, *args, **kwargs):
        # Auto-set expiration if not set
        if not self.expires_at:
            if self.priority == 'critical':
                self.expires_at = self.created_at + timezone.timedelta(days=7)
            else:
                self.expires_at = self.created_at + timezone.timedelta(days=30)
        super().save(*args, **kwargs)
    
    @property
    def is_expired(self):
        """Check if alert has expired"""
        if not self.expires_at:
            return False
        return timezone.now() > self.expires_at
    
    @property
    def requires_immediate_attention(self):
        """Check if alert requires immediate attention"""
        return self.priority in ['critical', 'high'] and not self.is_read


class InsightConfig(models.Model):
    """
    Configuration for insight generation and alerts
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Insight generation settings
    insight_generation_enabled = models.BooleanField(default=True)
    daily_generation_time = models.TimeField(
        default=timezone.datetime.time(timezone.datetime(2024, 1, 1, 2, 0)),  # 2 AM
        help_text="Time to run daily insight generation"
    )
    retention_days = models.IntegerField(
        default=90,
        validators=[MinValueValidator(30), MaxValueValidator(365)],
        help_text="Days to keep insights before cleanup"
    )
    
    # Alert thresholds
    student_risk_days = models.IntegerField(
        default=7,
        help_text="Days of inactivity to flag student as at-risk"
    )
    low_rating_threshold = models.IntegerField(
        default=2,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Rating threshold for low rating alerts"
    )
    high_dropout_threshold = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=40.0,
        help_text="Dropout rate threshold for alerts (%)"
    )
    
    # Notification settings
    enable_email_alerts = models.BooleanField(default=True)
    enable_push_alerts = models.BooleanField(default=False)
    enable_in_app_alerts = models.BooleanField(default=True)
    
    # Update tracking
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'role': 'admin'}
    )
    
    class Meta:
        verbose_name = "Insight Configuration"
        verbose_name_plural = "Insight Configurations"
    
    def __str__(self):
        return "Insight Generation Configuration"
    
    def save(self, *args, **kwargs):
        # Ensure only one configuration exists
        if not self.pk and InsightConfig.objects.exists():
            raise ValueError("Only one InsightConfig instance is allowed")
        super().save(*args, **kwargs)
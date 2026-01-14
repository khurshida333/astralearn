"""
Enrollment System Models
Handles student enrollments, progress tracking, quizzes, assignments, and certificates
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from apps.accounts.models import User
from apps.courses.models import Course, Lesson, Quiz, Assignment
import uuid
import secrets


# ==================== ENROLLMENT MODEL ====================

class Enrollment(models.Model):
    """Student enrollment in a course"""
    
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('free', 'Free'),
        ('trial', 'Free Trial (7 days)'),
        ('paid', 'Paid'),
        ('refunded', 'Refunded'),
        ('failed', 'Payment Failed'),
    ]
    
    STATUS_CHOICES = [
       ('active', 'Active'),
       ('completed', 'Completed'),
       ('dropped', 'Dropped'),
       ('suspended', 'Suspended'),
    ] 
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='enrollments',
        limit_choices_to={'role': 'student'}
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    
    # Enrollment type
    ENROLLMENT_TYPE_CHOICES = [
      ('free', 'Free'),
      ('scholarship', 'Scholarship'),
      ('admin_granted', 'Admin Granted'),
    ]

    enrollment_type = models.CharField(
       max_length=20,
       choices=ENROLLMENT_TYPE_CHOICES,
       default='free'
    )
    
    # Progress Tracking
    progress_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    lessons_completed = models.IntegerField(default=0)
    quizzes_passed = models.IntegerField(default=0)
    assignments_submitted = models.IntegerField(default=0)
    
    current_lesson = models.ForeignKey(
        Lesson,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='current_enrollments',
        help_text="Last lesson student was viewing"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active'
    )
    
    # Timestamps
    enrolled_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    last_accessed = models.DateTimeField(auto_now=True)
    dropped_at = models.DateTimeField(null=True, blank=True)
    
    # Certificate
    certificate_issued = models.BooleanField(default=False)
    certificate_issued_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    total_time_spent_seconds = models.IntegerField(
        default=0,
        help_text="Total time spent in course"
    )
    completion_time_days = models.IntegerField(
        null=True,
        blank=True,
        help_text="Days taken to complete course"
    )
    
    class Meta:
        unique_together = ['student', 'course']
        ordering = ['-enrolled_at']
        indexes = [
            models.Index(fields=['student', '-enrolled_at']),
            models.Index(fields=['course', 'status']),
        ]
    
    def __str__(self):
        return f"{self.student.email} - {self.course.title}"

    @property
    def is_completed(self):
        return self.status == 'completed' and self.progress_percentage >= 100
    
    @property
    def days_since_enrollment(self):
        """Days since enrolled"""
        delta = timezone.now() - self.enrolled_at
        return delta.days


# ==================== LESSON PROGRESS MODEL ====================

class LessonProgress(models.Model):
    """Track student progress through individual lessons"""
    
    STATUS_CHOICES = [
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='lesson_progress'
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='student_progress'
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='not_started'
    )
    
    # Video Progress (for video lessons)
    video_progress_seconds = models.IntegerField(
        default=0,
        help_text="Last position in video (seconds)"
    )
    video_completed = models.BooleanField(
        default=False,
        help_text="Watched >= minimum_watch_percentage"
    )
    
    # Time Tracking
    time_spent_seconds = models.IntegerField(
        default=0,
        help_text="Total time spent on this lesson"
    )
    
    # Access Tracking
    view_count = models.IntegerField(
        default=0,
        help_text="Number of times lesson was opened"
    )
    first_accessed = models.DateTimeField(null=True, blank=True)
    last_accessed = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Notes (student can take notes)
    notes = models.TextField(
        blank=True,
        help_text="Student's personal notes for this lesson"
    )
    
    class Meta:
        unique_together = ['enrollment', 'lesson']
        ordering = ['lesson__module__order', 'lesson__order']
        indexes = [
            models.Index(fields=['enrollment', 'status']),
            models.Index(fields=['lesson', 'status']),
        ]
    
    def __str__(self):
        return f"{self.enrollment.student.email} - {self.lesson.title}"
    
    @property
    def completion_percentage(self):
        """Calculate completion percentage for video lessons"""
        if self.lesson.content_type == 'video' and self.lesson.video_duration_seconds > 0:
            return (self.video_progress_seconds / self.lesson.video_duration_seconds) * 100
        return 100 if self.status == 'completed' else 0


# ==================== QUIZ ATTEMPT MODEL ====================

class QuizAttempt(models.Model):
    """Student quiz attempts and results"""
    
    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('submitted', 'Submitted'),
        ('graded', 'Graded'),
        ('expired', 'Expired'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='quiz_attempts'
    )
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='attempts'
    )
    
    # Attempt Information
    attempt_number = models.IntegerField(
        default=1,
        help_text="1st, 2nd, 3rd attempt, etc."
    )
    
    # Timing
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    time_taken_seconds = models.IntegerField(
        default=0,
        help_text="Time spent taking quiz"
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When quiz expires (if time limit set)"
    )
    
    # Answers and Grading
    answers = models.JSONField(
        default=dict,
        help_text="""
        Student's answers:
        {
            "question_id_1": {
                "selected_answer": "Option A",
                "is_correct": true,
                "points_earned": 10
            }
        }
        """
    )
    
    # Scores
    total_points = models.IntegerField(default=0)
    earned_points = models.IntegerField(default=0)
    score_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    passed = models.BooleanField(
        default=False,
        help_text="Whether score >= passing_score_percentage"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='in_progress'
    )
    
    # Feedback
    instructor_feedback = models.TextField(
        blank=True,
        help_text="Optional feedback from instructor"
    )
    
    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['enrollment', 'quiz', '-started_at']),
            models.Index(fields=['quiz', 'passed']),
        ]
    
    def __str__(self):
        return f"{self.enrollment.student.email} - {self.quiz.title} (Attempt #{self.attempt_number})"
    
    @property
    def is_expired(self):
        """Check if quiz attempt has expired"""
        if not self.expires_at:
            return False
        return timezone.now() > self.expires_at and self.status == 'in_progress'
    
    @property
    def time_remaining_seconds(self):
        """Time remaining in quiz (for timed quizzes)"""
        if not self.expires_at or self.status != 'in_progress':
            return None
        remaining = (self.expires_at - timezone.now()).total_seconds()
        return max(0, int(remaining))


# ==================== ASSIGNMENT SUBMISSION MODEL ====================

class AssignmentSubmission(models.Model):
    """Student assignment submissions"""
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('grading', 'Being Graded'),
        ('graded', 'Graded'),
        ('returned', 'Returned for Revision'),
        ('resubmitted', 'Resubmitted'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='assignment_submissions'
    )
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    
    # Submission Content
    submission_type = models.CharField(max_length=20)  # From assignment
    submission_content = models.TextField(
        blank=True,
        help_text="Text or code submission"
    )
    submission_url = models.URLField(
        blank=True,
        help_text="URL to uploaded file or external link"
    )
    
    # File metadata (if file upload)
    file_name = models.CharField(max_length=255, blank=True)
    file_size_mb = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True
    )
    
    # Submission Timing
    submitted_at = models.DateTimeField(null=True, blank=True)
    is_late = models.BooleanField(
        default=False,
        help_text="Submitted after due date"
    )
    late_penalty_applied = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Percentage deducted for late submission"
    )
    
    # Grading
    grade = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Points earned (e.g., 85.5)"
    )
    max_score = models.IntegerField(
        default=100,
        help_text="Maximum possible score"
    )
    percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Grade as percentage"
    )
    
    # Instructor Feedback
    feedback = models.TextField(
        blank=True,
        help_text="Instructor's feedback on submission"
    )
    rubric_scores = models.JSONField(
        default=dict,
        blank=True,
        help_text="Scores per rubric criterion"
    )
    
    graded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='graded_assignments',
        limit_choices_to={'role': 'instructor'}
    )
    graded_at = models.DateTimeField(null=True, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )
    
    # Revision tracking
    revision_number = models.IntegerField(
        default=1,
        help_text="1st submission, 2nd revision, etc."
    )
    previous_submission = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='revisions'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['enrollment', 'assignment']),
            models.Index(fields=['assignment', 'status']),
            models.Index(fields=['graded_by', 'status']),
        ]
    
    def __str__(self):
        return f"{self.enrollment.student.email} - {self.assignment.title}"
    
    @property
    def final_grade(self):
        """Calculate final grade after late penalty"""
        if self.grade is None:
            return None
        if not self.is_late or self.late_penalty_applied == 0:
            return self.grade
        return self.grade * (1 - self.late_penalty_applied / 100)


# ==================== CERTIFICATE MODEL ====================

class Certificate(models.Model):
    """Course completion certificates"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.OneToOneField(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='certificate'
    )
    
    # Certificate Details
    certificate_number = models.CharField(
        max_length=100,
        unique=True,
        help_text="Unique certificate ID (e.g., CERT-2025-ABC123)"
    )
    
    # PDF Information
    pdf_url = models.URLField(
        blank=True,
        help_text="S3 URL to generated certificate PDF"
    )
    template_used = models.CharField(
        max_length=100,
        default='default',
        help_text="Which template was used"
    )
    
    # Verification
    verification_code = models.CharField(
        max_length=64,
        unique=True,
        help_text="Code for employers to verify authenticity"
    )
    is_revoked = models.BooleanField(
        default=False,
        help_text="Can be revoked if academic dishonesty detected"
    )
    revoked_at = models.DateTimeField(null=True, blank=True)
    revocation_reason = models.TextField(blank=True)
    
    # Timestamps
    issued_at = models.DateTimeField(auto_now_add=True)
    
    # Statistics (for the certificate)
    completion_time_days = models.IntegerField(
        help_text="Days taken to complete course"
    )
    final_grade = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Overall grade/score (optional)"
    )
    
    class Meta:
        ordering = ['-issued_at']
        indexes = [
            models.Index(fields=['verification_code']),
            models.Index(fields=['certificate_number']),
        ]
    
    def __str__(self):
        return f"Certificate #{self.certificate_number} - {self.enrollment.student.email}"
    
    def save(self, *args, **kwargs):
        if not self.certificate_number:
            # Generate unique certificate number
            year = timezone.now().year
            random_code = secrets.token_hex(4).upper()
            self.certificate_number = f"CERT-{year}-{random_code}"
        
        if not self.verification_code:
            # Generate verification code
            self.verification_code = secrets.token_urlsafe(32)
        
        super().save(*args, **kwargs)



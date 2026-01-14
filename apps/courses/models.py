from django.db import models
from django.utils.text import slugify
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.accounts.models import User
import uuid


# ==================== CATEGORY MODEL ====================

class Category(models.Model):
    """Course categories for organization"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)  # Icon class name
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']
    
    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Category.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    
    def __str__(self):
        return self.name


# ==================== COURSE MODEL ====================

class Course(models.Model):
    """Enhanced Course Model with Marketplace Features"""
    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]
    
    APPROVAL_STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending_review', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    description = models.TextField()
    short_description = models.CharField(max_length=500, help_text="Brief summary for course cards")
    
    instructor = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='courses_teaching',
        limit_choices_to={'role': 'instructor'}
    )
    
    category = models.ForeignKey(
        Category, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='courses'
    )
    
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='beginner')
    language = models.CharField(max_length=50, default='English')
    
    is_free = models.BooleanField(default=True) 
    # Quality Control
    approval_status = models.CharField(
        max_length=20,
        choices=APPROVAL_STATUS_CHOICES,
        default='draft'
    )
    rejection_reason = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='courses_reviewed',
        limit_choices_to={'role': 'admin'}
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    # Media
    thumbnail = models.URLField(blank=True, help_text="Course thumbnail URL")
    preview_video = models.URLField(blank=True, help_text="Course preview video URL")
    
    # Certificate
    certificate_template = models.URLField(
        blank=True,
        help_text="Custom certificate template for this course"
    )
    issues_certificate = models.BooleanField(
        default=True,
        help_text="Award certificate upon completion"
    )
    
    # Metadata
    estimated_duration_hours = models.DecimalField(
        max_digits=5, 
        decimal_places=1, 
        default=0,
        help_text="Estimated completion time in hours"
    )
    
    # Status
    is_published = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    
    # Stats (updated by signals/tasks)
    total_enrollments = models.IntegerField(default=0)
    active_students = models.IntegerField(default=0)
    completed_students = models.IntegerField(default=0)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    total_reviews = models.IntegerField(default=0)
    average_completion_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Percentage of enrolled students who complete"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_published', 'approval_status', '-created_at']),
            models.Index(fields=['category', 'is_published']),
            models.Index(fields=['instructor', '-created_at']),
            models.Index(fields=['difficulty', 'is_published']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
            original_slug = self.slug
            counter = 1
            while Course.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f"{original_slug}-{counter}"
                counter += 1
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.title
    
    @property
    def completion_rate(self):
        """Calculate completion rate percentage"""
        if self.total_enrollments == 0:
            return 0
        return (self.completed_students / self.total_enrollments) * 100
    
    @property
    def total_modules(self):
        return self.modules.count()
    
    @property
    def total_lessons(self):
        return sum(module.lessons.count() for module in self.modules.all())


# ==================== MODULE MODEL ====================

class Module(models.Model):
    """Course modules/sections"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules')
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    
    attachments = models.JSONField(
        default=dict, 
        blank=True, 
        help_text='Dictionary of file attachments with metadata'
    )

    # Duration calculated from lessons
    estimated_duration_minutes = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['course', 'order']
        unique_together = ['course', 'order']
        indexes = [
            models.Index(fields=['course', 'order']),
        ]
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"
    
    @property
    def total_lessons(self):
        return self.lessons.count()


# ==================== LESSON MODEL ====================

class Lesson(models.Model):
    """Enhanced Lesson with file upload support"""
    CONTENT_TYPE_CHOICES = [
        ('video', 'Video'),
        ('text', 'Text/Article'),
        ('pdf', 'PDF Document'),
        ('code', 'Code Exercise'),
        ('quiz', 'Quiz'),
        ('external', 'External Link'),
        ('live_session', 'Live Session'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='lessons')
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    
    content_type = models.CharField(max_length=20, choices=CONTENT_TYPE_CHOICES, default='text')
    
    # Content fields
    text_content = models.TextField(
        blank=True, 
        help_text="Markdown/HTML content for text lessons"
    )
    video_url = models.URLField(
        blank=True, 
        help_text="YouTube, Vimeo, or direct video URL"
    )
    video_duration_seconds = models.IntegerField(
        default=0,
        help_text="Video duration in seconds"
    )
    pdf_url = models.URLField(blank=True, help_text="PDF file URL")
    external_url = models.URLField(blank=True, help_text="External resource URL")
    
    # Code exercise
    code_language = models.CharField(max_length=50, blank=True)
    code_starter = models.TextField(blank=True, help_text="Starter code for students")
    code_solution = models.TextField(blank=True, help_text="Solution code (hidden from students)")
    code_test_cases = models.JSONField(
        default=list,
        blank=True,
        help_text="Test cases for auto-grading code exercises"
    )
    
    # Live sessions (Zoom/Google Meet integration)
    live_session_url = models.URLField(blank=True)
    live_session_date = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    duration_minutes = models.IntegerField(
        default=0,
        help_text="Estimated time to complete"
    )
    is_preview = models.BooleanField(
        default=False,
        help_text="Can be viewed without enrollment"
    )
    
    # Downloadable resources (PDFs, slides, code files, etc.)
    attachments = models.JSONField(
        default=list,
        blank=True,
        help_text='List of file attachments with metadata'
    )
    
    # Completion criteria
    requires_quiz_pass = models.BooleanField(
        default=False,
        help_text="Student must pass quiz to mark lesson complete"
    )
    requires_assignment_submission = models.BooleanField(
        default=False,
        help_text="Student must submit assignment to mark complete"
    )
    minimum_watch_percentage = models.IntegerField(
        default=80,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Minimum % of video to watch for completion"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['module', 'order']
        unique_together = ['module', 'order']
        indexes = [
            models.Index(fields=['module', 'order']),
        ]
    
    def __str__(self):
        return f"{self.module.title} - {self.title}"


# ==================== QUIZ MODEL ====================

class Quiz(models.Model):
    """Enhanced Quiz with auto-grading"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lesson = models.OneToOneField(Lesson, on_delete=models.CASCADE, related_name='quiz')
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # Quiz settings
    time_limit_minutes = models.IntegerField(
        default=0,
        help_text="0 means no time limit"
    )
    passing_score_percentage = models.IntegerField(
        default=70,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    max_attempts = models.IntegerField(
        default=3,
        help_text="0 means unlimited attempts"
    )
    
    # Auto-grading
    auto_grade = models.BooleanField(
        default=True,
        help_text="Automatically grade and show results"
    )
    
    # Randomization
    shuffle_questions = models.BooleanField(default=False)
    shuffle_answers = models.BooleanField(default=False)
    
    # Feedback
    show_correct_answers = models.BooleanField(
        default=True,
        help_text="Show correct answers after submission"
    )
    show_score_immediately = models.BooleanField(
        default=True,
        help_text="Show score right after submission"
    )
    
    # Certificates
    certificate_on_pass = models.BooleanField(
        default=False,
        help_text="Award certificate if student passes this quiz"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title
    
    @property
    def total_points(self):
        return sum(q.points for q in self.questions.all())


# ==================== QUESTION MODEL ====================

class Question(models.Model):
    """Quiz questions"""
    QUESTION_TYPE_CHOICES = [
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True/False'),
        ('short_answer', 'Short Answer'),
        ('essay', 'Essay'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    
    question_text = models.TextField()
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPE_CHOICES)
    
    # For multiple choice and true/false
    choices = models.JSONField(
        default=list,
        blank=True,
        help_text='List of answer choices: [{"text": "Answer 1", "is_correct": true}, ...]'
    )
    
    # For short answer/essay
    correct_answer = models.TextField(
        blank=True,
        help_text="Correct answer for auto-grading"
    )
    
    explanation = models.TextField(
        blank=True,
        help_text="Explanation shown after answering"
    )
    
    points = models.IntegerField(default=1, validators=[MinValueValidator(1)])
    order = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['quiz', 'order']
        unique_together = ['quiz', 'order']
    
    def __str__(self):
        return f"{self.quiz.title} - Q{self.order}"


# ==================== ASSIGNMENT MODEL ====================

class Assignment(models.Model):
    """Assignments for lessons"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lesson = models.OneToOneField(
        Lesson, 
        on_delete=models.CASCADE, 
        related_name='assignment'
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    instructions = models.TextField(help_text="Detailed assignment instructions")
    
    # Grading
    max_score = models.IntegerField(default=100)
    
    # Deadlines
    due_date = models.DateTimeField(null=True, blank=True)
    allow_late_submission = models.BooleanField(default=True)
    late_penalty_percentage = models.IntegerField(
        default=10,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    # Submission settings
    submission_type = models.CharField(
        max_length=20,
        choices=[
            ('text', 'Text Submission'),
            ('file', 'File Upload'),
            ('url', 'URL Link'),
            ('code', 'Code Submission'),
        ],
        default='text'
    )
    
    allowed_file_types = models.JSONField(
        default=list,
        blank=True,
        help_text='List of allowed file extensions: ["pdf", "docx", "zip"]'
    )
    max_file_size_mb = models.IntegerField(default=10)
    
    # Rubric (optional)
    rubric = models.JSONField(
        default=dict,
        blank=True,
        help_text='Grading rubric as JSON'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title


# ==================== COURSE REVIEW MODEL ====================

class CourseReview(models.Model):
    """Student reviews for courses"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='reviews')
    student = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='course_reviews'
    )
    
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    review_text = models.TextField(blank=True)
    
    # Helpful votes
    helpful_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['course', 'student']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student.email} - {self.course.title} ({self.rating}★)"


# ==================== COURSE FAQ MODEL ====================

class CourseFAQ(models.Model):
    """Frequently asked questions for courses"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='faqs')
    
    question = models.CharField(max_length=300)
    answer = models.TextField()
    order = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['course', 'order']
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"
    
    def __str__(self):
        return f"{self.course.title} - {self.question}"


# ==================== LEARNING OBJECTIVE MODEL ====================

class LearningObjective(models.Model):
    """What students will learn in the course"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course, 
        on_delete=models.CASCADE, 
        related_name='learning_objectives'
    )
    
    objective = models.CharField(max_length=300)
    order = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['course', 'order']
    
    def __str__(self):
        return f"{self.course.title} - {self.objective}"


# ==================== PREREQUISITE MODEL ====================

class Prerequisite(models.Model):
    """Course prerequisites"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course, 
        on_delete=models.CASCADE, 
        related_name='prerequisites'
    )
    prerequisite_course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='required_for',
        null=True,
        blank=True
    )
    description = models.CharField(
        max_length=300,
        help_text="Text description if not a specific course"
    )
    is_required = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        if self.prerequisite_course:
            return f"{self.course.title} requires {self.prerequisite_course.title}"
        return f"{self.course.title} requires: {self.description}"


# ==================== INSTRUCTOR ANALYTICS MODEL ====================

class InstructorAnalytics(models.Model):
    """Daily analytics for instructors"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    instructor = models.ForeignKey(
        User, 
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'instructor'}
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    date = models.DateField()
    
    # Student metrics
    new_enrollments = models.IntegerField(default=0)
    active_students = models.IntegerField(default=0)
    completed_students = models.IntegerField(default=0)
    
    # Engagement metrics (from Phase 4)
    total_watch_time_minutes = models.IntegerField(default=0)
    lessons_completed = models.IntegerField(default=0)
    quizzes_taken = models.IntegerField(default=0)
    assignments_submitted = models.IntegerField(default=0)
    # Reviews
    new_reviews = models.IntegerField(default=0)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['instructor', 'course', 'date']
        ordering = ['-date']
        indexes = [
            models.Index(fields=['instructor', 'course', '-date']),
        ]
    
    def __str__(self):
        return f"{self.instructor.email} - {self.course.title} - {self.date}"


# ==================== NOTIFICATION MODEL ====================

class Notification(models.Model):
    """User notifications"""
    NOTIFICATION_TYPES = [
        # Student notifications
        ('enrollment_success', 'Enrollment Success'),
        ('lesson_unlocked', 'New Lesson Available'),
        ('quiz_graded', 'Quiz Graded'),
        ('assignment_graded', 'Assignment Graded'),
        ('certificate_earned', 'Certificate Earned'),
        ('course_completed', 'Course Completed'),
        ('deadline_reminder', 'Assignment Deadline Reminder'),
        
        # Instructor notifications
        ('new_enrollment', 'New Student Enrolled'),
        ('new_review', 'New Course Review'),
        ('assignment_submitted', 'New Assignment Submission'),
        ('course_approved', 'Course Approved'),
        ('course_rejected', 'Course Rejected'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    
    # Related objects (generic foreign key alternative)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, null=True, blank=True)
    related_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional data like quiz score, grade, etc."
    )
    
    # Delivery
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    send_email = models.BooleanField(default=True)
    email_sent = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.title}"
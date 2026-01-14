"""
Enrollment Serializers
"""
from rest_framework import serializers
from .models import (
    Enrollment, LessonProgress, QuizAttempt,
    AssignmentSubmission, Certificate, 
)
from apps.courses.models import Course, Lesson, Quiz, Assignment


# ==================== ENROLLMENT SERIALIZERS ====================

class EnrollmentListSerializer(serializers.ModelSerializer):
    """List view of enrollments"""
    course_title = serializers.CharField(source='course.title', read_only=True)
    course_thumbnail = serializers.URLField(source='course.thumbnail', read_only=True)
    instructor_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Enrollment
        fields = [
            'id', 'course', 'course_title', 'course_thumbnail',
            'instructor_name',
            'progress_percentage', 'status', 'enrolled_at',
            'last_accessed',
            'certificate_issued'
        ]
    
    def get_instructor_name(self, obj):
        return obj.course.instructor.get_full_name() or obj.course.instructor.email


class EnrollmentDetailSerializer(serializers.ModelSerializer):
    """Detailed enrollment view with progress"""
    course_title = serializers.CharField(source='course.title', read_only=True)
    course_description = serializers.CharField(source='course.description', read_only=True)
    instructor_name = serializers.SerializerMethodField()
    total_lessons = serializers.SerializerMethodField()
    days_since_enrollment = serializers.ReadOnlyField()
    
    class Meta:
        model = Enrollment
        fields = [
           'id', 'course', 'course_title', 'course_description',
           'instructor_name',
            'progress_percentage',
           'lessons_completed', 'quizzes_passed', 'assignments_submitted',
           'current_lesson',
           'status', 'enrolled_at', 'completed_at',
           'last_accessed',
           'certificate_issued', 'certificate_issued_at',
           'total_time_spent_seconds', 'completion_time_days',
           'days_since_enrollment',
           'total_lessons'
]

    
    def get_instructor_name(self, obj):
        return obj.course.instructor.get_full_name() or obj.course.instructor.email
    
    def get_total_lessons(self, obj):
        return obj.course.total_lessons


class EnrollmentCreateSerializer(serializers.Serializer):
    course = serializers.UUIDField()

    def validate_course(self, value):
        try:
            return Course.objects.get(id=value, is_published=True)
        except Course.DoesNotExist:
            raise serializers.ValidationError("Course not found or not published")

    def validate(self, data):
        student = self.context['request'].user
        course = data['course']

        if Enrollment.objects.filter(student=student, course=course).exists():
            raise serializers.ValidationError("You are already enrolled in this course")

        return data


# ==================== LESSON PROGRESS SERIALIZERS ====================

class LessonProgressSerializer(serializers.ModelSerializer):
    """Lesson progress tracking"""
    lesson_title = serializers.CharField(source='lesson.title', read_only=True)
    lesson_content_type = serializers.CharField(source='lesson.content_type', read_only=True)
    lesson_duration_minutes = serializers.IntegerField(source='lesson.duration_minutes', read_only=True)
    completion_percentage = serializers.ReadOnlyField()
    
    class Meta:
        model = LessonProgress
        fields = [
            'id', 'lesson', 'lesson_title', 'lesson_content_type',
            'lesson_duration_minutes', 'status', 'video_progress_seconds',
            'video_completed', 'time_spent_seconds', 'view_count',
            'first_accessed', 'last_accessed', 'completed_at',
            'notes', 'completion_percentage'
        ]
        read_only_fields = ['id', 'view_count', 'first_accessed']


class LessonProgressUpdateSerializer(serializers.ModelSerializer):
    """Update lesson progress"""
    class Meta:
        model = LessonProgress
        fields = ['video_progress_seconds', 'notes', 'status']


class CourseProgressSerializer(serializers.Serializer):
    """Overall course progress summary"""
    enrollment_id = serializers.UUIDField()
    progress_percentage = serializers.DecimalField(max_digits=5, decimal_places=2)
    lessons_completed = serializers.IntegerField()
    total_lessons = serializers.IntegerField()
    quizzes_passed = serializers.IntegerField()
    total_quizzes = serializers.IntegerField()
    assignments_submitted = serializers.IntegerField()
    total_assignments = serializers.IntegerField()
    time_spent_hours = serializers.DecimalField(max_digits=10, decimal_places=2)
    current_module = serializers.CharField()
    next_lesson = serializers.DictField()


# ==================== QUIZ ATTEMPT SERIALIZERS ====================

class QuizAttemptListSerializer(serializers.ModelSerializer):
    """List of quiz attempts"""
    quiz_title = serializers.CharField(source='quiz.title', read_only=True)
    
    class Meta:
        model = QuizAttempt
        fields = [
            'id', 'quiz', 'quiz_title', 'attempt_number',
            'started_at', 'submitted_at', 'time_taken_seconds',
            'score_percentage', 'passed', 'status'
        ]


class QuizAttemptDetailSerializer(serializers.ModelSerializer):
    """Detailed quiz attempt with answers"""
    quiz_title = serializers.CharField(source='quiz.title', read_only=True)
    quiz_passing_score = serializers.IntegerField(source='quiz.passing_score_percentage', read_only=True)
    time_remaining_seconds = serializers.ReadOnlyField()
    is_expired = serializers.ReadOnlyField()
    
    class Meta:
        model = QuizAttempt
        fields = [
            'id', 'quiz', 'quiz_title', 'quiz_passing_score',
            'attempt_number', 'started_at', 'submitted_at',
            'time_taken_seconds', 'expires_at', 'time_remaining_seconds',
            'is_expired', 'answers', 'total_points', 'earned_points',
            'score_percentage', 'passed', 'status', 'instructor_feedback'
        ]
        read_only_fields = ['attempt_number', 'expires_at']


class QuizSubmissionSerializer(serializers.Serializer):
    """Submit quiz answers"""
    answers = serializers.JSONField(
        help_text="""
        {
            "question_id_1": "Selected answer text",
            "question_id_2": "Option B",
            ...
        }
        """
    )
    
    def validate_answers(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Answers must be a dictionary")
        if not value:
            raise serializers.ValidationError("Cannot submit empty answers")
        return value


# ==================== ASSIGNMENT SUBMISSION SERIALIZERS ====================

class AssignmentSubmissionListSerializer(serializers.ModelSerializer):
    """List of assignment submissions"""
    assignment_title = serializers.CharField(source='assignment.title', read_only=True)
    assignment_max_score = serializers.IntegerField(source='assignment.max_score', read_only=True)
    final_grade = serializers.ReadOnlyField()
    
    class Meta:
        model = AssignmentSubmission
        fields = [
            'id', 'assignment', 'assignment_title', 'assignment_max_score',
            'submitted_at', 'is_late', 'grade', 'percentage',
            'final_grade', 'status', 'graded_at'
        ]


class AssignmentSubmissionDetailSerializer(serializers.ModelSerializer):
    """Detailed assignment submission"""
    assignment_title = serializers.CharField(source='assignment.title', read_only=True)
    assignment_description = serializers.CharField(source='assignment.description', read_only=True)
    assignment_max_score = serializers.IntegerField(source='assignment.max_score', read_only=True)
    due_date = serializers.DateTimeField(source='assignment.due_date', read_only=True)
    graded_by_name = serializers.SerializerMethodField()
    final_grade = serializers.ReadOnlyField()
    
    class Meta:
        model = AssignmentSubmission
        fields = [
            'id', 'assignment', 'assignment_title', 'assignment_description',
            'assignment_max_score', 'due_date', 'submission_type',
            'submission_content', 'submission_url', 'file_name',
            'file_size_mb', 'submitted_at', 'is_late',
            'late_penalty_applied', 'grade', 'max_score', 'percentage',
            'final_grade', 'feedback', 'rubric_scores', 'graded_by',
            'graded_by_name', 'graded_at', 'status', 'revision_number'
        ]
        read_only_fields = ['is_late', 'graded_by', 'graded_at']
    
    def get_graded_by_name(self, obj):
        if obj.graded_by:
            return obj.graded_by.get_full_name() or obj.graded_by.email
        return None


class AssignmentSubmissionCreateSerializer(serializers.ModelSerializer):
    """Create/submit assignment"""
    class Meta:
        model = AssignmentSubmission
        fields = [
            'assignment', 'submission_type', 'submission_content',
            'submission_url', 'file_name', 'file_size_mb'
        ]
    
    def validate(self, data):
        submission_type = data.get('submission_type')
        
        if submission_type == 'text' and not data.get('submission_content'):
            raise serializers.ValidationError("Text submission requires submission_content")
        
        if submission_type == 'file' and not data.get('submission_url'):
            raise serializers.ValidationError("File submission requires submission_url")
        
        if submission_type == 'url' and not data.get('submission_url'):
            raise serializers.ValidationError("URL submission requires submission_url")
        
        if submission_type == 'code' and not data.get('submission_content'):
            raise serializers.ValidationError("Code submission requires submission_content")
        
        return data


class AssignmentGradeSerializer(serializers.Serializer):
    """Grade an assignment (instructor use)"""
    grade = serializers.DecimalField(max_digits=6, decimal_places=2)
    feedback = serializers.CharField(required=False, allow_blank=True)
    rubric_scores = serializers.JSONField(required=False)
    
    def validate_grade(self, value):
        if value < 0:
            raise serializers.ValidationError("Grade cannot be negative")
        return value


# ==================== CERTIFICATE SERIALIZERS ====================

class CertificateSerializer(serializers.ModelSerializer):
    """Certificate details"""
    student_name = serializers.SerializerMethodField()
    course_title = serializers.CharField(source='enrollment.course.title', read_only=True)
    instructor_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Certificate
        fields = [
            'id', 'certificate_number', 'student_name', 'course_title',
            'instructor_name', 'pdf_url', 'verification_code',
            'is_revoked', 'issued_at', 'completion_time_days',
            'final_grade'
        ]
    
    def get_student_name(self, obj):
        return obj.enrollment.student.get_full_name() or obj.enrollment.student.email
    
    def get_instructor_name(self, obj):
        instructor = obj.enrollment.course.instructor
        return instructor.get_full_name() or instructor.email




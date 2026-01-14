"""
Enrollment API Views
"""
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404

from .models import (
    Enrollment, LessonProgress, QuizAttempt, 
    AssignmentSubmission, Certificate
)
from .serializers import (
    EnrollmentListSerializer, EnrollmentDetailSerializer,
    EnrollmentCreateSerializer, LessonProgressSerializer,
    LessonProgressUpdateSerializer, CourseProgressSerializer,
    QuizAttemptListSerializer, QuizAttemptDetailSerializer,
    QuizSubmissionSerializer, AssignmentSubmissionListSerializer,
    AssignmentSubmissionDetailSerializer, AssignmentSubmissionCreateSerializer,
    AssignmentGradeSerializer, CertificateSerializer,
)
from . import services, selectors
from apps.courses.models import Course, Lesson, Quiz, Assignment
from apps.accounts.permissions import IsStudent, IsInstructor


# ==================== ENROLLMENT VIEWSET ====================

class EnrollmentViewSet(viewsets.ModelViewSet):
    """
    Student enrollments in courses
    """
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'student':
            return Enrollment.objects.filter(student=user).select_related('course', 'course__instructor')
        elif user.role == 'instructor':
            return Enrollment.objects.filter(course__instructor=user).select_related('student', 'course')
        return Enrollment.objects.none()
    
    def get_serializer_class(self):
        if self.action == 'list':
            return EnrollmentListSerializer
        elif self.action == 'create':
            return EnrollmentCreateSerializer
        return EnrollmentDetailSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        course = serializer.validated_data['course']

        try:
            enrollment = services.create_free_enrollment(request.user, course)
            return Response(
                EnrollmentDetailSerializer(enrollment).data,
                status=status.HTTP_201_CREATED
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    
    @action(detail=True, methods=['get'])
    def progress(self, request, pk=None):
        """Get detailed progress for enrollment"""
        enrollment = self.get_object()
        progress_data = selectors.get_enrollment_progress(enrollment)
        return Response(progress_data)
    
    @action(detail=True, methods=['get'])
    def certificate(self, request, pk=None):
        """Get certificate if available"""
        enrollment = self.get_object()
        
        if not enrollment.certificate_issued:
            return Response(
                {"error": "Certificate not yet issued"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            certificate = enrollment.certificate
            serializer = CertificateSerializer(certificate)
            return Response(serializer.data)
        except Certificate.DoesNotExist:
            return Response(
                {"error": "Certificate not found"},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['delete'])
    def drop(self, request, pk=None):
        """Drop/unenroll from course"""
        enrollment = self.get_object()
        
        if enrollment.student != request.user:
            return Response(
                {"error": "Cannot drop another student's enrollment"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        enrollment.status = 'dropped'
        enrollment.dropped_at = timezone.now()
        enrollment.save()
        
        return Response({"message": "Successfully dropped from course"})


# ==================== LESSON PROGRESS VIEWSET ====================

class LessonProgressViewSet(viewsets.ModelViewSet):
    """
    Track progress through lessons
    """
    permission_classes = [IsAuthenticated, IsStudent]
    serializer_class = LessonProgressSerializer
    
    def get_queryset(self):
        enrollment_id = self.kwargs.get('enrollment_pk')
        return LessonProgress.objects.filter(
            enrollment_id=enrollment_id,
            enrollment__student=self.request.user
        ).select_related('lesson', 'lesson__module')
    
    @action(detail=True, methods=['post'])
    def start(self, request, enrollment_pk=None, pk=None):
        """Mark lesson as started"""
        progress = self.get_object()
        
        if progress.status == 'not_started':
            progress.status = 'in_progress'
            progress.first_accessed = timezone.now()
            progress.view_count += 1
            progress.save()
        
        return Response(LessonProgressSerializer(progress).data)
    
    @action(detail=True, methods=['post'])
    def complete(self, request, enrollment_pk=None, pk=None):
        """Mark lesson as completed"""
        progress = self.get_object()
        
        try:
            services.update_lesson_progress(
                progress.enrollment,
                progress.lesson,
                status='completed'
            )
            
            return Response(LessonProgressSerializer(progress).data)
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def track(self, request, enrollment_pk=None, pk=None):
        """Update video progress"""
        progress = self.get_object()
        
        video_progress = request.data.get('video_progress_seconds')
        notes = request.data.get('notes')
        
        if video_progress is not None:
            services.update_lesson_progress(
                progress.enrollment,
                progress.lesson,
                video_progress=video_progress,
                notes=notes
            )
        
        return Response(LessonProgressSerializer(progress).data)


# ==================== QUIZ ATTEMPT VIEWSET ====================

class QuizAttemptViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Quiz attempts and results
    """
    permission_classes = [IsAuthenticated, IsStudent]
    
    def get_queryset(self):
        enrollment_id = self.kwargs.get('enrollment_pk')
        return QuizAttempt.objects.filter(
            enrollment_id=enrollment_id,
            enrollment__student=self.request.user
        ).select_related('quiz')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return QuizAttemptListSerializer
        return QuizAttemptDetailSerializer
    
    @action(detail=False, methods=['post'])
    def start(self, request, enrollment_pk=None):
        """Start a new quiz attempt"""
        quiz_id = request.data.get('quiz_id')
        
        try:
            quiz = Quiz.objects.get(id=quiz_id)
            enrollment = Enrollment.objects.get(
                id=enrollment_pk,
                student=request.user
            )
            
            attempt = services.start_quiz_attempt(enrollment, quiz)
            
            return Response(
                QuizAttemptDetailSerializer(attempt).data,
                status=status.HTTP_201_CREATED
            )
        
        except (Quiz.DoesNotExist, Enrollment.DoesNotExist):
            return Response(
                {"error": "Quiz or enrollment not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def submit(self, request, enrollment_pk=None, pk=None):
        """Submit quiz answers for grading"""
        attempt = self.get_object()
        
        serializer = QuizSubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            graded_attempt = services.submit_quiz_attempt(
                attempt,
                serializer.validated_data['answers']
            )
            
            return Response(QuizAttemptDetailSerializer(graded_attempt).data)
        
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


# ==================== ASSIGNMENT SUBMISSION VIEWSET ====================

class AssignmentSubmissionViewSet(viewsets.ModelViewSet):
    """
    Assignment submissions
    """
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        enrollment_id = self.kwargs.get('enrollment_pk')
        user = self.request.user
        
        if user.role == 'student':
            # FIXED: Changed enrollment_pk to enrollment_id
            return AssignmentSubmission.objects.filter(
                enrollment_id=enrollment_id,
                enrollment__student=user
            ).select_related('assignment')
        elif user.role == 'instructor':
            return AssignmentSubmission.objects.filter(
                enrollment__course__instructor=user
            ).select_related('assignment', 'enrollment__student')
        
        return AssignmentSubmission.objects.none()
    
    def get_serializer_class(self):
        if self.action == 'list':
            return AssignmentSubmissionListSerializer
        elif self.action == 'create':
            return AssignmentSubmissionCreateSerializer
        return AssignmentSubmissionDetailSerializer
    
    def create(self, request, enrollment_pk=None):
        """Submit assignment"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            enrollment = Enrollment.objects.get(
                id=enrollment_pk,
                student=request.user
            )
            assignment = serializer.validated_data['assignment']
            
            submission = services.submit_assignment(
                enrollment,
                assignment,
                serializer.validated_data
            )
            
            return Response(
                AssignmentSubmissionDetailSerializer(submission).data,
                status=status.HTTP_201_CREATED
            )
        
        except Enrollment.DoesNotExist:
            return Response(
                {"error": "Enrollment not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsInstructor])
    def grade(self, request, enrollment_pk=None, pk=None):
        """Grade an assignment (instructor only)"""
        submission = self.get_object()
        
        serializer = AssignmentGradeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            graded_submission = services.grade_assignment(
                submission,
                grade=serializer.validated_data['grade'],
                feedback=serializer.validated_data.get('feedback', ''),
                rubric_scores=serializer.validated_data.get('rubric_scores'),
                graded_by=request.user
            )
            
            return Response(AssignmentSubmissionDetailSerializer(graded_submission).data)
        
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


# ==================== CERTIFICATE VERIFICATION ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def verify_certificate(request, verification_code):
    """Verify certificate authenticity (public endpoint)"""
    try:
        certificate = Certificate.objects.select_related(
            'enrollment__student',
            'enrollment__course'
        ).get(verification_code=verification_code)
        
        if certificate.is_revoked:
            return Response({
                "valid": False,
                "error": "Certificate has been revoked",
                "revocation_reason": certificate.revocation_reason
            })
        
        return Response({
            "valid": True,
            "certificate_number": certificate.certificate_number,
            "student_name": certificate.enrollment.student.get_full_name(),
            "course_title": certificate.enrollment.course.title,
            "instructor_name": certificate.enrollment.course.instructor.get_full_name(),
            "issued_at": certificate.issued_at,
            "completion_time_days": certificate.completion_time_days
        })
    
    except Certificate.DoesNotExist:
        return Response({
            "valid": False,
            "error": "Certificate not found"
        }, status=status.HTTP_404_NOT_FOUND)
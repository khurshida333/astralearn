from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from django.shortcuts import get_object_or_404

from .models import (
    StudentInsight, CourseInsight, InstructorInsight,
    PlatformInsight, InsightAlert
)
from .serializers import (
    StudentInsightSerializer, CourseInsightSerializer,
    InstructorInsightSerializer, PlatformInsightSerializer,
    InsightAlertSerializer, InsightGenerationRequestSerializer,
    InsightActionSerializer
)
from .services import InsightGenerationService
from apps.common.permissions import IsStudent, IsInstructor, IsAdmin
import uuid


class StudentInsightViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for student insights"""
    serializer_class = StudentInsightSerializer
    permission_classes = [permissions.IsAuthenticated, IsStudent]
    
    def get_queryset(self):
        return StudentInsight.objects.filter(
            student=self.request.user
        ).select_related('student', 'course').order_by('-generated_at')
    
    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate insights for current student"""
        task_id = InsightGenerationService.trigger_insight_generation(
            insight_type='student',
            target_id=request.user.id,
            days_back=30
        )
        
        if not task_id:
            return Response(
                {"error": "Failed to start insight generation"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        return Response({
            "message": "Insight generation started",
            "task_id": task_id,
            "status": "processing",
            "check_status": f"/api/insights/tasks/{task_id}/status/"
        })
    
    @action(detail=True, methods=['post'])
    def acknowledge(self, request, pk=None):
        """Acknowledge an insight"""
        insight = self.get_object()
        insight.acknowledged_at = timezone.now()
        insight.save()
        return Response({"status": "acknowledged"})
    
    @action(detail=True, methods=['post'])
    def action(self, request, pk=None):
        """Record action taken on insight"""
        insight = self.get_object()
        serializer = InsightActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        insight.action_completed = data['completed']
        insight.action_completed_at = timezone.now() if data['completed'] else None
        insight.metadata['action_notes'] = data.get('notes', '')
        insight.save()
        
        return Response({"status": "action recorded"})


class CourseInsightViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for course insights"""
    serializer_class = CourseInsightSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        queryset = CourseInsight.objects.select_related('course')
        
        if user.role == 'student':
            # Students can see insights for courses they're enrolled in
            from apps.enrollments.models import Enrollment
            enrolled_course_ids = Enrollment.objects.filter(
                student=user
            ).values_list('course_id', flat=True)
            queryset = queryset.filter(course_id__in=enrolled_course_ids)
        elif user.role == 'instructor':
            # Instructors can see insights for their courses
            queryset = queryset.filter(course__instructor=user)
        
        return queryset.order_by('-generated_at')
    
    @action(detail=False, methods=['post'], permission_classes=[IsInstructor | IsAdmin])
    def generate_for_course(self, request):
        """Generate insights for a specific course"""
        course_id = request.data.get('course_id')
        if not course_id:
            return Response(
                {"error": "course_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            course_uuid = uuid.UUID(course_id)
        except ValueError:
            return Response(
                {"error": "Invalid course ID format"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        task_id = InsightGenerationService.trigger_insight_generation(
            insight_type='course',
            target_id=course_uuid,
            days_back=30
        )
        
        if not task_id:
            return Response(
                {"error": "Failed to start insight generation"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        return Response({
            "message": "Course insight generation started",
            "task_id": task_id,
            "status": "processing",
            "check_status": f"/api/insights/tasks/{task_id}/status/"
        })


class InstructorInsightViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for instructor insights"""
    serializer_class = InstructorInsightSerializer
    permission_classes = [permissions.IsAuthenticated, IsInstructor]
    
    def get_queryset(self):
        return InstructorInsight.objects.filter(
            instructor=self.request.user
        ).select_related('instructor', 'course').order_by('-generated_at')
    
    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate insights for current instructor"""
        task_id = InsightGenerationService.trigger_insight_generation(
            insight_type='instructor',
            target_id=request.user.id,
            days_back=90
        )
        
        if not task_id:
            return Response(
                {"error": "Failed to start insight generation"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        return Response({
            "message": "Instructor insight generation started",
            "task_id": task_id,
            "status": "processing",
            "check_status": f"/api/insights/tasks/{task_id}/status/"
        })


class PlatformInsightViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for platform insights (admin only)"""
    serializer_class = PlatformInsightSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    
    def get_queryset(self):
        return PlatformInsight.objects.all().order_by('-generated_at')
    
    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate platform insights"""
        task_id = InsightGenerationService.trigger_insight_generation(
            insight_type='platform',
            days_back=30
        )
        
        if not task_id:
            return Response(
                {"error": "Failed to start insight generation"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        return Response({
            "message": "Platform insight generation started",
            "task_id": task_id,
            "status": "processing",
            "check_status": f"/api/insights/tasks/{task_id}/status/"
        })


class InsightAlertViewSet(viewsets.ModelViewSet):
    """ViewSet for insight alerts"""
    serializer_class = InsightAlertSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return InsightAlert.objects.filter(
            user=self.request.user
        ).select_related('user').order_by('-created_at')
    
    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all alerts as read"""
        InsightAlert.objects.filter(
            user=request.user, is_read=False
        ).update(
            is_read=True,
            read_at=timezone.now()
        )
        return Response({"message": "All alerts marked as read"})
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark a specific alert as read"""
        alert = self.get_object()
        alert.is_read = True
        alert.read_at = timezone.now()
        alert.save()
        return Response({"message": "Alert marked as read"})


class InsightGenerationView(APIView):
    """API endpoint for triggering insight generation"""
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    
    def post(self, request):
        serializer = InsightGenerationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        
        if data['insight_type'] == 'all':
            # Trigger daily insights generation
            from .tasks import generate_daily_insights
            task = generate_daily_insights.delay()
            
            return Response({
                "message": "Batch insight generation started",
                "task_id": task.id,
                "status": "processing",
                "check_status": f"/api/insights/tasks/{task.id}/status/"
            })
        else:
            # Generate specific insight type
            target_id = data.get('target_id')
            if not target_id and data['insight_type'] != 'platform':
                return Response(
                    {"error": "target_id is required for this insight type"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            target_uuid = uuid.UUID(target_id) if target_id else None
            
            task_id = InsightGenerationService.trigger_insight_generation(
                data['insight_type'],
                target_uuid,
                data['days_back']
            )
            
            if not task_id:
                return Response(
                    {"error": "Failed to trigger insight generation"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            return Response({
                "message": f"{data['insight_type']} insight generation started",
                "task_id": task_id,
                "status": "processing",
                "check_status": f"/api/insights/tasks/{task_id}/status/"
            })


from celery.result import AsyncResult
from config.celery import app as celery_app

class TaskStatusView(APIView):
    """Check status of a Celery task"""
    
    def get(self, request, task_id):
        try:
            task_result = AsyncResult(task_id, app=celery_app)
            
            response = {
                'task_id': task_id,
                'status': task_result.status,
                'ready': task_result.ready(),
                'successful': task_result.successful(),
                'failed': task_result.failed(),
            }
            
            if task_result.ready():
                response['result'] = task_result.result
                if task_result.failed():
                    response['error'] = str(task_result.result)
            
            return Response(response)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
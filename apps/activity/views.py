# ==================== views.py ====================
"""
Activity Tracking API Views
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
import uuid

from .models import UserActivity, UserSession, EngagementMetric
from .serializers import (
    UserActivitySerializer, UserSessionSerializer,
    EngagementMetricSerializer, ActivityTrackingSerializer,
    PageTrackingSerializer, VideoTrackingSerializer
)
from . import services, selectors
from apps.courses.models import Course, Lesson
from apps.enrollments.models import Enrollment


class ActivityViewSet(viewsets.ReadOnlyModelViewSet):
    """
    View user activities
    Read-only - activities are created via tracking endpoints
    """
    permission_classes = [IsAuthenticated]
    serializer_class = UserActivitySerializer
    
    def get_queryset(self):
        return UserActivity.objects.filter(
            user=self.request.user
        ).select_related('course', 'lesson')[:100]
    
    @action(detail=False, methods=['get'])
    def timeline(self, request):
        """Get activity timeline"""
        days = int(request.query_params.get('days', 30))
        timeline = selectors.get_user_activity_timeline(request.user, days=days)
        return Response(timeline)
    
    @action(detail=False, methods=['get'])
    def by_type(self, request):
        """Get activities grouped by type"""
        days = int(request.query_params.get('days', 30))
        by_type = selectors.get_activity_by_type(request.user, days=days)
        return Response(by_type)


class SessionViewSet(viewsets.ReadOnlyModelViewSet):
    """View user sessions"""
    permission_classes = [IsAuthenticated]
    serializer_class = UserSessionSerializer
    
    def get_queryset(self):
        return UserSession.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get session statistics"""
        days = int(request.query_params.get('days', 30))
        stats = selectors.get_session_statistics(request.user, days=days)
        return Response(stats)
    
    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get current active session"""
        session_id = request.session.session_key
        if not session_id:
            return Response({'error': 'No active session'}, status=404)
        
        session = UserSession.objects.filter(session_id=session_id).first()
        if not session:
            return Response({'error': 'Session not found'}, status=404)
        
        serializer = self.get_serializer(session)
        return Response(serializer.data)


class EngagementViewSet(viewsets.ReadOnlyModelViewSet):
    """View engagement metrics"""
    permission_classes = [IsAuthenticated]
    serializer_class = EngagementMetricSerializer
    
    def get_queryset(self):
        return EngagementMetric.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def trend(self, request):
        """Get engagement trend"""
        days = int(request.query_params.get('days', 30))
        trend = selectors.get_user_engagement_trend(request.user, days=days)
        return Response(trend)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get engagement summary"""
        days = int(request.query_params.get('days', 30))
        summary = selectors.get_user_engagement_summary(request.user, days=days)
        return Response(summary)


# ==================== TRACKING ENDPOINTS ====================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def track_activity(request):
    """
    Track a user activity
    
    POST /api/activity/track/
    {
        "activity_type": "lesson_start",
        "course_id": "uuid",
        "lesson_id": "uuid",
        "metadata": {},
        "duration_seconds": 0
    }
    """
    serializer = ActivityTrackingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    data = serializer.validated_data
    
    # Get session ID
    session_id = request.session.session_key
    if not session_id:
        request.session.create()
        session_id = request.session.session_key
    
    # Get related objects
    course = None
    lesson = None
    enrollment = None
    
    if data.get('course_id'):
        course = Course.objects.filter(id=data['course_id']).first()
    
    if data.get('lesson_id'):
        lesson = Lesson.objects.filter(id=data['lesson_id']).first()
    
    if data.get('enrollment_id'):
        enrollment = Enrollment.objects.filter(id=data['enrollment_id']).first()
    
    # Track activity
    activity = services.track_activity(
        user=request.user,
        activity_type=data['activity_type'],
        session_id=session_id,
        course=course,
        lesson=lesson,
        enrollment=enrollment,
        metadata=data.get('metadata', {}),
        duration_seconds=data.get('duration_seconds', 0),
        request=request
    )
    
    return Response(
        UserActivitySerializer(activity).data,
        status=status.HTTP_201_CREATED
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def track_page_view(request):
    """
    Track a page view
    
    POST /api/activity/track/page/
    {
        "url_path": "/courses/python-101",
        "page_title": "Python 101",
        "referrer": "/dashboard",
        "course_id": "uuid"
    }
    """
    serializer = PageTrackingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    data = serializer.validated_data
    
    session_id = request.session.session_key
    if not session_id:
        request.session.create()
        session_id = request.session.session_key
    
    # Get related objects
    course = None
    lesson = None
    
    if data.get('course_id'):
        course = Course.objects.filter(id=data['course_id']).first()
    
    if data.get('lesson_id'):
        lesson = Lesson.objects.filter(id=data['lesson_id']).first()
    
    page_view = services.track_page_view(
        url_path=data['url_path'],
        session_id=session_id,
        user=request.user,
        page_title=data.get('page_title', ''),
        referrer=data.get('referrer', ''),
        course=course,
        lesson=lesson,
        request=request
    )
    
    return Response({'success': True, 'page_view_id': str(page_view.id)})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def track_video(request):
    """
    Track video watching event
    
    POST /api/activity/track/video/
    {
        "lesson_id": "uuid",
        "event_type": "play",
        "video_position_seconds": 120,
        "video_duration_seconds": 600,
        "watch_session_id": "uuid",
        "playback_speed": 1.0
    }
    """
    serializer = VideoTrackingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    data = serializer.validated_data
    
    try:
        lesson = Lesson.objects.get(id=data['lesson_id'])
    except Lesson.DoesNotExist:
        return Response(
            {'error': 'Lesson not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    session_id = request.session.session_key
    if not session_id:
        request.session.create()
        session_id = request.session.session_key
    
    # Get enrollment
    enrollment = Enrollment.objects.filter(
        student=request.user,
        course=lesson.module.course
    ).first()
    
    event = services.track_video_event(
        user=request.user,
        lesson=lesson,
        event_type=data['event_type'],
        video_position_seconds=data['video_position_seconds'],
        video_duration_seconds=data['video_duration_seconds'],
        session_id=session_id,
        watch_session_id=data['watch_session_id'],
        enrollment=enrollment,
        playback_speed=data.get('playback_speed', 1.0)
    )
    
    return Response({'success': True, 'event_id': str(event.id)})

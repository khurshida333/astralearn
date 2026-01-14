
# ==================== views.py ====================
"""
Analytics API Views
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from datetime import timedelta

from apps.accounts.permissions import IsInstructor, IsAdminUser
from .models import (
    CourseAnalytics, LessonAnalytics, UserLearningAnalytics,
    InstructorAnalytics, PlatformAnalytics
)
from .serializers import (
    CourseAnalyticsSerializer, LessonAnalyticsSerializer,
    UserLearningAnalyticsSerializer, InstructorAnalyticsSerializer,
    PlatformAnalyticsSerializer
)
from . import selectors


class CourseAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Course analytics for instructors
    """
    serializer_class = CourseAnalyticsSerializer
    permission_classes = [IsAuthenticated, IsInstructor]
    
    def get_queryset(self):
        # Instructors can only see their own course analytics
        return CourseAnalytics.objects.filter(
            course__instructor=self.request.user
        ).select_related('course')
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get summary analytics for instructor's courses"""
        course_id = request.query_params.get('course_id')
        days = int(request.query_params.get('days', 30))
        
        if not course_id:
            return Response(
                {'error': 'course_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from apps.courses.models import Course
        try:
            course = Course.objects.get(id=course_id, instructor=request.user)
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        summary = selectors.get_course_performance_summary(course, days)
        return Response(summary)
    
    @action(detail=False, methods=['get'])
    def enrollment_trend(self, request):
        """Get enrollment trend for a course"""
        course_id = request.query_params.get('course_id')
        days = int(request.query_params.get('days', 90))
        
        if not course_id:
            return Response(
                {'error': 'course_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from apps.courses.models import Course
        try:
            course = Course.objects.get(id=course_id, instructor=request.user)
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        trend = selectors.get_course_enrollment_trend(course, days)
        return Response(trend)
    
    @action(detail=False, methods=['get'])
    def engagement(self, request):
        """Get engagement breakdown for a course"""
        course_id = request.query_params.get('course_id')
        days = int(request.query_params.get('days', 30))
        
        if not course_id:
            return Response(
                {'error': 'course_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from apps.courses.models import Course
        try:
            course = Course.objects.get(id=course_id, instructor=request.user)
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        engagement = selectors.get_course_engagement_breakdown(course, days)
        return Response(engagement)
    
    @action(detail=False, methods=['get'])
    def top_lessons(self, request):
        """Get top performing lessons in a course"""
        course_id = request.query_params.get('course_id')
        
        if not course_id:
            return Response(
                {'error': 'course_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from apps.courses.models import Course
        try:
            course = Course.objects.get(id=course_id, instructor=request.user)
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        lessons = selectors.get_top_performing_lessons(course)
        return Response(lessons)
    
    @action(detail=False, methods=['get'])
    def struggling_lessons(self, request):
        """Get lessons where students struggle"""
        course_id = request.query_params.get('course_id')
        
        if not course_id:
            return Response(
                {'error': 'course_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from apps.courses.models import Course
        try:
            course = Course.objects.get(id=course_id, instructor=request.user)
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        lessons = selectors.get_struggling_lessons(course)
        return Response(lessons)
    
    @action(detail=False, methods=['get'])
    def at_risk_students(self, request):
        """Identify students at risk of dropping out"""
        course_id = request.query_params.get('course_id')
        
        if not course_id:
            return Response(
                {'error': 'course_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from apps.courses.models import Course
        try:
            course = Course.objects.get(id=course_id, instructor=request.user)
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        students = selectors.identify_at_risk_students(course)
        return Response(students)


class StudentAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Learning analytics for students (their own data)
    """
    serializer_class = UserLearningAnalyticsSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # Students can only see their own analytics
        return UserLearningAnalytics.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def progress(self, request):
        """Get learning progress overview"""
        progress = selectors.get_student_progress_overview(request.user)
        return Response(progress)
    
    @action(detail=False, methods=['get'])
    def performance(self, request):
        """Get performance metrics"""
        days = int(request.query_params.get('days', 30))
        metrics = selectors.get_student_performance_metrics(request.user, days)
        return Response(metrics)
    
    @action(detail=False, methods=['get'])
    def learning_path(self, request):
        """Get learning journey with milestones"""
        journey = selectors.get_student_learning_path(request.user)
        return Response(journey)


class InstructorAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Instructor dashboard analytics
    """
    serializer_class = InstructorAnalyticsSerializer
    permission_classes = [IsAuthenticated, IsInstructor]
    
    def get_queryset(self):
        return InstructorAnalytics.objects.filter(instructor=self.request.user)
    
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Get complete instructor dashboard"""
        month_param = request.query_params.get('month')
        
        if month_param:
            from datetime import datetime
            month = datetime.strptime(month_param, '%Y-%m').date()
        else:
            month = timezone.now().date().replace(day=1)
        
        dashboard = selectors.get_instructor_dashboard(request.user, month)
        
        if not dashboard:
            return Response(
                {'error': 'No analytics available for this period'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        return Response(dashboard)
    
    @action(detail=False, methods=['get'])
    def student_insights(self, request):
        """Get insights about students"""
        days = int(request.query_params.get('days', 30))
        insights = selectors.get_instructor_student_insights(request.user, days)
        return Response(insights)


class PlatformAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Platform-wide analytics (admin only)
    """
    serializer_class = PlatformAnalyticsSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]
    queryset = PlatformAnalytics.objects.all()
    
    @action(detail=False, methods=['get'])
    def overview(self, request):
        """Get platform overview"""
        days = int(request.query_params.get('days', 30))
        overview = selectors.get_platform_overview(days)
        return Response(overview)
    
    @action(detail=False, methods=['get'])
    def growth(self, request):
        """Get growth metrics"""
        months = int(request.query_params.get('months', 6))
        growth = selectors.get_growth_metrics(months)
        return Response(growth)
    
    @action(detail=False, methods=['get'])
    def popular_categories(self, request):
        """Get popular categories"""
        categories = selectors.get_popular_categories()
        return Response(categories)

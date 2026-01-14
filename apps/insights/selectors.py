"""
Selector functions for querying insights data
"""
from django.db.models import Q, Count, Avg, Subquery, OuterRef
from django.utils import timezone
from datetime import timedelta, datetime
from typing import List, Dict, Any, Optional
import uuid

from .models import (
    StudentInsight, CourseInsight, InstructorInsight,
    PlatformInsight, InsightAlert
)
from apps.accounts.models import User
from apps.courses.models import Course
from apps.enrollments.models import Enrollment


class InsightSelectors:
    """
    Selector functions for querying and filtering insights
    """
    
    @staticmethod
    def get_student_insights(
        student_id: uuid.UUID,
        insight_type: Optional[str] = None,
        priority: Optional[str] = None,
        category: Optional[str] = None,
        include_acknowledged: bool = False,
        days_back: int = 30
    ) -> List[StudentInsight]:
        """
        Get insights for a specific student with filtering
        """
        queryset = StudentInsight.objects.filter(
            student_id=student_id,
            generated_at__gte=timezone.now() - timedelta(days=days_back)
        ).select_related('student', 'course')
        
        if not include_acknowledged:
            queryset = queryset.filter(acknowledged_at__isnull=True)
        
        if insight_type:
            queryset = queryset.filter(insight_type=insight_type)
        
        if priority:
            queryset = queryset.filter(priority=priority)
        
        if category:
            queryset = queryset.filter(category=category)
        
        return queryset.order_by('-priority', '-generated_at')
    
    @staticmethod
    def get_course_insights(
        course_id: uuid.UUID,
        insight_type: Optional[str] = None,
        priority: Optional[str] = None,
        days_back: int = 30
    ) -> List[CourseInsight]:
        """
        Get insights for a specific course
        """
        queryset = CourseInsight.objects.filter(
            course_id=course_id,
            generated_at__gte=timezone.now() - timedelta(days=days_back)
        ).select_related('course')
        
        if insight_type:
            queryset = queryset.filter(insight_type=insight_type)
        
        if priority:
            queryset = queryset.filter(priority=priority)
        
        return queryset.order_by('-priority', '-generated_at')
    
    @staticmethod
    def get_instructor_insights(
        instructor_id: uuid.UUID,
        include_acknowledged: bool = False,
        days_back: int = 90
    ) -> List[InstructorInsight]:
        """
        Get insights for an instructor
        """
        queryset = InstructorInsight.objects.filter(
            instructor_id=instructor_id,
            generated_at__gte=timezone.now() - timedelta(days=days_back)
        ).select_related('instructor', 'course')
        
        if not include_acknowledged:
            queryset = queryset.filter(acknowledged_at__isnull=True)
        
        return queryset.order_by('-priority', '-generated_at')
    
    @staticmethod
    def get_high_priority_insights(
        user: User,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get high priority insights for a user's dashboard
        """
        insights = []
        
        if user.role == 'student':
            student_insights = StudentInsight.objects.filter(
                student=user,
                priority__in=['high', 'critical'],
                acknowledged_at__isnull=True,
                generated_at__gte=timezone.now() - timedelta(days=7)
            ).select_related('course')[:limit]
            
            for insight in student_insights:
                insights.append({
                    'type': 'student',
                    'id': insight.id,
                    'title': insight.title,
                    'description': insight.description[:100] + '...' if len(insight.description) > 100 else insight.description,
                    'priority': insight.priority,
                    'insight_type': insight.insight_type,
                    'course_title': insight.course.title if insight.course else None,
                    'generated_at': insight.generated_at,
                    'action': insight.action
                })
        
        elif user.role == 'instructor':
            # Get instructor insights
            instructor_insights = InstructorInsight.objects.filter(
                instructor=user,
                priority__in=['high', 'critical'],
                acknowledged_at__isnull=True,
                generated_at__gte=timezone.now() - timedelta(days=7)
            ).select_related('course')[:limit//2]
            
            for insight in instructor_insights:
                insights.append({
                    'type': 'instructor',
                    'id': insight.id,
                    'title': insight.title,
                    'description': insight.description[:100] + '...' if len(insight.description) > 100 else insight.description,
                    'priority': insight.priority,
                    'insight_type': insight.insight_type,
                    'course_title': insight.course.title if insight.course else None,
                    'generated_at': insight.generated_at,
                    'action': insight.action
                })
            
            # Get course insights for instructor's courses
            course_ids = Course.objects.filter(instructor=user).values_list('id', flat=True)
            course_insights = CourseInsight.objects.filter(
                course_id__in=course_ids,
                priority__in=['high', 'critical'],
                generated_at__gte=timezone.now() - timedelta(days=7)
            ).select_related('course')[:limit//2]
            
            for insight in course_insights:
                insights.append({
                    'type': 'course',
                    'id': insight.id,
                    'title': insight.title,
                    'description': insight.description[:100] + '...' if len(insight.description) > 100 else insight.description,
                    'priority': insight.priority,
                    'insight_type': insight.insight_type,
                    'course_title': insight.course.title,
                    'generated_at': insight.generated_at,
                    'action': insight.action
                })
        
        elif user.role == 'admin':
            # Get platform insights
            platform_insights = PlatformInsight.objects.filter(
                priority__in=['high', 'critical'],
                generated_at__gte=timezone.now() - timedelta(days=7)
            )[:limit//2]
            
            for insight in platform_insights:
                insights.append({
                    'type': 'platform',
                    'id': insight.id,
                    'title': insight.title,
                    'description': insight.description[:100] + '...' if len(insight.description) > 100 else insight.description,
                    'priority': insight.priority,
                    'insight_type': insight.insight_type,
                    'audience': insight.audience,
                    'generated_at': insight.generated_at,
                    'action': insight.action
                })
            
            # Get critical student insights
            critical_student_insights = StudentInsight.objects.filter(
                priority='critical',
                acknowledged_at__isnull=True,
                generated_at__gte=timezone.now() - timedelta(days=3)
            ).select_related('student', 'course')[:limit//2]
            
            for insight in critical_student_insights:
                insights.append({
                    'type': 'student',
                    'id': insight.id,
                    'title': insight.title,
                    'description': f"{insight.student.email}: {insight.description[:80]}...",
                    'priority': insight.priority,
                    'insight_type': insight.insight_type,
                    'course_title': insight.course.title if insight.course else None,
                    'generated_at': insight.generated_at,
                    'action': insight.action
                })
        
        # Sort by priority and recency
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        insights.sort(key=lambda x: (priority_order[x['priority']], x['generated_at']), reverse=True)
        
        return insights[:limit]
    
    @staticmethod
    def get_insight_statistics(
        user: User,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """
        Get statistics about insights for a user
        """
        stats = {}
        
        if user.role == 'student':
            student_insights = StudentInsight.objects.filter(
                student=user,
                generated_at__gte=timezone.now() - timedelta(days=days_back)
            )
            
            stats = {
                'total': student_insights.count(),
                'by_type': dict(student_insights.values_list('insight_type').annotate(count=Count('id'))),
                'by_priority': dict(student_insights.values_list('priority').annotate(count=Count('id'))),
                'acknowledged': student_insights.filter(acknowledged_at__isnull=False).count(),
                'action_completed': student_insights.filter(action_completed=True).count(),
                'critical_count': student_insights.filter(priority='critical').count(),
            }
        
        elif user.role == 'instructor':
            # Instructor insights
            instructor_insights = InstructorInsight.objects.filter(
                instructor=user,
                generated_at__gte=timezone.now() - timedelta(days=days_back)
            )
            
            # Course insights for instructor's courses
            course_ids = Course.objects.filter(instructor=user).values_list('id', flat=True)
            course_insights = CourseInsight.objects.filter(
                course_id__in=course_ids,
                generated_at__gte=timezone.now() - timedelta(days=days_back)
            )
            
            stats = {
                'instructor_insights': {
                    'total': instructor_insights.count(),
                    'by_type': dict(instructor_insights.values_list('insight_type').annotate(count=Count('id'))),
                    'critical': instructor_insights.filter(priority='critical').count(),
                },
                'course_insights': {
                    'total': course_insights.count(),
                    'by_type': dict(course_insights.values_list('insight_type').annotate(count=Count('id'))),
                    'critical': course_insights.filter(priority='critical').count(),
                }
            }
        
        elif user.role == 'admin':
            # Platform insights
            platform_insights = PlatformInsight.objects.filter(
                generated_at__gte=timezone.now() - timedelta(days=days_back)
            )
            
            # All critical insights
            critical_insights = StudentInsight.objects.filter(
                priority='critical',
                generated_at__gte=timezone.now() - timedelta(days=days_back)
            ).count()
            
            stats = {
                'platform_insights': platform_insights.count(),
                'critical_insights_total': critical_insights,
                'insights_by_audience': dict(platform_insights.values_list('audience').annotate(count=Count('id'))),
                'recent_alerts': InsightAlert.objects.filter(
                    created_at__gte=timezone.now() - timedelta(days=7)
                ).count(),
            }
        
        return stats
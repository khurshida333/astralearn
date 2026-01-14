"""
Service layer for generating and managing insights - WITH CELERY INTEGRATION
"""
from django.db.models import Q, Count, Avg, Sum, F, DecimalField, ExpressionWrapper
from django.db import transaction
from django.utils import timezone
from datetime import timedelta, datetime
from typing import Dict, List, Any, Optional, Tuple
from decimal import Decimal
import uuid
import logging

from apps.insights.models import (
    StudentInsight, CourseInsight, InstructorInsight, 
    PlatformInsight, InsightAlert
)
from apps.insights.rules import InsightRules
from apps.analytics.models import (
    UserLearningAnalytics, CourseAnalytics, InstructorAnalytics,
    PlatformAnalytics, LessonAnalytics
)
from apps.activity.models import UserActivity, EngagementMetric
from apps.enrollments.models import Enrollment, LessonProgress
from apps.courses.models import Course
from apps.accounts.models import User

logger = logging.getLogger(__name__)


class InsightService:
    """
    Service for generating and managing insights
    """
    
    @staticmethod
    def generate_student_insights(student_id: uuid.UUID, days_back: int = 30) -> List[Dict[str, Any]]:
        """
        Generate insights for a specific student
        """
        try:
            student = User.objects.get(id=student_id, role='student')
        except User.DoesNotExist:
            return []
        
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days_back)
        
        # Get student's analytics
        analytics = UserLearningAnalytics.objects.filter(
            user=student,
            week_start_date__gte=start_date
        ).order_by('-week_start_date')
        
        if not analytics.exists():
            return []
        
        latest = analytics.first()
        
        # Get engagement metrics
        engagement = EngagementMetric.objects.filter(
            user=student,
            date__gte=start_date
        ).aggregate(
            avg_engagement=Avg('engagement_score'),
            total_time=Sum('total_time_seconds'),
            avg_active_days=Avg('sessions_count')
        )
        
        # Get activity data
        last_activity = UserActivity.objects.filter(
            user=student
        ).order_by('-timestamp').first()
        
        days_since_last_activity = 0
        if last_activity:
            days_since_last_activity = (end_date - last_activity.timestamp).days
        
        # Apply rules
        is_at_risk, risk_reason, risk_score = InsightRules.identify_at_risk_student(
            login_days_last_week=latest.login_days,
            progress_last_week=latest.completion_velocity,
            average_engagement=engagement['avg_engagement'] or Decimal('0'),
            days_since_last_activity=days_since_last_activity
        )
        
        engagement_level = InsightRules.calculate_engagement_level(
            engagement_score=latest.engagement_score,
            last_active_days=days_since_last_activity
        )
        
        insights = []
        
        # Risk insight
        if is_at_risk:
            insights.append({
                "type": "danger",
                "title": "At Risk of Dropping Out",
                "message": risk_reason,
                "priority": "high",
                "action": "intervene",
                "data": {
                    "risk_score": risk_score,
                    "engagement_level": engagement_level,
                    "days_since_activity": days_since_last_activity
                }
            })
        
        # Engagement insight
        if engagement_level == "low":
            insights.append({
                "type": "warning",
                "title": "Low Engagement",
                "message": "Student shows low engagement with course material.",
                "priority": "medium",
                "action": "increase_engagement",
                "data": {
                    "engagement_score": latest.engagement_score,
                    "weekly_login_days": latest.login_days
                }
            })
        
        # Progress insight
        if latest.completion_velocity < 10:
            insights.append({
                "type": "warning",
                "title": "Slow Progress",
                "message": f"Progress rate is {latest.completion_velocity}%/week. Student may need additional support.",
                "priority": "medium",
                "action": "provide_support",
                "data": {
                    "progress_rate": float(latest.completion_velocity),
                    "lessons_completed_week": latest.lessons_completed
                }
            })
        
        return insights
    
    @staticmethod
    def generate_course_insights(course_id: uuid.UUID, days_back: int = 30) -> List[Dict[str, Any]]:
        """
        Generate insights for a specific course
        """
        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return []
        
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days_back)
        
        # Get course analytics
        analytics = CourseAnalytics.objects.filter(
            course=course,
            date__gte=start_date
        ).order_by('date')
        
        if not analytics.exists():
            return []
        
        # Calculate trends
        enrollment_trend = "stable"
        if analytics.count() > 1:
            enrollments = [a.new_enrollments for a in analytics]
            if enrollments[-1] > enrollments[0] * 1.2:
                enrollment_trend = "increasing"
            elif enrollments[-1] < enrollments[0] * 0.8:
                enrollment_trend = "decreasing"
        
        # Get aggregated metrics
        aggregated = analytics.aggregate(
            avg_completion=Avg('avg_completion_rate'),
            avg_rating=Avg('avg_rating'),
            total_dropouts=Sum('dropped_enrollments'),
            total_enrollments=Sum('new_enrollments'),
        )
        
        dropout_rate = 0
        if aggregated['total_enrollments'] and aggregated['total_enrollments'] > 0:
            dropout_rate = (aggregated['total_dropouts'] / aggregated['total_enrollments']) * 100
        
        # Get enrollment data for completion rate
        enrollments = Enrollment.objects.filter(
            course=course,
            enrolled_at__gte=start_date
        )
        total_enrollments = enrollments.count()
        completed_enrollments = enrollments.filter(status='completed').count()
        
        completion_rate = 0
        if total_enrollments > 0:
            completion_rate = (completed_enrollments / total_enrollments) * 100
        
        # Apply rules
        insights = InsightRules.generate_course_insights(
            completion_rate=Decimal(completion_rate),
            avg_rating=aggregated['avg_rating'] or Decimal('0'),
            dropout_rate=Decimal(dropout_rate),
            avg_time_to_complete=0,  # Would need actual data
            enrollment_trend=enrollment_trend
        )
        
        return insights
    
    @staticmethod
    def generate_instructor_insights(instructor_id: uuid.UUID, months_back: int = 3) -> List[Dict[str, Any]]:
        """
        Generate insights for an instructor
        """
        try:
            instructor = User.objects.get(id=instructor_id, role='instructor')
        except User.DoesNotExist:
            return []
        
        end_date = timezone.now()
        start_date = end_date - timedelta(days=months_back * 30)
        
        # Get instructor analytics
        analytics = InstructorAnalytics.objects.filter(
            instructor=instructor,
            month__gte=start_date
        ).order_by('month')
        
        if not analytics.exists():
            return []
        
        # Calculate trends
        latest = analytics.last()
        
        # Calculate student satisfaction from reviews
        from apps.courses.models import CourseReview
        reviews = CourseReview.objects.filter(
            course__instructor=instructor,
            created_at__gte=start_date
        ).aggregate(avg_rating=Avg('rating'))
        
        student_satisfaction = reviews['avg_rating'] or Decimal('0')
        
        # Calculate completion rate
        total_enrollments = Enrollment.objects.filter(
            course__instructor=instructor,
            enrolled_at__gte=start_date
        ).count()
        
        completed_enrollments = Enrollment.objects.filter(
            course__instructor=instructor,
            status='completed',
            enrolled_at__gte=start_date
        ).count()
        
        completion_rate = Decimal('0')
        if total_enrollments > 0:
            completion_rate = Decimal(completed_enrollments / total_enrollments * 100)
        
        # Apply rules
        insights = InsightRules.generate_instructor_insights(
            student_satisfaction=student_satisfaction,
            completion_rate=completion_rate,
            student_growth=Decimal('0'),  # Would need growth data
            response_time_hours=Decimal('24.0')  # Placeholder
        )
        
        return insights
    
    @staticmethod
    def generate_platform_insights(days_back: int = 30) -> List[Dict[str, Any]]:
        """
        Generate platform-level insights
        """
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days_back)
        
        # Get platform analytics
        analytics = PlatformAnalytics.objects.filter(
            date__gte=start_date
        ).order_by('date')
        
        if not analytics.exists():
            return []
        
        # Calculate trends
        active_users = [a.active_users for a in analytics]
        active_users_trend = "stable"
        if len(active_users) > 1:
            if active_users[-1] > active_users[0] * 1.1:
                active_users_trend = "increasing"
            elif active_users[-1] < active_users[0] * 0.9:
                active_users_trend = "decreasing"
        
        # Apply rules
        insights = InsightRules.generate_platform_insights(
            active_users_trend=active_users_trend,
            course_creation_rate=Decimal('0'),  # Would need actual data
            engagement_growth=Decimal('0'),  # Would need actual data
            support_tickets=0  # Placeholder
        )
        
        return insights
    
    @staticmethod
    @transaction.atomic
    def store_insights(insight_type: str, target_id: uuid.UUID, insights: List[Dict[str, Any]]) -> bool:
        """
        Store generated insights in the database
        """
        try:
            # Clear old insights for this target (keep last 30 days)
            cutoff_date = timezone.now() - timedelta(days=30)
            
            if insight_type == 'student':
                StudentInsight.objects.filter(
                    student_id=target_id,
                    generated_at__lt=cutoff_date
                ).delete()
                
                for insight in insights:
                    StudentInsight.objects.create(
                        student_id=target_id,
                        insight_type=insight['type'],
                        title=insight['title'],
                        description=insight['message'],
                        priority=insight['priority'],
                        action=insight.get('action'),
                        metadata=insight.get('data', {})
                    )
            
            elif insight_type == 'course':
                CourseInsight.objects.filter(
                    course_id=target_id,
                    generated_at__lt=cutoff_date
                ).delete()
                
                for insight in insights:
                    CourseInsight.objects.create(
                        course_id=target_id,
                        insight_type=insight['type'],
                        title=insight['title'],
                        description=insight['message'],
                        priority=insight['priority'],
                        action=insight.get('action'),
                        metadata=insight.get('data', {})
                    )
            
            elif insight_type == 'instructor':
                InstructorInsight.objects.filter(
                    instructor_id=target_id,
                    generated_at__lt=cutoff_date
                ).delete()
                
                for insight in insights:
                    InstructorInsight.objects.create(
                        instructor_id=target_id,
                        insight_type=insight['type'],
                        title=insight['title'],
                        description=insight['message'],
                        priority=insight['priority'],
                        action=insight.get('action'),
                        metadata=insight.get('data', {})
                    )
            
            elif insight_type == 'platform':
                PlatformInsight.objects.filter(
                    generated_at__lt=cutoff_date
                ).delete()
                
                for insight in insights:
                    PlatformInsight.objects.create(
                        insight_type=insight['type'],
                        title=insight['title'],
                        description=insight['message'],
                        priority=insight['priority'],
                        action=insight.get('action'),
                        metadata=insight.get('data', {})
                    )
            
            return True
            
        except Exception as e:
            logger.error(f"Error storing insights: {e}")
            return False
    
    @staticmethod
    def create_alert_for_insight(insight: Dict[str, Any], target_id: uuid.UUID, insight_type: str):
        """
        Create alert for critical insights
        """
        try:
            if insight.get('priority') not in ['critical', 'high']:
                return None
            
            # Determine who should receive the alert
            if insight_type == 'student':
                # Alert goes to student and instructor
                from apps.enrollments.models import Enrollment
                enrollments = Enrollment.objects.filter(
                    student_id=target_id,
                    status='active'
                ).select_related('course')
                
                for enrollment in enrollments:
                    InsightAlert.objects.create(
                        user=enrollment.course.instructor,
                        alert_type='student_risk',
                        title=f"Student Alert: {insight['title']}",
                        message=f"Student {enrollment.student.email}: {insight['message']}",
                        priority=insight['priority'],
                        related_object_type='student',
                        related_object_id=target_id
                    )
            
            elif insight_type == 'platform':
                # Alert goes to all admins
                admins = User.objects.filter(role='admin')
                for admin in admins:
                    InsightAlert.objects.create(
                        user=admin,
                        alert_type='platform_issue',
                        title=insight['title'],
                        message=insight['message'],
                        priority=insight['priority'],
                        related_object_type='platform'
                    )
            
            return True
            
        except Exception as e:
            logger.error(f"Error creating alert: {e}")
            return False


# CELERY TASK INTEGRATION
class InsightGenerationService:
    """
    Service for triggering insight generation via Celery
    """
    
    @staticmethod
    def trigger_insight_generation(insight_type: str, target_id: uuid.UUID = None, days_back: int = 30):
        """
        Trigger insight generation - will use Celery if available, otherwise synchronous
        """
        try:
            # Try to use Celery if installed
            from celery import current_app
            
            if insight_type == 'student':
                from apps.insights.tasks import generate_student_insights_task
                task = generate_student_insights_task.delay(str(target_id), days_back)
            elif insight_type == 'course':
                from apps.insights.tasks import generate_course_insights_task
                task = generate_course_insights_task.delay(str(target_id), days_back)
            elif insight_type == 'instructor':
                from apps.insights.tasks import generate_instructor_insights_task
                task = generate_instructor_insights_task.delay(str(target_id), days_back)
            elif insight_type == 'platform':
                from apps.insights.tasks import generate_platform_insights_task
                task = generate_platform_insights_task.delay(days_back)
            else:
                return None
            
            return task.id
            
        except ImportError:
            # Celery not available, run synchronously
            logger.warning("Celery not available, running synchronously")
            
            if insight_type == 'student':
                insights = InsightService.generate_student_insights(target_id, days_back)
                InsightService.store_insights('student', target_id, insights)
            elif insight_type == 'course':
                insights = InsightService.generate_course_insights(target_id, days_back)
                InsightService.store_insights('course', target_id, insights)
            elif insight_type == 'instructor':
                insights = InsightService.generate_instructor_insights(target_id, days_back)
                InsightService.store_insights('instructor', target_id, insights)
            elif insight_type == 'platform':
                insights = InsightService.generate_platform_insights(days_back)
                InsightService.store_insights('platform', uuid.uuid4(), insights)
            
            return "synchronous_complete"
            
        except Exception as e:
            logger.error(f"Error triggering insight generation: {e}")
            return None
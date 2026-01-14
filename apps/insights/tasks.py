"""
Celery tasks for insights app
"""
from celery import shared_task
from django.utils import timezone
import logging
import uuid
from apps.insights.services import InsightService
from apps.insights.models import InsightAlert
from apps.accounts.models import User

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def generate_student_insights_task(self, student_id: str, days_back: int = 30):
    """
    Async task to generate insights for a student
    """
    try:
        student_uuid = uuid.UUID(student_id)
        insights = InsightService.generate_student_insights(student_uuid, days_back)
        
        if insights:
            success = InsightService.store_insights('student', student_uuid, insights)
            
            # Create alerts for critical insights
            for insight in insights:
                if insight.get('priority') in ['critical', 'high']:
                    InsightService.create_alert_for_insight(insight, student_uuid, 'student')
            
            return {
                'success': success,
                'student_id': student_id,
                'insights_generated': len(insights),
                'critical_count': sum(1 for i in insights if i.get('priority') in ['critical', 'high']),
                'task_id': self.request.id
            }
        else:
            return {
                'success': True,
                'student_id': student_id,
                'insights_generated': 0,
                'message': 'No insights generated'
            }
            
    except Exception as e:
        logger.error(f"Error in generate_student_insights_task: {e}")
        return {'error': str(e), 'task_id': self.request.id}


@shared_task(bind=True)
def generate_course_insights_task(self, course_id: str, days_back: int = 30):
    """
    Async task to generate insights for a course
    """
    try:
        course_uuid = uuid.UUID(course_id)
        insights = InsightService.generate_course_insights(course_uuid, days_back)
        
        if insights:
            success = InsightService.store_insights('course', course_uuid, insights)
            
            # Create alerts for critical insights
            for insight in insights:
                if insight.get('priority') in ['critical', 'high']:
                    InsightService.create_alert_for_insight(insight, course_uuid, 'course')
            
            return {
                'success': success,
                'course_id': course_id,
                'insights_generated': len(insights),
                'task_id': self.request.id
            }
        else:
            return {
                'success': True,
                'course_id': course_id,
                'insights_generated': 0,
                'message': 'No insights generated'
            }
            
    except Exception as e:
        logger.error(f"Error in generate_course_insights_task: {e}")
        return {'error': str(e), 'task_id': self.request.id}


@shared_task(bind=True)
def generate_instructor_insights_task(self, instructor_id: str, months_back: int = 3):
    """
    Async task to generate insights for an instructor
    """
    try:
        instructor_uuid = uuid.UUID(instructor_id)
        insights = InsightService.generate_instructor_insights(instructor_uuid, months_back)
        
        if insights:
            success = InsightService.store_insights('instructor', instructor_uuid, insights)
            
            # Create alerts for critical insights
            for insight in insights:
                if insight.get('priority') in ['critical', 'high']:
                    InsightService.create_alert_for_insight(insight, instructor_uuid, 'instructor')
            
            return {
                'success': success,
                'instructor_id': instructor_id,
                'insights_generated': len(insights),
                'task_id': self.request.id
            }
        else:
            return {
                'success': True,
                'instructor_id': instructor_id,
                'insights_generated': 0,
                'message': 'No insights generated'
            }
            
    except Exception as e:
        logger.error(f"Error in generate_instructor_insights_task: {e}")
        return {'error': str(e), 'task_id': self.request.id}


@shared_task(bind=True)
def generate_platform_insights_task(self, days_back: int = 30):
    """
    Async task to generate platform insights
    """
    try:
        insights = InsightService.generate_platform_insights(days_back)
        
        if insights:
            success = InsightService.store_insights('platform', uuid.uuid4(), insights)
            
            # Create alerts for critical insights
            for insight in insights:
                if insight.get('priority') in ['critical', 'high']:
                    InsightService.create_alert_for_insight(insight, None, 'platform')
            
            return {
                'success': success,
                'insights_generated': len(insights),
                'timestamp': timezone.now().isoformat(),
                'task_id': self.request.id
            }
        else:
            return {
                'success': True,
                'insights_generated': 0,
                'message': 'No platform insights generated',
                'task_id': self.request.id
            }
            
    except Exception as e:
        logger.error(f"Error in generate_platform_insights_task: {e}")
        return {'error': str(e), 'task_id': self.request.id}


@shared_task
def generate_daily_insights():
    """
    Daily task to generate insights for all entities
    """
    from apps.accounts.models import User
    from apps.courses.models import Course
    
    logger.info("Starting daily insight generation")
    
    results = {
        'students': 0,
        'courses': 0,
        'instructors': 0,
        'platform': True,
        'timestamp': timezone.now().isoformat()
    }
    
    try:
        # Generate insights for at-risk students
        at_risk_students = User.objects.filter(
            role='student',
            last_login__lt=timezone.now() - timezone.timedelta(days=7)
        )[:10]  # Limit to 10 students for daily run
        
        for student in at_risk_students:
            generate_student_insights_task.delay(str(student.id), 30)
            results['students'] += 1
        
        # Generate insights for popular courses
        popular_courses = Course.objects.filter(
            is_published=True
        ).order_by('-total_enrollments')[:5]
        
        for course in popular_courses:
            generate_course_insights_task.delay(str(course.id), 30)
            results['courses'] += 1
        
        # Generate insights for active instructors
        active_instructors = User.objects.filter(
            role='instructor',
            last_login__gte=timezone.now() - timezone.timedelta(days=30)
        )[:5]
        
        for instructor in active_instructors:
            generate_instructor_insights_task.delay(str(instructor.id), 90)
            results['instructors'] += 1
        
        # Generate platform insights
        platform_task = generate_platform_insights_task.delay(30)
        
        logger.info(f"Daily insight generation queued: {results}")
        
        results['platform_task_id'] = platform_task.id
        return results
        
    except Exception as e:
        logger.error(f"Error in daily insight generation: {e}")
        results['error'] = str(e)
        return results


@shared_task
def cleanup_old_insights_task():
    """
    Clean up old insights
    """
    try:
        from django.db.models import Q
        from apps.insights.models import (
            StudentInsight, CourseInsight, 
            InstructorInsight, PlatformInsight
        )
        
        cutoff_date = timezone.now() - timezone.timedelta(days=90)
        alert_cutoff = timezone.now() - timezone.timedelta(days=30)
        
        deleted_count = 0
        
        # Delete old insights
        deleted_count += StudentInsight.objects.filter(
            Q(generated_at__lt=cutoff_date) &
            Q(priority__in=['low', 'medium']) &
            Q(action_completed=True)
        ).delete()[0]
        
        deleted_count += CourseInsight.objects.filter(
            generated_at__lt=cutoff_date,
            priority__in=['low', 'medium']
        ).delete()[0]
        
        deleted_count += InstructorInsight.objects.filter(
            generated_at__lt=cutoff_date,
            priority__in=['low', 'medium']
        ).delete()[0]
        
        deleted_count += PlatformInsight.objects.filter(
            generated_at__lt=cutoff_date,
            priority__in=['low', 'medium']
        ).delete()[0]
        
        # Clean up old alerts
        deleted_count += InsightAlert.objects.filter(
            created_at__lt=alert_cutoff,
            is_read=True
        ).delete()[0]
        
        logger.info(f"Cleaned up {deleted_count} old insights and alerts")
        
        return {
            'success': True,
            'deleted_count': deleted_count,
            'cutoff_date': cutoff_date.isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error cleaning up old insights: {e}")
        return {'error': str(e)}
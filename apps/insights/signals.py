"""
Django signals for insights app
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from apps.accounts.models import User
from apps.courses.models import Course, CourseReview
from apps.enrollments.models import Enrollment
from apps.activity.models import UserActivity
from .models import InsightAlert
from .services import InsightService
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=UserActivity)
def detect_at_risk_student_activity(sender, instance, created, **kwargs):
    """
    Detect at-risk student based on activity patterns
    """
    if not created or instance.user.role != 'student':
        return
    
    # Check if student hasn't logged in for 7 days
    from django.db.models import Max
    last_activity = UserActivity.objects.filter(
        user=instance.user,
        activity_type='login'
    ).aggregate(last_login=Max('timestamp'))['last_login']
    
    if last_activity:
        days_since_login = (timezone.now() - last_activity).days
        if days_since_login >= 7:
            # Create alert for instructor
            enrollments = Enrollment.objects.filter(
                student=instance.user,
                status='active'
            ).select_related('course')
            
            for enrollment in enrollments:
                alert = InsightAlert.objects.create(
                    user=enrollment.course.instructor,
                    alert_type='student_risk',
                    title=f"Student At Risk: {instance.user.email}",
                    message=f"{instance.user.email} hasn't logged in for {days_since_login} days. "
                           f"They are enrolled in your course '{enrollment.course.title}'.",
                    priority='medium',
                    related_object_type='student',
                    related_object_id=instance.user.id
                )
                logger.info(f"Created at-risk alert for student {instance.user.email}")


@receiver(post_save, sender=CourseReview)
def analyze_course_review_insight(sender, instance, created, **kwargs):
    """
    Analyze course reviews for insights
    """
    if not created:
        return
    
    # If rating is low (1-2 stars), create alert for instructor
    if instance.rating <= 2:
        alert = InsightAlert.objects.create(
            user=instance.course.instructor,
            alert_type='course_issue',
            title=f"Low Rating for {instance.course.title}",
            message=f"Student gave {instance.rating} stars to your course '{instance.course.title}'. "
                   f"Review: {instance.review_text[:200]}...",
            priority='medium',
            related_object_type='course',
            related_object_id=instance.course.id
        )
        
        # Also trigger insight generation for this course
        from .tasks import generate_insights_async
        generate_insights_async.delay('course', str(instance.course.id), 30)


@receiver(post_save, sender=Enrollment)
def analyze_enrollment_patterns(sender, instance, created, **kwargs):
    """
    Analyze enrollment patterns for insights
    """
    if not created:
        return
    
    # Check if this is a new enrollment for a course with low completion rate
    from django.db.models import Count, Q
    course_stats = Enrollment.objects.filter(
        course=instance.course
    ).aggregate(
        total=Count('id'),
        completed=Count('id', filter=Q(status='
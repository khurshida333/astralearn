from django.db import transaction
from django.utils import timezone
from decimal import Decimal

from .models import Course, InstructorEarnings, Notification


@transaction.atomic
def approve_course(course: Course, admin_user):
    course.approval_status = 'approved'
    course.reviewed_by = admin_user
    course.reviewed_at = timezone.now()
    course.save()

    Notification.objects.create(
        user=course.instructor,
        notification_type='course_approved',
        title='Course Approved',
        message=f'Your course "{course.title}" has been approved.',
        course=course
    )


@transaction.atomic
def reject_course(course: Course, admin_user, reason: str):
    course.approval_status = 'rejected'
    course.rejection_reason = reason
    course.reviewed_by = admin_user
    course.reviewed_at = timezone.now()
    course.save()

    Notification.objects.create(
        user=course.instructor,
        notification_type='course_rejected',
        title='Course Rejected',
        message=reason,
        course=course
    )



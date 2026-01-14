from django.db.models import Avg, Count
from .models import Course, Category, InstructorAnalytics, Notification


def get_published_courses():
    return Course.objects.filter(
        is_published=True,
        approval_status='approved'
    ).select_related('category', 'instructor')


def get_courses_by_category(category_slug):
    return Course.objects.filter(
        category__slug=category_slug,
        is_published=True
    )


def get_instructor_dashboard_stats(instructor):
    return {
        "total_courses": Course.objects.filter(instructor=instructor).count(),
        "published_courses": Course.objects.filter(
            instructor=instructor, is_published=True
        ).count(),
        "average_rating": Course.objects.filter(
            instructor=instructor
        ).aggregate(avg=Avg('average_rating'))['avg'],
    }


def get_unread_notifications(user):
    return Notification.objects.filter(user=user, is_read=False)


def get_top_categories(limit=5):
    return Category.objects.annotate(
        course_count=Count('courses')
    ).order_by('-course_count')[:limit]

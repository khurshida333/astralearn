
# ==================== urls.py ====================
"""
Analytics URLs
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CourseAnalyticsViewSet, StudentAnalyticsViewSet,
    InstructorAnalyticsViewSet, PlatformAnalyticsViewSet
)

router = DefaultRouter()
router.register('courses', CourseAnalyticsViewSet, basename='course-analytics')
router.register('students', StudentAnalyticsViewSet, basename='student-analytics')
router.register('instructors', InstructorAnalyticsViewSet, basename='instructor-analytics')
router.register('platform', PlatformAnalyticsViewSet, basename='platform-analytics')

urlpatterns = router.urls
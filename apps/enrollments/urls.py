"""
Enrollment URL Configuration
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers

from .views import (
    EnrollmentViewSet, LessonProgressViewSet,
    QuizAttemptViewSet, AssignmentSubmissionViewSet,
    verify_certificate
)

# Main router
router = DefaultRouter()
router.register(r'enrollments', EnrollmentViewSet, basename='enrollment')

# Nested routers for enrollment relationships
enrollments_router = routers.NestedDefaultRouter(router, r'enrollments', lookup='enrollment')
enrollments_router.register(r'lessons', LessonProgressViewSet, basename='enrollment-lessons')
enrollments_router.register(r'quizzes', QuizAttemptViewSet, basename='enrollment-quizzes')
enrollments_router.register(r'assignments', AssignmentSubmissionViewSet, basename='enrollment-assignments')

urlpatterns = [
    # Enrollment and nested routes
    path('', include(router.urls)),
    path('', include(enrollments_router.urls)),
    
    # Certificate verification (public)
    path('certificates/verify/<str:verification_code>/', verify_certificate, name='verify-certificate'),
]

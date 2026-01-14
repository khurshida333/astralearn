from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Create a router and register our viewsets with it
router = DefaultRouter()
router.register(r'student-insights', views.StudentInsightViewSet, basename='student-insight')
router.register(r'course-insights', views.CourseInsightViewSet, basename='course-insight')
router.register(r'instructor-insights', views.InstructorInsightViewSet, basename='instructor-insight')
router.register(r'platform-insights', views.PlatformInsightViewSet, basename='platform-insight')
router.register(r'alerts', views.InsightAlertViewSet, basename='insight-alert')

# The API URLs are now determined automatically by the router
urlpatterns = [
    path('', include(router.urls)),
    path('generate/', views.InsightGenerationView.as_view(), name='insight-generation'),
    path('tasks/<str:task_id>/status/', views.TaskStatusView.as_view(), name='task-status'),
]
# ==================== urls.py ====================
"""
Activity API URLs
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ActivityViewSet, SessionViewSet, EngagementViewSet,
    track_activity, track_page_view, track_video
)

router = DefaultRouter()
router.register(r'activities', ActivityViewSet, basename='activity')
router.register(r'sessions', SessionViewSet, basename='session')
router.register(r'engagement', EngagementViewSet, basename='engagement')

urlpatterns = [
    # Viewsets
    path('', include(router.urls)),
    
    # Tracking endpoints
    path('track/', track_activity, name='track-activity'),
    path('track/page/', track_page_view, name='track-page'),
    path('track/video/', track_video, name='track-video'),
]
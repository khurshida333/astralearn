from rest_framework.routers import DefaultRouter
from .views import (
    CategoryViewSet, CourseViewSet,
    ModuleViewSet, LessonViewSet, QuizViewSet, QuestionViewSet,
    AssignmentViewSet, CourseReviewViewSet, CourseFAQViewSet,
    LearningObjectiveViewSet, PrerequisiteViewSet,
    InstructorAnalyticsViewSet, NotificationViewSet
)

router = DefaultRouter()

router.register('categories', CategoryViewSet)
router.register('courses', CourseViewSet)
router.register('modules', ModuleViewSet)
router.register('lessons', LessonViewSet)
router.register('quizzes', QuizViewSet)
router.register('questions', QuestionViewSet)
router.register('assignments', AssignmentViewSet)
router.register('reviews', CourseReviewViewSet)
router.register('faqs', CourseFAQViewSet)
router.register('objectives', LearningObjectiveViewSet)
router.register('prerequisites', PrerequisiteViewSet)
router.register('analytics', InstructorAnalyticsViewSet, basename='analytics')
router.register('notifications', NotificationViewSet, basename='notifications')

urlpatterns = router.urls

from rest_framework import serializers
from .models import (
    Category, PricingTier, Course, Module, Lesson, Quiz, Question,
    Assignment, CourseReview, CourseFAQ, LearningObjective, Prerequisite,
    InstructorAnalytics, Notification
)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'


class CourseSerializer(serializers.ModelSerializer):
    instructor_email = serializers.ReadOnlyField(source='instructor.email')
    current_price = serializers.ReadOnlyField()

    class Meta:
        model = Course
        fields = '__all__'
        read_only_fields = (
            'total_revenue', 'instructor_earnings',
            'platform_earnings', 'average_rating',
            'total_reviews'
        )


class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = '__all__'


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = '__all__'


class QuizSerializer(serializers.ModelSerializer):
    total_points = serializers.ReadOnlyField()

    class Meta:
        model = Quiz
        fields = '__all__'


class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = '__all__'


class AssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Assignment
        fields = '__all__'


class CourseReviewSerializer(serializers.ModelSerializer):
    student_email = serializers.ReadOnlyField(source='student.email')

    class Meta:
        model = CourseReview
        fields = '__all__'
        read_only_fields = ('student',)


class CourseFAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseFAQ
        fields = '__all__'


class LearningObjectiveSerializer(serializers.ModelSerializer):
    class Meta:
        model = LearningObjective
        fields = '__all__'


class PrerequisiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prerequisite
        fields = '__all__'


class InstructorAnalyticsSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstructorAnalytics
        fields = '__all__'


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'

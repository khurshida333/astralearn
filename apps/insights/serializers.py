from rest_framework import serializers
from .models import (
    StudentInsight, CourseInsight, InstructorInsight,
    PlatformInsight, InsightAlert
)
from apps.accounts.serializers import UserSerializer
from apps.courses.serializers import CourseSerializer


class StudentInsightSerializer(serializers.ModelSerializer):
    student = UserSerializer(read_only=True)
    course = CourseSerializer(read_only=True)
    
    class Meta:
        model = StudentInsight
        fields = [
            'id', 'student', 'course', 'insight_type', 'title', 
            'description', 'priority', 'category', 'action',
            'action_completed', 'impact_score', 'metadata',
            'generated_at', 'expires_at', 'acknowledged_at'
        ]
        read_only_fields = [
            'id', 'generated_at', 'expires_at', 'acknowledged_at'
        ]


class CourseInsightSerializer(serializers.ModelSerializer):
    course = CourseSerializer(read_only=True)
    
    class Meta:
        model = CourseInsight
        fields = [
            'id', 'course', 'insight_type', 'title', 'description',
            'priority', 'category', 'action', 'action_completed',
            'affected_metrics', 'estimated_impact', 'metadata',
            'generated_at', 'expires_at', 'acknowledged_at'
        ]
        read_only_fields = [
            'id', 'generated_at', 'expires_at', 'acknowledged_at'
        ]


class InstructorInsightSerializer(serializers.ModelSerializer):
    instructor = UserSerializer(read_only=True)
    course = CourseSerializer(read_only=True)
    
    class Meta:
        model = InstructorInsight
        fields = [
            'id', 'instructor', 'course', 'insight_type', 'title',
            'description', 'priority', 'category', 'action',
            'action_completed', 'metadata', 'generated_at',
            'expires_at', 'acknowledged_at'
        ]
        read_only_fields = [
            'id', 'generated_at', 'expires_at', 'acknowledged_at'
        ]


class PlatformInsightSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = PlatformInsight
        fields = [
            'id', 'insight_type', 'title', 'description', 'priority',
            'category', 'action', 'action_completed', 'audience',
            'scope', 'affected_users_count', 'metadata', 'generated_at',
            'expires_at', 'acknowledged_at'
        ]
        read_only_fields = [
            'id', 'generated_at', 'expires_at', 'acknowledged_at'
        ]


class InsightAlertSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = InsightAlert
        fields = [
            'id', 'user', 'alert_type', 'title', 'message', 'priority',
            'related_object_type', 'related_object_id', 'is_read',
            'read_at', 'created_at', 'expires_at'
        ]
        read_only_fields = [
            'id', 'created_at', 'expires_at', 'read_at'
        ]


class InsightGenerationRequestSerializer(serializers.Serializer):
    """Serializer for insight generation requests"""
    insight_type = serializers.ChoiceField(choices=[
        ('student', 'Student'),
        ('course', 'Course'),
        ('instructor', 'Instructor'),
        ('platform', 'Platform'),
        ('all', 'All Types')
    ])
    target_id = serializers.UUIDField(required=False)
    days_back = serializers.IntegerField(min_value=1, max_value=365, default=30)
    force_regenerate = serializers.BooleanField(default=False)


class InsightActionSerializer(serializers.Serializer):
    """Serializer for insight actions"""
    action = serializers.CharField(max_length=100)
    notes = serializers.CharField(required=False, allow_blank=True)
    completed = serializers.BooleanField(default=True)
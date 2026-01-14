from django.test import TestCase
from django.utils import timezone
from apps.insights.models import (
    StudentInsight, CourseInsight, InstructorInsight,
    PlatformInsight, InsightAlert, InsightConfig
)
from apps.accounts.models import User
from apps.courses.models import Course, Category
import uuid


class InsightModelTests(TestCase):
    
    def setUp(self):
        # Create test users
        self.student = User.objects.create_user(
            email='student@test.com',
            password='testpass123',
            role='student',
            first_name='Test',
            last_name='Student'
        )
        
        self.instructor = User.objects.create_user(
            email='instructor@test.com',
            password='testpass123',
            role='instructor',
            first_name='Test',
            last_name='Instructor'
        )
        
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='testpass123',
            role='admin',
            first_name='Test',
            last_name='Admin'
        )
        
        # Create test course
        category = Category.objects.create(
            name='Programming',
            description='Programming courses'
        )
        
        self.course = Course.objects.create(
            title='Python for Beginners',
            description='Learn Python programming',
            short_description='Python basics',
            instructor=self.instructor,
            category=category,
            difficulty='beginner',
            language='English',
            is_free=True,
            is_published=True
        )
    
    def test_student_insight_creation(self):
        """Test creating a student insight"""
        insight = StudentInsight.objects.create(
            student=self.student,
            course=self.course,
            insight_type='warning',
            title='Low Engagement Detected',
            description='Student shows low engagement with course material',
            priority='medium',
            category='engagement',
            impact_score=65
        )
        
        self.assertEqual(insight.student, self.student)
        self.assertEqual(insight.course, self.course)
        self.assertEqual(insight.insight_type, 'warning')
        self.assertEqual(insight.priority, 'medium')
        self.assertEqual(insight.category, 'engagement')
        self.assertTrue(insight.generated_at is not None)
        self.assertFalse(insight.action_completed)
    
    def test_course_insight_creation(self):
        """Test creating a course insight"""
        insight = CourseInsight.objects.create(
            course=self.course,
            insight_type='info',
            title='High Drop-off Rate',
            description='Many students drop off at lesson 3',
            priority='high',
            category='engagement',
            dropout_rate=45.5
        )
        
        self.assertEqual(insight.course, self.course)
        self.assertEqual(insight.priority, 'high')
        self.assertEqual(insight.dropout_rate, 45.5)
    
    def test_insight_alert_creation(self):
        """Test creating an insight alert"""
        alert = InsightAlert.objects.create(
            user=self.instructor,
            alert_type='student_risk',
            title='Student At Risk',
            message='Student has not logged in for 10 days',
            priority='medium',
            related_object_type='student',
            related_object_id=self.student.id
        )
        
        self.assertEqual(alert.user, self.instructor)
        self.assertEqual(alert.alert_type, 'student_risk')
        self.assertFalse(alert.is_read)
        self.assertTrue(alert.created_at is not None)
    
    def test_insight_config_singleton(self):
        """Test that only one InsightConfig can exist"""
        config1 = InsightConfig.objects.create()
        
        # Try to create second config - should raise error
        with self.assertRaises(ValueError):
            config2 = InsightConfig.objects.create()
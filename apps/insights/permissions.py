from rest_framework.permissions import BasePermission


class IsStudent(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'student'


class IsInstructor(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'instructor'


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'admin'


class CanViewStudentInsights(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if user.role == 'student':
            # Students can only view their own insights
            return True
        elif user.role == 'instructor':
            # Instructors can view insights for students in their courses
            return True
        elif user.role == 'admin':
            return True
        return False
    
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == 'student':
            return obj.student == user
        elif user.role == 'instructor':
            # Check if student is enrolled in instructor's course
            from apps.enrollments.models import Enrollment
            return Enrollment.objects.filter(
                student=obj.student,
                course__instructor=user
            ).exists()
        elif user.role == 'admin':
            return True
        return False


class CanViewCourseInsights(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if user.role == 'student':
            # Students can view insights for courses they're enrolled in
            return True
        elif user.role == 'instructor':
            # Instructors can view insights for their courses
            return True
        elif user.role == 'admin':
            return True
        return False
    
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == 'student':
            from apps.enrollments.models import Enrollment
            return Enrollment.objects.filter(
                student=user,
                course=obj.course
            ).exists()
        elif user.role == 'instructor':
            return obj.course.instructor == user
        elif user.role == 'admin':
            return True
        return False


class CanGenerateInsights(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        # Only admins can manually trigger insight generation
        return user.role == 'admin'
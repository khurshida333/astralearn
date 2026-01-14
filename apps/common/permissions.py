"""
Base permission classes for the Astralearn platform
"""
from rest_framework.permissions import BasePermission, SAFE_METHODS
from django.conf import settings


class IsAuthenticated(BasePermission):
    """
    Allows access only to authenticated users.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class IsAdminUser(BasePermission):
    """
    Allows access only to admin users.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'admin')


class IsInstructor(BasePermission):
    """
    Allows access only to instructors.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'instructor')


class IsStudent(BasePermission):
    """
    Allows access only to students.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'student')


class ReadOnly(BasePermission):
    """
    Allows read-only access for all users.
    """
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS


class IsOwnerOrReadOnly(BasePermission):
    """
    Object-level permission to only allow owners of an object to edit it.
    Assumes the model instance has an `owner` attribute.
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request
        if request.method in SAFE_METHODS:
            return True
        
        # Write permissions are only allowed to the owner
        return obj.owner == request.user


class IsInstructorOrReadOnly(BasePermission):
    """
    Allows instructors to write, others to read.
    """
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.role == 'instructor')


class IsCourseInstructor(BasePermission):
    """
    Allows access only to the instructor of a course.
    """
    def has_object_permission(self, request, view, obj):
        # Check if object has course attribute
        if hasattr(obj, 'course'):
            return obj.course.instructor == request.user
        # Check if object is a course
        elif hasattr(obj, 'instructor'):
            return obj.instructor == request.user
        return False


class IsEnrolledStudent(BasePermission):
    """
    Allows access only to students enrolled in a course.
    """
    def has_object_permission(self, request, view, obj):
        if not request.user.is_authenticated or request.user.role != 'student':
            return False
        
        # Check if object has course attribute
        if hasattr(obj, 'course'):
            from apps.enrollments.models import Enrollment
            return Enrollment.objects.filter(
                student=request.user,
                course=obj.course,
                status='active'
            ).exists()
        
        return False


class HasSubscription(BasePermission):
    """
    Allows access only to users with active subscription.
    For future premium features.
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        # For free platform, everyone has "subscription"
        # In future, check subscription status
        return True


class IsVerifiedUser(BasePermission):
    """
    Allows access only to verified users (email verified).
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        return request.user.is_verified


class IsStaffOrReadOnly(BasePermission):
    """
    Allows staff users to write, others to read.
    """
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and 
                   (request.user.role == 'admin' or request.user.role == 'instructor'))


class IsSameUserOrAdmin(BasePermission):
    """
    Allows users to access their own data, admins to access all.
    """
    def has_object_permission(self, request, view, obj):
        if request.user.role == 'admin':
            return True
        
        # Check if object is a user
        if hasattr(obj, 'id'):
            return obj.id == request.user.id
        
        # Check if object has user attribute
        if hasattr(obj, 'user'):
            return obj.user == request.user
        
        return False


class RateLimitPermission(BasePermission):
    """
    Custom permission for rate limiting specific endpoints.
    """
    def has_permission(self, request, view):
        from django.core.cache import cache
        from ipware import get_client_ip
        
        # Get client identifier
        client_ip, _ = get_client_ip(request)
        cache_key = f'endpoint_rate_limit:{view.__class__.__name__}:{client_ip}'
        
        # Get current count
        request_count = cache.get(cache_key, 0)
        
        # Check if limit exceeded
        limit = getattr(view, 'rate_limit', 60)  # Default: 60 requests per hour
        if request_count >= limit:
            return False
        
        # Increment count
        cache.set(cache_key, request_count + 1, 3600)  # 1 hour expiry
        
        return True


class MaintenanceModePermission(BasePermission):
    """
    Permission to check if platform is in maintenance mode.
    """
    def has_permission(self, request, view):
        from django.core.cache import cache
        
        maintenance_mode = cache.get('maintenance_mode', False)
        
        if maintenance_mode:
            # Allow admins and health checks
            if request.user.is_authenticated and request.user.role == 'admin':
                return True
            
            # Allow health endpoint
            if request.path == '/api/health/':
                return True
            
            # Allow login during maintenance (for admins)
            if request.path == '/api/auth/login/':
                return True
            
            return False
        
        return True


class FeatureFlagPermission(BasePermission):
    """
    Permission based on feature flags.
    """
    def has_permission(self, request, view):
        feature_name = getattr(view, 'feature_flag', None)
        
        if not feature_name:
            return True
        
        # Check feature flag from cache/database
        from django.core.cache import cache
        feature_enabled = cache.get(f'feature_flag:{feature_name}', True)
        
        if not feature_enabled:
            return False
        
        # Check if user has access to beta features
        if feature_name.endswith('_beta') and not getattr(request.user, 'is_beta_tester', False):
            return False
        
        return True
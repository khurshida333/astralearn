"""
Custom middleware for the Astralearn platform
"""
import time
import json
import logging
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
from django.http import JsonResponse
from django.core.cache import cache
from ipware import get_client_ip
from user_agents import parse

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(MiddlewareMixin):
    """
    Middleware to log all requests and responses
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Start timer
        start_time = time.time()
        
        # Log request
        self.log_request(request)
        
        # Process request
        response = self.get_response(request)
        
        # Calculate processing time
        duration = time.time() - start_time
        
        # Log response
        self.log_response(request, response, duration)
        
        return response
    
    def log_request(self, request):
        """Log incoming request details"""
        try:
            # Get client IP
            client_ip, is_routable = get_client_ip(request)
            
            # Parse user agent
            user_agent = parse(request.META.get('HTTP_USER_AGENT', ''))
            
            # Prepare log data
            log_data = {
                'method': request.method,
                'path': request.path,
                'query_params': dict(request.GET),
                'client_ip': client_ip,
                'user_agent': {
                    'browser': user_agent.browser.family,
                    'browser_version': user_agent.browser.version_string,
                    'os': user_agent.os.family,
                    'os_version': user_agent.os.version_string,
                    'device': user_agent.device.family,
                    'is_mobile': user_agent.is_mobile,
                    'is_tablet': user_agent.is_tablet,
                    'is_pc': user_agent.is_pc,
                    'is_bot': user_agent.is_bot,
                },
                'user_id': request.user.id if request.user.is_authenticated else None,
                'user_email': request.user.email if request.user.is_authenticated else None,
            }
            
            # Log request
            logger.info(f"Request: {json.dumps(log_data, default=str)}")
            
        except Exception as e:
            logger.error(f"Error logging request: {e}")
    
    def log_response(self, request, response, duration):
        """Log outgoing response details"""
        try:
            log_data = {
                'method': request.method,
                'path': request.path,
                'status_code': response.status_code,
                'duration_ms': round(duration * 1000, 2),
                'content_type': response.get('Content-Type', ''),
            }
            
            # Log response
            logger.info(f"Response: {json.dumps(log_data, default=str)}")
            
            # Add X-Response-Time header
            response['X-Response-Time'] = f'{duration:.3f}s'
            
        except Exception as e:
            logger.error(f"Error logging response: {e}")


class RateLimitMiddleware(MiddlewareMixin):
    """
    Simple rate limiting middleware
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.rate_limit_requests = getattr(settings, 'RATE_LIMIT_REQUESTS', 100)
        self.rate_limit_window = getattr(settings, 'RATE_LIMIT_WINDOW', 60)  # 60 seconds
    
    def __call__(self, request):
        # Skip rate limiting for certain paths
        if self.should_skip_rate_limit(request):
            return self.get_response(request)
        
        # Get client identifier (IP or user ID)
        identifier = self.get_client_identifier(request)
        
        # Check rate limit
        if self.is_rate_limited(identifier):
            from .exceptions import RateLimitError
            return JsonResponse({
                'success': False,
                'error': {
                    'code': 'rate_limit_exceeded',
                    'message': 'Too many requests. Please try again later.',
                    'type': 'RateLimitError',
                    'status_code': 429,
                }
            }, status=429)
        
        # Increment request count
        self.increment_request_count(identifier)
        
        return self.get_response(request)
    
    def should_skip_rate_limit(self, request):
        """Check if request should skip rate limiting"""
        skip_paths = [
            '/api/health/',
            '/api/auth/login/',
            '/api/auth/signup/',
            '/admin/',
        ]
        
        return any(request.path.startswith(path) for path in skip_paths)
    
    def get_client_identifier(self, request):
        """Get unique identifier for rate limiting"""
        # Use authenticated user ID if available
        if request.user.is_authenticated:
            return f'user:{request.user.id}'
        
        # Fallback to IP address
        client_ip, is_routable = get_client_ip(request)
        return f'ip:{client_ip}' if client_ip else 'anonymous'
    
    def is_rate_limited(self, identifier):
        """Check if identifier is rate limited"""
        cache_key = f'rate_limit:{identifier}'
        request_count = cache.get(cache_key, 0)
        
        return request_count >= self.rate_limit_requests
    
    def increment_request_count(self, identifier):
        """Increment request count for identifier"""
        cache_key = f'rate_limit:{identifier}'
        
        # Get current count or set to 0
        request_count = cache.get(cache_key, 0)
        
        # Increment count
        request_count += 1
        
        # Set cache with expiry
        cache.set(cache_key, request_count, self.rate_limit_window)


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Middleware to add security headers to responses
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Add security headers
        self.add_security_headers(response)
        
        return response
    
    def add_security_headers(self, response):
        """Add security headers to response"""
        # Prevent MIME type sniffing
        response['X-Content-Type-Options'] = 'nosniff'
        
        # Prevent clickjacking
        response['X-Frame-Options'] = 'DENY'
        
        # Enable XSS protection
        response['X-XSS-Protection'] = '1; mode=block'
        
        # Referrer policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Content Security Policy (CSP) - adjust based on your needs
        csp_policy = [
            "default-src 'self'",
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
            "font-src 'self' https://fonts.gstatic.com",
            "img-src 'self' data: https:",
            "connect-src 'self'",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
        ]
        
        response['Content-Security-Policy'] = '; '.join(csp_policy)
        
        # Permissions Policy
        permissions_policy = [
            "camera=()",
            "microphone=()",
            "geolocation=()",
            "payment=()",
        ]
        
        response['Permissions-Policy'] = ', '.join(permissions_policy)


class QueryDebugMiddleware(MiddlewareMixin):
    """
    Middleware to log database queries (development only)
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Only enable in development
        if not settings.DEBUG:
            return self.get_response(request)
        
        from django.db import connection
        
        # Reset query count
        connection.queries_log.clear()
        
        # Process request
        response = self.get_response(request)
        
        # Log queries if threshold exceeded
        self.log_queries_if_needed(request, connection.queries)
        
        return response
    
    def log_queries_if_needed(self, request, queries):
        """Log queries if count exceeds threshold"""
        query_count = len(queries)
        query_threshold = 50  # Adjust as needed
        
        if query_count > query_threshold:
            logger.warning(
                f"High query count ({query_count}) for {request.method} {request.path}"
            )
            
            # Log slow queries (> 100ms)
            slow_queries = [q for q in queries if float(q['time']) > 0.1]
            if slow_queries:
                logger.warning(f"Slow queries detected: {len(slow_queries)}")


class MaintenanceModeMiddleware(MiddlewareMixin):
    """
    Middleware to enable maintenance mode
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Check if maintenance mode is enabled
        if self.is_maintenance_mode(request):
            return JsonResponse({
                'success': False,
                'error': {
                    'code': 'maintenance_mode',
                    'message': 'Service is under maintenance. Please try again later.',
                    'type': 'MaintenanceModeError',
                    'status_code': 503,
                }
            }, status=503)
        
        return self.get_response(request)
    
    def is_maintenance_mode(self, request):
        """Check if maintenance mode is enabled"""
        # Check from cache or database
        maintenance_mode = cache.get('maintenance_mode', False)
        
        # Allow access to admin and health endpoints during maintenance
        if maintenance_mode:
            allowed_paths = [
                '/admin/',
                '/api/health/',
                '/api/auth/login/',
            ]
            
            # Check if request path is allowed
            if any(request.path.startswith(path) for path in allowed_paths):
                return False
            
            # Check if user is admin
            if request.user.is_authenticated and request.user.role == 'admin':
                return False
        
        return maintenance_mode


class CurrentUserMiddleware(MiddlewareMixin):
    """
    Middleware to set current user in thread-local storage
    Useful for models that need to track who made changes
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Store user in thread-local storage
        from .utils import set_current_user, clear_current_user
        
        if request.user.is_authenticated:
            set_current_user(request.user)
        else:
            clear_current_user()
        
        try:
            return self.get_response(request)
        finally:
            # Clear user after request
            clear_current_user()
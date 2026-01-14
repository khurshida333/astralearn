"""
Custom exceptions for the Astralearn platform
"""
from rest_framework.exceptions import APIException
from rest_framework import status
import logging
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class BaseAPIException(APIException):
    """Base exception for all API exceptions"""
    default_detail = 'An error occurred.'
    default_code = 'error'
    
    def __init__(self, detail=None, code=None, status_code=None):
        super().__init__(detail, code)
        if status_code:
            self.status_code = status_code
        logger.error(f"API Exception: {self.detail}")


class ValidationError(BaseAPIException):
    """Custom validation error"""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Validation error.'
    default_code = 'validation_error'


class AuthenticationError(BaseAPIException):
    """Authentication related errors"""
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = 'Authentication failed.'
    default_code = 'authentication_failed'


class PermissionDeniedError(BaseAPIException):
    """Permission denied errors"""
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = 'You do not have permission to perform this action.'
    default_code = 'permission_denied'


class NotFoundError(BaseAPIException):
    """Resource not found errors"""
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = 'The requested resource was not found.'
    default_code = 'not_found'


class ConflictError(BaseAPIException):
    """Conflict errors (e.g., duplicate resources)"""
    status_code = status.HTTP_409_CONFLICT
    default_detail = 'A conflict occurred.'
    default_code = 'conflict'


class RateLimitError(BaseAPIException):
    """Rate limiting errors"""
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = 'Too many requests.'
    default_code = 'rate_limit_exceeded'


class ServiceUnavailableError(BaseAPIException):
    """Service unavailable errors"""
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = 'Service temporarily unavailable.'
    default_code = 'service_unavailable'


class PaymentRequiredError(BaseAPIException):
    """Payment required errors (for future premium features)"""
    status_code = status.HTTP_402_PAYMENT_REQUIRED
    default_detail = 'Payment required.'
    default_code = 'payment_required'


class CourseEnrollmentError(BaseAPIException):
    """Course enrollment specific errors"""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Course enrollment error.'
    default_code = 'enrollment_error'


class ContentProcessingError(BaseAPIException):
    """Content processing errors"""
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = 'Error processing content.'
    default_code = 'content_processing_error'


class EmailServiceError(BaseAPIException):
    """Email service errors"""
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = 'Email service error.'
    default_code = 'email_service_error'


class FileUploadError(BaseAPIException):
    """File upload errors"""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'File upload error.'
    default_code = 'file_upload_error'


class DatabaseError(BaseAPIException):
    """Database operation errors"""
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = 'Database operation failed.'
    default_code = 'database_error'


class ExternalServiceError(BaseAPIException):
    """External service errors (e.g., third-party APIs)"""
    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = 'External service error.'
    default_code = 'external_service_error'


class InsufficientStorageError(BaseAPIException):
    """Insufficient storage errors"""
    status_code = status.HTTP_507_INSUFFICIENT_STORAGE
    default_detail = 'Insufficient storage.'
    default_code = 'insufficient_storage'


class BusinessRuleError(BaseAPIException):
    """Business rule violation errors"""
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = 'Business rule violation.'
    default_code = 'business_rule_violation'


# Exception handler function
def custom_exception_handler(exc, context):
    """
    Custom exception handler that returns consistent error responses
    """
    
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)
    
    if response is not None:
        # Customize the error response format
        error_data = {
            'success': False,
            'error': {
                'code': exc.default_code if hasattr(exc, 'default_code') else 'error',
                'message': str(exc.detail) if hasattr(exc, 'detail') else str(exc),
                'type': exc.__class__.__name__,
                'status_code': response.status_code,
            }
        }
        
        # Add validation errors detail if available
        if hasattr(exc, 'get_full_details'):
            error_data['error']['details'] = exc.get_full_details()
        
        response.data = error_data
    
    return response
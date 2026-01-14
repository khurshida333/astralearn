"""
Utility functions for the Astralearn platform
"""
import hashlib
import random
import string
import uuid
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from decimal import Decimal
import pytz

from django.core.cache import cache
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
from django.db.models import QuerySet, Model
from django.http import HttpRequest

logger = logging.getLogger(__name__)


class Singleton(type):
    """
    Singleton metaclass for creating singleton classes
    """
    _instances = {}
    
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]


class CurrentUser:
    """
    Thread-local storage for current user
    Useful for tracking who made changes in models
    """
    import threading
    _local = threading.local()
    
    @classmethod
    def get_current_user(cls):
        """Get current user from thread-local storage"""
        return getattr(cls._local, 'user', None)
    
    @classmethod
    def set_current_user(cls, user):
        """Set current user in thread-local storage"""
        cls._local.user = user
    
    @classmethod
    def clear_current_user(cls):
        """Clear current user from thread-local storage"""
        if hasattr(cls._local, 'user'):
            del cls._local.user


# Shortcut functions
def set_current_user(user):
    """Set current user"""
    CurrentUser.set_current_user(user)

def get_current_user():
    """Get current user"""
    return CurrentUser.get_current_user()

def clear_current_user():
    """Clear current user"""
    CurrentUser.clear_current_user()


def generate_random_string(length: int = 32) -> str:
    """
    Generate a random string of specified length
    """
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))


def generate_secure_token() -> str:
    """
    Generate a secure token using UUID and hash
    """
    token = str(uuid.uuid4()) + generate_random_string(16)
    return hashlib.sha256(token.encode()).hexdigest()


def generate_verification_code(length: int = 6) -> str:
    """
    Generate a numeric verification code
    """
    return ''.join(random.choice(string.digits) for _ in range(length))


def generate_course_code() -> str:
    """
    Generate a course code (e.g., PYTH101, MATH202)
    """
    import random
    import string
    
    # Generate 4-5 letter subject code
    subjects = ['PYTH', 'MATH', 'DATA', 'WEB', 'MACH', 'STAT', 'ALGO', 'CLOUD', 'SECU']
    subject = random.choice(subjects)
    
    # Generate 3-digit course number
    number = str(random.randint(100, 999))
    
    return f"{subject}{number}"


def format_duration(seconds: int) -> str:
    """
    Format duration in seconds to human readable string
    """
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        seconds = seconds % 60
        return f"{minutes}m {seconds}s"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}h {minutes}m"


def format_file_size(bytes_size: int) -> str:
    """
    Format file size in bytes to human readable string
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f} PB"


def calculate_percentage(part: int, whole: int) -> float:
    """
    Calculate percentage
    """
    if whole == 0:
        return 0.0
    return round((part / whole) * 100, 2)


def calculate_average(numbers: List[Union[int, float]]) -> float:
    """
    Calculate average of a list of numbers
    """
    if not numbers:
        return 0.0
    return sum(numbers) / len(numbers)


def calculate_progress(current: int, total: int) -> Dict[str, Any]:
    """
    Calculate progress with percentage and status
    """
    if total == 0:
        return {
            'current': 0,
            'total': 0,
            'percentage': 0,
            'status': 'not_started'
        }
    
    percentage = (current / total) * 100
    
    if percentage == 0:
        status = 'not_started'
    elif percentage < 100:
        status = 'in_progress'
    else:
        status = 'completed'
    
    return {
        'current': current,
        'total': total,
        'percentage': round(percentage, 2),
        'status': status
    }


def validate_email(email: str) -> bool:
    """
    Validate email format
    """
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_password(password: str) -> Dict[str, Any]:
    """
    Validate password strength
    """
    errors = []
    
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long")
    
    if not any(char.isdigit() for char in password):
        errors.append("Password must contain at least one number")
    
    if not any(char.isupper() for char in password):
        errors.append("Password must contain at least one uppercase letter")
    
    if not any(char.islower() for char in password):
        errors.append("Password must contain at least one lowercase letter")
    
    if not any(char in string.punctuation for char in password):
        errors.append("Password must contain at least one special character")
    
    return {
        'is_valid': len(errors) == 0,
        'errors': errors,
        'score': max(0, 100 - (len(errors) * 20))  # Simple score calculation
    }


def slugify(text: str) -> str:
    """
    Convert text to URL-safe slug
    """
    import unicodedata
    import re
    
    # Normalize unicode
    text = unicodedata.normalize('NFKD', text)
    
    # Convert to lowercase
    text = text.lower()
    
    # Remove non-word characters
    text = re.sub(r'[^\w\s-]', '', text)
    
    # Replace whitespace and hyphens with single hyphen
    text = re.sub(r'[-\s]+', '-', text)
    
    # Remove leading/trailing hyphens
    text = text.strip('-')
    
    return text


def truncate_text(text: str, max_length: int = 100, suffix: str = '...') -> str:
    """
    Truncate text to specified length
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def parse_query_params(request: HttpRequest) -> Dict[str, Any]:
    """
    Parse and validate query parameters
    """
    params = {}
    
    # Pagination
    page = request.GET.get('page', '1')
    page_size = request.GET.get('page_size', '20')
    
    try:
        params['page'] = max(1, int(page))
    except ValueError:
        params['page'] = 1
    
    try:
        params['page_size'] = min(100, max(1, int(page_size)))
    except ValueError:
        params['page_size'] = 20
    
    # Sorting
    sort_by = request.GET.get('sort_by', 'created_at')
    sort_order = request.GET.get('sort_order', 'desc')
    
    if sort_order not in ['asc', 'desc']:
        sort_order = 'desc'
    
    params['sort_by'] = sort_by
    params['sort_order'] = sort_order
    
    # Search
    search = request.GET.get('search', '').strip()
    if search:
        params['search'] = search
    
    # Filters
    filters = {}
    for key, value in request.GET.items():
        if key.startswith('filter_'):
            filter_key = key[7:]  # Remove 'filter_' prefix
            filters[filter_key] = value
    
    if filters:
        params['filters'] = filters
    
    return params


def cache_result(key: str, timeout: int = 300, version: int = 1):
    """
    Decorator to cache function results
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Generate cache key from function arguments
            cache_key = f"{key}:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Try to get from cache
            result = cache.get(cache_key, version=version)
            if result is not None:
                return result
            
            # Call function and cache result
            result = func(*args, **kwargs)
            cache.set(cache_key, result, timeout, version=version)
            
            return result
        return wrapper
    return decorator


def send_email_notification(
    to_email: Union[str, List[str]],
    subject: str,
    template_name: str,
    context: Dict[str, Any],
    from_email: Optional[str] = None
) -> bool:
    """
    Send email notification using template
    """
    try:
        if from_email is None:
            from_email = settings.DEFAULT_FROM_EMAIL
        
        # Ensure to_email is a list
        if isinstance(to_email, str):
            to_email = [to_email]
        
        # Render email template
        html_content = render_to_string(f'emails/{template_name}.html', context)
        text_content = render_to_string(f'emails/{template_name}.txt', context)
        
        # Send email
        send_mail(
            subject=subject,
            message=text_content,
            from_email=from_email,
            recipient_list=to_email,
            html_message=html_content,
            fail_silently=False,
        )
        
        logger.info(f"Email sent successfully to {', '.join(to_email)}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


def send_bulk_email_notification(
    to_emails: List[str],
    subject: str,
    template_name: str,
    context_list: List[Dict[str, Any]],
    from_email: Optional[str] = None
) -> Dict[str, Any]:
    """
    Send bulk email notifications with personalized contexts
    """
    results = {
        'total': len(to_emails),
        'successful': 0,
        'failed': 0,
        'errors': []
    }
    
    for i, email in enumerate(to_emails):
        try:
            context = context_list[i] if i < len(context_list) else {}
            
            success = send_email_notification(
                to_email=email,
                subject=subject,
                template_name=template_name,
                context=context,
                from_email=from_email
            )
            
            if success:
                results['successful'] += 1
            else:
                results['failed'] += 1
                results['errors'].append(f"Failed to send to {email}")
                
        except Exception as e:
            results['failed'] += 1
            results['errors'].append(f"Error sending to {email}: {str(e)}")
    
    return results


def generate_password_reset_token(user_id: int) -> str:
    """
    Generate a password reset token
    """
    import secrets
    timestamp = str(int(timezone.now().timestamp()))
    random_part = secrets.token_urlsafe(16)
    
    token_data = f"{user_id}:{timestamp}:{random_part}"
    token = hashlib.sha256(token_data.encode()).hexdigest()
    
    # Store token in cache with expiry (1 hour)
    cache_key = f"password_reset:{token}"
    cache.set(cache_key, {
        'user_id': user_id,
        'timestamp': timestamp,
        'created_at': timezone.now().isoformat()
    }, 3600)  # 1 hour expiry
    
    return token


def verify_password_reset_token(token: str) -> Optional[int]:
    """
    Verify password reset token and return user_id if valid
    """
    cache_key = f"password_reset:{token}"
    token_data = cache.get(cache_key)
    
    if not token_data:
        return None
    
    # Check if token is expired (additional safety)
    created_at = datetime.fromisoformat(token_data['created_at'])
    if timezone.now() - created_at > timedelta(hours=1):
        cache.delete(cache_key)
        return None
    
    return token_data['user_id']


def invalidate_password_reset_token(token: str) -> None:
    """
    Invalidate a password reset token
    """
    cache_key = f"password_reset:{token}"
    cache.delete(cache_key)


def generate_email_verification_token(user_id: int, email: str) -> str:
    """
    Generate email verification token
    """
    import secrets
    timestamp = str(int(timezone.now().timestamp()))
    random_part = secrets.token_urlsafe(16)
    
    token_data = f"{user_id}:{email}:{timestamp}:{random_part}"
    token = hashlib.sha256(token_data.encode()).hexdigest()
    
    # Store token in cache with expiry (24 hours)
    cache_key = f"email_verify:{token}"
    cache.set(cache_key, {
        'user_id': user_id,
        'email': email,
        'timestamp': timestamp,
        'created_at': timezone.now().isoformat()
    }, 86400)  # 24 hours expiry
    
    return token


def verify_email_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify email verification token
    """
    cache_key = f"email_verify:{token}"
    token_data = cache.get(cache_key)
    
    if not token_data:
        return None
    
    # Check if token is expired
    created_at = datetime.fromisoformat(token_data['created_at'])
    if timezone.now() - created_at > timedelta(days=1):
        cache.delete(cache_key)
        return None
    
    # Invalidate token after verification
    cache.delete(cache_key)
    
    return {
        'user_id': token_data['user_id'],
        'email': token_data['email']
    }


def generate_api_key() -> str:
    """
    Generate API key for external integrations
    """
    import secrets
    prefix = "astralearn_"
    random_part = secrets.token_urlsafe(32)
    return prefix + random_part


def hash_api_key(api_key: str) -> str:
    """
    Hash API key for secure storage
    """
    salt = settings.SECRET_KEY[:16]  # Use part of secret key as salt
    return hashlib.sha256(f"{salt}{api_key}".encode()).hexdigest()


def validate_api_key(api_key: str, hashed_key: str) -> bool:
    """
    Validate API key against hashed version
    """
    return hash_api_key(api_key) == hashed_key


def create_pagination_metadata(
    page: int,
    page_size: int,
    total_items: int,
    base_url: str,
    query_params: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create pagination metadata for API responses
    """
    total_pages = (total_items + page_size - 1) // page_size
    
    metadata = {
        'page': page,
        'page_size': page_size,
        'total_items': total_items,
        'total_pages': total_pages,
        'has_next': page < total_pages,
        'has_previous': page > 1,
    }
    
    # Add URL links
    if query_params is None:
        query_params = {}
    
    def build_url(page_num: int) -> str:
        params = query_params.copy()
        params['page'] = page_num
        params['page_size'] = page_size
        
        param_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        return f"{base_url}?{param_string}"
    
    metadata['first_page'] = build_url(1)
    metadata['last_page'] = build_url(total_pages) if total_pages > 0 else build_url(1)
    
    if page < total_pages:
        metadata['next_page'] = build_url(page + 1)
    
    if page > 1:
        metadata['previous_page'] = build_url(page - 1)
    
    return metadata


def format_currency(amount: Union[int, float, Decimal], currency: str = 'USD') -> str:
    """
    Format currency amount
    """
    from decimal import Decimal, ROUND_HALF_UP
    
    # Convert to Decimal for precise formatting
    decimal_amount = Decimal(str(amount))
    
    # Currency symbols
    currency_symbols = {
        'USD': '$',
        'EUR': '€',
        'GBP': '£',
        'INR': '₹',
        'JPY': '¥',
    }
    
    symbol = currency_symbols.get(currency, currency)
    
    # Format with appropriate decimal places
    if currency in ['JPY', 'KRW']:  # No decimal places
        formatted = f"{symbol}{decimal_amount.quantize(Decimal('1'), rounding=ROUND_HALF_UP):,}"
    else:
        formatted = f"{symbol}{decimal_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):,}"
    
    return formatted


def calculate_discount(original_price: Decimal, discount_percent: Decimal) -> Dict[str, Any]:
    """
    Calculate discount amount and final price
    """
    discount_amount = (original_price * discount_percent) / Decimal('100')
    final_price = original_price - discount_amount
    
    return {
        'original_price': original_price,
        'discount_percent': discount_percent,
        'discount_amount': discount_amount,
        'final_price': final_price,
        'savings_percent': round((discount_amount / original_price) * 100, 2) if original_price > 0 else 0
    }


def mask_email(email: str) -> str:
    """
    Mask email for privacy (e.g., j***@example.com)
    """
    if '@' not in email:
        return email
    
    username, domain = email.split('@')
    
    if len(username) <= 1:
        masked_username = '*'
    elif len(username) == 2:
        masked_username = username[0] + '*'
    else:
        masked_username = username[0] + '*' * (len(username) - 2) + username[-1]
    
    return f"{masked_username}@{domain}"


def mask_phone_number(phone: str) -> str:
    """
    Mask phone number for privacy (e.g., +1******7890)
    """
    if len(phone) <= 4:
        return '*' * len(phone)
    
    visible_digits = 4
    masked_part = '*' * (len(phone) - visible_digits)
    visible_part = phone[-visible_digits:]
    
    return masked_part + visible_part


def validate_url(url: str) -> bool:
    """
    Validate URL format
    """
    import re
    
    pattern = re.compile(
        r'^(https?://)?'  # http:// or https:// (optional)
        r'(([A-Z0-9][A-Z0-9_-]*)(\.[A-Z0-9][A-Z0-9_-]*)+)'  # domain
        r'(:\d+)?'  # port (optional)
        r'(/.*)?$',  # path (optional)
        re.IGNORECASE
    )
    
    return bool(pattern.match(url))


def extract_domain_from_url(url: str) -> Optional[str]:
    """
    Extract domain from URL
    """
    from urllib.parse import urlparse
    
    try:
        parsed = urlparse(url)
        if parsed.netloc:
            return parsed.netloc
        
        # If no scheme provided, try parsing as if it had http://
        if not url.startswith(('http://', 'https://')):
            parsed = urlparse(f'http://{url}')
            return parsed.netloc
        
        return None
    except:
        return None


def sanitize_html(html_content: str, allowed_tags: Optional[List[str]] = None) -> str:
    """
    Sanitize HTML content to prevent XSS attacks
    """
    from django.utils.html import strip_tags
    
    if allowed_tags is None:
        # Basic allowed tags for course content
        allowed_tags = [
            'p', 'br', 'b', 'strong', 'i', 'em', 'u', 's',
            'ul', 'ol', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
            'a', 'img', 'code', 'pre', 'blockquote',
            'table', 'thead', 'tbody', 'tr', 'th', 'td'
        ]
    
    # Use Django's strip_tags with allowed tags
    from django.utils.html import escape
    from bleach import clean
    
    # Configure bleach cleaner
    allowed_attributes = {
        'a': ['href', 'title', 'target', 'rel'],
        'img': ['src', 'alt', 'title', 'width', 'height'],
        '*': ['class', 'id', 'style']  # Allow class and id for styling
    }
    
    # Clean HTML
    cleaned_html = clean(
        html_content,
        tags=allowed_tags,
        attributes=allowed_attributes,
        strip=True,
        strip_comments=True
    )
    
    return cleaned_html


def compress_text(text: str) -> str:
    """
    Compress text by removing extra whitespace
    """
    import re
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove whitespace around punctuation
    text = re.sub(r'\s*([.,;:!?])\s*', r'\1 ', text)
    
    # Trim leading/trailing whitespace
    text = text.strip()
    
    return text


def extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
    """
    Extract keywords from text (simple implementation)
    """
    import re
    from collections import Counter
    
    # Remove punctuation and convert to lowercase
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    
    # Common stop words to exclude
    stop_words = {
        'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'any',
        'can', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has',
        'him', 'his', 'how', 'man', 'new', 'now', 'old', 'see', 'two',
        'way', 'who', 'boy', 'did', 'its', 'let', 'put', 'say', 'she',
        'too', 'use', 'was', 'why'
    }
    
    # Filter out stop words
    filtered_words = [word for word in words if word not in stop_words]
    
    # Count word frequencies
    word_counts = Counter(filtered_words)
    
    # Get most common keywords
    keywords = [word for word, count in word_counts.most_common(max_keywords)]
    
    return keywords


def calculate_reading_time(text: str, words_per_minute: int = 200) -> Dict[str, Any]:
    """
    Calculate estimated reading time for text
    """
    import re
    
    # Count words
    words = re.findall(r'\b\w+\b', text)
    word_count = len(words)
    
    # Calculate reading time in minutes
    minutes = word_count / words_per_minute
    
    # Round up to nearest minute
    if minutes < 1:
        reading_time = "Less than a minute"
        minutes_rounded = 1
    else:
        minutes_rounded = int(minutes) + (1 if minutes % 1 > 0.5 else 0)
        reading_time = f"{minutes_rounded} minute{'s' if minutes_rounded > 1 else ''}"
    
    return {
        'word_count': word_count,
        'minutes': minutes,
        'minutes_rounded': minutes_rounded,
        'reading_time': reading_time,
        'words_per_minute': words_per_minute
    }


def generate_qr_code(data: str, size: int = 200) -> Optional[str]:
    """
    Generate QR code as base64 string
    """
    try:
        import qrcode
        import io
        import base64
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(data)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffered = io.BytesIO()
        img.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
        
    except ImportError:
        logger.warning("qrcode package not installed")
        return None
    except Exception as e:
        logger.error(f"Error generating QR code: {e}")
        return None


def format_timestamp(timestamp: Union[datetime, str], format_type: str = 'human') -> str:
    """
    Format timestamp for display
    """
    if isinstance(timestamp, str):
        try:
            timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        except:
            return timestamp
    
    if format_type == 'human':
        # Human readable relative time (e.g., "2 hours ago")
        now = timezone.now()
        diff = now - timestamp
        
        if diff.days > 365:
            years = diff.days // 365
            return f"{years} year{'s' if years > 1 else ''} ago"
        elif diff.days > 30:
            months = diff.days // 30
            return f"{months} month{'s' if months > 1 else ''} ago"
        elif diff.days > 0:
            return f"{diff.days} day{'s' if diff.days > 1 else ''} ago"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
        else:
            return "Just now"
    
    elif format_type == 'short':
        return timestamp.strftime('%b %d, %Y')
    
    elif format_type == 'long':
        return timestamp.strftime('%B %d, %Y at %I:%M %p')
    
    elif format_type == 'iso':
        return timestamp.isoformat()
    
    else:
        return timestamp.strftime(format_type)


def get_client_ip(request: HttpRequest) -> Optional[str]:
    """
    Get client IP address from request
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    
    return ip


def get_user_agent_info(request: HttpRequest) -> Dict[str, Any]:
    """
    Parse user agent string
    """
    from user_agents import parse
    
    user_agent_string = request.META.get('HTTP_USER_AGENT', '')
    user_agent = parse(user_agent_string)
    
    return {
        'browser': {
            'family': user_agent.browser.family,
            'version': str(user_agent.browser.version),
        },
        'os': {
            'family': user_agent.os.family,
            'version': str(user_agent.os.version),
        },
        'device': {
            'family': user_agent.device.family,
            'brand': user_agent.device.brand,
            'model': user_agent.device.model,
        },
        'is_mobile': user_agent.is_mobile,
        'is_tablet': user_agent.is_tablet,
        'is_pc': user_agent.is_pc,
        'is_bot': user_agent.is_bot,
        'is_touch_capable': user_agent.is_touch_capable,
    }


def generate_file_hash(file_path: str, algorithm: str = 'sha256') -> Optional[str]:
    """
    Generate hash of a file
    """
    try:
        hash_func = hashlib.new(algorithm)
        
        with open(file_path, 'rb') as f:
            # Read file in chunks to handle large files
            for chunk in iter(lambda: f.read(4096), b''):
                hash_func.update(chunk)
        
        return hash_func.hexdigest()
        
    except Exception as e:
        logger.error(f"Error generating file hash: {e}")
        return None


def validate_file_extension(filename: str, allowed_extensions: List[str]) -> bool:
    """
    Validate file extension
    """
    import os
    
    ext = os.path.splitext(filename)[1].lower()
    return ext in allowed_extensions


def validate_file_size(file_size: int, max_size_mb: int) -> bool:
    """
    Validate file size
    """
    max_size_bytes = max_size_mb * 1024 * 1024
    return file_size <= max_size_bytes


def convert_size_to_mb(size_bytes: int) -> float:
    """
    Convert bytes to megabytes
    """
    return round(size_bytes / (1024 * 1024), 2)


def create_short_url(long_url: str) -> str:
    """
    Create short URL (simple implementation)
    """
    import base64
    
    # Create hash of URL
    url_hash = hashlib.md5(long_url.encode()).hexdigest()[:8]
    
    # Base64 encode to make it URL-safe
    short_code = base64.urlsafe_b64encode(url_hash.encode()).decode()[:6]
    
    return short_code


def calculate_age(birth_date: datetime) -> int:
    """
    Calculate age from birth date
    """
    today = timezone.now().date()
    
    # Handle timezone-aware datetimes
    if hasattr(birth_date, 'date'):
        birth_date = birth_date.date()
    
    age = today.year - birth_date.year
    
    # Adjust if birthday hasn't occurred this year
    if (today.month, today.day) < (birth_date.month, birth_date.day):
        age -= 1
    
    return age


def is_valid_date(date_string: str, date_format: str = '%Y-%m-%d') -> bool:
    """
    Check if date string is valid
    """
    try:
        datetime.strptime(date_string, date_format)
        return True
    except ValueError:
        return False


def get_current_semester() -> Dict[str, Any]:
    """
    Get current academic semester
    """
    now = timezone.now()
    month = now.month
    year = now.year
    
    if 1 <= month <= 5:
        semester = "Spring"
    elif 6 <= month <= 8:
        semester = "Summer"
    else:
        semester = "Fall"
    
    return {
        'semester': semester,
        'year': year,
        'code': f"{semester[:2]}{str(year)[-2:]}".upper(),
        'full_name': f"{semester} {year}"
    }


def generate_certificate_id() -> str:
    """
    Generate unique certificate ID
    """
    import secrets
    
    year = timezone.now().year
    random_part = secrets.token_hex(4).upper()
    
    return f"CERT-{year}-{random_part}"


def calculate_completion_stats(
    completed: int,
    total: int,
    previous_completed: int = 0,
    previous_total: int = 0
) -> Dict[str, Any]:
    """
    Calculate completion statistics with improvement metrics
    """
    current_percentage = calculate_percentage(completed, total) if total > 0 else 0
    
    stats = {
        'completed': completed,
        'total': total,
        'percentage': current_percentage,
        'remaining': total - completed,
    }
    
    # Calculate improvement if previous stats provided
    if previous_total > 0:
        previous_percentage = calculate_percentage(previous_completed, previous_total)
        improvement = current_percentage - previous_percentage
        
        stats.update({
            'previous_percentage': previous_percentage,
            'improvement': improvement,
            'improvement_absolute': completed - previous_completed,
            'is_improved': improvement > 0,
        })
    
    return stats


def create_analytics_time_series(
    start_date: datetime,
    end_date: datetime,
    interval: str = 'day'
) -> List[Dict[str, Any]]:
    """
    Create time series for analytics data
    """
    import pandas as pd
    
    # Generate date range
    if interval == 'day':
        freq = 'D'
    elif interval == 'week':
        freq = 'W'
    elif interval == 'month':
        freq = 'M'
    else:
        freq = 'D'
    
    date_range = pd.date_range(start=start_date, end=end_date, freq=freq)
    
    # Create time series structure
    time_series = []
    for date in date_range:
        time_series.append({
            'date': date.strftime('%Y-%m-%d'),
            'timestamp': date.isoformat(),
            'value': 0,
            'count': 0,
            'average': 0,
        })
    
    return time_series


def normalize_text(text: str) -> str:
    """
    Normalize text by removing accents and special characters
    """
    import unicodedata
    
    # Normalize unicode
    text = unicodedata.normalize('NFKD', text)
    
    # Remove non-ASCII characters
    text = text.encode('ASCII', 'ignore').decode('ASCII')
    
    # Convert to lowercase
    text = text.lower()
    
    # Remove extra whitespace
    text = ' '.join(text.split())
    
    return text


def generate_secure_filename(filename: str) -> str:
    """
    Generate secure filename by removing special characters
    """
    import os
    import re
    
    # Get filename without extension
    name, ext = os.path.splitext(filename)
    
    # Remove special characters
    name = re.sub(r'[^\w\s-]', '', name)
    name = re.sub(r'[-\s]+', '-', name)
    name = name.strip('-')
    
    # Add timestamp to prevent collisions
    timestamp = str(int(timezone.now().timestamp()))[-6:]
    secure_name = f"{name}_{timestamp}{ext}"
    
    return secure_name.lower()


def calculate_engagement_score(
    login_days: int,
    time_spent_minutes: int,
    lessons_completed: int,
    assignments_submitted: int,
    max_possible: Dict[str, int] = None
) -> Dict[str, Any]:
    """
    Calculate user engagement score
    """
    if max_possible is None:
        max_possible = {
            'login_days': 7,
            'time_spent_minutes': 7 * 60,  # 7 hours per week
            'lessons_completed': 10,
            'assignments_submitted': 5,
        }
    
    # Calculate individual scores (0-100)
    login_score = min(100, (login_days / max_possible['login_days']) * 100) if max_possible['login_days'] > 0 else 0
    time_score = min(100, (time_spent_minutes / max_possible['time_spent_minutes']) * 100) if max_possible['time_spent_minutes'] > 0 else 0
    lessons_score = min(100, (lessons_completed / max_possible['lessons_completed']) * 100) if max_possible['lessons_completed'] > 0 else 0
    assignments_score = min(100, (assignments_submitted / max_possible['assignments_submitted']) * 100) if max_possible['assignments_submitted'] > 0 else 0
    
    # Weighted average
    weights = {
        'login': 0.3,      # Regularity
        'time': 0.25,      # Time investment
        'lessons': 0.25,   # Content consumption
        'assignments': 0.2, # Active participation
    }
    
    total_score = (
        login_score * weights['login'] +
        time_score * weights['time'] +
        lessons_score * weights['lessons'] +
        assignments_score * weights['assignments']
    )
    
    # Determine engagement level
    if total_score >= 80:
        level = 'high'
    elif total_score >= 50:
        level = 'medium'
    elif total_score >= 20:
        level = 'low'
    else:
        level = 'inactive'
    
    return {
        'total_score': round(total_score, 2),
        'level': level,
        'breakdown': {
            'login': round(login_score, 2),
            'time': round(time_score, 2),
            'lessons': round(lessons_score, 2),
            'assignments': round(assignments_score, 2),
        },
        'weights': weights,
        'raw_data': {
            'login_days': login_days,
            'time_spent_minutes': time_spent_minutes,
            'lessons_completed': lessons_completed,
            'assignments_submitted': assignments_submitted,
        }
    }


def validate_json_schema(data: Dict[str, Any], schema: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate data against JSON schema (simplified implementation)
    """
    errors = []
    
    def validate_field(field_name: str, field_value: Any, field_schema: Dict[str, Any]) -> List[str]:
        field_errors = []
        
        # Check required
        if field_schema.get('required', False) and field_value is None:
            field_errors.append(f"{field_name} is required")
            return field_errors
        
        # Skip if field is optional and not provided
        if field_value is None and not field_schema.get('required', False):
            return field_errors
        
        # Check type
        expected_type = field_schema.get('type')
        if expected_type:
            type_map = {
                'string': str,
                'integer': int,
                'number': (int, float),
                'boolean': bool,
                'array': list,
                'object': dict,
            }
            
            if expected_type in type_map:
                expected_types = type_map[expected_type]
                if not isinstance(field_value, expected_types):
                    field_errors.append(f"{field_name} should be {expected_type}")
        
        # Check enum
        enum_values = field_schema.get('enum')
        if enum_values and field_value not in enum_values:
            field_errors.append(f"{field_name} should be one of {enum_values}")
        
        # Check min/max for numbers
        if isinstance(field_value, (int, float)):
            min_val = field_schema.get('minimum')
            max_val = field_schema.get('maximum')
            
            if min_val is not None and field_value < min_val:
                field_errors.append(f"{field_name} should be >= {min_val}")
            
            if max_val is not None and field_value > max_val:
                field_errors.append(f"{field_name} should be <= {max_val}")
        
        # Check min/max length for strings and arrays
        if isinstance(field_value, (str, list)):
            min_length = field_schema.get('minLength')
            max_length = field_schema.get('maxLength')
            
            if min_length is not None and len(field_value) < min_length:
                field_errors.append(f"{field_name} should have at least {min_length} characters/items")
            
            if max_length is not None and len(field_value) > max_length:
                field_errors.append(f"{field_name} should have at most {max_length} characters/items")
        
        # Recursively validate nested objects
        if isinstance(field_value, dict) and 'properties' in field_schema:
            properties = field_schema.get('properties', {})
            for prop_name, prop_schema in properties.items():
                prop_value = field_value.get(prop_name)
                prop_errors = validate_field(
                    f"{field_name}.{prop_name}",
                    prop_value,
                    prop_schema
                )
                field_errors.extend(prop_errors)
        
        # Validate array items
        if isinstance(field_value, list) and 'items' in field_schema:
            item_schema = field_schema['items']
            for i, item in enumerate(field_value):
                item_errors = validate_field(
                    f"{field_name}[{i}]",
                    item,
                    item_schema
                )
                field_errors.extend(item_errors)
        
        return field_errors
    
    # Validate each field in schema
    properties = schema.get('properties', {})
    for field_name, field_schema in properties.items():
        field_value = data.get(field_name)
        field_errors = validate_field(field_name, field_value, field_schema)
        errors.extend(field_errors)
    
    # Check required fields
    required_fields = schema.get('required', [])
    for field_name in required_fields:
        if field_name not in data:
            errors.append(f"{field_name} is required")
    
    return {
        'is_valid': len(errors) == 0,
        'errors': errors,
        'error_count': len(errors)
    }


def create_cache_key(*args, **kwargs) -> str:
    """
    Create consistent cache key from arguments
    """
    key_parts = []
    
    # Add positional arguments
    for arg in args:
        if isinstance(arg, (str, int, float, bool, type(None))):
            key_parts.append(str(arg))
        elif hasattr(arg, 'id'):
            key_parts.append(f"{arg.__class__.__name__}:{arg.id}")
        else:
            key_parts.append(hashlib.md5(str(arg).encode()).hexdigest()[:8])
    
    # Add keyword arguments
    for key, value in sorted(kwargs.items()):
        key_parts.append(f"{key}:{value}")
    
    # Join with separator
    cache_key = "::".join(key_parts)
    
    # Ensure key is not too long
    if len(cache_key) > 200:
        cache_key = hashlib.md5(cache_key.encode()).hexdigest()
    
    return f"cache:{cache_key}"


def benchmark_function(func, *args, **kwargs) -> Dict[str, Any]:
    """
    Benchmark function execution time
    """
    import time
    
    start_time = time.time()
    start_cpu = time.process_time()
    
    try:
        result = func(*args, **kwargs)
        success = True
    except Exception as e:
        result = e
        success = False
    
    end_time = time.time()
    end_cpu = time.process_time()
    
    return {
        'function': func.__name__,
        'success': success,
        'result': result if success else str(result),
        'wall_time_ms': round((end_time - start_time) * 1000, 2),
        'cpu_time_ms': round((end_cpu - start_cpu) * 1000, 2),
        'timestamp': timezone.now().isoformat(),
    }


def retry_on_exception(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """
    Decorator to retry function on exception
    """
    def decorator(func):
        import time
        
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt < max_retries - 1:
                        # Calculate delay with exponential backoff
                        current_delay = delay * (backoff ** attempt)
                        logger.warning(
                            f"Retry {attempt + 1}/{max_retries} for {func.__name__}: "
                            f"{str(e)}. Waiting {current_delay}s..."
                        )
                        time.sleep(current_delay)
                    else:
                        logger.error(
                            f"Failed after {max_retries} attempts for {func.__name__}: "
                            f"{str(e)}"
                        )
            
            # If all retries failed, raise the last exception
            raise last_exception
        
        return wrapper
    
    return decorator


def measure_execution_time(func):
    """
    Decorator to measure function execution time
    """
    import functools
    import time
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        execution_time = end_time - start_time
        
        # Log if execution is slow
        if execution_time > 1.0:  # More than 1 second
            logger.warning(
                f"Slow function: {func.__name__} took {execution_time:.2f}s "
                f"with args={args}, kwargs={kwargs}"
            )
        
        return result
    
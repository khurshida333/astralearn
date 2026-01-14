import secrets
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone


def generate_verification_token():
    return secrets.token_urlsafe(32)


def send_verification_email(user):
    print(f"\n{'='*50}")
    print(f"ATTEMPTING TO SEND EMAIL TO: {user.email}")
    print(f"{'='*50}")
    
    token = generate_verification_token()
    user.email_verification_token = token
    user.email_verification_sent_at = timezone.now()
    user.save()
    
    print(f"✓ Token generated: {token[:20]}...")
    print(f"✓ Token saved to database")
    
    # Use backend URL if frontend doesn't handle verification
    backend_url = getattr(settings, 'BACKEND_URL', 'http://127.0.0.1:8000')
    verification_url = f"{backend_url}/accounts/verify-email/{token}/"
    
    print(f"✓ Verification URL: {verification_url}")
    print(f"✓ Email settings:")
    print(f"  - EMAIL_HOST_USER: {settings.EMAIL_HOST_USER}")
    print(f"  - EMAIL_HOST: {settings.EMAIL_HOST}")
    print(f"  - EMAIL_PORT: {settings.EMAIL_PORT}")
    
    try:
        result = send_mail(
            subject="Verify your email - Learning Platform",
            message=f"""Hello,

Please verify your email by clicking the link below:

{verification_url}

This link will expire in 24 hours.

Thank you!""",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        print(f"✓ Email sent successfully! Result: {result}")
        print(f"{'='*50}\n")
        return True
    except Exception as e:
        print(f"✗ ERROR sending email: {e}")
        print(f"{'='*50}\n")
        import traceback
        traceback.print_exc()
        raise e
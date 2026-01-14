# accounts/services.py

import secrets
import pyotp
from datetime import timedelta

from django.utils import timezone
from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth import get_user_model

from .models import UserSession, AuditLog
from .selectors import (
    get_user_by_email,
    get_user_by_email_verification_token,
    get_user_by_password_reset_token
)
from .utils import send_verification_email

User = get_user_model()


# ==============================
# USER SERVICES
# ==============================

def create_user(*, email, password, role="student"):
    user = User.objects.create_user(
        email=email,
        password=password,
        role=role
    )

    send_verification_email(user)
    return user


def verify_user_email(token: str):
    user = get_user_by_email_verification_token(token)

    if not user:
        raise ValueError("Invalid verification token")

    if user.email_verification_sent_at:
        expiry = user.email_verification_sent_at + timedelta(hours=24)
        if timezone.now() > expiry:
            raise ValueError("Verification token expired")

    user.is_email_verified = True
    user.email_verification_token = ""
    user.save(update_fields=["is_email_verified", "email_verification_token"])

    return user


# ==============================
# PASSWORD RESET SERVICES
# ==============================

def request_password_reset(email: str):
    user = get_user_by_email(email)
    if not user:
        return  # Do not reveal user existence

    token = secrets.token_urlsafe(32)
    user.password_reset_token = token
    user.password_reset_sent_at = timezone.now()
    user.save(update_fields=["password_reset_token", "password_reset_sent_at"])

    reset_url = f"{settings.FRONTEND_URL}/reset-password/{token}"

    send_mail(
        subject="Password Reset Request",
        message=f"Click here to reset your password: {reset_url}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )


def confirm_password_reset(token: str, new_password: str):
    user = get_user_by_password_reset_token(token)

    if not user:
        raise ValueError("Invalid reset token")

    expiry = user.password_reset_sent_at + timedelta(hours=1)
    if timezone.now() > expiry:
        raise ValueError("Reset token expired")

    user.set_password(new_password)
    user.password_reset_token = ""
    user.save(update_fields=["password", "password_reset_token"])

    return user


# ==============================
# 2FA SERVICES
# ==============================

def generate_2fa_secret(user):
    if user.two_factor_enabled:
        raise ValueError("2FA already enabled")

    secret = pyotp.random_base32()
    user.two_factor_secret = secret
    user.save(update_fields=["two_factor_secret"])

    totp = pyotp.TOTP(secret)
    return {
        "secret": secret,
        "provisioning_uri": totp.provisioning_uri(
            name=user.email,
            issuer_name="YourApp"
        )
    }


def verify_2fa(user, otp_code: str):
    totp = pyotp.TOTP(user.two_factor_secret)

    if not totp.verify(otp_code):
        raise ValueError("Invalid OTP code")

    user.two_factor_enabled = True
    user.save(update_fields=["two_factor_enabled"])

    return True


# ==============================
# SESSION SERVICES
# ==============================

def create_user_session(*, user, session_token, device_info, ip_address):
    return UserSession.objects.create(
        user=user,
        session_token=session_token,
        device_info=device_info,
        ip_address=ip_address
    )


def revoke_user_session(*, session_id, user):
    UserSession.objects.filter(
        id=session_id,
        user=user
    ).update(is_active=False)


# ==============================
# AUDIT LOG SERVICES
# ==============================

def log_user_action(*, user, action, ip_address, details=None):
    return AuditLog.objects.create(
        user=user,
        action=action,
        ip_address=ip_address,
        details=details or {}
    )
def ensure_user_not_deleted(user):
    if user.is_deleted:
        raise ValueError("User account is deactivated")

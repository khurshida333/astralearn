# accounts/selectors.py

from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

from .models import UserSession, AuditLog

User = get_user_model()
User.active.all()


# ==============================
# USER SELECTORS
# ==============================

def get_user_by_email(email: str):
    return User.objects.filter(email=email, is_deleted=False).first()


def get_user_by_id(user_id):
    return User.objects.filter(id=user_id, is_deleted=False).first()


def get_user_by_email_verification_token(token: str):
    return User.objects.filter(
        email_verification_token=token,
        is_deleted=False
    ).first()


def get_user_by_password_reset_token(token: str):
    return User.objects.filter(
        password_reset_token=token,
        is_deleted=False
    ).first()


def get_active_users():
    return User.objects.filter(is_active=True, is_deleted=False)


def get_users_by_role(role: str):
    return User.objects.filter(
        role=role,
        is_active=True,
        is_deleted=False
    )


# ==============================
# SESSION SELECTORS
# ==============================

def get_active_sessions_for_user(user):
    return UserSession.objects.filter(
        user=user,
        is_active=True
    )


def get_session_by_id(session_id, user):
    return UserSession.objects.filter(
        id=session_id,
        user=user,
        is_active=True
    ).first()


def get_recent_sessions(minutes=30):
    threshold = timezone.now() - timedelta(minutes=minutes)
    return UserSession.objects.filter(
        last_activity__gte=threshold,
        is_active=True
    )


# ==============================
# AUDIT LOG SELECTORS
# ==============================

def get_audit_logs_for_user(user):
    return AuditLog.objects.filter(user=user).order_by('-timestamp')


def get_recent_audit_logs(limit=50):
    return AuditLog.objects.all().order_by('-timestamp')[:limit]


# ==============================
# ADMIN DASHBOARD SELECTORS
# ==============================

def get_user_counts_by_role():
    return {
        "students": User.objects.filter(role="student").count(),
        "instructors": User.objects.filter(role="instructor").count(),
        "admins": User.objects.filter(role="admin").count(),
    }


def get_recent_users(limit=10):
    return User.objects.order_by("-date_joined")[:limit]


def get_recent_login_logs(limit=20):
    return AuditLog.objects.filter(
        action="login"
    ).order_by("-timestamp")[:limit]


def get_active_session_count():
    return UserSession.objects.filter(is_active=True).count()

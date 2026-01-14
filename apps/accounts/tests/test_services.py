import pytest
from django.contrib.auth import get_user_model
from accounts.services import create_user, verify_user_email

User = get_user_model()

@pytest.mark.django_db
def test_create_user():
    user = create_user(
        email="test@example.com",
        password="strongpass123",
        role="student"
    )
    assert user.email == "test@example.com"
    assert user.check_password("strongpass123")
    assert user.role == "student"


@pytest.mark.django_db
def test_verify_user_email():
    user = User.objects.create_user(
        email="verify@test.com",
        password="pass"
    )
    user.email_verification_token = "abc123"
    user.save()

    verified_user = verify_user_email("abc123")
    assert verified_user.is_email_verified is True

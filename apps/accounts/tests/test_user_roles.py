import pytest
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.mark.django_db
def test_user_role_instructor():
    user = User.objects.create_user(
        email="inst@example.com",
        password="pass1234",
        role="instructor",
    )
    assert user.role == "instructor"


@pytest.mark.django_db
def test_user_role_admin():
    user = User.objects.create_user(
        email="admin@example.com",
        password="pass1234",
        role="admin",
    )
    assert user.role == "admin"

@pytest.mark.django_db
def test_soft_delete_flag():
    user = User.objects.create_user(
        email="student@example.com",
        password="pass1234",
    )
    assert user.is_deleted is False

    user.is_deleted = True
    user.save()

    user.refresh_from_db()
    assert user.is_deleted is True

@pytest.mark.django_db
def test_create_superuser_defaults_to_admin_role():
    admin = User.objects.create_superuser(
        email="super@example.com",
        password="pass1234",
    )

    assert admin.role == "admin"
    assert admin.is_staff is True
    assert admin.is_superuser is True

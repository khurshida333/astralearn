import pytest
from django.contrib.auth import get_user_model

User = get_user_model()

@pytest.mark.django_db
def test_user_default_role_is_student():
    user = User.objects.create_user(
        email="akhurshida70@gmail.com",
        password="pass1234",
    )
    assert user.role == "student"

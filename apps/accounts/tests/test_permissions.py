from accounts.permissions import IsAdminUser
from django.contrib.auth import get_user_model

User = get_user_model()

def test_is_admin_permission():
    user = User(role="admin", is_authenticated=True)
    perm = IsAdminUser()
    assert perm.has_permission(type("r", (), {"user": user}), None)

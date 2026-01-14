from django.urls import path
from .views import (
    HealthCheckView, 
    RegisterView, 
    verify_email,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    UserProfileView,
    Enable2FAView, 
    Verify2FAView, 
    CustomTokenObtainPairView  # ✅ Your custom view with 2FA
)
from .admin_views import (
    AdminDashboardStatsView,
    AdminRecentUsersView,
    AdminAuditLogsView,
)
from .admin_user_views import (
    AdminUserListView,
    AdminDeactivateUserView,
)
from rest_framework_simplejwt.views import TokenRefreshView  # Only need this one

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="accounts-health"),
    path("signup/", RegisterView.as_view(), name="signup"),
    
    # ✅ FIXED: Use CustomTokenObtainPairView for login (with 2FA support)
    path("login/", CustomTokenObtainPairView.as_view(), name="login"),
    
    path("refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("verify-email/<str:token>/", verify_email, name="verify-email"),
    path('profile/', UserProfileView.as_view(), name='user-profile'),

    # 2FA management endpoints
    path('2fa/enable/', Enable2FAView.as_view(), name='enable_2fa'),
    path('2fa/verify/', Verify2FAView.as_view(), name='verify_2fa'),
    
    # Password reset endpoints
    path("password-reset/request/", PasswordResetRequestView.as_view(), name="password-reset-request"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),

    path("admin/dashboard/", AdminDashboardStatsView.as_view()),
    path("admin/recent-users/", AdminRecentUsersView.as_view()),
    path("admin/audit-logs/", AdminAuditLogsView.as_view()),
    
    path("admin/users/", AdminUserListView.as_view()),
    path("admin/users/<uuid:user_id>/deactivate/", AdminDeactivateUserView.as_view()),

]
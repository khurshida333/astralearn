from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .permissions import IsAdminUser
from .selectors import (
    get_user_counts_by_role,
    get_recent_users,
    get_recent_login_logs,
    get_active_session_count,
)

class AdminDashboardStatsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        return Response({
            "user_counts": get_user_counts_by_role(),
            "active_sessions": get_active_session_count(),
        })


class AdminRecentUsersView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        users = get_recent_users()
        return Response([
            {
                "email": u.email,
                "role": u.role,
                "joined": u.date_joined,
            }
            for u in users
        ])


class AdminAuditLogsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        logs = get_recent_login_logs()
        return Response([
            {
                "user": log.user.email if log.user else None,
                "action": log.action,
                "ip": log.ip_address,
                "time": log.timestamp,
            }
            for log in logs
        ])

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .permissions import IsAdminUser
from .models import User

class AdminUserListView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        users = User.active.all()
        return Response([
            {
                "id": u.id,
                "email": u.email,
                "role": u.role,
                "active": u.is_active,
            }
            for u in users
        ])


class AdminDeactivateUserView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request, user_id):
        User.objects.filter(id=user_id).update(is_deleted=True)
        return Response({"message": "User soft-deleted"})

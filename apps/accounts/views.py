# accounts/views.py

from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from django_ratelimit.decorators import ratelimit
from django.utils.decorators import method_decorator

import pyotp
import qrcode
from io import BytesIO
import base64

from .serializers import (
    RegisterSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
    Verify2FASerializer,
)
from .selectors import (
    get_active_sessions_for_user,
)
from .services import (
    create_user,
    verify_user_email,
    request_password_reset,
    confirm_password_reset,
    generate_2fa_secret,
    verify_2fa,
)
from .models import UserSession


# =========================
# HEALTH
# =========================

class HealthCheckView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"status": "ok", "service": "accounts"})


# =========================
# REGISTER
# =========================

@method_decorator(ratelimit(key='ip', rate='5/m', method='POST'), name='dispatch')
class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = create_user(**serializer.validated_data)

        return Response(
            {
                "message": "User created successfully. Verification email sent.",
                "email": user.email,
                "role": user.role,
            },
            status=status.HTTP_201_CREATED,
        )


# =========================
# EMAIL VERIFICATION
# =========================

@api_view(["GET"])
@permission_classes([AllowAny])
def verify_email(request, token):
    try:
        user = verify_user_email(token)
    except ValueError as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    return Response(
        {
            "message": "Email verified successfully. You can now login.",
            "email": user.email,
        }
    )


# =========================
# PROFILE
# =========================

class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        return Response({
            "email": user.email,
            "role": user.role,
            "is_email_verified": user.is_email_verified,
            "two_factor_enabled": user.two_factor_enabled,
        })


# =========================
# PASSWORD RESET
# =========================

class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        request_password_reset(serializer.validated_data["email"])

        return Response(
            {"message": "If the email exists, a reset link has been sent."}
        )


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            confirm_password_reset(
                serializer.validated_data["token"],
                serializer.validated_data["new_password"],
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=400)

        return Response({"message": "Password reset successful"})


# =========================
# 2FA
# =========================

class Enable2FAView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = generate_2fa_secret(request.user)
        except ValueError as e:
            return Response({"error": str(e)}, status=400)

        # Generate QR
        qr = qrcode.make(data["provisioning_uri"])
        buffer = BytesIO()
        qr.save(buffer, format="PNG")

        return Response({
            "secret": data["secret"],
            "qr_code": f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}"
        })


class Verify2FAView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = Verify2FASerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            verify_2fa(request.user, serializer.validated_data["otp_code"])
        except ValueError as e:
            return Response({"error": str(e)}, status=400)

        return Response({"message": "2FA enabled successfully"})


# =========================
# JWT LOGIN WITH 2FA
# =========================

class CustomTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.user

        if user.two_factor_enabled:
            otp_code = request.data.get("otp_code")
            if not otp_code:
                return Response(
                    {"require_2fa": True},
                    status=status.HTTP_202_ACCEPTED,
                )

            totp = pyotp.TOTP(user.two_factor_secret)
            if not totp.verify(otp_code):
                return Response({"error": "Invalid OTP"}, status=400)

        return Response(serializer.validated_data)


# =========================
# ACTIVE SESSIONS
# =========================

class ActiveSessionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sessions = get_active_sessions_for_user(request.user)

        return Response([
            {
                "id": s.id,
                "device": s.device_info,
                "ip": s.ip_address,
                "last_activity": s.last_activity,
            }
            for s in sessions
        ])

    def delete(self, request, session_id):
        UserSession.objects.filter(
            id=session_id,
            user=request.user
        ).update(is_active=False)

        return Response({"message": "Session revoked"})

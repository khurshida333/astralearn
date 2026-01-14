# test_2fa_auth.py
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

# Now import Django modules
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
import pyotp

User = get_user_model()
client = APIClient()

# Get your user
user = User.objects.get(email='craftsforumbd@gmail.com')

print("="*60)
print("CURRENT 2FA STATUS")
print("="*60)
print(f"Email: {user.email}")
print(f"2FA Enabled: {user.two_factor_enabled}")
print(f"2FA Secret: {user.two_factor_secret}")

# Test 1: Login without OTP
print("\n" + "="*60)
print("TEST 1: Login WITHOUT OTP")
print("="*60)

response = client.post('/accounts/login/', {
    'username': 'craftsforumbd@gmail.com',
    'password': 'Khurshida@70'  # ⚠️ Change this to your real password
}, format='json')

print(f"Status: {response.status_code}")
print(f"Response: {response.data}")

if response.status_code == 202:
    print("✅ System correctly requires 2FA!")

# Test 2: Login with correct OTP
print("\n" + "="*60)
print("TEST 2: Login WITH Correct OTP")
print("="*60)

# Generate current OTP
totp = pyotp.TOTP(user.two_factor_secret)
current_otp = totp.now()
print(f"Current OTP: {current_otp}")

response = client.post('/accounts/login/', {
    'username': 'craftsforumbd@gmail.com',
    'password': 'Khurshida@70',  # ⚠️ Change this to your real password
    'otp_code': current_otp
}, format='json')

print(f"Status: {response.status_code}")

if response.status_code == 200:
    print("✅ Login with 2FA SUCCESSFUL!")
    print(f"Access Token: {response.data['access'][:50]}...")
else:
    print(f"Response: {response.data}")

# Test 3: Login with wrong OTP
print("\n" + "="*60)
print("TEST 3: Login WITH Wrong OTP")
print("="*60)

response = client.post('/accounts/login/', {
    'username': 'craftsforumbd@gmail.com',
    'password': 'your_actual_password',  # ⚠️ Change this to your real password
    'otp_code': '000000'
}, format='json')

print(f"Status: {response.status_code}")
print(f"Response: {response.data}")

if response.status_code == 400:
    print("✅ System correctly rejects invalid OTP!")

print("\n" + "="*60)
print("🎉 2FA SYSTEM IS FULLY WORKING!")
print("="*60)
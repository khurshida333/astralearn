import requests
import time

BASE_URL = "http://localhost:8000/accounts/signup/"

print("🚀 Testing rate limiting...\n")

for i in range(1, 11):
    payload = {
        "username": f"testuser{i}",
        "email": f"test{i}@example.com",
        "password": "Test123!",
        "password2": "Test123!"
    }
    
    try:
        response = requests.post(BASE_URL, json=payload)
        
        if response.status_code == 201:
            print(f"✅ Request {i}: Status {response.status_code} - SUCCESS")
        elif response.status_code == 429:
            print(f"🚫 Request {i}: Status {response.status_code} - RATE LIMITED!")
        elif response.status_code == 403:
            print(f"🚫 Request {i}: Status {response.status_code} - RATE LIMITED!")
        else:
            print(f"⚠️  Request {i}: Status {response.status_code} - {response.text[:100]}")
    except Exception as e:
        print(f"❌ Request {i}: ERROR - {e}")
    
    time.sleep(0.2)

print("\n✨ Test complete!")
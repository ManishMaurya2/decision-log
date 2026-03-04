import requests
import json

# Test registration as engineer
payload = {
    "email": "engineer@test.com",
    "name": "Test Engineer",
    "password": "password123",
    "role": "engineer"
}

try:
    response = requests.post(
        "http://localhost:5000/auth/register",
        json=payload,
        timeout=5
    )
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")

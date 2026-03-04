import requests
import json
import uuid

roles = ["admin", "engineer", "trainee"]

for i, role in enumerate(roles):
    unique_id = str(uuid.uuid4())[:8]
    payload = {
        "email": f"{role}-{unique_id}@test.com",
        "name": f"Test {role.title()}",
        "password": "password123",
        "role": role
    }
    
    try:
        response = requests.post(
            "http://localhost:5000/auth/register",
            json=payload,
            timeout=5
        )
        print(f"\n{role.upper()} Registration:")
        print(f"  Status: {response.status_code}")
        data = response.json()
        if response.status_code == 201:
            print(f"  ✓ Success! User registered as '{data['user']['role']}'")
        else:
            print(f"  ✗ Error: {data.get('error', 'Unknown error')}")
    except Exception as e:
        print(f"\n{role.upper()} Registration: Error - {e}")

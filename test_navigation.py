import requests
import uuid
import json

BASE_URL = "http://localhost:5000"

# Test 1: Register as Engineer
print("=" * 60)
print("TEST 1: Register New Engineer")
print("=" * 60)

engineer_email = f"eng-{str(uuid.uuid4())[:6]}@test.com"
register_payload = {
    "email": engineer_email,
    "name": "Test Engineer",
    "password": "password123",
    "role": "engineer"
}

reg_response = requests.post(
    f"{BASE_URL}/auth/register",
    json=register_payload
)

print(f"Status: {reg_response.status_code}")
if reg_response.status_code == 201:
    data = reg_response.json()
    token = data['token']
    user = data['user']
    print(f"✓ Registered successfully!")
    print(f"  Email: {user['email']}")
    print(f"  Role: {user['role']}")
    print(f"  Token received: {token[:20]}...")
    print(f"  → Frontend should NOW show dashboard (no reload needed)")
    
    # Test 2: That user can immediately create a proposal
    print("\n" + "=" * 60)
    print("TEST 2: Immediately Create Proposal After Registration")
    print("=" * 60)
    
    create_payload = {
        "title": "Use Docker",
        "context": "We need containerization",
        "decision": "Use Docker and Kubernetes",
        "consequences": "Need DevOps team"
    }
    
    create_response = requests.post(
        f"{BASE_URL}/api/decisions",
        json=create_payload,
        headers={"Authorization": f"Bearer {token}"}
    )
    
    print(f"Status: {create_response.status_code}")
    if create_response.status_code == 201:
        proposal = create_response.json()
        print(f"✓ Proposal created successfully!")
        print(f"  Proposal ID: {proposal['id']}")
        print(f"  Status: {proposal['status']}")
        print(f"  Title: {proposal['title']}")
    else:
        print(f"✗ Failed to create proposal: {create_response.json()}")
else:
    print(f"✗ Registration failed: {reg_response.json()}")

# Test 3: Login
print("\n" + "=" * 60)
print("TEST 3: Login Existing User")
print("=" * 60)

login_payload = {
    "email": "engineer@test.com",
    "password": "password123",
    "role": "engineer"
}

# First register an engineer for login testing
reg_payload = {
    "email": "engineer@test.com",
    "name": "Engineer User",
    "password": "password123",
    "role": "engineer"
}

pre_reg = requests.post(f"{BASE_URL}/auth/register", json=reg_payload)
if pre_reg.status_code != 201:
    # Already exists, that's OK
    pass

login_response = requests.post(f"{BASE_URL}/auth/login", json=login_payload)

print(f"Status: {login_response.status_code}")
if login_response.status_code == 200:
    data = login_response.json()
    print(f"✓ Login successful!")
    print(f"  User: {data['user']['name']} ({data['user']['role']})")
    print(f"  Token received: {data['token'][:20]}...")
    print(f"  → Frontend should NOW show dashboard (no reload needed)")
else:
    print(f"✗ Login failed: {login_response.json()}")

print("\n" + "=" * 60)
print("✅ Test Complete!")
print("=" * 60)
print("\nFrontend should NOW immediately show the dashboard after")
print("login/register WITHOUT requiring a manual page reload.")

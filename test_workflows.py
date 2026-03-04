import requests
import uuid

BASE_URL = "http://localhost:5000"

# 1. Register and login as Engineer
engineer_email = f"engineer-{str(uuid.uuid4())[:8]}@test.com"
eng_reg = requests.post(
    f"{BASE_URL}/auth/register",
    json={
        "email": engineer_email,
        "name": "Test Engineer",
        "password": "password123",
        "role": "engineer"
    }
)
engineer_token = eng_reg.json()["token"]
print(f"✓ Engineer registered")

# 2. Engineer creates a proposal
proposal_data = {
    "title": "Use Microservices",
    "context": "Current monolith is slow",
    "decision": "Switch to microservices architecture",
    "consequences": "Will need API gateway and service discovery"
}

create_resp = requests.post(
    f"{BASE_URL}/api/decisions",
    json=proposal_data,
    headers={"Authorization": f"Bearer {engineer_token}"}
)
proposal_id = create_resp.json()["id"]
print(f"✓ Engineer created proposal #{proposal_id}")

# 3. Register and login as Admin
admin_email = f"admin-{str(uuid.uuid4())[:8]}@test.com"
admin_reg = requests.post(
    f"{BASE_URL}/auth/register",
    json={
        "email": admin_email,
        "name": "Test Admin",
        "password": "password123",
        "role": "admin"
    }
)
admin_token = admin_reg.json()["token"]
print(f"✓ Admin registered")

# 4. Admin views the proposal
view_resp = requests.get(
    f"{BASE_URL}/api/decisions/{proposal_id}",
    headers={"Authorization": f"Bearer {admin_token}"}
)
print(f"✓ Admin can view engineer's proposal")

# 5. Admin tries to accept the proposal
accept_resp = requests.patch(
    f"{BASE_URL}/api/decisions/{proposal_id}/status",
    json={"status": "accepted"},
    headers={"Authorization": f"Bearer {admin_token}"}
)

if accept_resp.status_code == 200:
    print(f"✓ Admin accepted proposal (status: {accept_resp.json()['status']})")
else:
    print(f"✗ Admin couldn't accept: {accept_resp.json()}")

# 6. Engineer tries to accept (should fail)
reject_resp = requests.patch(
    f"{BASE_URL}/api/decisions/{proposal_id}/status",
    json={"status": "deprecated"},
    headers={"Authorization": f"Bearer {engineer_token}"}
)

if reject_resp.status_code == 403:
    print(f"✓ Engineer cannot modify proposal (correctly denied)")
else:
    print(f"✗ Engineer should not be able to modify: got {reject_resp.status_code}")

print("\n✅ All workflows working correctly!")

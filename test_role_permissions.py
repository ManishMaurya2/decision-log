import requests
import json
import uuid

BASE_URL = "http://localhost:5000"

def test_role_permissions():
    """Test that admins and engineers can create, trainees cannot"""
    
    test_proposal = {
        "title": "Test Proposal",
        "context": "Testing role permissions",
        "decision": "Engineers and admins should be able to create",
        "consequences": "Trainees should not"
    }
    
    roles = {
        "admin": True,      # Can create
        "engineer": True,   # Can create
        "trainee": False    # Cannot create
    }
    
    print("Testing CREATE proposal permissions:\n")
    
    for role, can_create in roles.items():
        # First register a user
        unique_id = str(uuid.uuid4())[:8]
        user_email = f"{role}-{unique_id}@test.com"
        
        reg_payload = {
            "email": user_email,
            "name": f"Test {role.title()}",
            "password": "password123",
            "role": role
        }
        
        reg_response = requests.post(
            f"{BASE_URL}/auth/register",
            json=reg_payload
        )
        
        if reg_response.status_code != 201:
            print(f"✗ {role.upper()}: Failed to register")
            continue
        
        token = reg_response.json()["token"]
        
        # Now try to create a proposal
        create_response = requests.post(
            f"{BASE_URL}/api/decisions",
            json=test_proposal,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        if can_create:
            if create_response.status_code == 201:
                print(f"✓ {role.upper()}: Can create proposals ✓")
            else:
                print(f"✗ {role.upper()}: Should be able to create but got {create_response.status_code}")
                print(f"  Error: {create_response.json()}")
        else:
            if create_response.status_code == 403:
                print(f"✓ {role.upper()}: Cannot create proposals ✓")
            else:
                print(f"✗ {role.upper()}: Should get 403 but got {create_response.status_code}")
                print(f"  Response: {create_response.json()}")

if __name__ == "__main__":
    test_role_permissions()

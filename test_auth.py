#!/usr/bin/env python3
"""
Simple test script to verify auth workflow.
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def test_auth_flow():
    print("🧪 Testing Authentication Flow\n")
    
    # Test 1: Register a new user
    print("1️⃣  Testing /auth/register")
    reg_data = {
        "email": "testuser@example.com",
        "name": "Test User",
        "password": "testpass123"
    }
    resp = requests.post(f"{BASE_URL}/auth/register", json=reg_data)
    print(f"   Status: {resp.status_code}")
    print(f"   Response: {resp.json()}\n")
    
    if resp.status_code != 201:
        print("❌ Registration failed!")
        return False
    
    user_data = resp.json()
    user_id = user_data.get("id")
    
    # Test 2: Login with the same credentials
    print("2️⃣  Testing /auth/login")
    login_data = {
        "email": "testuser@example.com",
        "password": "testpass123"
    }
    resp = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    print(f"   Status: {resp.status_code}")
    response = resp.json()
    print(f"   Response: {json.dumps(response, indent=2)}\n")
    
    if resp.status_code != 200:
        print("❌ Login failed!")
        return False
    
    token = response.get("token")
    
    # Test 3: Verify token works for getting decisions
    print("3️⃣  Testing authenticated request to /api/decisions")
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(f"{BASE_URL}/api/decisions", headers=headers)
    print(f"   Status: {resp.status_code}")
    print(f"   Response: {resp.json()}\n")
    
    if resp.status_code != 200:
        print("❌ Authenticated request failed!")
        return False
    
    # Test 4: Try to access without token
    print("4️⃣  Testing unauthenticated request (should fail)")
    resp = requests.get(f"{BASE_URL}/api/decisions")
    print(f"   Status: {resp.status_code}")
    print(f"   Response: {resp.json()}\n")
    
    if resp.status_code != 401:
        print("⚠️  Expected 401 Unauthorized!")
    else:
        print("✅ Correctly rejected unauthenticated request\n")
    
    # Test 5: Create a decision with authenticated user
    print("5️⃣  Testing POST /api/decisions (create decision)")
    decision_data = {
        "title": "Use PostgreSQL",
        "context": "Need a reliable database",
        "decision": "Adopt PostgreSQL for data storage",
        "consequences": "Need to set up and manage PostgreSQL instances"
    }
    resp = requests.post(f"{BASE_URL}/api/decisions", json=decision_data, headers=headers)
    print(f"   Status: {resp.status_code}")
    print(f"   Response: {resp.json()}\n")
    
    if resp.status_code not in [200, 201]:
        print("❌ Create decision failed!")
        return False
    
    print("✅ All tests passed!")
    return True

if __name__ == "__main__":
    try:
        test_auth_flow()
    except Exception as e:
        print(f"❌ Error: {e}")
